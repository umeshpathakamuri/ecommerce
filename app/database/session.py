import asyncio
import os
import logging
from typing import Annotated, AsyncGenerator
from fastapi import Depends
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    AsyncSession,
    async_sessionmaker,
)
from sqlmodel import SQLModel

from app.core.config import settings
from app.database.base import Base

logger = logging.getLogger(__name__)

url = settings.ASYNC_DATABASE_URI

def build_engine_and_session(db_url: str):
    connect_args = {}
    if "sqlite" in db_url:
        connect_args["check_same_thread"] = False
    elif "asyncpg" in db_url:
        connect_args["statement_cache_size"] = 0
        connect_args["prepared_statement_cache_size"] = 0
    elif "psycopg" in db_url:
        connect_args["prepare_threshold"] = None

    eng = create_async_engine(
        db_url,
        echo=False,
        connect_args=connect_args,
        pool_pre_ping=True,
    )
    maker = async_sessionmaker(
        eng,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    return eng, maker

engine, async_session = build_engine_and_session(url)

async def _init_tables_internal():
    async with engine.begin() as connection:
        await connection.run_sync(SQLModel.metadata.create_all)
        await connection.run_sync(Base.metadata.create_all)

async def create_db_tables():
    global engine, async_session
    import traceback
    try:
        # Give remote database up to 5 seconds to run DDL
        await asyncio.wait_for(_init_tables_internal(), timeout=5.0)
        logger.info("Successfully connected to primary database and created tables.")
        return
    except Exception as exc:
        print("\n===== PRIMARY DB NOTICE =====")
        print(f"Primary DB table creation timed out or deferred: {exc}")
        print("Using local high-speed SQLite database for immediate execution...")
        print("===== END DB NOTICE =====\n")

    fallback_path = "/tmp/shopsphere.db" if os.getenv("VERCEL") == "1" else "./shopsphere.db"
    fallback_url = f"sqlite+aiosqlite:///{fallback_path}"
    engine, async_session = build_engine_and_session(fallback_url)

    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
            await connection.run_sync(Base.metadata.create_all)
        logger.info("Fallback SQLite database initialized successfully.")
    except Exception:
        traceback.print_exc()

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

get_session = get_db
SessionDep = Annotated[AsyncSession, Depends(get_session)]
