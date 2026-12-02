import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from anki_eng_ipa.core.compact import compact_entries  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures" / "kaikki"


class FixtureSource:
    """Serves per-word kaikki JSONL files from tests/fixtures/kaikki."""

    name = "fixtures"

    def fetch(self, word):
        p = FIXTURES / f"{word}.jsonl"
        if not p.is_file():
            return None
        raws = [json.loads(line) for line in p.open(encoding="utf-8")]
        return [e for e in compact_entries(raws) if e["word"] == word]


@pytest.fixture
def fixture_source():
    return FixtureSource()


@pytest.fixture
def fixtures_dir():
    return FIXTURES
