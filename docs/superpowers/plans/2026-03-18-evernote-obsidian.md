# Evernote → Obsidian Migration Tool Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a single Python script (`convert.py`) that converts Evernote `.enex` export files into a structured Obsidian markdown vault.

**Architecture:** One `.enex` file = one notebook folder; one note element = one `.md` file. The script parses `.enex` XML with `lxml`, pre-processes ENML with BeautifulSoup, converts to Markdown with `markdownify`, and prepends YAML frontmatter. Stage 2 (pre-process) is the designed extension point for custom mapping logic.

**Tech Stack:** Python 3.11+, `uv` (inline deps via PEP 723), `lxml`, `beautifulsoup4`, `markdownify`, `pytest`

---

## File Map

| File | Responsibility |
|------|----------------|
| `convert.py` | Single script: all conversion logic + CLI entry point |
| `tests/conftest.py` | Shared pytest fixtures (sample ENEX strings, tmp dirs) |
| `tests/fixtures/sample.enex` | Minimal real-ish `.enex` file for integration tests |
| `tests/test_sanitize.py` | Tests for `sanitize_filename()` |
| `tests/test_parser.py` | Tests for `parse_enex()` |
| `tests/test_preprocessor.py` | Tests for `preprocess_enml()` |
| `tests/test_frontmatter.py` | Tests for `parse_enml_date()` and `build_frontmatter()` |
| `tests/test_pipeline.py` | End-to-end integration tests |

---

## Task 1: Project scaffold + uv inline dependencies

**Files:**
- Create: `convert.py`
- Create: `tests/conftest.py`
- Create: `tests/fixtures/sample.enex`

- [ ] **Step 1: Create `convert.py` with uv inline dep header and stub functions**

```python
# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "beautifulsoup4",
#   "markdownify",
#   "lxml",
# ]
# ///

"""Evernote .enex → Obsidian vault converter."""

import argparse
import base64
import re
import shutil
from datetime import datetime
from pathlib import Path

from bs4 import BeautifulSoup
from lxml import etree
import markdownify


def parse_enex(path: Path):
    """Yield note dicts from a .enex file."""
    raise NotImplementedError


def sanitize_filename(title: str, used: set[str]) -> str:
    """Return a filesystem-safe, collision-free filename (without .md extension)."""
    raise NotImplementedError


def parse_enml_date(date_str: str) -> str:
    """Convert ENML date (YYYYMMDDTHHmmssZ) to ISO 8601 string."""
    raise NotImplementedError


def build_frontmatter(note: dict) -> str:
    """Return a YAML frontmatter block string for a note dict."""
    raise NotImplementedError


def preprocess_enml(content: str, resources: list[dict]) -> tuple[BeautifulSoup, dict]:
    """
    Normalize ENML for markdownify. Returns (soup, attachment_map).
    attachment_map: {hash: {'filename': str, 'data': bytes, 'mime': str}}
    """
    raise NotImplementedError


def convert_note(note: dict) -> tuple[str, dict]:
    """
    Run the full conversion pipeline for one note.
    Returns (markdown_body, attachment_map).
    """
    raise NotImplementedError


def write_note(note: dict, notebook_dir: Path, used_names: set[str]) -> dict:
    """
    Write one note to disk. Returns a stats dict with keys:
    'status': 'converted' | 'skipped' | 'error'
    'title': str
    'error': str (only if status == 'error')
    """
    raise NotImplementedError


def process_enex_file(enex_path: Path, output_dir: Path, limit: int | None) -> dict:
    """Process one .enex file. Returns stats dict."""
    raise NotImplementedError


def main():
    parser = argparse.ArgumentParser(description="Convert Evernote .enex to Obsidian vault")
    parser.add_argument("--input", required=True, type=Path, help="Directory of .enex files")
    parser.add_argument("--output", required=True, type=Path, help="Output vault directory")
    parser.add_argument("--limit", type=int, default=None, help="Max notes per .enex file (for testing)")
    args = parser.parse_args()

    if args.output.exists():
        shutil.rmtree(args.output)
    args.output.mkdir(parents=True)

    enex_files = list(args.input.glob("*.enex"))
    if not enex_files:
        print(f"No .enex files found in {args.input}")
        return

    for enex_path in sorted(enex_files):
        stats = process_enex_file(enex_path, args.output, args.limit)
        print(f"\n{enex_path.name}:")
        print(f"  Converted: {stats['converted']}")
        print(f"  Skipped (empty): {stats['skipped']}")
        if stats['errors']:
            print(f"  Errors ({len(stats['errors'])}):")
            for title, msg in stats['errors']:
                print(f"    - {title}: {msg}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Create `tests/conftest.py` with shared fixtures**

```python
import pytest
from pathlib import Path


SAMPLE_ENEX = """\
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE en-export SYSTEM "http://xml.evernote.com/pub/evernote-export4.dtd">
<en-export export-date="20240101T000000Z" application="Evernote" version="10.0">
  <note>
    <title>Test Note</title>
    <created>20230412T091500Z</created>
    <updated>20240103T142200Z</updated>
    <tag>project</tag>
    <tag>ideas</tag>
    <content><![CDATA[<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE en-note SYSTEM "http://xml.evernote.com/pub/enml2.dtd">
<en-note><div><b>Hello</b> world</div></en-note>]]></content>
  </note>
</en-export>
"""

ENEX_WITH_CODE = """\
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE en-export SYSTEM "http://xml.evernote.com/pub/evernote-export4.dtd">
<en-export>
  <note>
    <title>Code Note</title>
    <created>20230412T091500Z</created>
    <updated>20230412T091500Z</updated>
    <content><![CDATA[<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE en-note SYSTEM "http://xml.evernote.com/pub/enml2.dtd">
<en-note>
  <div style="font-family: monospace;">print("hello")</div>
  <div>Normal text</div>
</en-note>]]></content>
  </note>
</en-export>
"""


@pytest.fixture
def sample_enex(tmp_path):
    f = tmp_path / "test-notebook.enex"
    f.write_text(SAMPLE_ENEX)
    return f


@pytest.fixture
def output_dir(tmp_path):
    d = tmp_path / "vault"
    d.mkdir()
    return d
```

- [ ] **Step 3: Create `tests/fixtures/sample.enex`** — copy the `SAMPLE_ENEX` string from conftest into a real file for manual inspection

```bash
mkdir -p tests/fixtures
# Write sample.enex with the SAMPLE_ENEX content from conftest.py
```

- [ ] **Step 4: Verify `uv run convert.py --help` works**

```bash
uv run convert.py --help
```

Expected: argparse help text with `--input`, `--output`, `--limit` flags shown.

- [ ] **Step 5: Commit**

```bash
git init
git add convert.py tests/
git commit -m "feat: scaffold convert.py with CLI and stub functions"
```

---

## Task 2: Filename sanitization

**Files:**
- Modify: `convert.py` — implement `sanitize_filename()`
- Create: `tests/test_sanitize.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_sanitize.py
import sys
sys.path.insert(0, ".")
from convert import sanitize_filename


def test_clean_title_unchanged():
    assert sanitize_filename("My Note", set()) == "My Note"


def test_invalid_chars_replaced():
    assert sanitize_filename('Note: "hello" / world', set()) == "Note- -hello- - world"


def test_consecutive_dashes_collapsed():
    assert sanitize_filename("???", set()) == "Untitled"


def test_leading_trailing_stripped():
    assert sanitize_filename("-Note-", set()) == "Note"


def test_empty_result_falls_back_to_untitled():
    assert sanitize_filename("???", set()) == "Untitled"


def test_truncated_to_200_chars():
    long = "A" * 300
    result = sanitize_filename(long, set())
    assert len(result) == 200


def test_collision_appends_suffix():
    used = {"My Note"}
    assert sanitize_filename("My Note", used) == "My Note-2"


def test_collision_increments():
    used = {"My Note", "My Note-2"}
    assert sanitize_filename("My Note", used) == "My Note-3"


def test_null_bytes_replaced():
    assert sanitize_filename("Note\x00title", set()) == "Note-title"
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_sanitize.py -v
```

Expected: All fail with `NotImplementedError`.

- [ ] **Step 3: Implement `sanitize_filename()`**

```python
def sanitize_filename(title: str, used: set[str]) -> str:
    INVALID = r'[\\/:*?"<>|\x00]'
    name = re.sub(INVALID, "-", title)
    name = re.sub(r"-+", "-", name)          # collapse consecutive dashes
    name = name.strip("- ")                   # strip leading/trailing
    name = name[:200]                         # truncate
    if not name:
        name = "Untitled"

    if name not in used:
        return name

    counter = 2
    while f"{name}-{counter}" in used:
        counter += 1
    return f"{name}-{counter}"
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/test_sanitize.py -v
```

Expected: All pass.

- [ ] **Step 5: Commit**

```bash
git add convert.py tests/test_sanitize.py
git commit -m "feat: implement sanitize_filename with collision handling"
```

---

## Task 3: ENEX parser

**Files:**
- Modify: `convert.py` — implement `parse_enex()`
- Create: `tests/test_parser.py`

- [ ] **Step 1: Write the failing tests**

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_parser.py -v
```

Expected: All fail with `NotImplementedError`.

- [ ] **Step 3: Implement `parse_enex()`**

Add `import hashlib` at the top of `convert.py`.

The `<en-media hash="...">` attribute contains the MD5 hex digest of the resource's raw binary data. There is no XML element that stores this hash — you must compute it yourself by decoding the base64 `<data>` field and hashing the result.

```python
def parse_enex(path: Path):
    """Yield note dicts from a .enex file."""
    import hashlib
    tree = etree.parse(str(path))
    root = tree.getroot()

    for note_el in root.findall("note"):
        def text(tag, default=""):
            el = note_el.find(tag)
            return el.text or default if el is not None else default

        tags = [t.text for t in note_el.findall("tag") if t.text]
        content = text("content")

        resources = []
        for res in note_el.findall("resource"):
            data_el = res.find("data")
            mime_el = res.find("mime")
            filename_el = res.find(".//resource-attributes/file-name")
            raw_b64 = data_el.text.strip() if data_el is not None and data_el.text else ""
            # Compute MD5 of decoded binary to match <en-media hash="...">
            binary = base64.b64decode(raw_b64) if raw_b64 else b""
            md5_hash = hashlib.md5(binary).hexdigest() if binary else ""
            resources.append({
                "data": raw_b64,
                "mime": mime_el.text if mime_el is not None else "application/octet-stream",
                "hash": md5_hash,
                "filename": filename_el.text if filename_el is not None else "",
            })

        yield {
            "title": text("title", "Untitled"),
            "created": text("created"),
            "updated": text("updated"),
            "tags": tags,
            "content": content,
            "resources": resources,
        }
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/test_parser.py -v
```

Expected: All pass.

- [ ] **Step 5: Commit**

```bash
git add convert.py tests/test_parser.py
git commit -m "feat: implement parse_enex to extract note dicts from .enex files"
```

---

## Task 4: Date parsing + frontmatter builder

**Files:**
- Modify: `convert.py` — implement `parse_enml_date()` and `build_frontmatter()`
- Create: `tests/test_frontmatter.py`

- [ ] **Step 1: Write the failing tests**

```python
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
    assert "title: My Note" in fm


def test_frontmatter_contains_tags():
    note = {"title": "X", "tags": ["a", "b"], "created": "20230412T091500Z", "updated": "20230412T091500Z"}
    fm = build_frontmatter(note)
    assert "- a" in fm
    assert "- b" in fm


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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_frontmatter.py -v
```

Expected: All fail with `NotImplementedError`.

- [ ] **Step 3: Implement `parse_enml_date()` and `build_frontmatter()`**

```python
def parse_enml_date(date_str: str) -> str:
    if not date_str:
        return ""
    try:
        dt = datetime.strptime(date_str, "%Y%m%dT%H%M%SZ")
        return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return date_str  # return raw if unparseable


def build_frontmatter(note: dict) -> str:
    lines = ["---"]
    lines.append(f"title: {note['title']}")
    if note.get("tags"):
        lines.append("tags:")
        for tag in note["tags"]:
            lines.append(f"  - {tag}")
    if note.get("created"):
        lines.append(f"created: {parse_enml_date(note['created'])}")
    if note.get("updated"):
        lines.append(f"updated: {parse_enml_date(note['updated'])}")
    if note.get("conversion_error"):
        lines.append("conversion_error: true")
    lines.append("---")
    return "\n".join(lines) + "\n"
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/test_frontmatter.py -v
```

Expected: All pass.

- [ ] **Step 5: Commit**

```bash
git add convert.py tests/test_frontmatter.py
git commit -m "feat: implement date parsing and frontmatter builder"
```

---

## Task 5: ENML pre-processor

**Files:**
- Modify: `convert.py` — implement `preprocess_enml()`
- Create: `tests/test_preprocessor.py`

**Note:** `preprocess_enml()` takes the raw ENML content string and the note's `resources` list. It returns a tuple of `(soup, attachment_map)` where `soup` is the pre-processed BeautifulSoup object ready for `markdownify`, and `attachment_map` is `{original_hash: {'filename': str, 'data': bytes, 'mime': str}}`.

- [ ] **Step 1: Write the failing tests**

```python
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
    pdf_enml = MEDIA_ENML.replace("image/png", "application/pdf").replace("hash=\"abc123\"", "hash=\"def456\"")
    resources = [{"hash": "def456", "mime": "application/pdf", "data": "", "filename": "doc.pdf"}]
    soup, _ = preprocess_enml(pdf_enml, resources)
    text = soup.get_text()
    assert "[[doc.pdf]]" in text
    assert "![[" not in text
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_preprocessor.py -v
```

Expected: All fail with `NotImplementedError`.

- [ ] **Step 3: Implement `preprocess_enml()`**

```python
MIME_TO_EXT = {
    "image/png": "png", "image/jpeg": "jpg", "image/gif": "gif",
    "image/webp": "webp", "application/pdf": "pdf",
    "application/octet-stream": "bin",
}
IMAGE_MIMES = {"image/png", "image/jpeg", "image/gif", "image/webp", "image/svg+xml"}


def preprocess_enml(content: str, resources: list[dict]) -> tuple[BeautifulSoup, dict]:
    soup = BeautifulSoup(content, "lxml")

    # Build resource lookup by hash
    resource_map = {r["hash"]: r for r in resources if r.get("hash")}
    attachment_map = {}

    # Code blocks: monospace style or en-codeblock class
    for div in soup.find_all("div"):
        style = div.get("style", "")
        classes = div.get("class", [])
        is_code = "monospace" in style or "en-codeblock" in classes
        if is_code:
            pre = soup.new_tag("pre")
            code = soup.new_tag("code")
            code.string = div.get_text()
            pre.append(code)
            div.replace_with(pre)

    # Checkboxes
    for todo in soup.find_all("en-todo"):
        checked = todo.get("checked", "false").lower() == "true"
        marker = "- [x] " if checked else "- [ ] "
        todo.replace_with(marker)

    # Media → Obsidian references
    for media in soup.find_all("en-media"):
        hash_val = media.get("hash", "")
        mime = media.get("type", "application/octet-stream")
        resource = resource_map.get(hash_val)

        if resource:
            filename = resource.get("filename") or ""
            if not filename:
                ext = MIME_TO_EXT.get(mime, "bin")
                filename = f"attachment-{hash_val}.{ext}"
            is_image = mime in IMAGE_MIMES
            ref = f"![[{filename}]]" if is_image else f"[[{filename}]]"
            # Decode attachment data
            raw_data = resource.get("data", "")
            binary = base64.b64decode(raw_data) if raw_data else b""
            attachment_map[hash_val] = {"filename": filename, "data": binary, "mime": mime}
            media.replace_with(ref)
        else:
            media.decompose()

    return soup, attachment_map
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/test_preprocessor.py -v
```

Expected: All pass.

- [ ] **Step 5: Commit**

```bash
git add convert.py tests/test_preprocessor.py
git commit -m "feat: implement ENML pre-processor (code blocks, todos, media, attachments)"
```

---

## Task 6: Note converter + writer + error handling

**Files:**
- Modify: `convert.py` — implement `convert_note()` and `write_note()`
- Create: `tests/test_pipeline.py`

- [ ] **Step 1: Write the failing tests**

```python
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
    assert "title: FM Note" in text
    assert "- x" in text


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


def test_process_enex_file_limit(tmp_path):
    # Build enex with 3 notes
    three_notes = SAMPLE_ENEX.replace(
        "</en-export>",
        "<note><title>Note 2</title><created>20230412T091500Z</created>"
        "<updated>20230412T091500Z</updated>"
        "<content><![CDATA[<?xml version=\"1.0\"?><!DOCTYPE en-note SYSTEM \"http://xml.evernote.com/pub/enml2.dtd\"><en-note><div>text</div></en-note>]]></content></note>"
        "<note><title>Note 3</title><created>20230412T091500Z</created>"
        "<updated>20230412T091500Z</updated>"
        "<content><![CDATA[<?xml version=\"1.0\"?><!DOCTYPE en-note SYSTEM \"http://xml.evernote.com/pub/enml2.dtd\"><en-note><div>text</div></en-note>]]></content></note>"
        "</en-export>"
    )
    enex = tmp_path / "nb.enex"
    enex.write_text(three_notes)
    output = tmp_path / "vault"
    output.mkdir()
    stats = process_enex_file(enex, output, limit=1)
    assert stats["converted"] == 1
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_pipeline.py -v
```

Expected: All fail with `NotImplementedError`.

- [ ] **Step 3: Implement `convert_note()`**

```python
def convert_note(note: dict) -> tuple[str, dict]:
    """Run full pipeline. Returns (markdown_body, attachment_map)."""
    soup, attachment_map = preprocess_enml(note["content"], note.get("resources", []))

    # Scope to en-note body if present
    en_note = soup.find("en-note")
    target = en_note if en_note else soup

    md = markdownify.markdownify(str(target), heading_style="ATX")
    return md.strip(), attachment_map
```

- [ ] **Step 4: Implement `write_note()`**

```python
def write_note(note: dict, notebook_dir: Path, used_names: set[str]) -> dict:
    title = note.get("title", "Untitled")
    try:
        md_body, attachment_map = convert_note(note)

        # Check for empty note
        if not md_body.strip():
            return {"status": "skipped", "title": title}

        filename = sanitize_filename(title, used_names)
        used_names.add(filename)

        frontmatter = build_frontmatter(note)
        full_content = frontmatter + "\n" + md_body + "\n"

        md_path = notebook_dir / f"{filename}.md"
        md_path.write_text(full_content, encoding="utf-8")

        # Write attachments
        if attachment_map:
            att_dir = notebook_dir / "attachments"
            att_dir.mkdir(exist_ok=True)
            for att in attachment_map.values():
                (att_dir / att["filename"]).write_bytes(att["data"])

        return {"status": "converted", "title": title}

    except Exception as e:
        # Write error placeholder
        filename = sanitize_filename(title, used_names)
        used_names.add(filename)
        error_note = {**note, "conversion_error": True}
        frontmatter = build_frontmatter(error_note)
        raw_content = note.get("content", "")
        placeholder = (
            frontmatter
            + f"\n**Conversion error:** {e}\n\n"
            + "```xml\n" + raw_content + "\n```\n"
        )
        (notebook_dir / f"{filename}.md").write_text(placeholder, encoding="utf-8")
        return {"status": "error", "title": title, "error": str(e)}
```

- [ ] **Step 5: Implement `process_enex_file()`**

```python
def process_enex_file(enex_path: Path, output_dir: Path, limit: int | None) -> dict:
    notebook_name = enex_path.stem
    notebook_dir = output_dir / notebook_name
    notebook_dir.mkdir(parents=True, exist_ok=True)

    stats = {"converted": 0, "skipped": 0, "errors": []}
    used_names: set[str] = set()

    notes = parse_enex(enex_path)
    if limit is not None:
        import itertools
        notes = itertools.islice(notes, limit)

    for note in notes:
        result = write_note(note, notebook_dir, used_names)
        if result["status"] == "converted":
            stats["converted"] += 1
        elif result["status"] == "skipped":
            stats["skipped"] += 1
        else:
            stats["errors"].append((result["title"], result.get("error", "")))

    return stats
```

- [ ] **Step 6: Run all tests**

```bash
uv run pytest -v
```

Expected: All tests pass.

- [ ] **Step 7: Commit**

```bash
git add convert.py tests/test_pipeline.py
git commit -m "feat: implement convert_note, write_note, and process_enex_file"
```

---

## Task 7: Smoke test with a real .enex file

This task is manual — run the tool on real data and inspect the output.

- [ ] **Step 1: Place your `.enex` files in `enex/`**

```bash
mkdir -p enex
# Copy your real .enex files into enex/
```

- [ ] **Step 2: Run with --limit 3 on one notebook**

```bash
uv run convert.py --input ./enex --output ./vault --limit 3
```

Expected: 3 notes written, summary printed, no crashes.

- [ ] **Step 3: Open `vault/` in Obsidian and inspect**

- Check frontmatter renders correctly in Obsidian's reading view
- Check code blocks render as fenced blocks
- Check tags appear in Obsidian tag pane
- Note any formatting issues to address in custom pre-processing logic

- [ ] **Step 4: If adjustments needed, modify `preprocess_enml()` in `convert.py` and re-run**

The pre-processor is the designed extension point. Common tunings:
- Add more monospace font families to the code-block detection heuristic
- Handle `<br>` tags that render as extra blank lines
- Handle Evernote-specific `<div>` wrapping that creates excess newlines in `markdownify`

- [ ] **Step 5: Run full migration once satisfied**

```bash
uv run convert.py --input ./enex --output ./vault
```

- [ ] **Step 6: Commit final state**

```bash
git add convert.py
git commit -m "feat: tuned ENML pre-processor based on real .enex inspection"
```
