from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from .config import settings


def _prepare_url(raw: str) -> tuple[str, dict]:
    """Приводить будь-який рядок підключення до формату SQLAlchemy async."""
    if not raw:
        return "sqlite+aiosqlite:///./univibe.db", {}

    url = raw.strip()
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+asyncpg://" + url[len("postgresql://"):]

    connect_args: dict = {}
    if url.startswith("postgresql+asyncpg://"):
        parts = urlsplit(url)
        query = dict(parse_qsl(parts.query))
        sslmode = query.pop("sslmode", None)
        query.pop("channel_binding", None)
        if sslmode and sslmode != "disable":
            connect_args["ssl"] = True
        # потрібно для пулерів типу pgbouncer (Supabase)
        connect_args["statement_cache_size"] = 0
        url = urlunsplit(parts._replace(query=urlencode(query)))
    return url, connect_args


DB_URL, _connect_args = _prepare_url(settings.DATABASE_URL)
IS_SQLITE = DB_URL.startswith("sqlite")

engine = create_async_engine(
    DB_URL,
    connect_args=_connect_args,
    pool_pre_ping=True,  # Neon засинає, тому перевіряємо з'єднання
    **({} if IS_SQLITE else {"pool_recycle": 300}),
)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_session():
    async with SessionLocal() as session:
        yield session


async def init_db() -> None:
    """Автоматично створює відсутні таблиці (проста «авто-міграція»)."""
    from .models import Base

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
