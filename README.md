# eto

Converts Evernote `.enex` exports to an Obsidian vault. Each `.enex` file becomes a notebook folder. Each note inside becomes a `.md` file.

## What it does

- Converts ENML content to Markdown, preserving heading levels, inline formatting, and lists
- Detects code blocks from monospace-styled divs and Evernote's `en-codeblock` class
- Converts checkboxes (`en-todo`) to Markdown task list syntax
- Writes YAML frontmatter with title, tags, and created/updated timestamps
- Saves attachments to an `attachments/` folder inside each notebook and links them with Obsidian `![[filename]]` syntax
- Skips empty notes silently
- Writes an error placeholder (with the raw XML preserved) for any note that fails to convert, so nothing is lost

## Requirements

[uv](https://docs.astral.sh/uv/). Dependencies are declared inline in `convert.py` and installed automatically on first run.

## Usage

Place your `.enex` files in a directory, then run:

```bash
uv run convert.py --input ./enex --output ./vault
```

Open `./vault` as an Obsidian vault.

### Options

| Flag | Required | Description |
|------|----------|-------------|
| `--input` | Yes | Directory containing `.enex` files |
| `--output` | Yes | Output vault directory (will be overwritten if it exists) |
| `--limit` | No | Max notes per file — useful for spot-checking before a full run |

## Recommended workflow

Test with a small sample before converting everything:

```bash
mkdir enex
# copy your .enex files into enex/
uv run convert.py --input ./enex --output ./vault --limit 3
```

Open `vault/` in Obsidian and inspect a few notes. If any formatting needs adjustment, edit `preprocess_enml()` in `convert.py`. When the output looks right:

```bash
uv run convert.py --input ./enex --output ./vault
```

## Output structure

```
vault/
  notebook-name/
    Note Title.md
    Another Note.md
    attachments/
      photo.png
      document.pdf
```

## Running tests

```bash
uv run pytest
```
