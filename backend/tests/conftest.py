"""Pytest configuration and optional live PostgreSQL fixtures."""

from __future__ import annotations

from collections.abc import Generator
import os
from pathlib import Path
import sys

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


@pytest.fixture(scope="session")
def pg_database_url() -> str:
    """Return TEST_DATABASE_URL or skip live PostgreSQL integration tests."""
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL is not set; skipping live PostgreSQL integration tests.")
    return url


@pytest.fixture(scope="session")
def pg_engine(pg_database_url: str) -> Generator[Engine, None, None]:
    """Create a PostgreSQL test engine and verify connectivity."""
    engine = create_engine(pg_database_url, pool_pre_ping=True)
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:
        engine.dispose()
        pytest.skip(f"PostgreSQL test database is unreachable: {exc}")
    yield engine
    engine.dispose()


@pytest.fixture()
def pg_session(pg_engine: Engine) -> Generator[Session, None, None]:
    """Yield a transactional session rolled back after each test."""
    connection = pg_engine.connect()
    transaction = connection.begin()
    session_factory = sessionmaker(bind=connection, autoflush=False, expire_on_commit=False)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()
