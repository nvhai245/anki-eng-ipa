#!/usr/bin/env python3
"""Build the offline pronunciation DB from a kaikki.org Wiktextract dump.

Download the English-language dump first (≈2–3 GB, can stay gzipped):

    https://kaikki.org/dictionary/English/kaikki.org-dictionary-English.jsonl.gz

Then:

    python tools/build_db.py kaikki.org-dictionary-English.jsonl.gz -o dist/en_pron.sqlite
    python tools/build_db.py dump.jsonl.gz -o /tmp/sample.sqlite --limit 50000   # quick sample

Inputs may also be a directory of per-word *.jsonl files (e.g. tests/fixtures/kaikki).
"""

from __future__ import annotations

import argparse
import datetime as dt
import gzip
import json
import sys
import time
from pathlib import Path
from typing import Iterator

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from anki_eng_ipa.core.compact import compact_entry, is_useful  # noqa: E402
from anki_eng_ipa.core.sources import DATA_VERSION, create_db, decode_entries, encode_entries  # noqa: E402


def iter_lines(path: Path) -> Iterator[str]:
    if path.is_dir():
        for p in sorted(path.glob("*.jsonl")):
            yield from p.open(encoding="utf-8")
        return
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as f:  # type: ignore[operator]
        yield from f


def build(src: Path, out: Path, limit: int | None, max_glosses: int, pron_only: bool = False) -> None:
    if out.exists():
        out.unlink()
    out.parent.mkdir(parents=True, exist_ok=True)
    conn = create_db(out)

    cur_word: str | None = None
    cur: list[dict] = []
    words = entries = merged = 0
    t0 = time.time()

    def flush() -> None:
        nonlocal words, merged
        if not cur_word or not cur:
            return
        # --pron-only: drop words with no pronunciation at all (keep all POS of the rest).
        if pron_only and not any(e["ipa"] or e["audio"] for e in cur):
            return
        row = conn.execute("SELECT data FROM words WHERE word = ?", (cur_word,)).fetchone()
        data = cur
        if row:  # the word appeared earlier in the dump: merge
            data = decode_entries(row[0]) + cur
            merged += 1
        else:
            words += 1
        conn.execute("INSERT OR REPLACE INTO words VALUES (?, ?)", (cur_word, encode_entries(data)))

    for n, line in enumerate(iter_lines(src), 1):
        if limit and n > limit:
            break
        try:
            raw = json.loads(line)
        except json.JSONDecodeError:
            continue
        e = compact_entry(raw, max_glosses=max_glosses)
        if e is None or not is_useful(e):
            continue
        entries += 1
        if e["word"] != cur_word:
            flush()
            cur_word, cur = e["word"], []
        cur.append(e)
        if n % 100_000 == 0:
            conn.commit()
            print(f"  {n:>9,} lines  {words:>8,} words  {time.time() - t0:6.0f}s", file=sys.stderr)
    flush()

    meta = {
        "built": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"),
        "source": src.name,
        "words": str(words),
        "entries": str(entries),
        "pron_only": str(int(pron_only)),
        "data_version": str(DATA_VERSION),
    }
    conn.executemany("INSERT OR REPLACE INTO meta VALUES (?, ?)", meta.items())
    conn.commit()
    conn.execute("VACUUM")
    conn.close()
    size = out.stat().st_size / 1e6
    print(f"Done: {words:,} words, {entries:,} entries ({merged:,} merges) -> {out} ({size:.1f} MB)",
          file=sys.stderr)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", type=Path, help="kaikki JSONL(.gz) dump or a directory of *.jsonl files")
    ap.add_argument("-o", "--output", type=Path, default=Path("dist/en_pron.sqlite"))
    ap.add_argument("--limit", type=int, help="stop after N input lines (for quick samples)")
    ap.add_argument("--max-glosses", type=int, default=5)
    ap.add_argument("--pron-only", action="store_true",
                    help="keep only words with IPA or audio (much smaller; other words "
                         "still work through online lookup)")
    a = ap.parse_args()
    build(a.input, a.output, a.limit, a.max_glosses, a.pron_only)


if __name__ == "__main__":
    main()
