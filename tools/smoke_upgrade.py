#!/usr/bin/env python3
"""Upgrade an old (v1) 'English Vocab (IPA)' note type on a throwaway collection
and check nothing is lost. Run with Anki's Python (see tools/e2e_anki.py)."""

from __future__ import annotations

import sys
import tempfile

from anki.collection import Collection

from anki_eng_ipa.gui import notetype as NT

col = Collection(tempfile.mkdtemp(prefix="eipa-up-") + "/c.anki2")
failures: list[str] = []

# Recreate the v1 note type exactly as v0.1.x made it, then customise it.
V1_FIELDS = [f for f in NT.FIELDS if f != NT.VI_FIELD]
mm = col.models
m = mm.new(NT.NOTE_TYPE_NAME)
for name in V1_FIELDS:
    mm.add_field(m, mm.new_field(name))
t = mm.new_template("Recognition")
t["qfmt"] = NT.FRONT
t["afmt"] = NT.BACK.replace(NT.VI_BLOCK, "").replace("{{FrontSide}}", "{{FrontSide}}<!-- my edit -->")
mm.add_template(m, t)
m["css"] = NT.CSS.split(".vietnamese")[0] + ".my-rule { color: red; }\n"
mm.add(m)

m = mm.by_name(NT.NOTE_TYPE_NAME)
note = col.new_note(m)
for f in V1_FIELDS:
    note[f] = f"value of {f}"
col.add_note(note, col.decks.id("Default"))
print("before:", mm.field_names(m), "| missing:", NT.missing_fields(col))

NT.upgrade_note_type(col)

m = mm.by_name(NT.NOTE_TYPE_NAME)
names = mm.field_names(m)
print("after: ", names)
if names != NT.FIELDS:
    failures.append(f"field order {names} != {NT.FIELDS}")
n = col.get_note(note.id)
for f in V1_FIELDS:
    if n[f] != f"value of {f}":
        failures.append(f"field {f} lost its content: {n[f]!r}")
if n[NT.VI_FIELD] != "":
    failures.append("new field should start empty")
afmt = m["tmpls"][0]["afmt"]
if "<!-- my edit -->" not in afmt:
    failures.append("user's template edit was lost")
if afmt.count(NT.VI_FIELD) != 3 or afmt.index(NT.VI_FIELD) > afmt.index("{{#Notes}}"):
    failures.append("Tiếng Việt block missing or not above Notes")
if ".my-rule" not in m["css"] or ".vietnamese" not in m["css"]:
    failures.append("CSS not merged")
if NT.missing_fields(col):
    failures.append("still missing fields")

# Idempotent: running again changes nothing.
before = (mm.field_names(m), m["tmpls"][0]["afmt"], m["css"])
NT.upgrade_note_type(col)
m = mm.by_name(NT.NOTE_TYPE_NAME)
if (mm.field_names(m), m["tmpls"][0]["afmt"], m["css"]) != before:
    failures.append("second upgrade changed the note type")

# The new field renders on the card.
n[NT.VI_FIELD] = "đĩa than"
col.update_note(n)
if "đĩa than" not in n.cards()[0].answer():
    failures.append("Tiếng Việt not shown on the card back")

col.close()
print("RESULT:", "OK" if not failures else "FAIL\n  " + "\n  ".join(failures))
sys.exit(1 if failures else 0)
