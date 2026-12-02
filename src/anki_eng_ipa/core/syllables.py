"""Syllabification and stress marking."""

from __future__ import annotations

import functools
from typing import Optional

PRIMARY = "ˈ"
SECONDARY = "ˌ"
_STRIP = "/[] "


def ipa_syllables(ipa: str) -> list[tuple[str, int]]:
    """Split an IPA transcription into (syllable, stress) pairs.

    stress: 1 = primary, 2 = secondary, 0 = none. Relies on the syllable dots
    and stress marks that Wiktionary transcriptions usually contain, so a
    transcription without them yields fewer syllables than it really has.
    Callers must check the count before trusting it.
    """
    ipa = ipa.strip().strip(_STRIP)
    # Use only the first alternative if several are given ("/a/, /b/").
    ipa = ipa.split(",")[0].strip().strip(_STRIP)
    # Optional segments "(ə)" don't make syllables of their own.
    ipa = ipa.replace("(", "").replace(")", "")
    out: list[tuple[str, int]] = []
    cur, stress = "", 0
    for ch in ipa:
        if ch in (".", PRIMARY, SECONDARY, " ", "‿"):
            if cur:
                out.append((cur, stress))
            cur = ""
            stress = 1 if ch == PRIMARY else 2 if ch == SECONDARY else 0
        else:
            cur += ch
    if cur:
        out.append((cur, stress))
    return out


@functools.lru_cache(maxsize=2)
def _pyphen(lang: str):
    from ..vendor import pyphen

    return pyphen.Pyphen(lang=lang)


def hyphenate(word: str, lang: str = "en_US") -> list[str]:
    """Fallback syllabification with Hunspell patterns (not always accurate)."""
    if " " in word:
        return [word]
    return _pyphen(lang).inserted(word, hyphen="\x00").split("\x00")


def stressed_index(parts: list[str], ipa: Optional[str]) -> Optional[int]:
    """Index of the primary-stressed part, if the IPA lines up with ``parts``."""
    if not ipa or len(parts) < 2:
        return None
    syl = ipa_syllables(ipa)
    if len(syl) != len(parts):
        return None
    for i, (_, s) in enumerate(syl):
        if s == 1:
            return i
    return None


def format_syllables(parts: list[str], ipa: Optional[str] = None, *, sep: str = "·",
                     highlight: bool = True) -> str:
    """'pro·nun·ci·<b>a</b>·tion'-style string (HTML)."""
    idx = stressed_index(parts, ipa) if highlight else None
    out = [f"<b>{p}</b>" if i == idx else p for i, p in enumerate(parts)]
    return sep.join(out)
