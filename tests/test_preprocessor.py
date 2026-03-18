# tests/test_preprocessor.py
import sys
sys.path.insert(0, ".")
from convert import preprocess_enml

CODE_ENML = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE en-note SYSTEM "http://xml.evernote.com/pub/enml2.dtd">
<en-note>
  <div style="font-family: monospace; font-size: 13px;">print("hello")</div>
  <div>Normal text</div>
</en-note>"""

CODE_CLASS_ENML = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE en-note SYSTEM "http://xml.evernote.com/pub/enml2.dtd">
<en-note>
  <div class="en-codeblock">print("hello")</div>
</en-note>"""

TODO_ENML = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE en-note SYSTEM "http://xml.evernote.com/pub/enml2.dtd">
<en-note>
  <en-todo checked="false"/>Buy milk
  <en-todo checked="true"/>Done task
</en-note>"""

MEDIA_ENML = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE en-note SYSTEM "http://xml.evernote.com/pub/enml2.dtd">
<en-note>
  <en-media type="image/png" hash="abc123"/>
</en-note>"""


def test_monospace_div_becomes_pre_code():
    soup, _ = preprocess_enml(CODE_ENML, [])
    assert soup.find("pre") is not None
    assert soup.find("code") is not None


def test_en_codeblock_class_becomes_pre_code():
    soup, _ = preprocess_enml(CODE_CLASS_ENML, [])
    assert soup.find("pre") is not None


def test_unchecked_todo_becomes_markdown():
    soup, _ = preprocess_enml(TODO_ENML, [])
    text = soup.get_text()
    assert "- [ ]" in text


def test_checked_todo_becomes_markdown():
    soup, _ = preprocess_enml(TODO_ENML, [])
    text = soup.get_text()
    assert "- [x]" in text


def test_en_media_replaced_with_obsidian_ref():
    resources = [{"hash": "abc123", "mime": "image/png", "data": "", "filename": "photo.png"}]
    soup, attachment_map = preprocess_enml(MEDIA_ENML, resources)
    text = soup.get_text()
    assert "![[photo.png]]" in text
    assert "abc123" in attachment_map


def test_en_media_non_image_uses_wiki_link():
    pdf_enml = MEDIA_ENML.replace("image/png", "application/pdf").replace('hash="abc123"', 'hash="def456"')
    resources = [{"hash": "def456", "mime": "application/pdf", "data": "", "filename": "doc.pdf"}]
    soup, _ = preprocess_enml(pdf_enml, resources)
    text = soup.get_text()
    assert "[[doc.pdf]]" in text
    assert "![[" not in text


def test_en_media_fallback_filename():
    resources = [{"hash": "abc123", "mime": "image/png", "data": "", "filename": ""}]
    soup, attachment_map = preprocess_enml(MEDIA_ENML, resources)
    text = soup.get_text()
    assert "![[attachment-abc123.png]]" in text
    assert attachment_map["abc123"]["filename"] == "attachment-abc123.png"
