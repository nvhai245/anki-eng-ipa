#!/usr/bin/env python3
"""Offscreen smoke test of the settings dialog with a fake `mw` and a throwaway
collection. Run with Anki's Python (see tools/e2e_anki.py for the Flatpak command)."""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from anki.collection import Collection  # noqa: E402
from aqt.qt import QApplication  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
app = QApplication(sys.argv)
tmp = Path(tempfile.mkdtemp(prefix="eipa-gui-"))
col = Collection(str(tmp / "c.anki2"))

saved: dict = {}


class FakeAddonManager:
    def getConfig(self, module):
        return saved.get("cfg") or json.loads((ROOT / "src/anki_eng_ipa/config.json").read_text())

    def writeConfig(self, module, conf):
        saved["cfg"] = conf


# Import while aqt.mw is still None so the package doesn't register hooks.
import aqt  # noqa: E402
from anki_eng_ipa.gui import common, database, notetype, settings  # noqa: E402

from aqt.qt import QWidget  # noqa: E402


class FakeMW(QWidget):  # dialogs need a real QWidget parent
    col = col
    addonManager = FakeAddonManager()


fake_mw = FakeMW()
aqt.mw = fake_mw  # config.load()/save() look this up at call time

for mod in (settings, database, notetype, common):
    mod.mw = fake_mw
common.user_files = database.user_files = lambda: tmp  # src/ is mounted read-only

notetype.add_note_type(col)
dlg = settings.SettingsDialog()
assert dlg.list.count() == 1, dlg.list.count()
ed = dlg.editor
assert ed.source.currentText() == "Word", ed.source.currentText()
assert ed.targets["ipa_uk"].currentText() == "IPA_UK"
assert ed.targets["ipa_us"].findText("Notes") >= 0  # field list populated from note type
print("status:", dlg.status.text())

# Change some options, add a profile, then save.
dlg.homograph.setCurrentIndex(1)
dlg.glosses.setValue(5)
assert dlg.audio_source.currentData() == "tts"
dlg.audio_source.setCurrentIndex(dlg.audio_source.findData("wiktionary_then_tts"))
dlg.voices_uk.setText("Apple_Daniel")
assert dlg.vietnamese.isChecked()
dlg.vietnamese.setChecked(False)
assert ed.targets["vietnamese"].currentText() == "Tiếng Việt"
dlg._add()
ed.name.setText("My Basic")
ed.note_type.setCurrentText("Basic")
ed.source.setCurrentText("Front")
ed.targets["ipa_us"].setCurrentText("Back")
dlg.list.setCurrentRow(0)  # switching rows must store the edited profile
dlg.accept()

cfg = saved["cfg"]
assert cfg["homograph_mode"] == "first" and cfg["max_glosses"] == 5
assert cfg["audio_source"] == "wiktionary_then_tts" and cfg["tts_voices_uk"] == "Apple_Daniel"
assert cfg["vietnamese_enabled"] is False and cfg["profiles"][0]["vietnamese"] == "Tiếng Việt"
names = [p["name"] for p in cfg["profiles"]]
assert names == ["English Vocab (IPA)", "My Basic"], names
basic = cfg["profiles"][1]
assert basic["source"] == "Front" and basic["ipa_us"] == "Back" and basic["ipa_uk"] == "", basic
print("saved profiles:", names)

# Remove the second profile and save again.
dlg2 = settings.SettingsDialog()
dlg2.list.setCurrentRow(1)
dlg2._remove()
dlg2.accept()
assert [p["name"] for p in saved["cfg"]["profiles"]] == ["English Vocab (IPA)"]

col.close()
print("GUI SMOKE OK")
