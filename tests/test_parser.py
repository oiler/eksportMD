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


def test_note_resource_hash_mime_filename(tmp_path):
    import base64, hashlib
    raw_data = b"fake image bytes"
    b64_data = base64.b64encode(raw_data).decode()
    expected_hash = hashlib.md5(raw_data).hexdigest()

    enex_with_resource = f"""\
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE en-export SYSTEM "http://xml.evernote.com/pub/evernote-export4.dtd">
<en-export>
  <note>
    <title>Resource Note</title>
    <created>20230412T091500Z</created>
    <updated>20230412T091500Z</updated>
    <content><![CDATA[<?xml version="1.0"?>
<!DOCTYPE en-note SYSTEM "http://xml.evernote.com/pub/enml2.dtd">
<en-note><en-media type="image/png" hash="{expected_hash}"/></en-note>]]></content>
    <resource>
      <data>{b64_data}</data>
      <mime>image/png</mime>
      <resource-attributes>
        <file-name>photo.png</file-name>
      </resource-attributes>
    </resource>
  </note>
</en-export>
"""
    f = tmp_path / "nb.enex"
    f.write_text(enex_with_resource)
    note = list(parse_enex(f))[0]
    assert len(note["resources"]) == 1
    res = note["resources"][0]
    assert res["hash"] == expected_hash
    assert res["mime"] == "image/png"
    assert res["filename"] == "photo.png"
