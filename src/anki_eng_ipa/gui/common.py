"""Small helpers shared by the GUI modules."""

from __future__ import annotations

from pathlib import Path

from aqt import mw
from aqt.utils import tooltip

from .. import config, fill

ADDON_NAME = "English IPA"
ADDON_DIR = Path(__file__).resolve().parent.parent


def user_files() -> Path:
    p = ADDON_DIR / "user_files"
    p.mkdir(exist_ok=True)
    return p


def sources(cfg: config.Config):
    return fill.get_sources(cfg, user_files())


def note_type_name(note) -> str:
    nt = note.note_type()
    return nt["name"] if nt else ""


def note_fields(note) -> dict[str, str]:
    return dict(note.items())


def notify(msg: str, period: int = 3000, parent=None) -> None:
    tooltip(f"{ADDON_NAME}: {msg}", period=period, parent=parent)


def summarize_errors(errors: list[str], limit: int = 3) -> str:
    if not errors:
        return ""
    head = "<br>".join(errors[:limit])
    more = f"<br>…and {len(errors) - limit} more" if len(errors) > limit else ""
    return head + more


def no_sources_message() -> str:
    return ("No dictionary source is enabled. Turn on online lookup or install the offline "
            "database (Tools → English IPA).")


__all__ = ["mw", "user_files", "sources", "note_type_name", "note_fields", "notify",
           "summarize_errors", "no_sources_message", "ADDON_NAME"]
