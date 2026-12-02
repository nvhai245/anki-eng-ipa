# English IPA: User Manual

Type an English word into a card. The add-on fills in the US and UK pronunciation (IPA), audio, syllables with the stressed one marked, part of speech, definitions and Vietnamese translations. Your own **Notes** field is never touched.

- [1. Install](#1-install)
- [2. Quick start](#2-quick-start)
- [3. What each field contains](#3-what-each-field-contains)
- [4. Everyday use](#4-everyday-use)
- [5. Audio](#5-audio)
- [6. Vietnamese (Tiếng Việt)](#6-vietnamese-tiếng-việt)
- [7. The offline database](#7-the-offline-database)
- [8. Settings reference](#8-settings-reference)
- [9. Using your own note type](#9-using-your-own-note-type)
- [10. Troubleshooting](#10-troubleshooting)
- [11. Privacy and data sources](#11-privacy-and-data-sources)
- [12. Updating and uninstalling](#12-updating-and-uninstalling)

Developed and tested with Anki 26.09 on Linux. The add-on declares Anki 25.09 as its minimum version; older versions are untested.

---

## 1. Install

**From AnkiWeb:** in Anki, open *Tools → Add-ons → Get Add-ons…*, enter the code **1251795769** ([AnkiWeb page](https://ankiweb.net/shared/info/1251795769)), click OK, and restart Anki.

**From GitHub:** download `anki_eng_ipa.ankiaddon` from the [latest release](https://github.com/nvhai245/anki-eng-ipa/releases/latest), then use *Tools → Add-ons → Install from file…* and restart Anki.

### What happens the first time Anki starts

Three things happen once, a moment after your profile opens:

1. **A note type is created**: "English Vocab (IPA)", with all the fields below and a ready-made card. A short message tells you it was added.
2. **You're asked whether to download the offline database** (about 30 MB). Say **Yes** for instant lookups that work without internet. If you say No, words are looked up online one at a time instead. You can change your mind later (see [section 7](#7-the-offline-database)).
3. If you upgraded from an older version, you may also be asked about adding the "Tiếng Việt" field and updating the database. See [section 12](#12-updating-and-uninstalling).

Each question is asked only once.

---

## 2. Quick start

1. Open **Add** (the usual Add window).
2. Choose the note type **English Vocab (IPA)**.
3. Type a word in the **Word** field, for example `record`.
4. Press **Tab**.

A moment later the other fields fill in. Text fields (IPA, syllables, part of speech, definitions, Vietnamese) appear almost instantly when the offline database is installed. Click **Add** as usual.

On the card back you'll see the syllables, both pronunciations with audio buttons, the parts of speech, definitions and Vietnamese translations, and your own notes at the bottom.

---

## 3. What each field contains

Example for the word **record**:

| Field | Content |
|---|---|
| **Word** | What you type. Capital letters, HTML and extra spaces are ignored when looking it up. |
| **IPA_US** | *n., adj.* /ˈɹɛk.ɚd/ · *v.* /ɹɪˈkɔɹd/ (General American) |
| **IPA_UK** | *n., adj.* /ˈɹɛk.ɔːd/ · *v.* /ɹɪˈkɔːd/ (Received Pronunciation) |
| **Audio_US / Audio_UK** | Text-to-speech tags by default, or recordings. See [section 5](#5-audio). |
| **Syllables** | **rec**·ord (n.) and re·**cord** (v.). The stressed syllable is bold. |
| **POS** | noun, adjective, verb |
| **Definition** | Short definitions, grouped by part of speech. |
| **Tiếng Việt** | Vietnamese translations by meaning. See [section 6](#6-vietnamese-tiếng-việt). |
| **Notes** | Empty. Yours to write in. The add-on never reads or changes it. |

**Words with several pronunciations** (*record*, *read*, *live*, *lead*, *wind*) show every pronunciation, each labelled with its part of speech, such as *n.* or *v. (past)*. When all parts of speech share one pronunciation, you get a single clean entry with no labels. To keep only the first pronunciation, see [Homographs](#8-settings-reference) in the settings.

**Syllables and stress:** the stressed syllable is only marked when the dictionary's pronunciation and syllable division agree on the number of syllables. If they don't, the syllables are shown without a bold one rather than a wrong guess.

---

## 4. Everyday use

### Adding and editing notes

- **Automatic:** type the word and press **Tab** (or click another field). Only **empty** fields are filled, so anything you've typed or edited stays.
- **The IPA button:** in the editor toolbar, click **IPA** or press **Ctrl+Alt+E** to regenerate the current note. Unlike the automatic fill, this **overwrites** the mapped fields (never Notes).
- If you change the word afterwards, press the IPA button to refresh everything for the new word.

### Filling many notes at once

1. In the Browser, select the notes (they must use a note type that has a profile, such as "English Vocab (IPA)").
2. Choose **Notes → Generate English Pronunciation**, or right-click and pick the same item.
3. Anki asks whether to also regenerate fields that already have content. **No** fills only the empty ones. **Yes** overwrites. (If *Overwrite fields that already have content* is on in the settings, it isn't asked and existing content is overwritten.)
4. A summary appears: how many notes were updated, and which words weren't found.

The whole run is **one undo step**: press **Ctrl+Z** in the Browser to revert it. Press **Escape** while the progress window is showing to stop early; the notes processed so far are kept.

### Existing cards that aren't this note type

The add-on works on any note type you tell it about. See [section 9](#9-using-your-own-note-type).

---

## 5. Audio

Choose the audio source in **Tools → English IPA → Settings → Options → Audio**.

| Setting | What it does | Pros and cons |
|---|---|---|
| **Device text-to-speech** (default) | Puts an Anki speech tag in the audio fields, e.g. `[anki:tts lang=en_US]record[/anki:tts]`. Nothing is downloaded. Each device speaks the word in its own voice. | Every word has audio, works offline, no rate limits. The voice depends on the device, and it can't tell *record* the noun from *record* the verb. |
| **Wiktionary recording, else text-to-speech** | Downloads a real human recording from Wikimedia Commons when one exists, and uses text-to-speech otherwise. | Real voices, but only about 21% of words have a US recording and about 3% a UK one. Needs internet, and downloads are slow. |
| **Wiktionary recordings only** | Recordings only; the field stays empty if none exists. | Same limits as above, plus empty fields. |

### Where text-to-speech plays

| Device | Plays? |
|---|---|
| macOS, Windows (Anki desktop) | Yes, using the system voices |
| iPhone / iPad (AnkiMobile) | Yes, using iOS voices |
| Android (AnkiDroid) | Yes, using Android's speech engine |
| **Linux (Anki desktop)** | **No.** Anki has no built-in speech engine on Linux, so the audio fields are silent. |

If a device plays nothing, check that it has an English voice installed (for example, on iPhone: *Settings → Accessibility → Spoken Content → Voices*).

### Choosing voices

Under **Preferred US voice(s)** and **Preferred UK voice(s)** you can list voice names separated by commas, for example `Apple_Samantha` for US or `Apple_Daniel` for UK. Anki uses the first one that's installed and otherwise any voice for that accent. On a Mac, run `say -v '?'` in Terminal to see the installed voices; Anki shows them with an `Apple_` prefix and underscores in place of spaces.

### About Wiktionary recordings

If you use recordings, they download from Wikimedia, one at a time and at least a second apart, because Wikimedia answers faster requests with "HTTP 429: Too Many Requests". The editor fills the text first and adds the audio a second or two later. A big bulk run takes about one to two seconds per note. The audio files are saved in your media folder and reused, so each recording is downloaded once.

---

## 6. Vietnamese (Tiếng Việt)

The **Tiếng Việt** field holds Vietnamese translations from Wiktionary, grouped by part of speech and by English meaning, so different senses stay apart:

```
lead     n. chì (chemical element)
         v. dẫn, dắt (guide or conduct with the hand, or by means…)
record   đĩa than, đĩa hát (phonograph record); bản ghi (information put into…); kỉ lục (…)
```

- The small grey text in brackets is the English meaning each translation belongs to. Senses with the same translation are merged.
- About **12,600 common words** have a Vietnamese translation. Rarer words stay empty. This is a free-data limit, not a bug.
- It needs the **offline database version 2** or newer (the add-on offers to update an older one).
- **To turn it off:** *Settings → Options → untick "Fill Vietnamese translations"*. The field is then left alone, and the card hides it when it's empty.

---

## 7. The offline database

The offline database holds pronunciations, definitions, syllables and Vietnamese translations for about **122,000 words**. With it, text fields appear instantly and work without internet. Without it, each word is fetched online from kaikki.org, which is slower and needs a connection.

The add-on checks the offline database first for every spelling of the word, and only goes online for words it doesn't contain (such as multi-word phrases or very rare words).

Manage it from **Tools → English IPA** or **Settings → Sources**:

| Action | What it does |
|---|---|
| **Download offline database** | Downloads the latest one (about 30 MB) from the add-on's GitHub releases. |
| **Install offline database from file…** | Installs a `.sqlite` or `.sqlite.gz` file you already have, for example one you built yourself. |
| **Delete** (in Settings → Sources) | Removes it. Online lookups still work. |
| **Refresh** | Re-reads the database status line. |

The database file is stored in the add-on's own folder (`user_files/en_pron.sqlite`), and it survives add-on updates.

To build your own from the full Wiktionary data, see the README ("Building the offline database").

---

## 8. Settings reference

Open **Tools → English IPA → Settings…**, or select the add-on in *Tools → Add-ons* and click **Config**.

### Options tab

| Setting | Default | Effect |
|---|---|---|
| Fill automatically when leaving the word field | on | Fill empty fields when you press Tab out of the Word field. |
| Fill empty fields when a note is added | on | A safety net: if a note is added with empty target fields (for example, from AnkiConnect), fill them. |
| Overwrite fields that already have content | off | When on, automatic fills and the Browser bulk action replace existing content. The IPA button always overwrites. |
| **Homographs** | All pronunciations | *All* lists each pronunciation labelled by part of speech. *Only the first* keeps just the first (most common) one. |
| IPA variants per accent | 1 | How many alternative transcriptions to show per accent (1–5). |
| IPA brackets | As in Wiktionary | *As in Wiktionary* keeps `/…/` or `[…]`. *Always /…/* or *No brackets* convert them. |
| Bold the stressed syllable | on | Marks the stressed syllable in the Syllables field. |
| Definitions per part of speech | 3 | Also limits how many meanings the Vietnamese field shows. |
| Fill Vietnamese translations | on | See [section 6](#6-vietnamese-tiếng-việt). |
| Audio | Device text-to-speech | See [section 5](#5-audio). |
| Preferred US / UK voice(s) | empty | Optional text-to-speech voice names. |
| One recording per pronunciation | on | Only for recording modes: download a separate recording for each distinct pronunciation (so *record* gets noun and verb). |
| Use IPA without an accent label for both US and UK | on | Wiktionary sometimes gives one unlabelled transcription; this uses it for both fields. |

### Sources tab

| Setting | Default | Effect |
|---|---|---|
| Look words up online at kaikki.org | on | Used for words the offline database lacks, or when it isn't installed. |
| Use the offline database when installed | on | Checked first, before going online. |
| Database URL | the latest GitHub release | Where "Download" gets the database from. |

### Profiles tab

See the next section.

---

## 9. Using your own note type

A **profile** tells the add-on which fields of which note type to fill. The "English Vocab (IPA)" profile is created for you. To use another note type:

1. Open **Tools → English IPA → Settings → Profiles** and click **Add**.
2. Fill in the form:
   - **Note type (name contains):** part of your note type's name. Matching ignores case, so `Vocab` matches "My Vocab Cards".
   - **Word (source) field:** the field you type the word in.
   - **IPA (US), IPA (UK), Audio (US), Audio (UK), Syllables, Part of speech, Definition, Vietnamese (Tiếng Việt):** pick the field for each, or leave it at *(none)* to skip it.
3. Click **OK**.

Fields you don't map (your own Notes, images, example sentences) are never touched. The field names in the list come from the note type you picked, so choose the note type first.

A profile applies to a note when the note type's name contains the text you entered and the note has the source field.

---

## 10. Troubleshooting

**Nothing happens when I press Tab.**
Automatic filling is silent when it has nothing to do, so press the **IPA** button to see why: it shows a message such as "No profile matches note type…" (the note type has no profile, see [section 9](#9-using-your-own-note-type)) or "The “Word” field is empty". Also check that *Fill automatically when leaving the word field* is on, and that the target fields are empty, since automatic fills never overwrite. The IPA button forces a refill.

**"“word” was not found."**
The word isn't in Wiktionary's English entries under that spelling. Check the spelling, and try the base form. Multi-word phrases are often missing.

**Some fields are empty but others are filled.**
Not every word has everything. Rarer words may lack a Vietnamese translation or definition, and not every word has a UK pronunciation distinct from the US one.

**There's no sound.**
On Linux, text-to-speech doesn't play in Anki desktop. See [section 5](#5-audio). On other devices, make sure an English voice is installed. If you use recordings, only a minority of words have one.

**"HTTP 429" or slow audio.**
This only happens in the Wiktionary-recording modes: Wikimedia limits how fast files can be downloaded. Wait a minute and try again, or switch to device text-to-speech, which downloads nothing.

**I added notes before and their fields are empty.**
Select them in the Browser and use **Notes → Generate English Pronunciation**.

**The Tiếng Việt field is missing from my note type.**
You used the add-on before it existed. Use **Tools → English IPA → Create / update note type** to add it. Anki will warn that this requires a full sync (see [section 12](#12-updating-and-uninstalling)).

**The Tiếng Việt field stays empty.**
About 12,600 words have a translation, and the offline database must be version 2 or newer: check *Settings → Sources* and download the latest database if needed. Also check that the option is turned on.

**Using Anki's experimental new editor.**
The new editor doesn't tell add-ons when you leave a field, so Tab doesn't trigger a fill. Use the **IPA** button on saved notes; new notes are filled when you click **Add**.

**I dismissed a first-run question and want that option back.**
The questions are asked only once, but everything they offer is still available from the **Tools → English IPA** menu: creating or updating the note type, and downloading the offline database.

If something else goes wrong, please [open an issue](https://github.com/nvhai245/anki-eng-ipa/issues) with your Anki version, your operating system, the word you tried, and any message you saw.

---

## 11. Privacy and data sources

The add-on doesn't collect anything about you and has no accounts or analytics. It contacts the internet only in these cases:

| When | Where it connects | What is sent |
|---|---|---|
| Looking up a word that isn't in the offline database (or if you haven't installed it) | kaikki.org | The word, as part of the web address |
| Downloading the offline database | github.com (the add-on's releases) | A normal download request |
| Recording modes only | upload.wikimedia.org | The recording's file name |

Nothing else is sent. With the offline database installed and device text-to-speech selected (the default), **the add-on makes no network requests while you study or add words** (apart from the one-time database download).

**Where the data comes from:**

- Pronunciations, syllables, definitions and Vietnamese translations: [Wiktionary](https://en.wiktionary.org) (CC BY-SA 4.0), extracted by [Wiktextract](https://github.com/tatuylonen/wiktextract) and published by [kaikki.org](https://kaikki.org).
- Recordings (optional mode): [Wikimedia Commons](https://commons.wikimedia.org), each under its own free licence. Open `https://commons.wikimedia.org/wiki/File:<file name>` to see a recording's author and licence.
- Hyphenation fallback: [Pyphen](https://pyphen.org) (bundled, MPL/LGPL/GPL).

If you share decks that contain this content, remember that Wiktionary text is CC BY-SA: credit Wiktionary and share under the same licence.

---

## 12. Updating and uninstalling

### Updating

Update from *Tools → Add-ons* (AnkiWeb installs) or reinstall the newer `.ankiaddon`, then restart Anki. Your settings, profiles and the offline database are kept.

Some updates offer one-time questions at startup:

- **"Add the Tiếng Việt field to your note type?"** This changes the note type by adding a field. Anki will warn that the next sync must be a **full sync in one direction**. That's Anki's rule for any note type change. **Sync your other devices first** so nothing unsynced is lost, then accept. Your notes, existing fields and template edits are kept, and the new field is placed just above Notes.
- **"Download the updated database?"** Newer databases add data (for example Vietnamese translations). The download is about 30 MB.

### Uninstalling

*Tools → Add-ons →* select **English IPA** → **Delete**, then restart Anki. Your notes and the "English Vocab (IPA)" note type stay as they are; only the automatic filling stops. Audio fields that contain text-to-speech tags keep working on devices that support them.
