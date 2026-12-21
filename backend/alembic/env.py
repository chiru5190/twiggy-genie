import asyncio
from alembic import context
from sqlalchemy import MetaData
from sqlalchemy.ext.asyncio import create_async_engine
from app.core.config import get_settings

# Phase 4 will substitute the real declarative model metadata.
target_metadata = MetaData()

def offline():
    context.configure(url=get_settings().database_url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()

def run(connection):
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()

async def online():
    engine = create_async_engine(get_settings().database_url)
    try:
        async with engine.connect() as connection:
            await connection.run_sync(run)
    finally:
        await engine.dispose()

if context.is_offline_mode():
    offline()
else:
    asyncio.run(online())
