"""Settings dialog: profiles (field mapping), options and database."""

from __future__ import annotations

from aqt import mw
from aqt.qt import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
    qconnect,
)

from .. import config, fill
from ..config import TARGET_KEYS, TARGET_LABELS, Profile
from . import database

NONE = "(none)"


class ProfileEditor(QWidget):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.form = QFormLayout(self)
        self.name = QLineEdit()
        self.note_type = QComboBox()
        self.note_type.setEditable(True)
        self.note_type.addItems(sorted(m["name"] for m in mw.col.models.all()))
        self.source = QComboBox()
        self.source.setEditable(True)
        self.targets: dict[str, QComboBox] = {}
        self.form.addRow("Profile name", self.name)
        self.form.addRow("Note type (name contains)", self.note_type)
        self.form.addRow("Word (source) field", self.source)
        for key in TARGET_KEYS:
            cb = QComboBox()
            cb.setEditable(True)
            self.targets[key] = cb
            self.form.addRow(TARGET_LABELS[key], cb)
        hint = QLabel("Fields you don't map (e.g. your Notes field) are never touched.")
        hint.setWordWrap(True)
        self.form.addRow(hint)
        qconnect(self.note_type.currentTextChanged, self._refresh_fields)

    def _field_names(self) -> list[str]:
        text = self.note_type.currentText().lower()
        for m in mw.col.models.all():
            if text and text in m["name"].lower():
                return [f["name"] for f in m["flds"]]
        return []

    def _refresh_fields(self, *_args) -> None:
        names = self._field_names()
        for cb, allow_none in [(self.source, False)] + [(c, True) for c in self.targets.values()]:
            cur = cb.currentText()
            cb.blockSignals(True)
            cb.clear()
            if allow_none:
                cb.addItem(NONE)
            cb.addItems(names)
            cb.setCurrentText(cur if cur else (NONE if allow_none else ""))
            cb.blockSignals(False)

    def load(self, p: Profile) -> None:
        self.name.setText(p.name)
        self.note_type.setCurrentText(p.note_type)
        self._refresh_fields()
        self.source.setCurrentText(p.source)
        for key, cb in self.targets.items():
            cb.setCurrentText(getattr(p, key) or NONE)

    def dump(self) -> Profile:
        p = Profile(name=self.name.text().strip(), note_type=self.note_type.currentText().strip(),
                    source=self.source.currentText().strip())
        for key, cb in self.targets.items():
            v = cb.currentText().strip()
            setattr(p, key, "" if v == NONE else v)
        return p


class SettingsDialog(QDialog):
    def __init__(self) -> None:
        super().__init__(mw)
        self.setWindowTitle("English IPA – Settings")
        self.setMinimumWidth(620)
        self.cfg = config.load()
        self.profiles = [Profile.from_dict(p.to_dict()) for p in self.cfg.profiles]
        self.current = -1

        tabs = QTabWidget()
        tabs.addTab(self._profiles_tab(), "Profiles")
        tabs.addTab(self._options_tab(), "Options")
        tabs.addTab(self._database_tab(), "Sources")

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        qconnect(buttons.accepted, self.accept)
        qconnect(buttons.rejected, self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(tabs)
        layout.addWidget(buttons)
        if self.profiles:
            self.list.setCurrentRow(0)

    # ----------------------------------------------------------- profiles
    def _profiles_tab(self) -> QWidget:
        w = QWidget()
        h = QHBoxLayout(w)
        left = QVBoxLayout()
        self.list = QListWidget()
        self.list.addItems([p.name or p.note_type or "(unnamed)" for p in self.profiles])
        qconnect(self.list.currentRowChanged, self._select)
        add, rm = QPushButton("Add"), QPushButton("Remove")
        qconnect(add.clicked, self._add)
        qconnect(rm.clicked, self._remove)
        row = QHBoxLayout()
        row.addWidget(add)
        row.addWidget(rm)
        left.addWidget(self.list)
        left.addLayout(row)
        self.editor = ProfileEditor(w)
        self.editor.setEnabled(bool(self.profiles))
        h.addLayout(left, 1)
        h.addWidget(self.editor, 2)
        return w

    def _store_current(self) -> None:
        if 0 <= self.current < len(self.profiles):
            p = self.editor.dump()
            self.profiles[self.current] = p
            self.list.item(self.current).setText(p.name or p.note_type or "(unnamed)")

    def _select(self, row: int) -> None:
        self._store_current()
        self.current = row
        self.editor.setEnabled(row >= 0)
        if row >= 0:
            self.editor.load(self.profiles[row])

    def _add(self) -> None:
        self._store_current()
        self.profiles.append(Profile(name="New profile", source="Word"))
        self.list.addItem("New profile")
        self.current = -1  # don't overwrite the new entry with the old editor contents
        self.list.setCurrentRow(len(self.profiles) - 1)

    def _remove(self) -> None:
        row = self.list.currentRow()
        if row < 0:
            return
        self.current = -1
        del self.profiles[row]
        self.list.takeItem(row)
        if not self.profiles:
            self.editor.setEnabled(False)

    # ------------------------------------------------------------ options
    def _options_tab(self) -> QWidget:
        c = self.cfg
        w = QWidget()
        f = QFormLayout(w)
        self.auto = QCheckBox("Fill automatically when leaving the word field")
        self.auto.setChecked(c.auto_fill_on_focus_lost)
        self.on_add = QCheckBox("Fill empty fields when a note is added (if not filled already)")
        self.on_add.setChecked(c.fill_on_add)
        self.overwrite = QCheckBox("Overwrite fields that already have content")
        self.overwrite.setChecked(c.overwrite_existing)
        self.homograph = QComboBox()
        self.homograph.addItem("All pronunciations, labelled by part of speech", "all")
        self.homograph.addItem("Only the first (most common) pronunciation", "first")
        self.homograph.setCurrentIndex(0 if c.homograph_mode == "all" else 1)
        self.variants = QSpinBox()
        self.variants.setRange(1, 5)
        self.variants.setValue(int(c.max_ipa_variants))
        self.brackets = QComboBox()
        for label, val in (("As in Wiktionary (/…/ or […])", "keep"), ("Always /…/", "slashes"),
                           ("No brackets", "strip")):
            self.brackets.addItem(label, val)
        self.brackets.setCurrentIndex(max(0, self.brackets.findData(c.ipa_brackets)))
        self.stress = QCheckBox("Bold the stressed syllable")
        self.stress.setChecked(c.highlight_stress)
        self.glosses = QSpinBox()
        self.glosses.setRange(1, 10)
        self.glosses.setValue(int(c.max_glosses))
        self.vietnamese = QCheckBox("Fill Vietnamese translations (the “Tiếng Việt” field)")
        self.vietnamese.setChecked(c.vietnamese_enabled)
        self.audio_source = QComboBox()
        for label, val in (
            ("Device text-to-speech (no downloads)", "tts"),
            ("Wiktionary recording, else text-to-speech", "wiktionary_then_tts"),
            ("Wiktionary recordings only", "wiktionary"),
        ):
            self.audio_source.addItem(label, val)
        self.audio_source.setCurrentIndex(max(0, self.audio_source.findData(c.audio_source)))
        self.voices_us = QLineEdit(c.tts_voices_us)
        self.voices_uk = QLineEdit(c.tts_voices_uk)
        self.voices_us.setPlaceholderText("optional, e.g. Apple_Samantha")
        self.voices_uk.setPlaceholderText("optional, e.g. Apple_Daniel")
        tts_note = QLabel("Text-to-speech uses each device's own voices: it plays on macOS, Windows, "
                          "iPhone/iPad and Android, but Anki on Linux has no built-in speech engine.")
        tts_note.setWordWrap(True)
        self.audio_all = QCheckBox("One recording per pronunciation (e.g. both 'record' n. and v.)")
        self.audio_all.setChecked(c.audio_per_pronunciation)
        self.untagged = QCheckBox("Use IPA without an accent label for both US and UK")
        self.untagged.setChecked(c.untagged_ipa_for_both)
        f.addRow(self.auto)
        f.addRow(self.on_add)
        f.addRow(self.overwrite)
        f.addRow("Homographs", self.homograph)
        f.addRow("IPA variants per accent", self.variants)
        f.addRow("IPA brackets", self.brackets)
        f.addRow(self.stress)
        f.addRow("Definitions per part of speech", self.glosses)
        f.addRow(self.vietnamese)
        f.addRow("Audio", self.audio_source)
        f.addRow("Preferred US voice(s)", self.voices_us)
        f.addRow("Preferred UK voice(s)", self.voices_uk)
        f.addRow(tts_note)
        f.addRow(self.audio_all)
        f.addRow(self.untagged)
        return w

    # ----------------------------------------------------------- database
    def _database_tab(self) -> QWidget:
        c = self.cfg
        w = QWidget()
        v = QVBoxLayout(w)
        self.online = QCheckBox("Look words up online at kaikki.org (Wiktionary data)")
        self.online.setChecked(c.online_lookup)
        self.local = QCheckBox("Use the offline database when installed (checked first)")
        self.local.setChecked(c.use_local_db)
        self.status = QLabel(database.status_text())
        self.status.setWordWrap(True)
        self.url = QLineEdit(c.db_url)
        self.url.setPlaceholderText("https://…/en_pron.sqlite.gz (optional)")
        row = QHBoxLayout()
        for label, fn in (("Install from file…", database.install_from_file),
                          ("Download", self._download), ("Delete", database.remove),
                          ("Refresh", None)):
            b = QPushButton(label)
            qconnect(b.clicked, (lambda _=False, fn=fn: (fn and fn(), self._refresh_status())))
            row.addWidget(b)
        v.addWidget(self.online)
        v.addWidget(self.local)
        v.addWidget(self.status)
        form = QFormLayout()
        form.addRow("Database URL", self.url)
        v.addLayout(form)
        v.addLayout(row)
        credit = QLabel("Pronunciations, definitions and recordings come from Wiktionary and "
                        "Wikimedia Commons (CC BY-SA and per-file licences), via kaikki.org.")
        credit.setWordWrap(True)
        v.addStretch()
        v.addWidget(credit)
        return w

    def _download(self) -> None:
        self.cfg.db_url = self.url.text().strip()
        config.save(self._collect())
        database.download()

    def _refresh_status(self) -> None:
        self.status.setText(database.status_text())

    # ---------------------------------------------------------------- save
    def _collect(self) -> config.Config:
        self._store_current()
        c = self.cfg
        c.profiles = self.profiles
        c.auto_fill_on_focus_lost = self.auto.isChecked()
        c.fill_on_add = self.on_add.isChecked()
        c.overwrite_existing = self.overwrite.isChecked()
        c.homograph_mode = self.homograph.currentData()
        c.max_ipa_variants = self.variants.value()
        c.ipa_brackets = self.brackets.currentData()
        c.highlight_stress = self.stress.isChecked()
        c.max_glosses = self.glosses.value()
        c.vietnamese_enabled = self.vietnamese.isChecked()
        c.audio_source = self.audio_source.currentData()
        c.tts_voices_us = self.voices_us.text().strip()
        c.tts_voices_uk = self.voices_uk.text().strip()
        c.audio_per_pronunciation = self.audio_all.isChecked()
        c.untagged_ipa_for_both = self.untagged.isChecked()
        c.online_lookup = self.online.isChecked()
        c.use_local_db = self.local.isChecked()
        c.db_url = self.url.text().strip()
        return c

    def accept(self) -> None:
        config.save(self._collect())
        fill.reset_sources()
        super().accept()


def open_settings() -> bool:
    SettingsDialog().exec()
    return True
