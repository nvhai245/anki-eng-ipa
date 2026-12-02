"""Create the bundled 'English Vocab (IPA)' note type."""

from __future__ import annotations

from aqt import mw
from aqt.operations import CollectionOp
from aqt.utils import showInfo

from .. import config

NOTE_TYPE_NAME = "English Vocab (IPA)"
FIELDS = ["Word", "IPA_US", "IPA_UK", "Audio_US", "Audio_UK", "Syllables", "POS", "Definition", "Notes"]

FRONT = """\
<div class="word">{{Word}}</div>
"""

BACK = """\
{{FrontSide}}
<hr id="answer">
{{#Syllables}}<div class="syllables">{{Syllables}}</div>{{/Syllables}}
<div class="prons">
  {{#IPA_US}}<div class="pron"><span class="flag">US</span> <span class="ipa">{{IPA_US}}</span> {{Audio_US}}</div>{{/IPA_US}}
  {{#IPA_UK}}<div class="pron"><span class="flag">UK</span> <span class="ipa">{{IPA_UK}}</span> {{Audio_UK}}</div>{{/IPA_UK}}
</div>
{{#POS}}<div class="pos-list">{{POS}}</div>{{/POS}}
{{#Definition}}<div class="definition">{{Definition}}</div>{{/Definition}}
{{#Notes}}<div class="notes">{{Notes}}</div>{{/Notes}}
"""

CSS = """\
.card {
  font-family: "Charis SIL", "Doulos SIL", "Noto Sans", "Segoe UI", Arial, sans-serif;
  font-size: 20px;
  text-align: center;
  color: black;
  background-color: white;
}
.word { font-size: 42px; font-weight: 600; }
.syllables { font-size: 22px; color: #555; margin: 6px 0; }
.syllables b { color: #c0392b; }
.prons { margin: 10px 0; }
.pron { margin: 4px 0; }
.flag { font-size: 12px; font-weight: bold; padding: 1px 5px; border-radius: 4px; background: #e8e8e8; color: #333; vertical-align: middle; }
.ipa { font-size: 24px; }
.eipa-pos { font-size: 13px; font-style: italic; color: #777; margin-right: 4px; }
.pos-list { font-style: italic; color: #777; font-size: 15px; }
.definition { text-align: left; max-width: 40em; margin: 12px auto; font-size: 17px; }
.definition ol { margin: 2px 0 8px; }
.notes { text-align: left; max-width: 40em; margin: 12px auto; padding: 8px 12px; border-left: 3px solid #f1c40f; background: #fffbe6; font-size: 16px; }
.nightMode .card, .card.nightMode { color: #eee; background-color: #2f2f31; }
.nightMode .syllables, .nightMode .eipa-pos, .nightMode .pos-list { color: #aaa; }
.nightMode .flag { background: #444; color: #ddd; }
.nightMode .notes { background: #3a3523; border-left-color: #b8960c; }
"""


def _ensure_profile() -> None:
    cfg = config.load()
    if any(p.note_type == NOTE_TYPE_NAME for p in cfg.profiles):
        return
    cfg.profiles.insert(0, config.Profile(
        name=NOTE_TYPE_NAME, note_type=NOTE_TYPE_NAME, source="Word",
        ipa_us="IPA_US", ipa_uk="IPA_UK", audio_us="Audio_US", audio_uk="Audio_UK",
        syllables="Syllables", pos="POS", definition="Definition",
    ))
    config.save(cfg)


def create_note_type() -> None:
    if mw.col.models.by_name(NOTE_TYPE_NAME):
        _ensure_profile()
        showInfo(f"The note type “{NOTE_TYPE_NAME}” already exists.", title="English IPA")
        return

    def done(_):
        _ensure_profile()
        showInfo(
            f"Created note type “{NOTE_TYPE_NAME}”.\n\n"
            "Type a word into the Word field and press Tab: IPA, audio, syllables, part of "
            "speech and definitions are filled in automatically. The Notes field is yours.",
            title="English IPA",
        )

    CollectionOp(parent=mw, op=add_note_type).success(done).run_in_background()


def add_note_type(col):
    """Add the note type to ``col`` (no GUI; also used by tools/e2e_anki.py)."""
    mm = col.models
    m = mm.new(NOTE_TYPE_NAME)
    for name in FIELDS:
        mm.add_field(m, mm.new_field(name))
    t = mm.new_template("Recognition")
    t["qfmt"] = FRONT
    t["afmt"] = BACK
    mm.add_template(m, t)
    m["css"] = CSS
    return mm.add(m)
