"""Typed access to the add-on's config.json (no Qt imports here)."""

from __future__ import annotations

from dataclasses import dataclass, fields
from typing import Any, Optional

from .core.format import FormatOptions

TARGET_KEYS = ("ipa_us", "ipa_uk", "audio_us", "audio_uk", "syllables", "pos", "definition", "vietnamese")
TARGET_LABELS = {
    "ipa_us": "IPA (US)",
    "ipa_uk": "IPA (UK)",
    "audio_us": "Audio (US)",
    "audio_uk": "Audio (UK)",
    "syllables": "Syllables",
    "pos": "Part of speech",
    "definition": "Definition",
    "vietnamese": "Vietnamese (Tiếng Việt)",
}


@dataclass
class Profile:
    name: str = ""
    note_type: str = ""  # matched case-insensitively as a substring of the note type name
    source: str = "Word"
    ipa_us: str = ""
    ipa_uk: str = ""
    audio_us: str = ""
    audio_uk: str = ""
    syllables: str = ""
    pos: str = ""
    definition: str = ""
    vietnamese: str = ""

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Profile":
        known = {f.name for f in fields(cls)}
        return cls(**{k: str(v) for k, v in d.items() if k in known and v is not None})

    def to_dict(self) -> dict[str, str]:
        return {f.name: getattr(self, f.name) for f in fields(self)}

    def targets(self) -> dict[str, str]:
        """target key -> field name, for targets that are configured."""
        return {k: getattr(self, k) for k in TARGET_KEYS if getattr(self, k)}

    def matches(self, note_type_name: str, field_names: list[str]) -> bool:
        return (
            bool(self.note_type)
            and self.note_type.lower() in note_type_name.lower()
            and self.source in field_names
        )


@dataclass
class Config:
    profiles: list[Profile]
    auto_fill_on_focus_lost: bool = True
    fill_on_add: bool = True
    overwrite_existing: bool = False
    homograph_mode: str = "all"
    max_ipa_variants: int = 1
    ipa_brackets: str = "keep"
    highlight_stress: bool = True
    max_glosses: int = 3
    vietnamese_enabled: bool = True  # fill the "Tiếng Việt" (Vietnamese translations) field
    audio_source: str = "tts"  # "tts" | "wiktionary_then_tts" | "wiktionary"
    tts_voices_us: str = ""  # optional preferred voices, e.g. "Apple_Samantha"
    tts_voices_uk: str = ""
    audio_per_pronunciation: bool = True
    untagged_ipa_for_both: bool = True
    use_local_db: bool = True
    online_lookup: bool = True
    db_url: str = ""
    db_offer_done: bool = False  # first-run download prompt already shown
    db_update_offered: int = 0  # highest DB data version we've offered to download
    notetype_auto_created: bool = False  # created on first run; never re-create after that
    notetype_upgrade_offered: int = 0  # highest note type version we've offered to upgrade to
    request_timeout: int = 10

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Config":
        known = {f.name for f in fields(cls)} - {"profiles"}
        kwargs = {k: v for k, v in d.items() if k in known}
        profiles = [Profile.from_dict(p) for p in d.get("profiles") or [] if isinstance(p, dict)]
        return cls(profiles=profiles, **kwargs)

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {f.name: getattr(self, f.name) for f in fields(self) if f.name != "profiles"}
        d["profiles"] = [p.to_dict() for p in self.profiles]
        return d

    def format_options(self) -> FormatOptions:
        return FormatOptions(
            homograph_mode=self.homograph_mode,
            max_ipa_variants=int(self.max_ipa_variants),
            brackets=self.ipa_brackets,
            highlight_stress=bool(self.highlight_stress),
            max_glosses=int(self.max_glosses),
        )

    def find_profile(self, note_type_name: str, field_names: list[str]) -> Optional[Profile]:
        for p in self.profiles:
            if p.matches(note_type_name, field_names):
                return p
        return None


def load() -> Config:
    from aqt import mw

    raw = mw.addonManager.getConfig(__name__) or {}
    return Config.from_dict(raw)


def save(cfg: Config) -> None:
    from aqt import mw

    mw.addonManager.writeConfig(__name__, cfg.to_dict())
