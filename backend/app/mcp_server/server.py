from urllib.parse import urlsplit
import jwt
from mcp.server.fastmcp import FastMCP
from mcp.server.auth.provider import AccessToken
from mcp.server.auth.settings import AuthSettings
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import BaseModel
from app.core.config import Settings
from app.core.security import decode_probe_token

class ProbeVerifier:
    def __init__(self, settings: Settings):
        self.settings = settings

    async def verify_token(self, token: str) -> AccessToken | None:
        try:
            claims = decode_probe_token(self.settings, token)
        except (jwt.InvalidTokenError, ValueError, TypeError, KeyError):
            return None
        return AccessToken(token=token, client_id=claims["sub"], subject=claims["sub"],
                           scopes=["mcp:probe"], expires_at=claims["exp"])

class ConnectionStatus(BaseModel):
    authenticated: bool
    subject: str
    stage: str = "phase-2-probe"

def build_mcp(settings: Settings) -> FastMCP:
    parsed = urlsplit(settings.public_base_url)
    host = parsed.netloc
    origin = f"{parsed.scheme}://{host}"
    mcp = FastMCP(
        "Twiggy Genie - Development Transport Probe",
        stateless_http=True, json_response=True, streamable_http_path="/mcp",
        token_verifier=ProbeVerifier(settings),
        auth=AuthSettings(issuer_url=settings.public_base_url,
            resource_server_url=settings.public_base_url.rstrip("/") + "/mcp",
            required_scopes=["mcp:probe"]),
        transport_security=TransportSecuritySettings(
            allowed_hosts=[host, "localhost:*", "127.0.0.1:*"],
            allowed_origins=[origin, "http://localhost:*", "http://127.0.0.1:*"]))
    if settings.app_env != "production":
        @mcp.tool()
        def connection_probe() -> ConnectionStatus:
            """Temporary developer-only tool to verify transport and per-request identity."""
            access = get_access_token()
            if access is None or access.subject is None:
                raise RuntimeError("Missing authentication context")
            return ConnectionStatus(authenticated=True, subject=access.subject)
    return mcp
