from __future__ import annotations

import sys
from pathlib import Path


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def bundle_root() -> Path:
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        return Path(meipass)
    return Path(__file__).resolve().parent.parent


def display_root() -> Path:
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def logs_root() -> Path:
    target = display_root() / "logs"
    target.mkdir(parents=True, exist_ok=True)
    return target


def icon_candidates() -> list[Path]:
    return [
        display_root() / "branding" / "arcana_bloom.ico",
        bundle_root() / "branding" / "arcana_bloom.ico",
    ]


def resolve_icon_path() -> Path | None:
    for candidate in icon_candidates():
        if candidate.exists():
            return candidate
    return None
