# MarkItDown Python API

Use this only for what the CLI (see `SKILL.md`) can't do. For a plain
one-file-in → one-`.md`-out conversion, the CLI is simpler — use it instead.

Run scripts against the resolved environment without activating it:

```bash
. "${CLAUDE_PLUGIN_ROOT}/skills/markitdown/scripts/resolve_markitdown.sh"
"$MD_PY" script.py   # requires the pyenv tier — MD_PY is empty on the uvx tier
```

## Basic shape

```python
from markitdown import MarkItDown

md = MarkItDown(enable_plugins=False)  # True to enable 3rd-party plugins
result = md.convert("test.xlsx")
print(result.text_content)   # the Markdown string, in memory
```

## What actually requires the API (no CLI flag exists for these)

### LLM image descriptions

Currently applies to PPTX and image files. Pass an OpenAI-compatible client object — that
can't be expressed as a command-line flag:

```python
from markitdown import MarkItDown
from openai import OpenAI

client = OpenAI()
md = MarkItDown(llm_client=client, llm_model="gpt-4o", llm_prompt="optional custom prompt")
result = md.convert("example.jpg")
print(result.text_content)
```

### `markitdown-ocr` plugin

Adds OCR to PDF/DOCX/PPTX/XLSX by extracting text from embedded images via LLM vision, using
the same `llm_client`/`llm_model` pattern as above.

```bash
"$MD_PY" -m pip install markitdown-ocr openai
```

```python
from markitdown import MarkItDown
from openai import OpenAI

md = MarkItDown(enable_plugins=True, llm_client=OpenAI(), llm_model="gpt-4o")
result = md.convert("document_with_images.pdf")
print(result.text_content)
```

**Gotcha:** without an `llm_client`, the plugin loads but OCR is silently skipped — it falls
back to the standard converter with no error. If OCR output looks like it didn't happen,
check that `llm_client` was actually passed.

## Scripted batch conversion

Worth it once you need branching logic a shell loop can't express cleanly — skip already
converted files, keep per-file errors from aborting the batch, etc.:

```python
from pathlib import Path
from markitdown import MarkItDown

md = MarkItDown()
src_dir = Path("docs")
for path in src_dir.glob("*.pdf"):
    out_path = path.with_suffix(".md")
    if out_path.exists():
        continue
    try:
        result = md.convert(str(path))
        out_path.write_text(result.text_content)
    except Exception as e:
        print(f"failed: {path}: {e}")
```

## Azure integrations

Both are also reachable from the CLI (`-d/-e`, `--use-cu`) — use the API form mainly when
scripting a batch that needs `cu_file_types` to control cost.

```python
from markitdown import MarkItDown
from markitdown.converters import ContentUnderstandingFileType

# Document Intelligence
md = MarkItDown(docintel_endpoint="<document_intelligence_endpoint>")

# Content Understanding, scoped to only route PDFs (avoid unnecessary billable calls)
md = MarkItDown(
    cu_endpoint="<content_understanding_endpoint>",
    cu_analyzer_id="my-invoice-analyzer",   # optional: custom analyzer
    cu_file_types=[ContentUnderstandingFileType.PDF],
)
result = md.convert("invoice.pdf")
print(result.markdown)  # may include YAML front matter with extracted fields
```

**Both are billable Azure API calls per `convert()`.** Never wire these in unless the user
explicitly asks for Document Intelligence or Content Understanding.

## Security — pick the narrowest entry point

`convert()` is permissive: it accepts local paths, URLs, and streams, and will fetch
network resources with the privileges of the current process. Prefer a narrower method when
the input source is known:

- `convert_local(path)` — local files only, no URL fetching.
- `convert_stream(stream)` — an already-open byte stream you control.
- `convert_response(response)` — a `requests.Response` you fetched yourself, so you control
  the request (headers, allowed hosts, etc.).

Matters most when input might come from outside the user's own filesystem (e.g. a path or URL
supplied by another system or user).
