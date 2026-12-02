#!/usr/bin/env python3
"""Check the note type is auto-created exactly once (throwaway collection).
Run with Anki's Python (see tools/e2e_anki.py)."""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from anki.collection import Collection  # noqa: E402

import aqt  # noqa: E402  (mw is None while importing: no hooks registered)
import aqt.utils  # noqa: E402
from anki_eng_ipa.gui import notetype as NT  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
col = Collection(tempfile.mkdtemp(prefix="eipa-auto-") + "/c.anki2")
store = {"cfg": json.loads((ROOT / "src/anki_eng_ipa/config.json").read_text())}


class AM:
    def getConfig(self, m):
        return store["cfg"]

    def writeConfig(self, m, c):
        store["cfg"] = c


class MW:
    addonManager = AM()


fake = MW()
fake.col = col
aqt.mw = NT.mw = fake
aqt.utils.tooltip = lambda *a, **k: print("  tooltip:", a[0])


class SyncOp:  # run CollectionOp synchronously
    def __init__(self, parent, op):
        self.op = op

    def success(self, fn):
        self.fn = fn
        return self

    def run_in_background(self, **k):
        self.fn(self.op(col))


NT.CollectionOp = SyncOp
failures = []

NT.auto_create()
m = col.models.by_name(NT.NOTE_TYPE_NAME)
if not m or col.models.field_names(m) != NT.FIELDS:
    failures.append("not created with all fields on first run")
if not store["cfg"]["notetype_auto_created"]:
    failures.append("flag not saved")
n_types = len(col.models.all_names_and_ids())

NT.auto_create()  # second start: nothing happens
if len(col.models.all_names_and_ids()) != n_types:
    failures.append("second run created another note type")

col.models.remove(m["id"])  # user deletes it
NT.auto_create()
if col.models.by_name(NT.NOTE_TYPE_NAME):
    failures.append("re-created after the user deleted it")

col.close()
print("RESULT:", "OK" if not failures else "FAIL\n  " + "\n  ".join(failures))
sys.exit(1 if failures else 0)
