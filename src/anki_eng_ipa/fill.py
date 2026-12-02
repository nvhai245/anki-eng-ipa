"""Compute field values for a note and apply them.

Split in two so the slow part (lookup + audio download) can run on a background
thread while the note itself is only touched on the main thread:

    result = prepare(word, profile, cfg, needed, media_have)   # background
    changed = apply(note, profile, result, cfg, media_write)    # main thread / CollectionOp
"""

from __future__ import annotations

import re
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional, Sequence

from .config import Config, Profile
from .core import format as F
from .core.accent import UK, US
from .core.lookup import Audio, WordInfo, lookup
from .core.normalize import clean_field
from .core.sources import HttpGet, KaikkiOnline, LocalDB, Source

DB_FILENAME = "en_pron.sqlite"
USER_AGENT = "anki-eng-ipa/0.1 (Anki add-on; English pronunciation lookup)"


# ------------------------------------------------------------------ plumbing

def http_get_factory(timeout: int) -> HttpGet:
    import requests  # bundled with Anki

    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT

    def get(url: str) -> tuple[int, bytes]:
        r = session.get(url, timeout=timeout)
        return r.status_code, r.content

    return get


_online: Optional[KaikkiOnline] = None
_db: Optional[LocalDB] = None


def get_sources(cfg: Config, user_files: Path) -> list[Source]:
    """Local DB first (fast, offline), then kaikki.org."""
    global _online, _db
    out: list[Source] = []
    if cfg.use_local_db:
        path = user_files / DB_FILENAME
        if _db is None or _db.path != path:
            _db = LocalDB(path)
        if _db.available():
            out.append(_db)
    if cfg.online_lookup:
        if _online is None:
            raw_get = http_get_factory(cfg.request_timeout)
            _online = KaikkiOnline(lambda url: polite_get(raw_get, url))
        out.append(_online)
    return out


def reset_sources() -> None:
    """Forget cached sources (after a DB install or config change)."""
    global _online, _db
    _online = None
    _db = None


# Both kaikki.org and Wikimedia answer bursts of requests with HTTP 429, so
# space requests to each host out and back off on 429/5xx. Shared across
# threads (editor + bulk can overlap); each host has its own clock.
MIN_INTERVAL = 1.0  # seconds between requests to one host (0.5s still triggered 429s)
RETRIES = 3  # extra attempts after a 429/5xx; waits 2s, 4s, 8s
_sleep: Callable[[float], None] = time.sleep
_clock: Callable[[], float] = time.monotonic
_throttle_lock = threading.Lock()
_last_request: dict[str, float] = {}  # host -> time of last request


def _host(url: str) -> str:
    return url.split("/")[2] if "://" in url else url


def polite_get(get: HttpGet, url: str) -> tuple[int, bytes]:
    host = _host(url)
    status, body = 0, b""
    for attempt in range(RETRIES + 1):
        with _throttle_lock:
            wait = _last_request.get(host, -1e9) + MIN_INTERVAL - _clock()
            if wait > 0:
                _sleep(wait)
            _last_request[host] = _clock()
        status, body = get(url)
        if status != 429 and status < 500:
            return status, body
        if attempt < RETRIES:
            _sleep(2.0 * 2 ** attempt)
    return status, body


# --------------------------------------------------------------------- model

@dataclass
class AudioFile:
    filename: str
    data: Optional[bytes]  # None if the file is already in the collection


@dataclass
class FillResult:
    word: str
    info: Optional[WordInfo]
    text: dict[str, str] = field(default_factory=dict)  # target key -> HTML
    audio: dict[str, list[AudioFile]] = field(default_factory=dict)  # "audio_us" -> files
    tts: dict[str, str] = field(default_factory=dict)  # "audio_us" -> [anki:tts] tag
    errors: list[str] = field(default_factory=list)

    @property
    def found(self) -> bool:
        return self.info is not None


def source_word(note_fields: dict[str, str], profile: Profile) -> str:
    return clean_field(note_fields.get(profile.source, ""))


def needed_targets(note_fields: dict[str, str], profile: Profile, overwrite: bool,
                   cfg: Optional[Config] = None) -> list[str]:
    """Target keys whose field exists in the note and may be written
    (and, given ``cfg``, that are switched on)."""
    out = []
    for key, fname in profile.targets().items():
        if cfg is not None and key == "vietnamese" and not cfg.vietnamese_enabled:
            continue
        if fname not in note_fields or fname == profile.source:
            continue
        current = note_fields[fname]
        if overwrite or (not clean_field(current) and "[sound:" not in current):
            out.append(key)
    return out


_SAFE = re.compile(r"[^A-Za-z0-9._-]+")


def audio_filename(a: Audio) -> str:
    """Stable media name derived from the Commons file: one download per recording."""
    stem = a.file.rsplit(".", 1)[0]
    # Lowercase: Anki normalises media names that way, so have() must match.
    return f"eipa_{_SAFE.sub('_', stem).strip('_')}.mp3".lower()


def _pick_audio(info: WordInfo, accent: str, cfg: Config) -> list[Audio]:
    groups = info.groups[:1] if cfg.homograph_mode == "first" else info.groups
    picked: list[Audio] = []
    for g in groups:
        lst = g.us_audio if accent == US else g.uk_audio
        if lst and all(x.file != lst[0].file for x in picked):
            picked.append(lst[0])
        if picked and not cfg.audio_per_pronunciation:
            break
    return picked


# ------------------------------------------------------------------- prepare

AUDIO_KEYS = ("audio_us", "audio_uk")
TTS_LANG = {"audio_us": "en_US", "audio_uk": "en_GB"}
AUDIO_SOURCES = ("tts", "wiktionary_then_tts", "wiktionary")


def tts_tag(word: str, key: str, cfg: Config) -> str:
    """Anki text-to-speech tag, spoken by the device's own voice when played.

    Plays on macOS, Windows, iOS and Android; Anki desktop on Linux has no
    built-in speech engine, so it is silent there.
    """
    text = re.sub(r"[\[\]<>]", "", word).strip()
    voices = (cfg.tts_voices_us if key == "audio_us" else cfg.tts_voices_uk).strip()
    attrs = f"lang={TTS_LANG[key]}" + (f" voices={voices.replace(' ', '')}" if voices else "")
    return f"[anki:tts {attrs}]{text}[/anki:tts]"


def download_keys(needed: Sequence[str], cfg: Config) -> list[str]:
    """Audio targets that need a (slow) download from Wikimedia."""
    if cfg.audio_source == "tts":
        return []
    return [k for k in needed if k in AUDIO_KEYS]


def prepare(word: str, needed: Sequence[str], cfg: Config, sources: Sequence[Source],
            media_have: Callable[[str], bool], http_get: Optional[HttpGet] = None,
            *, audio: bool = True) -> FillResult:
    """Look up ``word`` and build field values for the ``needed`` targets.

    With ``audio=False`` only the text fields are built (instant with the
    offline DB); call ``fetch_audio`` later for the recordings.

    Safe to call off the main thread. Network failures are recorded in
    ``errors`` rather than raised, except when the lookup itself fails.
    """
    res = FillResult(word=word, info=None)
    if not word or not needed:
        return res
    info = lookup(word, sources, untagged_fallback=cfg.untagged_ipa_for_both)
    res.info = info
    if info is None:
        return res

    opts = cfg.format_options()
    renderers: dict[str, Callable[[], str]] = {
        "ipa_us": lambda: F.format_ipa(info, US, opts),
        "ipa_uk": lambda: F.format_ipa(info, UK, opts),
        "syllables": lambda: F.format_syllables_field(info, opts),
        "pos": lambda: F.format_pos(info),
        "definition": lambda: F.format_definitions(info, opts),
        "vietnamese": lambda: F.format_vietnamese(info, opts),
    }
    for key in needed:
        if key in renderers:
            res.text[key] = renderers[key]()

    if cfg.audio_source == "tts":
        for key in needed:
            if key in AUDIO_KEYS:
                res.tts[key] = tts_tag(info.word, key, cfg)
    elif audio:
        fetch_audio(res, needed, cfg, media_have, http_get)
    return res


def fetch_audio(res: FillResult, needed: Sequence[str], cfg: Config,
                media_have: Callable[[str], bool], http_get: Optional[HttpGet] = None) -> FillResult:
    """Download the recordings for a looked-up word into ``res.audio`` (slow:
    network, throttled). Safe to call off the main thread."""
    info, word = res.info, res.word
    if info is None or cfg.audio_source == "tts":
        return res
    get = http_get
    for key, accent in (("audio_us", US), ("audio_uk", UK)):
        if key not in needed:
            continue
        files: list[AudioFile] = []
        for a in _pick_audio(info, accent, cfg):
            fname = audio_filename(a)
            if media_have(fname):
                files.append(AudioFile(fname, None))
                continue
            if not a.mp3:
                continue
            try:
                if get is None:
                    get = http_get_factory(cfg.request_timeout)
                status, body = polite_get(get, a.mp3)
                if status != 200 or len(body) < 100:
                    raise IOError(f"HTTP {status}")
                files.append(AudioFile(fname, body))
            except Exception as exc:  # noqa: BLE001
                res.errors.append(f"{word}: {accent} audio {a.file}: {exc}")
        res.audio[key] = files
        if not files and cfg.audio_source == "wiktionary_then_tts":
            res.tts[key] = tts_tag(info.word, key, cfg)
    return res


# --------------------------------------------------------------------- apply

def apply(note_fields: dict[str, str], profile: Profile, res: FillResult,
          media_write: Callable[[str, bytes], str]) -> dict[str, str]:
    """Return {field name: new value} for fields that should change.

    ``note_fields`` is only read. Audio bytes are written via ``media_write``,
    which may rename the file; the returned name goes in the [sound:] tag.
    """
    out: dict[str, str] = {}
    targets = profile.targets()
    for key, value in res.text.items():
        fname = targets.get(key)
        if fname and value and note_fields.get(fname) != value:
            out[fname] = value
    for key, files in res.audio.items():
        fname = targets.get(key)
        if not fname or not files:
            continue
        tags = []
        for f in files:
            name = f.filename if f.data is None else media_write(f.filename, f.data)
            tags.append(f"[sound:{name}]")
        value = "".join(tags)
        if note_fields.get(fname) != value:
            out[fname] = value
    for key, tag in res.tts.items():
        fname = targets.get(key)
        if fname and not res.audio.get(key) and note_fields.get(fname) != tag:
            out[fname] = tag
    return out
