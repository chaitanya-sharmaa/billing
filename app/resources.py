"""Locate bundled resources (works from source and from a PyInstaller build)."""

from __future__ import annotations

import sys
from pathlib import Path

BUILTIN_SIGNATURE = "builtin"


def resource_path(relative: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / relative


def resolve_signature(path_value: str) -> str:
    """'builtin' -> bundled signature from the user's sheet; '' -> none; else a file path."""
    if (path_value or "").strip() == BUILTIN_SIGNATURE:
        return str(resource_path("assets/signature.png"))
    return (path_value or "").strip()
