"""Create (and upgrade) the bundled 'English Vocab (IPA)' note type."""

from __future__ import annotations

from aqt import mw
from aqt.operations import CollectionOp
from aqt.utils import askUser, showInfo

from .. import config

NOTE_TYPE_NAME = "English Vocab (IPA)"
VI_FIELD = "Tiếng Việt"
FIELDS = ["Word", "IPA_US", "IPA_UK", "Audio_US", "Audio_UK", "Syllables", "POS", "Definition",
          VI_FIELD, "Notes"]
NOTE_TYPE_VERSION = 2  # 2: added the "Tiếng Việt" field

VI_BLOCK = "{{#Tiếng Việt}}<div class=\"vietnamese\">{{Tiếng Việt}}</div>{{/Tiếng Việt}}\n"
VI_CSS = """\
.vietnamese { text-align: left; max-width: 40em; margin: 12px auto; font-size: 18px; }
.eipa-vi-sense { font-size: 13px; color: #888; }
.nightMode .eipa-vi-sense { color: #999; }
"""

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
""" + VI_BLOCK + """\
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
""" + VI_CSS


DEFAULT_PROFILE = dict(
    name=NOTE_TYPE_NAME, note_type=NOTE_TYPE_NAME, source="Word",
    ipa_us="IPA_US", ipa_uk="IPA_UK", audio_us="Audio_US", audio_uk="Audio_UK",
    syllables="Syllables", pos="POS", definition="Definition", vietnamese=VI_FIELD,
)


def ensure_profile(field_names: list[str] | None = None) -> None:
    """Make sure the bundled note type has a profile, and map targets added in
    later versions (e.g. Tiếng Việt) if the note type has the field."""
    cfg = config.load()
    prof = next((p for p in cfg.profiles if p.note_type == NOTE_TYPE_NAME), None)
    if prof is None:
        cfg.profiles.insert(0, config.Profile(**DEFAULT_PROFILE))
        config.save(cfg)
        return
    changed = False
    for key, fname in DEFAULT_PROFILE.items():
        if getattr(prof, key) == "" and (field_names is None or fname in field_names):
            setattr(prof, key, fname)
            changed = True
    if changed:
        config.save(cfg)


def missing_fields(col) -> list[str]:
    m = col.models.by_name(NOTE_TYPE_NAME)
    if not m:
        return []
    have = set(col.models.field_names(m))
    return [f for f in FIELDS if f not in have]


def upgrade_note_type(col):
    """Add fields introduced in later versions, plus their template/CSS parts.

    Adding a field is a schema change (next sync is a one-way full sync), so
    the GUI must confirm with the user first. Template edits are additive and
    leave the user's own changes alone.
    """
    mm = col.models
    m = mm.by_name(NOTE_TYPE_NAME)
    have = set(mm.field_names(m))
    for name in FIELDS:
        if name not in have:
            mm.add_field(m, mm.new_field(name))
    # Put the new field just before Notes, matching new installs.
    names = mm.field_names(m)
    if VI_FIELD in names and "Notes" in names and names.index(VI_FIELD) > names.index("Notes"):
        mm.reposition_field(m, m["flds"][names.index(VI_FIELD)], names.index("Notes"))
    for t in m["tmpls"]:
        if VI_FIELD not in t["afmt"]:
            afmt = t["afmt"]
            if "{{#Notes}}" in afmt:  # just above the Notes block, like new installs
                t["afmt"] = afmt.replace("{{#Notes}}", VI_BLOCK + "{{#Notes}}", 1)
            else:
                t["afmt"] = afmt.rstrip("\n") + "\n" + VI_BLOCK
    if ".vietnamese" not in m["css"]:
        m["css"] = m["css"].rstrip("\n") + "\n" + VI_CSS
    return mm.update_dict(m)


def auto_create() -> None:
    """Startup: create the note type the first time the add-on runs.

    Only once: if the user later deletes or renames it, it isn't re-created
    (Tools → English IPA → Create / update note type still works). If a
    note type with this name already exists, it's left as is.
    """
    cfg = config.load()
    if cfg.notetype_auto_created:
        return
    cfg.notetype_auto_created = True
    config.save(cfg)
    if mw.col.models.by_name(NOTE_TYPE_NAME):
        return

    def done(_):
        ensure_profile()
        from aqt.utils import tooltip

        tooltip(f"English IPA: added the note type “{NOTE_TYPE_NAME}”. Pick it in Add, type a word, "
                "press Tab.", period=8000)

    CollectionOp(parent=mw, op=add_note_type).success(done).run_in_background()


def offer_upgrade() -> None:
    """Startup: offer (once per version) to add new fields to the bundled note type."""
    cfg = config.load()
    m = mw.col.models.by_name(NOTE_TYPE_NAME)
    if m is None:
        return
    names = mw.col.models.field_names(m)
    ensure_profile(names)
    missing = missing_fields(mw.col)
    if not missing or cfg.notetype_upgrade_offered >= NOTE_TYPE_VERSION:
        return
    if VI_FIELD in missing and not cfg.vietnamese_enabled and len(missing) == 1:
        return
    cfg.notetype_upgrade_offered = NOTE_TYPE_VERSION
    config.save(cfg)
    if not askUser(
        f"English IPA can now fill Vietnamese translations.\n\n"
        f"Add the field(s) {', '.join(missing)} to your “{NOTE_TYPE_NAME}” note type?\n"
        "Your existing notes and template changes are kept.\n\n"
        "You can also do this later via Tools → English IPA → Create/update note type.",
        title="English IPA",
    ):
        return
    run_upgrade()


def run_upgrade() -> None:
    if not mw.confirm_schema_modification():  # Anki's own "requires a full sync" prompt
        return

    def done(_):
        ensure_profile(mw.col.models.field_names(mw.col.models.by_name(NOTE_TYPE_NAME)))
        showInfo(f"Updated “{NOTE_TYPE_NAME}”. Use the IPA button, or Browser → Notes → "
                 "Generate English Pronunciation, to fill the new field on existing notes.",
                 title="English IPA")

    CollectionOp(parent=mw, op=upgrade_note_type).success(done).run_in_background()


def create_note_type() -> None:
    if mw.col.models.by_name(NOTE_TYPE_NAME):
        missing = missing_fields(mw.col)
        if missing:
            if askUser(f"“{NOTE_TYPE_NAME}” exists but lacks: {', '.join(missing)}.\n\nAdd them now?",
                       title="English IPA"):
                run_upgrade()
            return
        ensure_profile()
        showInfo(f"The note type “{NOTE_TYPE_NAME}” already exists and is up to date.",
                 title="English IPA")
        return

    def done(_):
        ensure_profile()
        showInfo(
            f"Created note type “{NOTE_TYPE_NAME}”.\n\n"
            "Type a word into the Word field and press Tab: IPA, audio, syllables, part of "
            "speech, definitions and Vietnamese translations are filled in automatically. "
            "The Notes field is yours.",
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
