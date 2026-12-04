"""Separate bundled read-only resources from persistent local data."""
from pathlib import Path
import sys


def resource_root():
    return Path(__file__).resolve().parent.parent


def application_root():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return resource_root()


def database_path():
    return application_root() / "data" / "okhe.sqlite3"
