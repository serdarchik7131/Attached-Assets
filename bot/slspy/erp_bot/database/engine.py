import os
from pathlib import Path
from sqlalchemy.ext.asyncio import create_async_engine, AsyncEngine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base

BASE_DIR = Path(__file__).resolve().parent.parent

# Production: DATABASE_URL (PostgreSQL), dev fallback: SQLite
_raw_url = os.getenv("DATABASE_URL") or os.getenv("DB_URL") or f"sqlite+aiosqlite:///{BASE_DIR / 'data.db'}"

# asyncpg uchun postgresql+asyncpg prefix
if _raw_url.startswith("postgresql://"):
    _raw_url = _raw_url.replace("postgresql://", "postgresql+asyncpg://", 1)
elif _raw_url.startswith("postgres://"):
    _raw_url = _raw_url.replace("postgres://", "postgresql+asyncpg://", 1)

DATABASE_URL = _raw_url

engine: AsyncEngine = create_async_engine(DATABASE_URL, future=True, echo=False)
async_session = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

Base = declarative_base()


async def init_db() -> None:
    """Create database tables if they don't exist."""
    try:
        from . import models_orm  # noqa: F401
    except Exception:
        pass

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
