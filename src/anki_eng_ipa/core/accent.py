"""Classify Wiktionary pronunciation/audio tags into US / UK accents."""

from __future__ import annotations

import re
from typing import Any, Iterable

US = "US"
UK = "UK"

# Lower score = better match. Tags not listed here don't identify the accent.
US_TAGS = {
    "general-american": 0,
    "us": 1,
    "ga": 1,
    "genam": 1,
    "american": 2,
    "canada": 5,
}
UK_TAGS = {
    "received-pronunciation": 0,
    "rp": 0,
    "uk": 1,
    "british": 1,
    "england": 2,
    "standard-southern-british": 1,
}
# Pronunciations tagged with these are historical/dialectal: avoid them.
BAD_TAGS = {"early", "modern", "obsolete", "archaic", "dialectal", "nonstandard", "rare", "middle"}

_AUDIO_PREFIX = re.compile(r"^en[-_ ]?(us|uk|gb|au|ca|nz|ie|in)[-_ ]", re.I)


def _norm(tags: Iterable[str]) -> set[str]:
    return {t.lower() for t in tags}


def accent_score(tags: Iterable[str], accent: str, extra_us: Iterable[str] = ()) -> int | None:
    """How well ``tags`` match ``accent``; None if they don't match at all."""
    t = _norm(tags)
    table = dict(US_TAGS if accent == US else UK_TAGS)
    if accent == US:
        for x in extra_us:
            table.setdefault(x.lower(), 5)
    scores = [table[x] for x in t if x in table]
    if not scores:
        return None
    score = min(scores)
    if t & BAD_TAGS:
        score += 50
    return score


def is_untagged(tags: Iterable[str]) -> bool:
    """True if tags don't name any accent (so the IPA may apply to both)."""
    t = _norm(tags)
    if t & BAD_TAGS:
        return False
    return not (t & set(US_TAGS)) and not (t & set(UK_TAGS)) and not _has_other_region(t)


def _has_other_region(t: set[str]) -> bool:
    regions = {
        "australia", "new-zealand", "ireland", "scotland", "india", "south-africa",
        "philippines", "singapore", "nigeria", "jamaica", "wales", "northern-england",
    }
    return bool(t & regions)


def select_ipa(ipas: list[dict[str, Any]], accent: str, *, untagged_fallback: bool = True,
               extra_us: Iterable[str] = ()) -> list[str]:
    """Pick IPA strings for an accent, best first (order otherwise preserved)."""
    scored = []
    for i, item in enumerate(ipas):
        s = accent_score(item.get("tags") or [], accent, extra_us)
        if s is not None:
            scored.append((s, i, item["ipa"]))
    if scored:
        scored.sort()
        best = scored[0][0]
        # Keep only the best tier (e.g. RP over "British Southern Standard").
        out = [ipa for s, _, ipa in scored if s == best]
    elif untagged_fallback:
        out = [item["ipa"] for item in ipas if is_untagged(item.get("tags") or [])]
    else:
        out = []
    return _dedupe(out)


def audio_accent(item: dict[str, Any]) -> str | None:
    """Accent of an audio item, from tags or the conventional file-name prefix."""
    tags = item.get("tags") or []
    us, uk = accent_score(tags, US), accent_score(tags, UK)
    if us is not None and (uk is None or us <= uk):
        return US
    if uk is not None:
        return UK
    m = _AUDIO_PREFIX.match(item.get("file") or "")
    if m:
        region = m.group(1).lower()
        if region == "us":
            return US
        if region in ("uk", "gb"):
            return UK
    return None


def _dedupe(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out = []
    for x in items:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out
