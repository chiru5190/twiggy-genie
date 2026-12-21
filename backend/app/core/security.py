from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4
import jwt
from app.core.config import Settings

# Phase 2 transport probe only. Persistent users, password hashes, revocation
# and account-scoped authorization arrive in Phase 4.
def issue_probe_token(settings: Settings, subject: UUID, ttl_seconds: int = 300) -> str:
    if settings.app_env == "production":
        raise RuntimeError("Development probe tokens are disabled in production")
    if not 1 <= ttl_seconds <= 600:
        raise ValueError("Probe token lifetime must be 1–600 seconds")
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {"sub": str(subject), "iss": settings.jwt_issuer, "aud": settings.jwt_audience,
         "iat": now, "exp": now + timedelta(seconds=ttl_seconds), "jti": str(uuid4()),
         "scope": "mcp:probe"},
        settings.jwt_secret.get_secret_value(), algorithm="HS256")

def decode_probe_token(settings: Settings, token: str) -> dict:
    if settings.app_env == "production":
        raise jwt.InvalidTokenError("Development probe disabled")
    claims = jwt.decode(token, settings.jwt_secret.get_secret_value(),
        algorithms=["HS256"], issuer=settings.jwt_issuer, audience=settings.jwt_audience,
        options={"require": ["sub", "iss", "aud", "iat", "exp", "jti", "scope"]})
    UUID(claims["sub"])
    if claims["scope"] != "mcp:probe":
        raise jwt.InvalidTokenError("Incorrect scope")
    return claims
