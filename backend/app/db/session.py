```python
"""Database engine, session factory, and transaction helpers."""

from collections.abc import Generator
from contextlib import contextmanager

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings


def create_db_engine(database_url: str | None = None) -> Engine:
    """Create a configured SQLAlchemy database engine."""

    url = database_url or settings.DATABASE_URL

    connect_args = (
        {"check_same_thread": False}
        if url.startswith("sqlite")
        else {}
    )

    engine_options = {
        "echo": getattr(settings, "DB_ECHO", False),
        "pool_pre_ping": not url.startswith("sqlite"),
        "connect_args": connect_args,
    }

    if not url.startswith("sqlite"):
        engine_options["pool_size"] = getattr(settings, "DB_POOL_SIZE", 10)
        engine_options["max_overflow"] = getattr(
            settings, "DB_MAX_OVERFLOW", 20
        )

    return create_engine(url, **engine_options)


def _build_engine(database_url: str) -> Engine:
    """Build an engine using the configured database URL."""
    return create_db_engine(database_url)


engine = create_db_engine()

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
    class_=Session,
)


def get_db() -> Generator[Session, None, None]:
    """Provide a request-scoped SQLAlchemy session."""

    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


@contextmanager
def transaction_scope(
    session_factory: sessionmaker = SessionLocal,
) -> Generator[Session, None, None]:
    """Provide a transactional scope around a series of operations."""

    session = session_factory()

    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def check_database_connection(db_engine: Engine = engine) -> bool:
    """Verify database connectivity using a lightweight SELECT 1 query."""

    with db_engine.connect() as conn:
        result = conn.execute(text("SELECT 1")).scalar()
        return result == 1
```