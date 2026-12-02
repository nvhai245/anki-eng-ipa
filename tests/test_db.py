import subprocess
import sys

from anki_eng_ipa.core.lookup import lookup
from anki_eng_ipa.core.sources import KaikkiOnline, LocalDB, kaikki_url

from conftest import ROOT


def test_build_db_from_fixtures_roundtrip(tmp_path, fixtures_dir, fixture_source):
    out = tmp_path / "en.sqlite"
    subprocess.run([sys.executable, str(ROOT / "tools" / "build_db.py"), str(fixtures_dir), "-o", str(out)],
                   check=True, capture_output=True)
    db = LocalDB(out)
    assert int(db.meta()["words"]) >= 9
    from_db = lookup("record", [db])
    from_fx = lookup("record", [fixture_source])
    assert [g.us_ipa for g in from_db.groups] == [g.us_ipa for g in from_fx.groups]
    assert from_db.source == "local database"
    assert db.fetch("xyzzyqq") is None


def test_missing_db_is_unavailable(tmp_path):
    db = LocalDB(tmp_path / "nope.sqlite")
    assert not db.available() and db.fetch("record") is None


def test_kaikki_url():
    assert kaikki_url("record") == "https://kaikki.org/dictionary/English/meaning/r/re/record.jsonl"
    assert kaikki_url("New York").endswith("/N/Ne/New%20York.jsonl")
    assert kaikki_url("a").endswith("/a/a/a.jsonl")


def test_kaikki_online_parses_and_caches(fixtures_dir):
    calls = []

    def http_get(url):
        calls.append(url)
        if url.endswith("/record.jsonl"):
            return 200, (fixtures_dir / "record.jsonl").read_bytes()
        return 404, b""

    src = KaikkiOnline(http_get)
    assert lookup("record", [src]).groups[0].us_ipa[0] == "/ˈɹɛk.ɚd/"
    lookup("record", [src])
    assert len(calls) == 1
    assert src.fetch("xyzzyqq") == []
