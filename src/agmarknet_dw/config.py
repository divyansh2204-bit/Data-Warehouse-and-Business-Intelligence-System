"""Configuration: YAML pipeline settings plus database connection from environment / .env."""
from __future__ import annotations

import getpass
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml
from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = REPO_ROOT / "configs" / "pipeline.yaml"

# Only databases whose name starts with this prefix may ever be touched by this project.
ALLOWED_DB_PREFIX = "agmarknet_dw"

load_dotenv(REPO_ROOT / ".env", override=False)


class UnsafeDatabaseError(RuntimeError):
    """Raised when code is asked to connect to a database outside this project."""


def assert_safe_db_name(name: str) -> str:
    """Refuse any database that does not belong to this project (e.g. `agmarknet`)."""
    if not (name == ALLOWED_DB_PREFIX or name.startswith(ALLOWED_DB_PREFIX + "_")):
        raise UnsafeDatabaseError(
            f"Refusing to use database {name!r}: only '{ALLOWED_DB_PREFIX}' or "
            f"'{ALLOWED_DB_PREFIX}_*' databases are allowed."
        )
    return name


@dataclass(frozen=True)
class DbSettings:
    host: str
    port: int
    user: str
    password: str
    database: str

    def url(self, database: str | None = None) -> str:
        db = assert_safe_db_name(database or self.database)
        auth = self.user if not self.password else f"{self.user}:{self.password}"
        return f"postgresql+psycopg://{auth}@{self.host}:{self.port}/{db}"

    def maintenance_url(self) -> str:
        """URL of the `postgres` maintenance DB, used only for CREATE/DROP DATABASE of project DBs."""
        auth = self.user if not self.password else f"{self.user}:{self.password}"
        return f"postgresql+psycopg://{auth}@{self.host}:{self.port}/postgres"


def db_settings(database: str | None = None) -> DbSettings:
    return DbSettings(
        host=os.getenv("PGHOST", "localhost"),
        port=int(os.getenv("PGPORT", "5432")),
        user=os.getenv("PGUSER", getpass.getuser()),
        password=os.getenv("PGPASSWORD", ""),
        database=assert_safe_db_name(database or os.getenv("DW_DATABASE", "agmarknet_dw")),
    )


def test_database_name() -> str:
    return assert_safe_db_name(os.getenv("DW_TEST_DATABASE", "agmarknet_dw_test"))


@lru_cache(maxsize=1)
def load_config() -> dict:
    with open(CONFIG_PATH, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def repo_path(relative: str) -> Path:
    p = Path(relative)
    return p if p.is_absolute() else REPO_ROOT / p
