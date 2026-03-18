# tests/test_parser.py
import sys, pytest
sys.path.insert(0, ".")
from convert import parse_enex
from tests.conftest import SAMPLE_ENEX
from pathlib import Path


def test_yields_one_note(tmp_path):
    f = tmp_path / "nb.enex"
    f.write_text(SAMPLE_ENEX)
    notes = list(parse_enex(f))
    assert len(notes) == 1


def test_note_title(tmp_path):
    f = tmp_path / "nb.enex"
    f.write_text(SAMPLE_ENEX)
    note = list(parse_enex(f))[0]
    assert note["title"] == "Test Note"


def test_note_tags(tmp_path):
    f = tmp_path / "nb.enex"
    f.write_text(SAMPLE_ENEX)
    note = list(parse_enex(f))[0]
    assert note["tags"] == ["project", "ideas"]


def test_note_created(tmp_path):
    f = tmp_path / "nb.enex"
    f.write_text(SAMPLE_ENEX)
    note = list(parse_enex(f))[0]
    assert note["created"] == "20230412T091500Z"


def test_note_content_is_string(tmp_path):
    f = tmp_path / "nb.enex"
    f.write_text(SAMPLE_ENEX)
    note = list(parse_enex(f))[0]
    assert isinstance(note["content"], str)
    assert "en-note" in note["content"]


def test_note_resources_default_empty(tmp_path):
    f = tmp_path / "nb.enex"
    f.write_text(SAMPLE_ENEX)
    note = list(parse_enex(f))[0]
    assert note["resources"] == []
