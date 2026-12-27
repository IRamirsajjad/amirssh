"""Consistent SQLite backups using the standard library backup API."""

from __future__ import annotations

import logging
import sqlite3
from datetime import datetime
from pathlib import Path

from sqlalchemy.engine import make_url

from config.settings import Settings, get_settings

logger = logging.getLogger("mashhad_auto.backup")


class BackupService:
    def __init__(self, database_url: str | None = None, settings: Settings | None = None):
        self.settings = settings or get_settings()
        self.database_url = database_url or self.settings.database_url

    def create_backup(self, destination: Path | None = None) -> Path:
        url = make_url(self.database_url)
        if url.get_backend_name() != "sqlite" or not url.database or url.database == ":memory:":
            raise ValueError("Backups currently require a file-based SQLite database")
        source_path = Path(url.database).expanduser().resolve()
        if not source_path.exists():
            raise FileNotFoundError(f"Database does not exist: {source_path}")
        if destination is None:
            backup_dir = self.settings.exports_dir / "backups"
            backup_dir.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            destination = backup_dir / f"mashhad_auto_{stamp}.db"
        destination = Path(destination).expanduser().resolve()
        if destination == source_path:
            raise ValueError("Backup destination must differ from the active database")
        destination.parent.mkdir(parents=True, exist_ok=True)
        source = sqlite3.connect(f"{source_path.as_uri()}?mode=ro", uri=True)
        target = sqlite3.connect(destination)
        try:
            source.backup(target)
        finally:
            target.close()
            source.close()
        logger.info("SQLite backup created; path=%s", destination)
        return destination

    def list_backups(self) -> list[Path]:
        directory = self.settings.exports_dir / "backups"
        if not directory.exists():
            return []
        return sorted(directory.glob("mashhad_auto_*.db"), reverse=True)
