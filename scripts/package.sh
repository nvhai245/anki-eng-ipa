#!/usr/bin/env bash
# Build dist/anki_eng_ipa.ankiaddon (a zip of the add-on folder's *contents*).
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p dist
python3 - <<'PY'
import zipfile
from pathlib import Path

src = Path("src/anki_eng_ipa")
out = Path("dist/anki_eng_ipa.ankiaddon")
skip_dirs = {"__pycache__", "user_files"}
skip_files = {"meta.json"}
n = 0
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for p in sorted(src.rglob("*")):
        rel = p.relative_to(src)
        if p.is_dir() or skip_dirs & set(rel.parts) or p.name in skip_files or p.suffix == ".pyc":
            continue
        z.write(p, rel.as_posix())
        n += 1
print(f"Built {out}: {n} files, {out.stat().st_size / 1024:.0f} KiB")
PY
