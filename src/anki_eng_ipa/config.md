**Tip:** *Tools → English IPA → Settings…* gives you a form for all of this.

### Profiles
Each profile maps a note type to fields. A profile applies when the note type's name **contains** `note_type` (case-insensitive) and the note has the `source` field. Set a target to `""` to skip it. Fields that aren't mapped, such as your **Notes** field, are never touched.

| key | filled with |
|---|---|
| `source` | the field you type the word into |
| `ipa_us` / `ipa_uk` | General American / Received Pronunciation IPA |
| `audio_us` / `audio_uk` | `[sound:…]` recordings from Wikimedia Commons |
| `syllables` | `pro·nun·ci·a·tion`, with the stressed syllable in bold |
| `pos` | parts of speech |
| `definition` | short definitions, grouped by part of speech |
| `vietnamese` | Vietnamese translations, grouped by part of speech and English sense |

### Options
- `auto_fill_on_focus_lost`: fill when you leave the source field.
- `fill_on_add`: when a note is added, fill any targets still empty. This covers the experimental editor and AnkiConnect.
- `overwrite_existing`: replace fields that already have content. The toolbar button always regenerates.
- `homograph_mode`: `"all"` lists every pronunciation with a part-of-speech label (e.g. *record* n. /ˈɹɛk.ɚd/, v. /ɹɪˈkɔɹd/). `"first"` keeps only the first one.
- `max_ipa_variants`: number of alternative transcriptions per accent.
- `ipa_brackets`: `"keep"`, `"slashes"` or `"strip"`.
- `highlight_stress`: bold the stressed syllable. This only happens when the IPA and the syllables line up.
- `max_glosses`: number of definitions per part of speech. Also the number of senses in the Vietnamese field.
- `vietnamese_enabled`: fill the Vietnamese ("Tiếng Việt") field. The translations come from Wiktionary, offline when the database is installed; about 12,600 words have one.
- `audio_source`: `"tts"` (default) puts an Anki text-to-speech tag in the audio fields. Nothing is downloaded; each device speaks the word with its own voice. It plays on macOS, Windows, iOS and Android, but not in Anki on Linux, which has no built-in speech engine. `"wiktionary_then_tts"` uses a real Wiktionary recording where one exists and text-to-speech otherwise. `"wiktionary"` uses recordings only.
- `tts_voices_us` / `tts_voices_uk`: optional comma-separated preferred voices, e.g. `"Apple_Samantha"`. Anki picks the first one that's installed and falls back to any voice for the language. To list a Mac's voices, run `say -v '?'` in Terminal.
- `audio_per_pronunciation`: one recording per distinct pronunciation, so *record* gets both the noun and the verb.
- `untagged_ipa_for_both`: use IPA with no accent label for both US and UK.
- `use_local_db`: use the offline database if it's installed (`user_files/en_pron.sqlite`).
- `online_lookup`: look words up at kaikki.org.
- `db_url`: where *Download offline database* gets the file from (this repo's latest GitHub release).
- `db_offer_done`, `db_update_offered`, `notetype_upgrade_offered`: remember which one-time prompts have already been shown.
- `request_timeout`: network timeout in seconds.
