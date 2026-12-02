"""Turn raw field contents into lookup keys."""

from __future__ import annotations

import html
import re

_SOUND = re.compile(r"\[sound:[^\]]*\]")
_CLOZE = re.compile(r"\{\{c\d+::(.*?)(?:::[^}]*)?\}\}", re.S)
_TAG = re.compile(r"<[^>]+>")
_WS = re.compile(r"\s+")
_EDGE_PUNCT = "\"'“”‘’.,;:!?()[]{}<>«»"


def clean_field(text: str) -> str:
    """Strip HTML, cloze markup, sound tags and entities; collapse whitespace."""
    text = _SOUND.sub(" ", text)
    text = _CLOZE.sub(r"\1", text)
    text = re.sub(r"<br\s*/?>|</div>|</p>", " ", text, flags=re.I)
    text = _TAG.sub("", text)
    text = html.unescape(text).replace("\xa0", " ")
    text = _WS.sub(" ", text).strip()
    return text.strip(_EDGE_PUNCT).strip()


def candidates(word: str) -> list[str]:
    """Lookup keys to try, in order: as typed, lowercase, Capitalised.

    No stemming: Wiktionary lists most inflections ("cats", "ran") as entries
    of their own, and guessing a lemma would attach the wrong pronunciation.
    """
    out: list[str] = []
    for w in (word, word.lower(), word[:1].upper() + word[1:].lower()):
        if w and w not in out:
            out.append(w)
    return out
