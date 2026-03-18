# tests/test_frontmatter.py
import sys
sys.path.insert(0, ".")
from convert import parse_enml_date, build_frontmatter


def test_parse_date_format():
    assert parse_enml_date("20230412T091500Z") == "2023-04-12T09:15:00Z"


def test_parse_date_empty_returns_empty():
    assert parse_enml_date("") == ""


def test_frontmatter_contains_title():
    note = {"title": "My Note", "tags": [], "created": "20230412T091500Z", "updated": "20230412T091500Z"}
    fm = build_frontmatter(note)
    assert 'title: "My Note"' in fm


def test_frontmatter_contains_tags():
    note = {"title": "X", "tags": ["a", "b"], "created": "20230412T091500Z", "updated": "20230412T091500Z"}
    fm = build_frontmatter(note)
    assert '- "a"' in fm
    assert '- "b"' in fm


def test_frontmatter_empty_tags_omitted():
    note = {"title": "X", "tags": [], "created": "20230412T091500Z", "updated": "20230412T091500Z"}
    fm = build_frontmatter(note)
    assert "tags:" not in fm


def test_frontmatter_iso_dates():
    note = {"title": "X", "tags": [], "created": "20230412T091500Z", "updated": "20240103T142200Z"}
    fm = build_frontmatter(note)
    assert "2023-04-12T09:15:00Z" in fm
    assert "2024-01-03T14:22:00Z" in fm


def test_frontmatter_wrapped_in_delimiters():
    note = {"title": "X", "tags": [], "created": "", "updated": ""}
    fm = build_frontmatter(note)
    assert fm.startswith("---\n")
    assert fm.endswith("---\n")
