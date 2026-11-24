"""Logging setup: console + rotating file in logs/."""
from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler

from .config import load_config, repo_path


def setup_logging(level: int = logging.INFO, log_name: str = "pipeline.log") -> None:
    root = logging.getLogger()
    if getattr(root, "_agmarknet_configured", False):
        return
    fmt = logging.Formatter("%(asctime)s %(levelname)-7s %(name)s: %(message)s")
    root.setLevel(level)
    console = logging.StreamHandler()
    console.setFormatter(fmt)
    root.addHandler(console)
    logs_dir = repo_path(load_config()["paths"]["logs_dir"])
    logs_dir.mkdir(parents=True, exist_ok=True)
    fh = RotatingFileHandler(logs_dir / log_name, maxBytes=5_000_000, backupCount=3, encoding="utf-8")
    fh.setFormatter(fmt)
    root.addHandler(fh)
    root._agmarknet_configured = True  # type: ignore[attr-defined]
