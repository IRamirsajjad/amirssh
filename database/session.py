"""SQLAlchemy engine and Alembic-backed database lifecycle."""

from __future__ import annotations

import logging
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
from typing import Iterator

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from config.logging import configure_logging
from config.settings import PROJECT_ROOT, Settings, get_settings

from .base import Base

logger = logging.getLogger("mashhad_auto.database")


class Database:
    def __init__(self, url: str | None = None, settings: Settings | None = None):
        self.settings = settings or get_settings()
        self.url = url or self.settings.database_url
        self.settings.ensure_directories()
        connect_args = (
            {"check_same_thread": False}
            if make_url(self.url).get_backend_name() == "sqlite"
            else {}
        )
        self.engine = create_engine(
            self.url, pool_pre_ping=True, connect_args=connect_args
        )
        if self.engine.dialect.name == "sqlite":
            @event.listens_for(self.engine, "connect")
            def enable_sqlite_foreign_keys(dbapi_connection, _connection_record):
                cursor = dbapi_connection.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()
        self.Session = sessionmaker(
            bind=self.engine, class_=Session, expire_on_commit=False
        )
        self._ensure_sqlite_parent()

    def _ensure_sqlite_parent(self) -> None:
        if self.engine.dialect.name != "sqlite":
            return
        database = make_url(self.url).database
        if database and database != ":memory:":
            Path(database).expanduser().resolve().parent.mkdir(
                parents=True, exist_ok=True
            )

    def initialize(self) -> None:
        """Apply all pending migrations using this engine's connection."""

        configure_logging()
        config = Config(str(PROJECT_ROOT / "alembic.ini"))
        config.set_main_option("script_location", str(PROJECT_ROOT / "database/alembic"))
        config.attributes["database_url"] = self.url
        # Sharing the connection also makes sqlite:///:memory: useful in tests.
        with self.engine.begin() as connection:
            config.attributes["connection"] = connection
            command.upgrade(config, "head")
        logger.info("Database migrations applied; revision=%s", self.migration_version())

    @contextmanager
    def session_scope(self) -> Iterator[Session]:
        session = self.Session()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def migration_version(self) -> str | None:
        try:
            with self.engine.connect() as connection:
                return connection.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalar_one_or_none()
        except Exception:
            return None

    def close(self) -> None:
        self.engine.dispose()


@lru_cache(maxsize=1)
def get_database() -> Database:
    return Database()
