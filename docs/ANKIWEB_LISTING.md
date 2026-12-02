# AnkiWeb listing

Copy-paste material for the upload form at <https://ankiweb.net/shared/upload> (you must be logged in to AnkiWeb).

## Upload checklist

1. Build the package: `scripts/package.sh` → `dist/anki_eng_ipa.ankiaddon` (or take it from the [latest GitHub release](https://github.com/nvhai245/anki-eng-ipa/releases/latest)).
2. Make sure `src/anki_eng_ipa/manifest.json` has the version you want to publish.
3. Open the upload page, fill in the form with the values below, and attach the `.ankiaddon`.
4. AnkiWeb assigned this add-on the code **1251795769** (https://ankiweb.net/shared/info/1251795769); it's already in the README and `docs/USER_MANUAL.md`.
5. For each new version: bump `human_version`, run `scripts/package.sh`, and upload the new file to the **same** listing (*Shared Items → your add-on → Edit*).

The offline database is **not** inside the add-on. The add-on downloads it from this repo's GitHub releases, so keep a release with `en_pron.sqlite.gz` attached (the "latest" release must always contain it).

## Form values

**Title**

```
English IPA: Pronunciation, Audio, Definitions & Vietnamese
```

**Support page** (the field asks for a URL)

```
https://github.com/nvhai245/anki-eng-ipa/issues
```

**Tags**

```
english, ipa, pronunciation, vocabulary, language learning, vietnamese
```

**Anki versions:** developed and tested on Anki 26.09 (the add-on's manifest declares 25.09 as the minimum).

## Description

The description box accepts basic HTML.

```html
<p><b>Type an English word. Get its pronunciation, audio, definitions and Vietnamese translations.</b></p>

<p>The add-on fills in your card from a single word, a bit like AJT Japanese does for Japanese:</p>

<ul>
<li><b>IPA</b> in separate US and UK fields</li>
<li><b>Audio</b> for both accents (device text-to-speech, or optional real Wiktionary recordings)</li>
<li><b>Syllables</b> with the stressed syllable in bold: <b>rec</b>·ord / re·<b>cord</b></li>
<li><b>Part of speech</b> and short <b>definitions</b></li>
<li><b>Tiếng Việt</b>: Vietnamese translations, grouped by meaning (can be turned off)</li>
<li>Your own <b>Notes</b> field is never touched</li>
</ul>

<p><b>Homographs are handled.</b> <i>record</i> shows <i>n.</i> /ˈɹɛk.ɚd/ and <i>v.</i> /ɹɪˈkɔɹd/, <i>read</i> shows both /ɹiːd/ and the past tense /ɹɛd/, and so on.</p>

<h3>How to use it</h3>
<ol>
<li>On first start the add-on creates an <b>English Vocab (IPA)</b> note type for you.</li>
<li>Add a note of that type, type a word in the <b>Word</b> field and press <b>Tab</b>. Everything fills in.</li>
<li>Select many notes in the Browser and choose <b>Notes &rarr; Generate English Pronunciation</b> to fill them all in one undoable step.</li>
<li>Use your own note types by mapping fields in <b>Tools &rarr; English IPA &rarr; Settings</b>.</li>
</ol>

<h3>Offline and fast</h3>
<p>On first start it offers a one-time 30 MB download of an offline database (about 122,000 words). With it, lookups are instant and need no internet. Without it, words are looked up online one at a time.</p>

<h3>Good to know</h3>
<ul>
<li>The default audio is <b>text-to-speech</b>, spoken by your device's own voices. It plays on macOS, Windows, iPhone/iPad and Android. <b>Anki on Linux has no built-in speech engine, so the audio fields are silent there.</b></li>
<li>Real Wiktionary recordings are optional: only about 21% of words have a US recording and about 3% a UK one, and Wikimedia rate-limits downloads.</li>
<li>About 12,600 common words have a Vietnamese translation; rarer words stay empty.</li>
<li>If you already have the note type from an older version, adding the new <b>Tiếng Việt</b> field is offered once and needs a one-way full sync, as for any note type change. Sync your other devices first.</li>
</ul>

<h3>Data and privacy</h3>
<p>The add-on collects nothing. Pronunciations, definitions and translations come from <a href="https://en.wiktionary.org">Wiktionary</a> (CC BY-SA 4.0) via <a href="https://kaikki.org">kaikki.org</a>; recordings come from Wikimedia Commons. It connects to the internet only to look up a word that isn't in the offline database, to download that database, and, if you choose recordings, to download them.</p>

<p><a href="https://github.com/nvhai245/anki-eng-ipa/blob/main/docs/USER_MANUAL.md">User manual</a> &middot; <a href="https://github.com/nvhai245/anki-eng-ipa">Source code</a> &middot; <a href="https://github.com/nvhai245/anki-eng-ipa/issues">Report a problem</a></p>
```
