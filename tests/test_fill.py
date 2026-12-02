import pytest

from anki_eng_ipa import fill
from anki_eng_ipa.config import Config, Profile


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    sleeps = []
    monkeypatch.setattr(fill, "_sleep", sleeps.append)
    return sleeps

PROFILE = Profile(name="t", note_type="English Vocab", source="Word", ipa_us="IPA_US", ipa_uk="IPA_UK",
                  audio_us="Audio_US", audio_uk="Audio_UK", syllables="Syllables", pos="POS",
                  definition="Definition", vietnamese="Tiếng Việt")
FIELDS = ["Word", "IPA_US", "IPA_UK", "Audio_US", "Audio_UK", "Syllables", "POS", "Definition",
          "Tiếng Việt", "Notes"]


def empty_note(word, **kw):
    d = {f: "" for f in FIELDS}
    d["Word"] = word
    d.update(kw)
    return d


class FakeHttp:
    def __init__(self, fail=False):
        self.urls = []
        self.fail = fail

    def __call__(self, url):
        self.urls.append(url)
        if self.fail:
            raise IOError("offline")
        return 200, b"ID3" + b"\0" * 200


def run(src, note, cfg=None, have=lambda f: False, http=None, overwrite=False):
    cfg = cfg or Config(profiles=[PROFILE], audio_source="wiktionary")
    needed = fill.needed_targets(note, PROFILE, overwrite, cfg)
    res = fill.prepare(fill.source_word(note, PROFILE), needed, cfg, [src], have, http or FakeHttp())
    written = {}

    def write(name, data):
        written[name] = data
        return name

    return res, fill.apply(note, PROFILE, res, write), written


def test_fill_record_all_fields(fixture_source):
    res, changes, written = run(fixture_source, empty_note("record"))
    assert "Notes" not in changes and "Word" not in changes
    assert "/ˈɹɛk.ɚd/" in changes["IPA_US"] and "/ɹɪˈkɔːd/" in changes["IPA_UK"]
    assert changes["Audio_US"] == ("[sound:eipa_en-us-record-noun.mp3]"
                                   "[sound:eipa_en-us-record-verb.mp3]")
    assert "Audio_UK" not in changes  # Wiktionary has no UK recording for "record"
    assert changes["POS"] == "noun, adjective, verb"
    assert "<ol>" in changes["Definition"]
    assert set(written) == {"eipa_en-us-record-noun.mp3", "eipa_en-us-record-verb.mp3"}


def test_existing_fields_kept_unless_overwrite(fixture_source):
    note = empty_note("water", IPA_US="my own", Notes="mine")
    _, changes, _ = run(fixture_source, note)
    assert "IPA_US" not in changes and "IPA_UK" in changes
    _, changes, _ = run(fixture_source, note, overwrite=True)
    assert changes["IPA_US"] == "/ˈwɔ.tɚ/"
    assert "Notes" not in changes


def test_html_source_field(fixture_source):
    _, changes, _ = run(fixture_source, empty_note("<b>Water</b>&nbsp;"))
    assert changes["IPA_UK"] == "/ˈwɔː.tə/"


def test_media_already_present_not_downloaded(fixture_source):
    http = FakeHttp()
    _, changes, written = run(fixture_source, empty_note("water"), have=lambda f: True, http=http)
    assert http.urls == [] and written == {}
    assert changes["Audio_US"] == "[sound:eipa_en-us-water.mp3]"


def test_audio_failure_is_reported_not_raised(fixture_source):
    res, changes, _ = run(fixture_source, empty_note("water"), http=FakeHttp(fail=True))
    assert res.errors and "IPA_US" in changes and "Audio_US" not in changes


def test_first_homograph_only(fixture_source):
    cfg = Config(profiles=[PROFILE], homograph_mode="first", audio_source="wiktionary")
    _, changes, _ = run(fixture_source, empty_note("record"), cfg=cfg)
    assert changes["IPA_US"] == "/ˈɹɛk.ɚd/"
    assert changes["Audio_US"] == "[sound:eipa_en-us-record-noun.mp3]"


def test_not_found(fixture_source):
    res, changes, _ = run(fixture_source, empty_note("xyzzyqq"))
    assert not res.found and changes == {}


def test_full_note_needs_nothing():
    note = {f: "x" for f in FIELDS}
    assert fill.needed_targets(note, PROFILE, overwrite=False) == []


def test_sound_only_field_counts_as_filled():
    note = empty_note("cat", Audio_US="[sound:a.mp3]")
    assert "audio_us" not in fill.needed_targets(note, PROFILE, overwrite=False)


def test_profile_matching():
    cfg = Config(profiles=[PROFILE])
    assert cfg.find_profile("English Vocab (IPA)", FIELDS) is PROFILE
    assert cfg.find_profile("Basic", ["Front", "Back"]) is None
    assert cfg.find_profile("english vocab", ["Front"]) is None  # source field missing


def test_config_roundtrip_ignores_unknown_keys():
    d = Config(profiles=[PROFILE]).to_dict()
    d["bogus"] = 1
    d["profiles"][0]["bogus"] = 2
    c = Config.from_dict(d)
    assert c.profiles[0] == PROFILE and c.to_dict()["max_glosses"] == 3


def test_default_config_json_loads():
    import json
    from conftest import ROOT

    c = Config.from_dict(json.loads((ROOT / "src/anki_eng_ipa/config.json").read_text()))
    assert c.profiles[0].ipa_uk == "IPA_UK" and c.online_lookup


def test_polite_get_retries_on_429(no_sleep):
    replies = iter([(429, b""), (503, b""), (200, b"ok")])
    status, body = fill.polite_get(lambda url: next(replies), "https://x/a.mp3")
    assert (status, body) == (200, b"ok")
    assert 2.0 in no_sleep and 4.0 in no_sleep  # exponential backoff


def test_polite_get_gives_up(no_sleep):
    calls = []

    def get(url):
        calls.append(url)
        return 429, b""

    assert fill.polite_get(get, "u")[0] == 429
    assert len(calls) == fill.RETRIES + 1


def test_polite_get_does_not_retry_404(no_sleep):
    calls = []
    fill.polite_get(lambda u: calls.append(u) or (404, b""), "u")
    assert len(calls) == 1


def test_polite_get_spaces_requests(monkeypatch, no_sleep):
    now = [100.0]
    monkeypatch.setattr(fill, "_clock", lambda: now[0])
    monkeypatch.setattr(fill, "_last_request", {})
    ok = lambda u: (200, b"")  # noqa: E731
    fill.polite_get(ok, "https://kaikki.org/a")
    fill.polite_get(ok, "https://upload.wikimedia.org/b")  # other host: no wait
    assert no_sleep == []
    fill.polite_get(ok, "https://kaikki.org/c")  # same host, same instant -> must wait
    assert no_sleep == [fill.MIN_INTERVAL]


# ------------------------------------------------------------- TTS audio

def test_tts_mode_writes_tags_without_network(fixture_source):
    http = FakeHttp()
    cfg = Config(profiles=[PROFILE])  # default audio_source is "tts"
    res, changes, written = run(fixture_source, empty_note("Record"), cfg=cfg, http=http)
    assert http.urls == [] and written == {}
    assert changes["Audio_US"] == "[anki:tts lang=en_US]record[/anki:tts]"
    assert changes["Audio_UK"] == "[anki:tts lang=en_GB]record[/anki:tts]"
    assert fill.download_keys(["audio_us", "ipa_us"], cfg) == []


def test_tts_preferred_voices(fixture_source):
    cfg = Config(profiles=[PROFILE], tts_voices_uk="Apple_Daniel, Apple_Kate")
    _, changes, _ = run(fixture_source, empty_note("water"), cfg=cfg)
    assert changes["Audio_UK"] == "[anki:tts lang=en_GB voices=Apple_Daniel,Apple_Kate]water[/anki:tts]"
    assert changes["Audio_US"] == "[anki:tts lang=en_US]water[/anki:tts]"


def test_recording_then_tts_fallback(fixture_source):
    # "record" has US recordings but no UK one on Wiktionary.
    cfg = Config(profiles=[PROFILE], audio_source="wiktionary_then_tts")
    _, changes, _ = run(fixture_source, empty_note("record"), cfg=cfg)
    assert changes["Audio_US"].startswith("[sound:eipa_en-us-record-noun.mp3]")
    assert changes["Audio_UK"] == "[anki:tts lang=en_GB]record[/anki:tts]"
    assert fill.download_keys(["audio_uk"], cfg) == ["audio_uk"]


def test_failed_download_falls_back_to_tts(fixture_source):
    cfg = Config(profiles=[PROFILE], audio_source="wiktionary_then_tts")
    _, changes, _ = run(fixture_source, empty_note("water"), cfg=cfg, http=FakeHttp(fail=True))
    assert changes["Audio_US"] == "[anki:tts lang=en_US]water[/anki:tts]"


def test_tts_tag_strips_brackets():
    cfg = Config(profiles=[PROFILE])
    assert fill.tts_tag("a[b]<c>", "audio_us", cfg) == "[anki:tts lang=en_US]abc[/anki:tts]"


# ------------------------------------------------------------ Vietnamese

def test_vietnamese_field_filled(fixture_source):
    _, changes, _ = run(fixture_source, empty_note("water"))
    vi = changes["Tiếng Việt"]
    assert vi.startswith('<span class="eipa-pos">n.</span> nước')
    assert "<br>" in vi and "tưới" in vi  # verb on its own line
    assert "(inorganic compound H₂O)" in vi


def test_vietnamese_can_be_turned_off(fixture_source):
    cfg = Config(profiles=[PROFILE], vietnamese_enabled=False)
    _, changes, _ = run(fixture_source, empty_note("water"), cfg=cfg)
    assert "Tiếng Việt" not in changes and "IPA_US" in changes
    assert "vietnamese" not in fill.needed_targets(empty_note("water"), PROFILE, False, cfg)


def test_vietnamese_single_pos_has_no_label_and_dedupes(fixture_source):
    _, changes, _ = run(fixture_source, empty_note("cat"))
    assert changes["Tiếng Việt"].startswith("mèo")
    assert changes["Tiếng Việt"].count("mèo") == 1
