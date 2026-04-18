import ssl
from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.config import settings

_pool_size = 5 if settings.ENVIRONMENT == "production" else 20
_max_overflow = 3 if settings.ENVIRONMENT == "production" else 10

_db_url = settings.DATABASE_URL
_connect_args: dict[str, object] = {}
if "neon.tech" in _db_url or "ssl=true" in _db_url:
    _connect_args["ssl"] = ssl.create_default_context()
_db_url = _db_url.replace("?ssl=true", "").replace("&ssl=true", "")

engine = create_async_engine(
    _db_url,
    echo=settings.ENVIRONMENT == "development",
    pool_size=_pool_size,
    max_overflow=_max_overflow,
    pool_pre_ping=True,
    pool_recycle=300,
    connect_args=_connect_args,
)

async_session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_db() -> AsyncIterator[AsyncSession]:
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
