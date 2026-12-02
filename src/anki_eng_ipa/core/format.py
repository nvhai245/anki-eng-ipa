"""Render a WordInfo into the HTML that goes into note fields."""

from __future__ import annotations

import html
from dataclasses import dataclass
from typing import Optional

from .accent import UK, US
from .lookup import PronGroup, WordInfo
from .syllables import format_syllables, hyphenate

POS_ABBR = {
    "noun": "n.", "verb": "v.", "adj": "adj.", "adv": "adv.", "prep": "prep.",
    "pron": "pron.", "conj": "conj.", "intj": "interj.", "det": "det.", "article": "art.",
    "num": "num.", "name": "proper n.", "particle": "part.", "phrase": "phr.",
    "prefix": "prefix", "suffix": "suffix", "contraction": "contr.", "abbrev": "abbr.",
}
POS_NAMES = {
    "adj": "adjective", "adv": "adverb", "prep": "preposition", "pron": "pronoun",
    "conj": "conjunction", "intj": "interjection", "det": "determiner", "num": "numeral",
    "name": "proper noun", "abbrev": "abbreviation",
}
FORM_ABBR = {
    "simple past and past participle": "past",
    "simple past": "past",
    "past participle": "past part.",
    "present participle": "pres. part.",
    "present participle and gerund": "-ing",
    "plural": "pl.",
    "third-person singular simple present indicative": "3sg.",
    "comparative degree": "comp.",
    "superlative degree": "superl.",
}


@dataclass
class FormatOptions:
    homograph_mode: str = "all"  # "all" | "first"
    max_ipa_variants: int = 1  # how many alternative transcriptions per accent
    brackets: str = "keep"  # "keep" | "strip" | "slashes"
    highlight_stress: bool = True
    max_glosses: int = 3
    syllable_separator: str = "·"


def _esc(s: str) -> str:
    return html.escape(s, quote=False)


def pos_name(pos: str) -> str:
    return POS_NAMES.get(pos, pos)


def short_label(label: str) -> str:
    """'verb (simple past and past participle)' -> 'v. (past)'."""
    pos, _, rest = label.partition(" (")
    abbr = POS_ABBR.get(pos, pos)
    if rest:
        form = rest.rstrip(")")
        return f"{abbr} ({FORM_ABBR.get(form, form)})"
    return abbr


def _label_html(labels: list[str]) -> str:
    return f'<span class="eipa-pos">{_esc(", ".join(short_label(x) for x in labels))}</span>'


def _fmt_ipa(ipa: str, brackets: str) -> str:
    core = ipa.strip()
    if brackets == "keep":
        return core
    inner = core.strip("/[]")
    return inner if brackets == "strip" else f"/{inner}/"


def _groups(info: WordInfo, opts: FormatOptions) -> list[PronGroup]:
    return info.groups[:1] if opts.homograph_mode == "first" else info.groups


def _merge_by(items: list[tuple[str, list[str]]]) -> list[tuple[str, list[str]]]:
    """Merge (value, labels) pairs with equal values, keeping first-seen order."""
    out: list[tuple[str, list[str]]] = []
    for value, labels in items:
        for v, ls in out:
            if v == value:
                ls.extend(x for x in labels if x not in ls)
                break
        else:
            out.append((value, list(labels)))
    return out


def format_ipa(info: WordInfo, accent: str, opts: FormatOptions) -> str:
    items = []
    for g in _groups(info, opts):
        ipas = g.us_ipa if accent == US else g.uk_ipa
        if not ipas:
            continue
        text = ", ".join(_fmt_ipa(x, opts.brackets) for x in ipas[: max(1, opts.max_ipa_variants)])
        items.append((text, g.labels))
    items = _merge_by(items)
    if not items:
        return ""
    if len(items) == 1:
        return _esc(items[0][0])
    return "<br>".join(f"{_label_html(labels)} {_esc(text)}" for text, labels in items)


def _stress_source(g: PronGroup) -> Optional[str]:
    # GA transcriptions on Wiktionary are more consistently dotted, so prefer them.
    return (g.us_ipa or g.uk_ipa or [None])[0]


def format_syllables_field(info: WordInfo, opts: FormatOptions) -> str:
    items = []
    for g in _groups(info, opts):
        parts = g.syllables or hyphenate(info.word)
        parts = [_esc(p) for p in parts]
        items.append(
            (format_syllables(parts, _stress_source(g), sep=opts.syllable_separator,
                              highlight=opts.highlight_stress), g.labels)
        )
    if not items:
        return opts.syllable_separator.join(_esc(p) for p in hyphenate(info.word))
    items = _merge_by(items)
    if len(items) == 1:
        return items[0][0]
    return "<br>".join(f"{_label_html(labels)} {text}" for text, labels in items)


def format_pos(info: WordInfo) -> str:
    return _esc(", ".join(pos_name(p) for p in info.pos_list))


def format_definitions(info: WordInfo, opts: FormatOptions) -> str:
    blocks = []
    for s in info.senses:
        gl = s.glosses[: max(1, opts.max_glosses)]
        lis = "".join(f"<li>{_esc(x)}</li>" for x in gl)
        blocks.append(f'<div class="eipa-sense">{_label_html([s.label])}<ol>{lis}</ol></div>')
    return "".join(blocks)


def _shorten(text: str, limit: int = 45) -> str:
    """Trim a long English sense hint at a word boundary."""
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0].rstrip(",;:—- ")
    return cut + "…"


def format_vietnamese(info: WordInfo, opts: FormatOptions) -> str:
    """'<pos> đĩa than, đĩa hát (phonograph record); …' per part of speech.

    The English sense is kept in small text so homographs stay distinguishable.
    POS labels are shown only when there is more than one part of speech.
    """
    groups = [g for g in info.vietnamese if g.senses]
    if not groups:
        return ""
    lines = []
    for g in groups:
        # Senses translating to the same words ("mèo" twice) collapse into one.
        merged: list[tuple[str, list[str]]] = []
        for sense, words in g.senses:
            if not any(ws == words for _, ws in merged):
                merged.append((sense, words))
        parts = []
        for sense, words in merged[: max(1, opts.max_glosses)]:
            hint = f' <span class="eipa-vi-sense">({_esc(_shorten(sense))})</span>' if sense else ""
            parts.append(f"{_esc(', '.join(words))}{hint}")
        body = "; ".join(parts)
        lines.append(f"{_label_html([g.label])} {body}" if len(groups) > 1 else body)
    return "<br>".join(lines)
