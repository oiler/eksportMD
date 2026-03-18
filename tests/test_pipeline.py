# tests/test_pipeline.py
import sys
sys.path.insert(0, ".")
from convert import write_note, process_enex_file
from tests.conftest import SAMPLE_ENEX, ENEX_WITH_CODE
from pathlib import Path


def test_write_note_creates_md_file(tmp_path):
    note = {
        "title": "Test Note", "tags": ["a"], "created": "20230412T091500Z",
        "updated": "20230412T091500Z", "content": """<?xml version="1.0"?>
<!DOCTYPE en-note SYSTEM "http://xml.evernote.com/pub/enml2.dtd">
<en-note><div>Hello world</div></en-note>""",
        "resources": [],
    }
    notebook_dir = tmp_path / "notebook"
    notebook_dir.mkdir()
    result = write_note(note, notebook_dir, set())
    assert result["status"] == "converted"
    md_path = notebook_dir / "Test Note.md"
    assert md_path.exists()


def test_write_note_includes_frontmatter(tmp_path):
    note = {
        "title": "FM Note", "tags": ["x"], "created": "20230412T091500Z",
        "updated": "20230412T091500Z",
        "content": """<?xml version="1.0"?><!DOCTYPE en-note SYSTEM "http://xml.evernote.com/pub/enml2.dtd"><en-note><div>hi</div></en-note>""",
        "resources": [],
    }
    notebook_dir = tmp_path / "nb"
    notebook_dir.mkdir()
    write_note(note, notebook_dir, set())
    text = (notebook_dir / "FM Note.md").read_text()
    assert "---" in text
    assert 'title: "FM Note"' in text
    assert '- "x"' in text


def test_empty_note_is_skipped(tmp_path):
    note = {
        "title": "Empty", "tags": [], "created": "", "updated": "",
        "content": """<?xml version="1.0"?><!DOCTYPE en-note SYSTEM "http://xml.evernote.com/pub/enml2.dtd"><en-note></en-note>""",
        "resources": [],
    }
    notebook_dir = tmp_path / "nb"
    notebook_dir.mkdir()
    result = write_note(note, notebook_dir, set())
    assert result["status"] == "skipped"
    assert not (notebook_dir / "Empty.md").exists()


def test_process_enex_file_full_run(tmp_path):
    enex = tmp_path / "notebook.enex"
    enex.write_text(SAMPLE_ENEX)
    output = tmp_path / "vault"
    output.mkdir()
    stats = process_enex_file(enex, output, limit=None)
    assert stats["converted"] == 1
    assert (output / "notebook" / "Test Note.md").exists()


def test_write_note_error_produces_placeholder(tmp_path):
    from unittest.mock import patch
    # Monkeypatch convert_note to reliably raise, since BeautifulSoup is lenient
    # with invalid XML and may not raise on its own.
    note = {
        "title": "Bad Note", "tags": [], "created": "", "updated": "",
        "content": "NOT_VALID_XML",
        "resources": [],
    }
    notebook_dir = tmp_path / "nb"
    notebook_dir.mkdir()
    with patch("convert.convert_note", side_effect=ValueError("forced parse error")):
        result = write_note(note, notebook_dir, set())
    assert result["status"] == "error"
    md_path = notebook_dir / "Bad Note.md"
    assert md_path.exists()
    text = md_path.read_text()
    assert "conversion_error: true" in text
    assert "NOT_VALID_XML" in text


def test_write_note_writes_attachment(tmp_path):
    import base64
    raw = b"fake png bytes"
    b64 = base64.b64encode(raw).decode()
    import hashlib
    md5 = hashlib.md5(raw).hexdigest()
    note = {
        "title": "Attach Note", "tags": [], "created": "20230412T091500Z",
        "updated": "20230412T091500Z",
        "content": f"""<?xml version="1.0"?><!DOCTYPE en-note SYSTEM "http://xml.evernote.com/pub/enml2.dtd"><en-note><en-media type="image/png" hash="{md5}"/></en-note>""",
        "resources": [{"hash": md5, "mime": "image/png", "data": b64, "filename": "photo.png"}],
    }
    notebook_dir = tmp_path / "nb"
    notebook_dir.mkdir()
    result = write_note(note, notebook_dir, set())
    assert result["status"] == "converted"
    att_path = notebook_dir / "attachments" / "photo.png"
    assert att_path.exists()
    assert att_path.read_bytes() == raw


def test_process_enex_file_limit(tmp_path):
    # Build enex with 3 notes
    three_notes = SAMPLE_ENEX.replace(
        "</en-export>",
        "<note><title>Note 2</title><created>20230412T091500Z</created>"
        "<updated>20230412T091500Z</updated>"
        '<content><![CDATA[<?xml version="1.0"?><!DOCTYPE en-note SYSTEM "http://xml.evernote.com/pub/enml2.dtd"><en-note><div>text</div></en-note>]]></content></note>'
        "<note><title>Note 3</title><created>20230412T091500Z</created>"
        "<updated>20230412T091500Z</updated>"
        '<content><![CDATA[<?xml version="1.0"?><!DOCTYPE en-note SYSTEM "http://xml.evernote.com/pub/enml2.dtd"><en-note><div>text</div></en-note>]]></content></note>'
        "</en-export>"
    )
    enex = tmp_path / "nb.enex"
    enex.write_text(three_notes)
    output = tmp_path / "vault"
    output.mkdir()
    stats = process_enex_file(enex, output, limit=1)
    assert stats["converted"] == 1
