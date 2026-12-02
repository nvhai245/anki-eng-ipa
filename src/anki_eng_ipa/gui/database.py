"""Install / download / inspect the optional offline database."""

from __future__ import annotations

import gzip
import shutil
import sqlite3
from pathlib import Path

from aqt import mw
from aqt.operations import QueryOp
from aqt.utils import askUser, getFile, showInfo, showWarning

from .. import config, fill
from ..core.sources import DATA_VERSION, SCHEMA_VERSION
from .common import user_files

TITLE = "English IPA"


def db_path() -> Path:
    return user_files() / fill.DB_FILENAME


def _validate(path: Path) -> dict[str, str]:
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        meta = dict(conn.execute("SELECT key, value FROM meta").fetchall())
        conn.execute("SELECT word FROM words LIMIT 1").fetchall()
    finally:
        conn.close()
    if meta.get("schema") != str(SCHEMA_VERSION):
        raise ValueError(f"unsupported database schema {meta.get('schema')!r}")
    return meta


def _install_from(src_open, size_hint: str = "") -> dict[str, str]:
    """Copy a (possibly gzipped) stream into place atomically and validate it."""
    tmp = db_path().with_suffix(".tmp")
    with src_open() as src, open(tmp, "wb") as out:
        shutil.copyfileobj(src, out, length=1 << 20)
    try:
        meta = _validate(tmp)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise
    fill.reset_sources()  # close our handle before replacing the file
    tmp.replace(db_path())
    return meta


def _opener_for_file(path: str):
    if path.endswith(".gz"):
        return lambda: gzip.open(path, "rb")
    return lambda: open(path, "rb")


def _report(meta: dict[str, str]) -> None:
    showInfo(f"Offline database installed: {int(meta.get('words', 0)):,} words "
             f"(built {meta.get('built', '?')}).", title=TITLE)


def install_from_file() -> None:
    def chosen(path) -> None:
        if not path:
            return
        QueryOp(parent=mw, op=lambda _col: _install_from(_opener_for_file(str(path))),
                success=_report).failure(
            lambda e: showWarning(f"Could not install the database:\n{e}", title=TITLE)
        ).with_progress("Installing English pronunciation database…").run_in_background()

    getFile(mw, "Choose en_pron.sqlite(.gz)", cb=chosen,
            filter="Pronunciation DB (*.sqlite *.sqlite.gz *.gz)", key="eipa_db")


def download(ask: bool = True) -> None:
    cfg = config.load()
    url = cfg.db_url.strip()
    if not url:
        showInfo(
            "No download URL is configured (\"db_url\" in the add-on config).\n\n"
            "Lookups work online without the database. To go offline, build it with "
            "tools/build_db.py and use “Install offline database from file…”.",
            title=TITLE,
        )
        return
    if ask and not askUser(f"Download the offline database from\n{url}\n\nThis is about 30 MB.",
                           title=TITLE):
        return

    def op(_col):
        import requests

        r = requests.get(url, stream=True, timeout=cfg.request_timeout,
                         headers={"User-Agent": fill.USER_AGENT})
        r.raise_for_status()
        r.raw.decode_content = True
        if url.endswith(".gz"):
            return _install_from(lambda: gzip.GzipFile(fileobj=r.raw))
        return _install_from(lambda: r.raw)

    QueryOp(parent=mw, op=op, success=_report).failure(
        lambda e: showWarning(f"Download failed:\n{e}", title=TITLE)
    ).with_progress("Downloading English pronunciation database…").run_in_background()


def offer_on_first_run() -> None:
    """Ask once (ever) whether to download the offline DB, if it isn't installed."""
    cfg = config.load()
    if cfg.db_offer_done or not cfg.use_local_db or not cfg.db_url.strip() or db_path().is_file():
        return
    cfg.db_offer_done = True  # never ask again, whatever the answer
    config.save(cfg)
    if askUser(
        "English IPA can download an offline pronunciation database (about 30 MB, "
        "122,000 words).\n\n"
        "With it, lookups are instant and work without internet (audio still needs "
        "internet). Without it, words are looked up online one at a time.\n\n"
        "Download it now? You can also do this later from Tools → English IPA.",
        title=TITLE,
    ):
        download(ask=False)


def installed_data_version() -> int:
    try:
        return int(_validate(db_path()).get("data_version", "1"))
    except Exception:  # noqa: BLE001 - missing or unreadable
        return 0


def offer_update() -> None:
    """Ask once per data version to replace an outdated offline DB."""
    cfg = config.load()
    if not cfg.use_local_db or not cfg.db_url.strip() or not db_path().is_file():
        return
    if installed_data_version() >= DATA_VERSION or cfg.db_update_offered >= DATA_VERSION:
        return
    cfg.db_update_offered = DATA_VERSION
    config.save(cfg)
    if askUser(
        "A newer offline database is available (about 30 MB). It adds Vietnamese "
        "translations for the “Tiếng Việt” field.\n\nDownload it now? You can also do "
        "this later from Tools → English IPA → Download offline database.",
        title=TITLE,
    ):
        download(ask=False)


def status_text() -> str:
    p = db_path()
    if not p.is_file():
        return "Offline database: not installed (online lookups only)."
    try:
        meta = _validate(p)
    except Exception as exc:  # noqa: BLE001
        return f"Offline database: present but unreadable ({exc})."
    return (f"Offline database: {int(meta.get('words', 0)):,} words, built {meta.get('built', '?')}, "
            f"{p.stat().st_size / 1e6:.0f} MB.")


def remove() -> None:
    p = db_path()
    if p.is_file() and askUser("Delete the offline database? Online lookups will still work.", title=TITLE):
        fill.reset_sources()
        p.unlink()
