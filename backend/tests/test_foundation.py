import asyncio
import os
import socket
import subprocess
import sys
import time
import unittest
from uuid import uuid4
from datetime import datetime, timezone, timedelta
import httpx
import jwt
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from app.core.config import Settings
from app.core.security import issue_probe_token, decode_probe_token

class FoundationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            cls.port = s.getsockname()[1]
        cls.url = f"http://127.0.0.1:{cls.port}"
        cls.secret = "phase-two-test-secret-only-not-for-deployment-" + str(uuid4())
        cls.settings = Settings(_env_file=None, app_env="test", jwt_secret=cls.secret,
            public_base_url=cls.url)
        env = {**os.environ, "APP_ENV": "test", "JWT_SECRET": cls.secret,
               "JWT_ISSUER": cls.settings.jwt_issuer, "JWT_AUDIENCE": cls.settings.jwt_audience,
               "PUBLIC_BASE_URL": cls.url}
        cls.proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app",
            "--host", "127.0.0.1", "--port", str(cls.port), "--log-level", "error"],
            env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        cls.addClassCleanup(cls._stop_server)
        for _ in range(100):
            try:
                if httpx.get(cls.url + "/healthz", timeout=0.2, trust_env=False).status_code == 200:
                    return
            except httpx.RequestError:
                pass
            if cls.proc.poll() is not None:
                raise RuntimeError(cls.proc.stderr.read().decode())
            time.sleep(0.05)
        raise RuntimeError("Backend did not start")

    @classmethod
    def _stop_server(cls):
        if cls.proc.poll() is None:
            cls.proc.terminate()
            cls.proc.wait(timeout=5)
        cls.proc.stderr.close()

    def test_health(self):
        self.assertEqual(httpx.get(self.url + "/healthz", trust_env=False).json()["phase"], 2)

    def test_no_bearer_rejected(self):
        response = httpx.post(self.url + "/mcp", trust_env=False, json={"jsonrpc":"2.0", "id":1,"method":"tools/list"})
        self.assertEqual(response.status_code, 401)

    def test_invalid_bearer_rejected(self):
        response = httpx.post(self.url + "/mcp", trust_env=False, headers={"Authorization":"Bearer invalid"},
                             json={"jsonrpc":"2.0","id":1,"method":"tools/list"})
        self.assertEqual(response.status_code, 401)

    def test_expired_and_forged_tokens(self):
        subject = uuid4()
        token = issue_probe_token(self.settings, subject)
        self.assertEqual(decode_probe_token(self.settings, token)["sub"], str(subject))
        claims = jwt.decode(token, options={"verify_signature":False})
        claims["exp"] = datetime.now(timezone.utc) - timedelta(seconds=1)
        expired = jwt.encode(claims, self.secret, algorithm="HS256")
        forged = jwt.encode(claims | {"exp": datetime.now(timezone.utc)+timedelta(minutes=5)}, "wrong-secret-"*5, algorithm="HS256")
        for value in [expired, forged]:
            with self.assertRaises(jwt.InvalidTokenError):
                decode_probe_token(self.settings, value)
            response = httpx.post(self.url + "/mcp", trust_env=False, headers={"Authorization":f"Bearer {value}"},
                                  json={"jsonrpc":"2.0","id":1,"method":"tools/list"})
            self.assertEqual(response.status_code, 401)

    def test_sdk_two_identities(self):
        async def verify():
            for subject in [uuid4(), uuid4()]:
                token = issue_probe_token(self.settings, subject)
                async with httpx.AsyncClient(trust_env=False, headers={"Authorization": f"Bearer {token}"}) as http:
                    async with streamable_http_client(self.url + "/mcp", http_client=http) as (read, write, _):
                        async with ClientSession(read, write) as session:
                            await session.initialize()
                            tools = await session.list_tools()
                            self.assertEqual([t.name for t in tools.tools], ["connection_probe"])
                            result = await session.call_tool("connection_probe", {})
                            self.assertFalse(result.isError)
                            self.assertEqual(result.structuredContent["subject"], str(subject))
                            self.assertTrue(result.structuredContent["authenticated"])
        asyncio.run(verify())

    def test_production_probe_token_disabled(self):
        settings = Settings(_env_file=None, app_env="production", jwt_secret=self.secret)
        with self.assertRaises(RuntimeError):
            issue_probe_token(settings, uuid4())

if __name__ == "__main__":
    unittest.main()
