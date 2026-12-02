#!/usr/bin/env python3
"""Check the editor's two-step fill (text first, audio later) with real Anki
libraries, a throwaway collection, the offline DB and live audio downloads.

    flatpak run --filesystem=$PWD:ro --filesystem=/tmp/eipa:ro --env=PYTHONPATH=$PWD/src \\
        --command=python3 net.ankiweb.Anki -B tools/smoke_editor.py /path/to/en_pron.sqlite
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import time
from concurrent.futures import Future
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from anki.collection import Collection  # noqa: E402

import aqt  # noqa: E402  (mw stays None while importing: no hooks registered)
from anki_eng_ipa import fill  # noqa: E402
from anki_eng_ipa.gui import common, editor, notetype  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
tmp = Path(tempfile.mkdtemp(prefix="eipa-ed-"))
shutil.copy(sys.argv[1], tmp / fill.DB_FILENAME)
col = Collection(str(tmp / "c.anki2"))
events: list[tuple[float, str]] = []
t0 = time.time()


def log(msg: str) -> None:
    events.append((time.time() - t0, msg))
    print(f"  {time.time() - t0:5.2f}s  {msg}")


class Taskman:
    """Runs background tasks synchronously, like a very fast thread pool."""

    def run_in_background(self, task, on_done, uses_collection=True):
        f: Future = Future()
        try:
            f.set_result(task())
        except Exception as e:  # noqa: BLE001
            f.set_exception(e)
        on_done(f)


class Media:
    def __init__(self, m):
        self.have, self.write_data = m.have, m.write_data


cfg = json.loads((ROOT / "src/anki_eng_ipa/config.json").read_text())
cfg["online_lookup"] = False  # prove the text comes from the offline DB
cfg["audio_source"] = "wiktionary"  # scenarios 1-2 exercise the download path


class AddonManager:
    def getConfig(self, module):
        return cfg


class FakeMW:
    taskman = Taskman()
    addonManager = AddonManager()

    def __init__(self):
        self.col = col


fake = FakeMW()
aqt.mw = fake
editor.mw = fake
common.user_files = lambda: tmp


class SyncCollectionOp:
    def __init__(self, parent, op):
        self.op = op

    def success(self, fn):
        self.fn = fn
        return self

    def run_in_background(self, initiator=None):
        self.fn(self.op(col))


editor.CollectionOp = SyncCollectionOp

# Instrument: log when text is written and when audio downloads start/finish.
orig_fetch = fill.fetch_audio


def logged_fetch(res, needed, *a, **k):
    log(f"audio download starts (IPA_US already = {note['IPA_US'][:30]!r})")
    out = orig_fetch(res, needed, *a, **k)
    log(f"audio download done: {[f.filename for fs in out.audio.values() for f in fs]}")
    return out


fill.fetch_audio = logged_fetch


class FakeEditor:
    widget = None

    def __init__(self, note):
        self.note = note
        self.reloads = 0

    def loadNoteKeepingFocus(self):
        self.reloads += 1
        log(f"editor reload #{self.reloads}: IPA_US={self.note['IPA_US'][:25]!r} "
            f"Audio_US={self.note['Audio_US']!r}")


failures = []
notetype.add_note_type(col)
nt = col.models.by_name(notetype.NOTE_TYPE_NAME)

print("\n[1] Add window: type 'Schedule' and tab out")
note = col.new_note(nt)
note["Word"] = "Schedule"
ed = FakeEditor(note)
editor._editors.add(ed)
editor.on_focus_lost(False, note, 0)
text_t = next(t for t, m in events if m.startswith("editor reload #1"))
audio_t = next(t for t, m in events if m.startswith("audio download starts"))
if not text_t <= audio_t:
    failures.append("text was not shown before the audio download started")
if "/ˈskɛd͡ʒ.ʊl/" not in note["IPA_US"] or "[sound:" not in note["Audio_US"]:
    failures.append(f"schedule not filled: {note['IPA_US']!r} {note['Audio_US']!r}")
if ed.reloads != 2:
    failures.append(f"expected 2 editor reloads (text, audio), got {ed.reloads}")

print("\n[2] Existing note, audio arrives after the user clicked Add")
note2 = col.new_note(nt)
note2["Word"] = "record"
ed2 = FakeEditor(note2)
editor._editors.add(ed2)
orig_fetch2 = fill.fetch_audio


def add_mid_download(res, needed, *a, **k):
    col.add_note(note2, col.decks.id("Default"))  # user clicks Add now
    editor.on_note_will_be_added(col, note2, 1)  # must not download audio again
    log(f"note added mid-download as id {note2.id}; Audio_US={note2['Audio_US']!r}")
    return orig_fetch2(res, needed, *a, **k)


fill.fetch_audio = add_mid_download
editor.on_focus_lost(False, note2, 0)
saved = col.get_note(note2.id)
log(f"saved note: Audio_US={saved['Audio_US']!r}")
if saved["Audio_US"].count("[sound:") != 2:
    failures.append("audio was not saved to the already-added note")
if "/ɹɪˈkɔɹd/" not in saved["IPA_US"]:
    failures.append("text missing on the added note")

print("\n[3] Default text-to-speech mode: one step, no downloads")
cfg["audio_source"] = "tts"
fill.fetch_audio = orig_fetch
note3 = col.new_note(nt)
note3["Word"] = "Water"
ed3 = FakeEditor(note3)
editor._editors.add(ed3)
n_before = len(events)
editor.on_focus_lost(False, note3, 0)
log(f"Audio_UK={note3['Audio_UK']!r}")
if note3["Audio_UK"] != "[anki:tts lang=en_GB]water[/anki:tts]":
    failures.append(f"TTS tag wrong: {note3['Audio_UK']!r}")
if ed3.reloads != 1 or any("download" in m for _, m in events[n_before:]):
    failures.append("TTS mode should fill in a single step without downloading")

col.close()
print("\nRESULT:", "OK" if not failures else "FAIL\n  " + "\n  ".join(failures))
sys.exit(1 if failures else 0)
