"""Turn compact entries for a word into a structured, accent-split WordInfo."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Iterable, Optional, Sequence

from .accent import UK, US, audio_accent, select_ipa
from .commons import mp3_url
from .normalize import candidates
from .sources import Entries, Source


@dataclass
class Audio:
    file: str  # original Commons file name, e.g. "en-us-record-noun.ogg"
    accent: str

    @property
    def mp3(self) -> str:
        return mp3_url(self.file)


@dataclass
class PronGroup:
    """One distinct pronunciation of the word, shared by one or more POS."""

    labels: list[str]  # e.g. ["noun", "adjective"] or ["verb (simple past)"]
    us_ipa: list[str]
    uk_ipa: list[str]
    us_audio: list[Audio] = field(default_factory=list)
    uk_audio: list[Audio] = field(default_factory=list)
    syllables: Optional[list[str]] = None  # from Wiktionary hyphenation


@dataclass
class SenseGroup:
    pos: str
    label: str
    glosses: list[str]


@dataclass
class ViGroup:
    """Vietnamese translations for one part of speech, grouped by English sense."""

    label: str
    senses: list[tuple[str, list[str]]]  # (English sense, [Vietnamese words])


@dataclass
class WordInfo:
    query: str
    word: str  # the headword actually found
    groups: list[PronGroup]
    senses: list[SenseGroup]
    source: str = ""
    vietnamese: list[ViGroup] = field(default_factory=list)

    @property
    def pos_list(self) -> list[str]:
        out: list[str] = []
        for s in self.senses:
            if s.pos not in out:
                out.append(s.pos)
        return out

    def has_pronunciation(self) -> bool:
        return any(g.us_ipa or g.uk_ipa for g in self.groups)


def _label(entry: dict[str, Any]) -> str:
    pos = entry.get("pos") or "?"
    if entry.get("form_of") and entry.get("form_label"):
        return f"{pos} ({entry['form_label']})"
    return pos


_STD_AUDIO = re.compile(r"^en-(us|uk|gb)-", re.I)


def _audio_rank(a: Audio) -> tuple[int, int]:
    """Prefer the standard 'en-us-word.ogg' recordings over Lingua Libre and
    regional variants ('En-us-inlandnorth-cat.ogg'); shorter names first."""
    if _STD_AUDIO.match(a.file):
        tier = 0
    elif a.file.startswith("LL-"):
        tier = 1
    else:
        tier = 2
    return tier, len(a.file)


def build_word_info(query: str, entries: Entries, *, untagged_fallback: bool = True,
                    source: str = "") -> WordInfo:
    groups: list[PronGroup] = []
    vi_groups: list[ViGroup] = []
    by_key: dict[tuple[tuple[str, ...], tuple[str, ...]], PronGroup] = {}
    senses: list[SenseGroup] = []

    for e in entries:
        label = _label(e)
        if e.get("glosses"):
            # Merge consecutive entries with the same label (e.g. two "noun" etymologies).
            existing = next((s for s in senses if s.label == label), None)
            if existing:
                for g in e["glosses"]:
                    if g not in existing.glosses:
                        existing.glosses.append(g)
            else:
                senses.append(SenseGroup(pos=e.get("pos") or "", label=label, glosses=list(e["glosses"])))

        if e.get("vi"):
            vg = next((v for v in vi_groups if v.label == label), None)
            if vg is None:
                vg = ViGroup(label=label, senses=[])
                vi_groups.append(vg)
            for sense, viword in e["vi"]:
                slot = next((ws for sn, ws in vg.senses if sn == sense), None)
                if slot is None:
                    vg.senses.append((sense, [viword]))
                elif viword not in slot:
                    slot.append(viword)

        us = select_ipa(e.get("ipa") or [], US, untagged_fallback=untagged_fallback)
        uk = select_ipa(e.get("ipa") or [], UK, untagged_fallback=untagged_fallback)
        if not us and not uk:
            continue
        key = (tuple(us), tuple(uk))
        g = by_key.get(key)
        if g is None:
            g = PronGroup(labels=[], us_ipa=us, uk_ipa=uk)
            by_key[key] = g
            groups.append(g)
        if label not in g.labels:
            g.labels.append(label)
        for a in e.get("audio") or []:
            acc = audio_accent(a)
            if acc is None:
                continue
            target = g.us_audio if acc == US else g.uk_audio
            if all(x.file != a["file"] for x in target):
                target.append(Audio(file=a["file"], accent=acc))
        if g.syllables is None and e.get("hyph"):
            g.syllables = list(e["hyph"][0])

    for g in groups:
        g.us_audio.sort(key=_audio_rank)
        g.uk_audio.sort(key=_audio_rank)

    return WordInfo(query=query, word=entries[0]["word"] if entries else query,
                    groups=groups, senses=senses, source=source, vietnamese=vi_groups)


def lookup(word: str, sources: Sequence[Source], *, untagged_fallback: bool = True) -> Optional[WordInfo]:
    """Look ``word`` up in each source in turn; first hit wins.

    Source-major order: every spelling variant ("Record", "record") is tried
    in the local DB before any network request is made.

    Errors from a source (e.g. network down) are re-raised only if no other
    source finds the word.
    """
    errors: list[Exception] = []
    for src in sources:
        for cand in candidates(word):
            try:
                entries = src.fetch(cand)
            except Exception as exc:  # noqa: BLE001 - surface later if nothing else works
                errors.append(exc)
                continue
            if entries:
                return build_word_info(word, entries, untagged_fallback=untagged_fallback,
                                       source=getattr(src, "name", ""))
    if errors:
        raise errors[0]
    return None


def iter_audio(info: WordInfo, accent: str) -> Iterable[Audio]:
    for g in info.groups:
        yield from (g.us_audio if accent == US else g.uk_audio)
