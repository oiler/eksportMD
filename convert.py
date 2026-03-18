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
import hashlib
import itertools
import re
import shutil
from datetime import datetime
from pathlib import Path

from bs4 import BeautifulSoup
from lxml import etree
import markdownify


MIME_TO_EXT = {
    "image/png": "png", "image/jpeg": "jpg", "image/gif": "gif",
    "image/webp": "webp", "application/pdf": "pdf",
    "application/octet-stream": "bin",
}
IMAGE_MIMES = {"image/png", "image/jpeg", "image/gif", "image/webp", "image/svg+xml"}


def parse_enex(path: Path):
    """Yield note dicts from a .enex file."""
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


def sanitize_filename(title: str, used: set[str]) -> str:
    """Return a filesystem-safe, collision-free filename (without .md extension).

    Caller is responsible for adding the returned name to `used` after each call.
    """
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


def parse_enml_date(date_str: str) -> str:
    """Convert ENML date (YYYYMMDDTHHmmssZ) to ISO 8601 string."""
    if not date_str:
        return ""
    try:
        dt = datetime.strptime(date_str, "%Y%m%dT%H%M%SZ")
        return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return date_str  # return raw if unparseable


def build_frontmatter(note: dict) -> str:
    """Return a YAML frontmatter block string for a note dict."""
    def yaml_quote(s: str) -> str:
        """Quote a YAML string value to handle colons, special chars, etc."""
        return '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'

    lines = ["---"]
    lines.append(f"title: {yaml_quote(note['title'])}")
    if note.get("tags"):
        lines.append("tags:")
        for tag in note["tags"]:
            lines.append(f"  - {yaml_quote(tag)}")
    if note.get("created"):
        lines.append(f"created: {parse_enml_date(note['created'])}")
    if note.get("updated"):
        lines.append(f"updated: {parse_enml_date(note['updated'])}")
    if note.get("conversion_error"):
        lines.append("conversion_error: true")
    lines.append("---")
    return "\n".join(lines) + "\n"


def preprocess_enml(content: str, resources: list[dict]) -> tuple[BeautifulSoup, dict]:
    """
    Normalize ENML for markdownify. Returns (soup, attachment_map).
    attachment_map: {hash: {'filename': str, 'data': bytes, 'mime': str}}
    """
    soup = BeautifulSoup(content, "lxml-xml")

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
            attachment_map[hash_val] = {"filename": filename, "data": binary, "mime": resource["mime"]}
            media.replace_with(ref)
        else:
            media.decompose()

    return soup, attachment_map


def convert_note(note: dict) -> tuple[str, dict]:
    """
    Run the full conversion pipeline for one note.
    Returns (markdown_body, attachment_map).
    """
    soup, attachment_map = preprocess_enml(note["content"], note.get("resources", []))

    # Scope to en-note body if present
    en_note = soup.find("en-note")
    target = en_note if en_note else soup

    md = markdownify.markdownify(str(target), heading_style="ATX")
    return md.strip(), attachment_map


def write_note(note: dict, notebook_dir: Path, used_names: set[str]) -> dict:
    """
    Write one note to disk. Returns a stats dict with keys:
    'status': 'converted' | 'skipped' | 'error'
    'title': str
    'error': str (only if status == 'error')
    """
    title = note.get("title", "Untitled")
    try:
        md_body, attachment_map = convert_note(note)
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

    # Check for empty note (outside try/except — not a conversion error)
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


def process_enex_file(enex_path: Path, output_dir: Path, limit: int | None) -> dict:
    """Process one .enex file. Returns stats dict."""
    notebook_name = enex_path.stem
    notebook_dir = output_dir / notebook_name
    notebook_dir.mkdir(parents=True, exist_ok=True)

    stats = {"converted": 0, "skipped": 0, "errors": []}
    used_names: set[str] = set()

    notes = parse_enex(enex_path)
    if limit is not None:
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


def main():
    parser = argparse.ArgumentParser(description="Convert Evernote .enex to Obsidian vault")
    parser.add_argument("--input", required=True, type=Path, help="Directory of .enex files")
    parser.add_argument("--output", required=True, type=Path, help="Output vault directory")
    parser.add_argument("--limit", type=int, default=None, help="Max notes per .enex file (for testing)")
    args = parser.parse_args()

    if not args.input.is_dir():
        print(f"Error: input directory not found: {args.input}")
        return

    if args.output.exists():
        print(f"Output directory exists and will be overwritten: {args.output}")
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
