"""Environment-based settings with no committed credentials."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, Field

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _absolute_path(value: str | Path) -> Path:
    path = Path(value).expanduser()
    return path if path.is_absolute() else PROJECT_ROOT / path


class Settings(BaseModel):
    """Runtime settings.

    Environment variables are read by :meth:`from_env`.  The database URL can
    be overridden for tests or a later cloud deployment; no secret is stored
    in this object by default.
    """

    data_dir: Path = Field(default=PROJECT_ROOT / "data")
    exports_dir: Path = Field(default=PROJECT_ROOT / "exports")
    logs_dir: Path = Field(default=PROJECT_ROOT / "logs")
    database_url: str = Field(default="")
    min_training_rows: int = Field(default=12, ge=6)
    min_comparable_listings: int = Field(default=3, ge=1)
    random_state: int = Field(default=42)

    @classmethod
    def from_env(cls) -> "Settings":
        data_dir = _absolute_path(os.getenv("MAI_DATA_DIR", "data"))
        exports_dir = _absolute_path(os.getenv("MAI_EXPORTS_DIR", "exports"))
        logs_dir = _absolute_path(os.getenv("MAI_LOGS_DIR", "logs"))
        default_database = (data_dir / "mashhad_auto.db").as_posix()
        database_url = os.getenv(
            "MAI_DATABASE_URL", f"sqlite:///{default_database}"
        )
        return cls(
            data_dir=data_dir,
            exports_dir=exports_dir,
            logs_dir=logs_dir,
            database_url=database_url,
            min_training_rows=int(os.getenv("MAI_MIN_TRAINING_ROWS", "12")),
            min_comparable_listings=int(
                os.getenv("MAI_MIN_COMPARABLE_LISTINGS", "3")
            ),
            random_state=int(os.getenv("MAI_RANDOM_STATE", "42")),
        )

    def ensure_directories(self) -> None:
        for directory in (self.data_dir, self.exports_dir, self.logs_dir):
            directory.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings.from_env()
    settings.ensure_directories()
    return settings
