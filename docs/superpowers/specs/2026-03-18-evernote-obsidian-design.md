# Evernote → Obsidian Migration Tool

**Date:** 2026-03-18
**Status:** Approved

## Overview

A one-time migration script that converts exported Evernote `.enex` files into a structured Obsidian vault. Written in Python, run via `uv run` with inline dependencies — no installation required.

## Goals

- Preserve text formatting with high fidelity
- Preserve metadata: tags, creation and modified dates
- Handle code blocks correctly (Evernote's non-standard markup)
- Support incremental testing via `--limit N` before a full run

## Non-Goals

- Incremental/synced migration (one-time only)
- GUI or interactive interface

## Input / Output Structure

**Input:** A directory of `.enex` files, one per Evernote notebook.

**Output:** An Obsidian vault directory where each `.enex` file becomes a subfolder, and each note inside becomes a `.md` file.

```
enex/
  work-notes.enex
  personal.enex

vault/
  work-notes/
    My First Note.md
    Another Note.md
  personal/
    Ideas.md
```

## CLI

```bash
uv run convert.py --input ./enex --output ./vault
uv run convert.py --input ./enex --output ./vault --limit 5
```

| Flag | Description |
|------|-------------|
| `--input` | Directory containing `.enex` files |
| `--output` | Target directory for the Obsidian vault |
| `--limit N` | Pull only the first N notes per `.enex` file (in document order), applied independently to each file. N counts notes pulled, not notes successfully converted — empty and errored notes count toward the limit. |

The output directory is deleted and fully recreated at the start of each run. Re-running is safe — no orphaned files are left behind.

## Conversion Pipeline

Each note passes through these stages:

1. **Parse** — Use `lxml.etree` to parse the `.enex` file and iterate `<note>` elements. The `<content>` field contains ENML in a CDATA block, which `lxml` unwraps automatically — do not add redundant stripping. Extract per-note fields: `title`, `created`, `updated`, `tags`, `content` (ENML), and any `<resource>` elements (attachments). Pass the content string to BeautifulSoup using `lxml` as its parser backend: `BeautifulSoup(content, "lxml")`.
2. **Pre-process ENML** — Use BeautifulSoup to normalize Evernote-specific markup:
   - Code blocks: detect `<div>` elements whose `style` contains a monospace font family or whose `class` contains `en-codeblock` (a class convention, not a real ENML tag) → convert to `<pre><code>` elements. This heuristic may need tuning per export. `markdownify` will render these as triple-backtick fenced blocks with no language hint (Evernote does not store language metadata); no custom `markdownify` options or subclass are needed for this.
   - `<en-todo>` checkboxes: the `checked` attribute equals `"true"` for checked and `"false"` (or is absent) for unchecked → replace with `- [x]` and `- [ ]` respectively
   - `<en-media>` tags: replace inline with their Obsidian reference strings (`![[filename]]` for images, `[[filename]]` for other types) at this stage, before `markdownify` runs. The actual binary file writes happen in stage 5.
   - Strip Evernote namespace artifacts
3. **Convert** — Run `markdownify` on the cleaned HTML to produce Markdown
4. **Frontmatter** — Prepend YAML frontmatter with `title`, `tags`, `created`, `updated`. ENML dates are stored as `YYYYMMDDTHHmmssZ` and must be parsed with `datetime.strptime(val, "%Y%m%dT%H%M%SZ")` and reformatted to ISO 8601 (`YYYY-MM-DDTHH:mm:ssZ`) before writing.
5. **Write** — Sanitize the note title for use as a filename, write to `vault/<notebook>/<title>.md`. For any attachments extracted in stage 1: decode the base64 `<data>` field and write the binary to `vault/<notebook>/attachments/<filename>`. If an attachment has no filename in its `<resource-attributes>`, generate one as `attachment-<md5hash>.<mime-extension>`. (The Obsidian reference strings were already inserted into the note body during stage 2.)

Stage 2 (pre-process) is the designed extension point for custom mapping logic.

## Frontmatter Format

```yaml
---
title: My Note Title
tags:
  - project
  - ideas
created: 2023-04-12T09:15:00Z
updated: 2024-01-03T14:22:00Z
---
```

## Error Handling

- **Per-note failures:** Never abort the full run. Write a placeholder `.md` that includes a frontmatter block with whatever fields were successfully extracted before the failure, plus `conversion_error: true`, followed by the error message and raw ENML in a fenced code block. The `conversion_error` flag makes failed notes easy to find in Obsidian.
- **Filename collisions:** The first occurrence uses the bare name. Each subsequent collision appends `-N` starting at `2` — e.g., `My Note.md`, `My Note-2.md`, `My Note-3.md`.
- **Invalid filename characters:** Replace any of `\ / : * ? " < > |` and null bytes with `-`. Collapse consecutive `-` into one, then strip leading/trailing `-` and whitespace. If the result is empty (e.g., a title of `???`), fall back to `Untitled`. Truncate sanitized names to 200 characters to stay safely within filesystem limits.
- **Empty notes:** A note is considered empty if its ENML `<content>` element is absent, blank, or converts to zero visible characters after Markdown conversion. Empty notes are skipped — no file is written.
- **Run summary:** Print per-notebook: notes converted, notes skipped (empty), notes errored with reasons.

## Dependencies (inline via uv)

- `beautifulsoup4` — ENML pre-processing
- `markdownify` — HTML to Markdown conversion
- `lxml` — XML parsing of `.enex` files

## File Structure

```
convert.py       # single script, inline uv deps
enex/            # input: place .enex files here
vault/           # output: generated Obsidian vault
```
