import pytest

from anki_eng_ipa.core import format as F
from anki_eng_ipa.core.accent import UK, US, audio_accent, select_ipa
from anki_eng_ipa.core.lookup import lookup
from anki_eng_ipa.core.normalize import candidates, clean_field
from anki_eng_ipa.core.syllables import format_syllables, hyphenate, ipa_syllables, stressed_index

OPTS = F.FormatOptions()


def info(src, word):
    i = lookup(word, [src])
    assert i is not None, word
    return i


# ------------------------------------------------------------------ normalize

@pytest.mark.parametrize("raw,expected", [
    ("record", "record"),
    ("<b>Record</b>&nbsp;", "Record"),
    ("record<br>", "record"),
    ("{{c1::record::hint}}", "record"),
    ("record [sound:en_record_US.mp3]", "record"),
    ("  “water.”  ", "water"),
])
def test_clean_field(raw, expected):
    assert clean_field(raw) == expected


def test_candidates_case_variants():
    assert candidates("Record") == ["Record", "record"]
    assert candidates("english") == ["english", "English"]
    assert candidates("cats") == ["cats", "Cats"]  # no stemming


# --------------------------------------------------------------------- accent

def test_select_ipa_prefers_rp_over_other_british():
    ipas = [
        {"ipa": "/ˈʃɛd͡ʒʉwl/", "tags": ["British", "Southern", "Standard"]},
        {"ipa": "/ˈʃɛd͡ʒuːl/", "tags": ["Received-Pronunciation"]},
        {"ipa": "/ˈskɛd͡ʒ.ʊl/", "tags": ["General-American", "Philippines"]},
    ]
    assert select_ipa(ipas, UK) == ["/ˈʃɛd͡ʒuːl/"]
    assert select_ipa(ipas, US) == ["/ˈskɛd͡ʒ.ʊl/"]


def test_select_ipa_avoids_historical():
    ipas = [{"ipa": "/rɛːd/", "tags": ["Early", "Modern", "UK"]}, {"ipa": "/ɹiːd/", "tags": ["UK"]}]
    assert select_ipa(ipas, UK) == ["/ɹiːd/"]


def test_untagged_fallback():
    ipas = [{"ipa": "/ˈɹʌnɪŋ/", "tags": []}, {"ipa": "/x/", "tags": ["Australia"]}]
    assert select_ipa(ipas, US) == ["/ˈɹʌnɪŋ/"]
    assert select_ipa(ipas, UK, untagged_fallback=False) == []


@pytest.mark.parametrize("item,acc", [
    ({"file": "en-us-read.ogg", "tags": ["US"]}, US),
    ({"file": "En-uk-red.ogg", "tags": ["Received-Pronunciation"]}, UK),
    ({"file": "En-uk-water.ogg", "tags": []}, UK),
    ({"file": "en-au-water.ogg", "tags": ["Australia"]}, None),
])
def test_audio_accent(item, acc):
    assert audio_accent(item) == acc


# ------------------------------------------------------------------ syllables

def test_ipa_syllables():
    assert ipa_syllables("/pɹəˌnʌn.siˈeɪ.ʃən/") == [
        ("pɹə", 0), ("nʌn", 2), ("si", 0), ("eɪ", 1), ("ʃən", 0)]
    assert ipa_syllables("/ɹɪˈkɔːd/") == [("ɹɪ", 0), ("kɔːd", 1)]


def test_stress_only_when_counts_match():
    assert stressed_index(["rec", "ord"], "/ˈɹɛk.ɔːd/") == 0
    assert stressed_index(["re", "cord"], "/ɹɪˈkɔɹd/") == 1
    assert stressed_index(["sched", "ule"], "/ˈʃɛd͡ʒuːl/") is None  # 1 IPA syllable vs 2 parts
    assert format_syllables(["re", "cord"], "/ɹɪˈkɔɹd/") == "re·<b>cord</b>"
    assert format_syllables(["re", "cord"], "/ɹɪˈkɔɹd/", highlight=False) == "re·cord"


def test_pyphen_fallback():
    assert hyphenate("pronunciation") == ["pro", "nun", "ci", "a", "tion"]


# ----------------------------------------------------------- lookup + format

def test_record_homographs(fixture_source):
    i = info(fixture_source, "record")
    assert F.format_ipa(i, US, OPTS) == (
        '<span class="eipa-pos">n., adj.</span> /ˈɹɛk.ɚd/<br>'
        '<span class="eipa-pos">v.</span> /ɹɪˈkɔɹd/')
    assert F.format_ipa(i, UK, OPTS).endswith("/ɹɪˈkɔːd/")
    syl = F.format_syllables_field(i, OPTS)
    assert "<b>rec</b>·ord" in syl and "re·<b>cord</b>" in syl
    assert [a.file for a in i.groups[0].us_audio] == ["en-us-record-noun.ogg"]
    assert [a.file for a in i.groups[1].us_audio] == ["en-us-record-verb.ogg"]
    assert not i.groups[0].uk_audio


def test_record_first_mode(fixture_source):
    i = info(fixture_source, "record")
    opts = F.FormatOptions(homograph_mode="first")
    assert F.format_ipa(i, US, opts) == "/ˈɹɛk.ɚd/"


def test_read_past_tense_label(fixture_source):
    i = info(fixture_source, "read")
    us = F.format_ipa(i, US, OPTS)
    assert "/ɹid/" in us and '<span class="eipa-pos">v. (past)</span> /ɹɛd/' in us
    assert "/ɹiːd/" in F.format_ipa(i, UK, OPTS)


def test_single_pronunciation_has_no_labels(fixture_source):
    i = info(fixture_source, "tomato")
    assert F.format_ipa(i, US, OPTS) == "/təˈmeɪ.toʊ/"
    assert F.format_ipa(i, UK, OPTS) == "/təˈmɑː.təʊ/"
    assert F.format_pos(i) == "noun, adjective, verb"


def test_schedule_accents_differ(fixture_source):
    i = info(fixture_source, "schedule")
    assert F.format_ipa(i, US, OPTS) == "/ˈskɛd͡ʒ.ʊl/"
    assert F.format_ipa(i, UK, OPTS) == "/ˈʃɛd͡ʒuːl/"


def test_brackets_and_variants(fixture_source):
    i = info(fixture_source, "schedule")
    assert F.format_ipa(i, UK, F.FormatOptions(brackets="strip")) == "ˈʃɛd͡ʒuːl"
    two = F.format_ipa(i, UK, F.FormatOptions(max_ipa_variants=2))
    assert two == "/ˈʃɛd͡ʒuːl/, /ˈskɛd͡ʒ.uːl/"


def test_audio_ranking_prefers_standard_files(fixture_source):
    i = info(fixture_source, "cat")
    assert i.groups[0].us_audio[0].file == "En-us-cat.ogg"
    assert all(a.mp3.endswith(".mp3") for a in i.groups[0].us_audio)


def test_definitions_capped_and_escaped(fixture_source):
    i = info(fixture_source, "water")
    html = F.format_definitions(i, F.FormatOptions(max_glosses=2))
    first = html.split("</div>")[0]
    assert first.count("<li>") == 2
    assert "<span class=\"eipa-pos\">n.</span>" in first


def test_capitalised_query_found(fixture_source):
    i = info(fixture_source, "Record")
    assert i.word == "record"


def test_unknown_word(fixture_source):
    assert lookup("xyzzyqq", [fixture_source]) is None


def test_source_error_raised_only_if_nothing_found(fixture_source):
    class Broken:
        name = "broken"

        def fetch(self, word):
            raise IOError("offline")

    assert lookup("record", [Broken(), fixture_source]) is not None
    with pytest.raises(IOError):
        lookup("xyzzyqq", [Broken(), fixture_source])


def test_commons_mp3_url_matches_kaikki(fixtures_dir):
    import json

    from anki_eng_ipa.core.commons import mp3_url

    n = 0
    for p in fixtures_dir.glob("*.jsonl"):
        for line in p.open(encoding="utf-8"):
            for s in json.loads(line).get("sounds", []):
                if s.get("audio") and s.get("mp3_url"):
                    assert mp3_url(s["audio"]) == s["mp3_url"], s["audio"]
                    n += 1
    assert n > 50
    assert mp3_url("en-us-lexicography.mp3").endswith("/9/96/En-us-lexicography.mp3")


def test_compact_drops_other_accents(fixture_source):
    for e in fixture_source.fetch("water"):
        assert all(audio_accent(a) in (US, UK) for a in e["audio"])
        assert all("mp3" not in a for a in e["audio"])


def test_local_db_tried_with_all_spellings_before_online(fixture_source):
    class Online:
        name = "online"

        def __init__(self):
            self.calls = []

        def fetch(self, word):
            self.calls.append(word)
            return []

    on = Online()
    assert lookup("Record", [fixture_source, on]).word == "record"
    assert on.calls == []  # found locally as "record": no network request
    lookup("xyzzyqq", [fixture_source, on])
    assert on.calls == ["xyzzyqq", "Xyzzyqq"]  # only when the DB has nothing


def test_shorten_sense_hint():
    assert F._shorten("attractive") == "attractive"
    long = "a procedural plan, usually but not necessarily tabular in nature"
    out = F._shorten(long)
    assert out.endswith("…") and len(out) <= 46 and not out[:-1].endswith(" ")
