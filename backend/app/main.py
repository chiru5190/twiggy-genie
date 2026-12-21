from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from app.core.config import Settings, get_settings
from app.mcp_server.server import build_mcp

def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    mcp = build_mcp(settings)
    mcp_app = mcp.streamable_http_app()

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        async with mcp.session_manager.run():
            yield

    app = FastAPI(title="Twiggy Genie", version="0.1.0", lifespan=lifespan)

    @app.get("/healthz")
    async def health():
        return {"status": "ok", "phase": 2, "service": "twiggy-genie"}

    @app.get("/readyz")
    async def ready():
        try:
            from app.core.database import check_database
            if await check_database(settings.database_url):
                return {"status": "ready", "database": "reachable"}
        except Exception:
            pass
        return JSONResponse({"status": "not_ready", "database": "unavailable"}, status_code=503)

    # Mount the SDK application at root after our explicit routes. Its exact
    # internal route is /mcp (not /mcp/mcp or /mcp/).
    # Frontend production static mounting will be integrated in Phase 7.
    app.mount("/", mcp_app)
    return app

app = create_app()
