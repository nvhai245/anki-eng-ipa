#!/usr/bin/env python3
"""End-to-end check against real Anki libraries, using a throwaway collection.

Never touches your profile: creates a fresh collection in a temp dir, adds the
bundled note type, fills notes using live kaikki.org lookups and Commons audio
downloads, and checks the result. Run it with Anki's Python, e.g. for Flatpak:

    flatpak run --filesystem=$PWD:ro --env=PYTHONPATH=$PWD/src --command=python3 \\
        net.ankiweb.Anki -B tools/e2e_anki.py
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

from anki.collection import Collection

from anki_eng_ipa import fill
from anki_eng_ipa.config import Config
from anki_eng_ipa.gui.notetype import NOTE_TYPE_NAME, add_note_type

ROOT = Path(__file__).resolve().parent.parent
WORDS = ["record", "schedule", "pronunciation", "either", "xyzzyqq"]


def main() -> int:
    cfg = Config.from_dict(json.loads((ROOT / "src/anki_eng_ipa/config.json").read_text()))
    cfg.use_local_db = False
    tmp = Path(tempfile.mkdtemp(prefix="eipa-e2e-"))
    col = Collection(str(tmp / "collection.anki2"))
    failures: list[str] = []
    try:
        add_note_type(col)
        nt = col.models.by_name(NOTE_TYPE_NAME)
        profile = cfg.find_profile(NOTE_TYPE_NAME, col.models.field_names(nt))
        assert profile, "default profile should match the bundled note type"

        nids = []
        for w in WORDS:
            note = col.new_note(nt)
            note["Word"] = w
            note["Notes"] = "my note"
            col.add_note(note, col.decks.id("Default"))
            nids.append(note.id)

        srcs = fill.get_sources(cfg, tmp)
        pos = col.add_custom_undo_entry("English IPA: generate pronunciation")
        changed = []
        for nid in nids:
            note = col.get_note(nid)
            fields = dict(note.items())
            word = fill.source_word(fields, profile)
            res = fill.prepare(word, fill.needed_targets(fields, profile, False, cfg), cfg, srcs, col.media.have)
            if res.errors:
                print("  audio errors:", res.errors)
            for k, v in fill.apply(fields, profile, res, col.media.write_data).items():
                note[k] = v
            changed.append(note)
        col.update_notes(changed)
        col.merge_undo_entries(pos)

        for nid in nids:
            n = col.get_note(nid)
            print(f"\n== {n['Word']}")
            for f in ("IPA_US", "IPA_UK", "Audio_US", "Audio_UK", "Syllables", "POS"):
                print(f"  {f:9} {n[f]}")
            print(f"  {'Notes':9} {n['Notes']}")

        rec = col.get_note(nids[0])
        if "/ɹɪˈkɔɹd/" not in rec["IPA_US"]:
            failures.append("record: verb IPA missing")
        if rec["Audio_US"] != "[anki:tts lang=en_US]record[/anki:tts]":
            failures.append(f"record: unexpected US audio {rec['Audio_US']!r}")
        langs = [t.lang for t in rec.cards()[0].answer_av_tags()]
        print("\ncard 'record' playable TTS tags:", langs)
        if langs != ["en_US", "en_GB"]:
            failures.append(f"card TTS tags not recognised by Anki: {langs}")
        print("  record Tiếng Việt:", rec["Tiếng Việt"][:80])
        if "đĩa than" not in rec["Tiếng Việt"]:
            failures.append(f"record: Tiếng Việt missing {rec['Tiếng Việt']!r}")
        if any(col.get_note(n)["Notes"] != "my note" for n in nids):
            failures.append("Notes field was modified")
        if col.get_note(nids[-1])["IPA_US"]:
            failures.append("nonsense word got IPA")
        files = sorted(p.name for p in Path(col.media.dir()).iterdir())
        if files:
            failures.append(f"TTS mode should not download media, got {files}")

        # Undo should revert all fills in one step.
        status = col.undo_status()
        print("\nundo step:", status.undo)
        col.undo()
        if col.get_note(nids[0])["IPA_US"]:
            failures.append("undo did not revert the fill")
    finally:
        col.close()

    print("\nRESULT:", "OK" if not failures else "FAIL\n  " + "\n  ".join(failures))
    print("temp collection:", tmp)
    return 1 if failures else 0


if __name__ == "__main__":
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    sys.exit(main())
