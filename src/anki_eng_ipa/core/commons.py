"""Wikimedia Commons URLs, derived from a file name.

Commons stores ``File:Foo bar.ogg`` at ``/x/xy/Foo_bar.ogg`` where ``xy`` is
the start of the md5 of the normalised name, and serves an MP3 transcode
next to it. Deriving URLs lets the DB store only file names.
"""

from __future__ import annotations

import hashlib
from urllib.parse import quote

BASE = "https://upload.wikimedia.org/wikipedia/commons"


def _normalise(file: str) -> str:
    name = file.strip().replace(" ", "_")
    return name[:1].upper() + name[1:]


def mp3_url(file: str) -> str:
    name = _normalise(file)
    h = hashlib.md5(name.encode("utf-8")).hexdigest()
    q = quote(name)
    if name.lower().endswith(".mp3"):
        return f"{BASE}/{h[0]}/{h[:2]}/{q}"
    return f"{BASE}/transcoded/{h[0]}/{h[:2]}/{q}/{q}.mp3"
