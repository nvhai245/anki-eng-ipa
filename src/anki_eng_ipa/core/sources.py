"""Where compact entries come from: a local SQLite DB and/or kaikki.org online."""

from __future__ import annotations

import json
import sqlite3
import threading
import zlib
from collections import OrderedDict
from pathlib import Path
from typing import Any, Callable, Optional, Protocol
from urllib.parse import quote

from .compact import compact_entries

Entries = list[dict[str, Any]]
# http_get(url) -> (status_code, body_bytes); raises on network failure.
HttpGet = Callable[[str], "tuple[int, bytes]"]

SCHEMA_VERSION = 1  # table layout
DATA_VERSION = 2  # contents: 2 = adds Vietnamese translations


class Source(Protocol):
    name: str

    def fetch(self, word: str) -> Optional[Entries]:
        """Entries for exactly ``word``; None/[] if unknown."""


# --------------------------------------------------------------------------- DB


def encode_entries(entries: Entries) -> bytes:
    return zlib.compress(json.dumps(entries, ensure_ascii=False, separators=(",", ":")).encode(), 9)


def decode_entries(blob: bytes) -> Entries:
    return json.loads(zlib.decompress(blob).decode())


def create_db(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(path))
    conn.executescript(
        """
        PRAGMA journal_mode = OFF;
        PRAGMA synchronous = OFF;
        CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE IF NOT EXISTS words (word TEXT PRIMARY KEY, data BLOB NOT NULL) WITHOUT ROWID;
        """
    )
    conn.execute("INSERT OR REPLACE INTO meta VALUES ('schema', ?)", (str(SCHEMA_VERSION),))
    return conn


class LocalDB:
    name = "local database"

    def __init__(self, path: Path):
        self.path = Path(path)
        # Anki calls us from both the main thread and background threads.
        self._local = threading.local()

    def _conn(self) -> sqlite3.Connection:
        conn = getattr(self._local, "conn", None)
        if conn is None:
            uri = self.path.resolve().as_uri() + "?mode=ro"
            conn = sqlite3.connect(uri, uri=True, check_same_thread=False)
            self._local.conn = conn
        return conn

    def available(self) -> bool:
        return self.path.is_file()

    def meta(self) -> dict[str, str]:
        return dict(self._conn().execute("SELECT key, value FROM meta").fetchall())

    def fetch(self, word: str) -> Optional[Entries]:
        if not self.available():
            return None
        row = self._conn().execute("SELECT data FROM words WHERE word = ?", (word,)).fetchone()
        return decode_entries(row[0]) if row else None


# ----------------------------------------------------------------------- online

KAIKKI_BASE = "https://kaikki.org/dictionary/English/meaning"


def kaikki_url(word: str) -> str:
    def q(s: str) -> str:
        return quote(s, safe="")

    return f"{KAIKKI_BASE}/{q(word[0])}/{q(word[:2])}/{q(word)}.jsonl"


class KaikkiOnline:
    """Fetch one word at a time from kaikki.org's per-word JSONL files."""

    name = "kaikki.org (online)"

    def __init__(self, http_get: HttpGet, cache_size: int = 512):
        self.http_get = http_get
        self._cache: "OrderedDict[str, Entries]" = OrderedDict()
        self._cache_size = cache_size
        self._lock = threading.Lock()

    def fetch(self, word: str) -> Optional[Entries]:
        with self._lock:
            if word in self._cache:
                self._cache.move_to_end(word)
                return self._cache[word]
        status, body = self.http_get(kaikki_url(word))
        if status == 404:
            entries: Entries = []
        elif status != 200:
            raise IOError(f"kaikki.org returned HTTP {status} for {word!r}")
        else:
            raws = [json.loads(line) for line in body.decode("utf-8").splitlines() if line.strip()]
            # The per-word file can include case variants; keep the exact word.
            entries = [e for e in compact_entries(raws) if e["word"] == word]
        with self._lock:
            self._cache[word] = entries
            if len(self._cache) > self._cache_size:
                self._cache.popitem(last=False)
        return entries
