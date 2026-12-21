# Imports are lazy so the transport/liveness probe can run before database packages
# or a PostgreSQL instance are installed.
async def check_database(url: str) -> bool:
    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import create_async_engine
    engine = create_async_engine(url, pool_pre_ping=True, connect_args={"timeout": 3})
    try:
        async with engine.connect() as conn:
            return (await conn.scalar(text("SELECT 1"))) == 1
    finally:
        await engine.dispose()
