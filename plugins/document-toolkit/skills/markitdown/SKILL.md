---
name: markitdown
description: Convert documents to Markdown for LLM consumption using the MarkItDown CLI —
  PDF, DOCX, PPTX, XLSX/XLS, images (EXIF + OCR), audio (transcription), HTML, CSV/JSON/XML,
  ZIP, EPub, Outlook .msg, and YouTube URLs. Use when asked to convert, extract text from,
  read, or summarize any of these file types, or to turn a document into Markdown.
allowed-tools: Bash, Read, Write
---

# MarkItDown

CLI-first workflow for converting files to Markdown with the
[markitdown](https://github.com/microsoft/markitdown) tool.

## Environment — read this first

The binary is not guaranteed to be on PATH. Resolve it through the bundled resolver, which
tries PATH, then a pyenv virtualenv named `markitdown-env`, then `uvx` — first hit wins:

```bash
. "${CLAUDE_PLUGIN_ROOT}/skills/markitdown/scripts/resolve_markitdown.sh"
# exports MD_BIN (always) and MD_PY (may be empty on the uvx tier)
```

If it exits non-zero, none of the three tiers resolved — **do not `pip install` blindly**.
Read `references/setup.md` and follow the verify/bootstrap steps there.

**Tier caveat:** when `MD_PY` is empty (the `uvx` fallback resolved), the article-extraction
path below is unavailable — it needs `bs4`, which a bare `uvx markitdown` invocation doesn't
provide. In that case skip straight to the full-page conversion and say so; don't silently
produce a smaller or malformed result.

## Core usage

```bash
. "${CLAUDE_PLUGIN_ROOT}/skills/markitdown/scripts/resolve_markitdown.sh"

# file -> file (preferred; avoids shell-redirect encoding issues)
$MD_BIN input.pdf -o output.md

# file -> stdout (for piping into further processing)
$MD_BIN input.pdf

# stdin -> stdout (no filename to sniff, so declare the type explicitly)
cat input.pdf | $MD_BIN -x .pdf
```

## URL input

`markitdown <url>` converts the **whole page** — nav, footer, related-article lists, network
link farms. To get just the article, pre-extract the main element before converting, so the
boilerplate is dropped on disk and never enters context:

```bash
. "${CLAUDE_PLUGIN_ROOT}/skills/markitdown/scripts/resolve_markitdown.sh"
SKILL_DIR="${CLAUDE_PLUGIN_ROOT}/skills/markitdown"

# article only — the default for news/blog URLs (requires MD_PY; see tier caveat above)
"$MD_PY" "$SKILL_DIR/scripts/extract_article.py" "$URL" | $MD_BIN -x .html -o article.md

# full page, unmodified
$MD_BIN "$URL" -o article-raw.md
```

`extract_article.py` takes a URL, a local HTML file, or `-` for stdin. It strips
`nav`/`aside`/`footer`/`script`/`style`/`form` document-wide, then scores every remaining
`article`/`main`/`div`/`section` by prose volume penalised by link density and keeps the
highest scorer — this generalises across CSS conventions (classic CMS themes and
Tailwind/utility-class sites alike) instead of trusting a tag name or class vocabulary, which
isn't portable between sites. The title is reattached separately since it commonly lives outside
the winning container — a title-classed heading (`post-title`/`entry-title`/etc.) is preferred
over the document's first `<h1>`, since some platforms (Blogger) reserve `<h1>` for the site
header rather than the post; when several such headings exist (post-list widgets), the one
immediately preceding the chosen body container is used. It warns on stderr if the result is
under 200 characters — that usually means the page is not article-shaped and the full-page
conversion is the better call.

**Known limit:** container selection is structural and holds up well, but on marketing/docs
pages a promo block (a "Recommended for you" card row, bare CTA links) can sit *inside* the
correct container and read structurally like prose — link density and class names can't tell it
apart there. A small English/Spanish phrase list (`PROMO_HEADING`, `CTA_LINK` in the script)
catches the common cases and is guarded against over-deletion, but it won't catch every
marketing pattern or any other language. News/blog articles remain the reliable case; treat
output from a heavily marketing-styled page as needing a look before trusting it fully.

**Already converted a full page and only now want it trimmed?** Slice by line number rather
than reading the file, so no article text enters context:

```bash
START=$(grep -n '^# ' out.md | head -1 | cut -d: -f1)
END=$(grep -n '^En Applesfera |' out.md | head -1 | cut -d: -f1)   # site-specific end marker
sed -n "${START},$((END-1))p" out.md > article.md
```

## Output handling — do not re-read by default

This skill's purpose is to **save tokens**: convert with the local CLI instead of feeding the
document through the model. Re-reading the generated `.md` back into context defeats that.

1. **Default rule.** After writing the `-o` output file, stop. Do not pull its contents into
   context by any route — not `Read`, and not `cat`/`head`/`tail`/`grep`/`sed` through Bash.
   The tool used is irrelevant; what matters is that the converted text must not re-enter the
   conversation. Report the output path and finish.

   Checking that the file exists and is non-empty is fine — `wc -l`, `ls -l`, a command's exit
   status — because those return metadata, not document text.

2. **The exception.** Pull the output into context only when the user's own request requires
   its content — asking a question about the document, requesting a summary, or explicitly
   asking to see or fix the output. See the "Read a document to answer a question about it"
   recipe below.

3. **PDF-specific pre-flight.** PDF input is a special case: markitdown's PDF extraction
   (`pdfminer.six`) reconstructs tables heuristically from text coordinates, with no structural
   table detection — complex tables commonly come out split or degraded to plain text mid-table
   (see the docintel note under Flag reference). Before converting a PDF, ask the user whether
   they want formatting cleaned up afterward, naming that tradeoff. If yes: convert, read, clean
   up. If no (or unspecified and they don't say otherwise): convert and stop, no re-read. This
   pre-flight question applies to PDF input only — every other format follows the default rule
   above with no question asked.

4. **URL input.** Web pages carry nav/footer/link-farm boilerplate, and `markdownify` reproduces
   every bit of it — on a news article the body is typically under 15% of the output. Default to
   `extract_article.py` (see "URL input" above) for article-shaped URLs, and offer the raw
   full-page conversion as the alternative. **Never** trim boilerplate by pulling the converted
   file into context and rewriting it: that pulls the whole page through the model and then
   re-emits the article verbatim, which is the single most expensive way to do this job.

5. **Do not silently "improve".** Never rewrite converted output on your own initiative. If
   something looks malformed and the user did not opt in to cleanup, say so in one line and
   leave the file untouched.

## Flag reference

Verified against `packages/markitdown/src/markitdown/__main__.py` in the upstream repo.

| Flag | Purpose |
|---|---|
| `-o, --output FILE` | write result to a file instead of stdout |
| `-x, --extension EXT` | declare file type when reading from stdin (e.g. `.pdf`) |
| `-m, --mime-type TYPE` | declare MIME type when reading from stdin |
| `-c, --charset ENC` | override input charset detection |
| `-p, --use-plugins` | enable 3rd-party plugins (disabled by default) |
| `--list-plugins` | list installed plugins |
| `--keep-data-uris` | keep embedded images as base64 data URIs instead of stripping them |
| `-d, --use-docintel` `-e, --endpoint URL` | route through Azure Document Intelligence |
| `--use-cu, --use-content-understanding` `--cu-endpoint URL` | route through Azure Content Understanding |
| `--cu-analyzer ID` | use a custom Content Understanding analyzer |
| `--cu-file-types LIST` | restrict which formats route to Content Understanding |
| `-v, --version` | print version |

**Known quirk:** plain-text/Markdown input can fail with
`UnicodeDecodeError: 'ascii' codec can't decode byte ...` even though the shell locale is
UTF-8. Fix by forcing the charset explicitly:
```bash
$MD_BIN input.md -c utf-8 -o output.md
```

**PDF table caveat:** `pdfminer.six` (markitdown's PDF backend) infers tables from text
coordinates, not structure — complex tables can come out split or degraded to plain text.
`-d/--use-docintel` is markitdown's layout-aware fix for this, but it's a billable Azure call —
see `## Cost / network warning` before using it.

## Recipes

Each snippet below re-resolves `MD_BIN`/`MD_PY` so it stands alone.

**Single file → Markdown:**
```bash
. "${CLAUDE_PLUGIN_ROOT}/skills/markitdown/scripts/resolve_markitdown.sh"
$MD_BIN report.pdf -o report.md
```

**Whole directory, one .md per file:**
```bash
. "${CLAUDE_PLUGIN_ROOT}/skills/markitdown/scripts/resolve_markitdown.sh"
find . -maxdepth 1 -name '*.pdf' -exec sh -c \
  '"$0" "$1" -o "${1%.*}.md"' "$MD_BIN" {} \;
```

**Read a document to answer a question about it** (most common real use — convert to a temp
file, then read that with the Read tool rather than dumping raw output into the shell):
```bash
. "${CLAUDE_PLUGIN_ROOT}/skills/markitdown/scripts/resolve_markitdown.sh"
$MD_BIN contract.docx -o /tmp/contract.md
```

**YouTube transcript:**
```bash
. "${CLAUDE_PLUGIN_ROOT}/skills/markitdown/scripts/resolve_markitdown.sh"
$MD_BIN "https://www.youtube.com/watch?v=VIDEO_ID" -o transcript.md
```
Requires `youtube-transcript-api>=1.1` (upstream pins `~=1.0.0`, which is broken — see
`references/setup.md` §4/§7). Even on a current version, YouTube may still IP-block the request
outright (`IpBlocked`/HTTP 429); `references/setup.md` §7 has the `yt-dlp` fallback chain for
that case. Output is whatever caption track exists — often auto-generated ASR in the video's
original language, not necessarily English, and unpunctuated.

**ZIP archive** (iterates over contents automatically):
```bash
. "${CLAUDE_PLUGIN_ROOT}/skills/markitdown/scripts/resolve_markitdown.sh"
$MD_BIN archive.zip -o archive-contents.md
```

## Cost / network warning

`-d/--use-docintel` and `--use-cu/--use-content-understanding` call **billable Azure APIs**.
Never add these flags unless the user explicitly asks for Document Intelligence or Content
Understanding. When batch-converting with `--use-cu`, use `--cu-file-types` to scope which
formats actually route to the paid service.

## When to look further

- **Install, bootstrap on a new machine, repair, upgrade, or verify the environment** →
  `references/setup.md`
- **LLM image descriptions, the `markitdown-ocr` plugin, scripted batch conversion with
  per-file logic, or in-memory post-processing** — none of these are reachable from the CLI →
  `references/python-api.md`
