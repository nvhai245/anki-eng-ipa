"""Convert raw Wiktextract (kaikki.org) entries into a compact form.

The compact form is what gets stored in the SQLite DB and what the rest of the
add-on works with. It is a plain dict so it can be serialised as JSON:

    {
        "word": "record",
        "pos": "verb",
        "etym": 2,                       # etymology number (0 if absent)
        "ipa": [{"ipa": "/ɹɪˈkɔːd/", "tags": ["Received-Pronunciation"]}, ...],
        "audio": [{"file": "en-us-record-verb.ogg", "tags": ["US"]}, ...],  # US/UK only
        "hyph": [["re", "cord"]],        # zero or more hyphenation variants
        "glosses": ["To make a record of information.", ...],
        "form_of": ["read"],             # lemma(s) if every sense is an inflection
        "form_label": "simple past and past participle",
        "vi": [["phonograph record", "đĩa than"], ...],  # Vietnamese translations
    }
"""

from __future__ import annotations

from typing import Any, Iterable

from .accent import UK, US, accent_score, audio_accent, is_untagged

MAX_GLOSSES = 8


def _ipa_relevant(tags: list[str]) -> bool:
    return accent_score(tags, US) is not None or accent_score(tags, UK) is not None or is_untagged(tags)


def _hyphenations(raw: dict[str, Any]) -> list[list[str]]:
    out: list[list[str]] = []
    for h in raw.get("hyphenations") or []:
        parts = h.get("parts") if isinstance(h, dict) else None
        if parts and all(isinstance(p, str) for p in parts):
            out.append(list(parts))
    # Older dumps used a flat "hyphenation" list of parts.
    old = raw.get("hyphenation")
    if not out and isinstance(old, list) and old and all(isinstance(p, str) for p in old):
        out.append(list(old))
    return out


def _form_of(senses: list[dict[str, Any]]) -> tuple[list[str], str]:
    """Return (lemmas, label) if *every* sense is a form-of/alt-of sense."""
    if not senses:
        return [], ""
    lemmas: list[str] = []
    label = ""
    for s in senses:
        refs = s.get("form_of") or s.get("alt_of")
        if not refs:
            return [], ""
        for r in refs:
            w = r.get("word") if isinstance(r, dict) else None
            if w and w not in lemmas:
                lemmas.append(w)
        if not label:
            gl = (s.get("glosses") or [""])[-1]
            # "simple past and past participle of read" -> "simple past and past participle"
            if " of " in gl:
                label = gl.rsplit(" of ", 1)[0].strip()
    return lemmas, label


def compact_entry(raw: dict[str, Any], max_glosses: int = MAX_GLOSSES) -> dict[str, Any] | None:
    """Compact one raw English entry. Returns None for non-English entries."""
    if raw.get("lang_code") != "en":
        return None
    word = raw.get("word")
    if not isinstance(word, str) or not word:
        return None

    ipa: list[dict[str, Any]] = []
    audio: list[dict[str, Any]] = []
    seen_ipa: set[tuple[str, tuple[str, ...]]] = set()
    seen_audio: set[str] = set()
    for s in raw.get("sounds") or []:
        if not isinstance(s, dict):
            continue
        tags = [t for t in (s.get("tags") or []) if isinstance(t, str)]
        # Only US/UK (or accent-neutral) data is ever used, so drop the rest.
        if s.get("ipa") and _ipa_relevant(tags):
            key = (s["ipa"], tuple(tags))
            if key not in seen_ipa:
                seen_ipa.add(key)
                ipa.append({"ipa": s["ipa"], "tags": tags})
        if s.get("audio") and (s.get("mp3_url") or s.get("ogg_url")):
            item = {"file": s["audio"], "tags": tags}
            # URLs are derived from the file name (core.commons), not stored.
            if s["audio"] not in seen_audio and audio_accent(item) is not None:
                seen_audio.add(s["audio"])
                audio.append(item)

    senses = [s for s in (raw.get("senses") or []) if isinstance(s, dict)]
    glosses: list[str] = []
    for s in senses:
        gl = s.get("glosses") or s.get("raw_glosses")
        if not gl:
            continue
        text = gl[-1].strip()  # last item is the most specific sub-sense
        if text and text not in glosses:
            glosses.append(text)
        if len(glosses) >= max_glosses:
            break

    form_of, form_label = _form_of(senses)

    vi: list[list[str]] = []
    trs = list(raw.get("translations") or [])
    for s in senses:
        trs.extend(s.get("translations") or [])
    for t in trs:
        if not isinstance(t, dict) or t.get("lang_code") != "vi" or not t.get("word"):
            continue
        pair = [str(t.get("sense") or "").strip(), str(t["word"]).strip()]
        if pair not in vi:
            vi.append(pair)

    out: dict[str, Any] = {
        "word": word,
        "pos": raw.get("pos") or "",
        "etym": int(raw.get("etymology_number") or 0),
        "ipa": ipa,
        "audio": audio,
        "hyph": _hyphenations(raw),
        "glosses": glosses,
    }
    if vi:
        out["vi"] = vi
    if form_of:
        out["form_of"] = form_of
        out["form_label"] = form_label
    return out


def compact_entries(raws: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for r in raws:
        c = compact_entry(r)
        if c is not None:
            out.append(c)
    return out


def is_useful(entry: dict[str, Any]) -> bool:
    """Whether an entry is worth storing in the pronunciation DB.

    Anything with pronunciation data is kept. Entries without it are kept only
    for single words (so definitions still work), not for multi-word phrases.
    """
    if entry["ipa"] or entry["audio"] or entry.get("form_of") or entry["hyph"]:
        return True
    return " " not in entry["word"] and bool(entry["glosses"])
