# English IPA: Pronunciation, Audio & Definitions for Anki

An English counterpart to AJT Japanese. Type a word and the add-on fills in:

| Field | Example (*record*) |
|---|---|
| IPA (US) | *n., adj.* /ˈɹɛk.ɚd/ · *v.* /ɹɪˈkɔɹd/ |
| IPA (UK) | *n., adj.* /ˈɹɛk.ɔːd/ · *v.* /ɹɪˈkɔːd/ |
| Audio (US / UK) | text-to-speech in a US or UK voice, spoken by the device (default), or real Wikimedia Commons recordings (optional) |
| Syllables | *n., adj.* **rec**·ord · *v.* re·**cord** |
| POS | noun, adjective, verb |
| Definition | short definitions, grouped by part of speech |
| Tiếng Việt | Vietnamese translations by meaning, e.g. *đĩa than, đĩa hát (phonograph record); kỉ lục (…)*. Can be turned off. |
| Notes | left alone, for your own notes |

Homographs are handled: *record*, *read* (/ɹiːd/ vs past tense /ɹɛd/), *live*, and so on.

**Documentation:** [User manual](docs/USER_MANUAL.md) · [AnkiWeb listing text](docs/ANKIWEB_LISTING.md)

## Install
**From AnkiWeb:** in Anki, *Tools → Add-ons → Get Add-ons…* and enter the code **1251795769** ([AnkiWeb page](https://ankiweb.net/shared/info/1251795769)), then restart Anki.

**From GitHub:** download `anki_eng_ipa.ankiaddon` from the [latest release](https://github.com/nvhai245/anki-eng-ipa/releases/latest), then in Anki use *Tools → Add-ons → Install from file…* and restart Anki.

## Usage
1. On first start, the add-on creates an **"English Vocab (IPA)"** note type (once; if you delete it, it isn't re-created, but *Tools → English IPA → Create / update note type* brings it back). Alternatively, map your own note type under *Settings → Profiles*.
2. In Add or Edit, type the word and press **Tab**. The fields fill in a moment later.
3. To regenerate the current note, use the toolbar's **IPA** button or `Ctrl+Alt+E`.
4. To fill many notes, select them in the Browser and choose **Notes → Generate English Pronunciation**. It's a single undo step.

Anki 26's experimental Svelte editor (opt-in) doesn't support focus-lost hooks. With it, use the **IPA** button on existing notes. New notes are filled when you click **Add**.

## Data sources
- **Online (default):** each word is fetched on demand from [kaikki.org](https://kaikki.org)'s per-word Wiktionary extracts.
- **Offline (optional, recommended):** a SQLite database of about 122k words (30 MB) built from the full kaikki dump. The first time you start Anki with the add-on, it asks once whether to download it from this repo's [latest release](https://github.com/nvhai245/anki-eng-ipa/releases/latest). Later you can use *Tools → English IPA → Download offline database*, or *Install offline database from file…*. When present, it's checked first, and online lookup only covers words it doesn't have.
- **Audio (default): text-to-speech.** The audio fields get `[anki:tts lang=en_US]word[/anki:tts]` (and `en_GB`), so nothing is downloaded. The device's own voice speaks it on macOS, Windows, iPhone/iPad and Android. **Anki on Linux has no built-in speech engine, so these are silent there.**
- **Audio (optional): Wiktionary recordings** from `upload.wikimedia.org`, either alone or with text-to-speech for words without one (*Settings → Options → Audio*). Wikimedia limits request rates: downloads are spaced 1 s apart with backoff, and you may still hit HTTP 429 when filling many notes. Only about 21% of words have a US recording, and about 3% a UK one.

### Building the offline database
```bash
curl -O https://kaikki.org/dictionary/English/kaikki.org-dictionary-English.jsonl.gz
# Recommended: only words that have a pronunciation (~122k words, 32 MB, ~1 min to build)
python3 tools/build_db.py kaikki.org-dictionary-English.jsonl.gz -o dist/en_pron.sqlite --pron-only
# Everything incl. definition-only words: ~1.24M words, 193 MB
python3 tools/build_db.py kaikki.org-dictionary-English.jsonl.gz -o dist/en_pron_full.sqlite
gzip -k dist/en_pron.sqlite   # optional: the installer accepts .sqlite or .sqlite.gz
```

## Development
```bash
uv venv .venv && uv pip install --python .venv/bin/python pytest
.venv/bin/python -m pytest                 # unit tests (no Anki needed)
scripts/package.sh                         # -> dist/anki_eng_ipa.ankiaddon

# End-to-end against real Anki libraries + live network, on a throwaway collection:
flatpak run --filesystem=$PWD:ro --env=PYTHONPATH=$PWD/src --command=python3 \
    net.ankiweb.Anki -B tools/e2e_anki.py
```

Layout:
- `src/anki_eng_ipa/core/`: pure Python (lookup, accents, formatting, syllables). It's unit-tested without Anki.
- `src/anki_eng_ipa/fill.py`: turns a word into field values. Lookups and downloads run off the main thread, and results are applied on the main thread.
- `src/anki_eng_ipa/gui/`: editor, browser, note type, settings and database UI.
- `src/anki_eng_ipa/vendor/pyphen`: hyphenation fallback (en_US/en_GB only), MPL/LGPL/GPL.

## Licences and credits
Pronunciations, definitions and syllabification come from [Wiktionary](https://en.wiktionary.org) (CC BY-SA 4.0), extracted by [Wiktextract / kaikki.org](https://kaikki.org). The recordings are hosted on [Wikimedia Commons](https://commons.wikimedia.org), each under its own free licence; open `https://commons.wikimedia.org/wiki/File:<name>` to see a file's licence and author. If you share decks containing this content, you must comply with CC BY-SA.
