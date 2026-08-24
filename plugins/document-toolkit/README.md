# document-toolkit

Document ingestion and conversion skills: turn PDFs, Office files, media and web pages into
Markdown.

## Skills

| Skill | Description |
|---|---|
| [`markitdown`](skills/markitdown/SKILL.md) | Convert PDF, DOCX, PPTX, XLSX/XLS, images (EXIF + OCR), audio (transcription), HTML, CSV/JSON/XML, ZIP, EPub, Outlook `.msg`, and YouTube URLs to Markdown via the MarkItDown CLI. |

## Prerequisites

`markitdown` resolves its binary in three tiers — a `markitdown` already on `PATH`, a pyenv
virtualenv named `markitdown-env`, or `uvx` — see
[`skills/markitdown/references/setup.md`](skills/markitdown/references/setup.md) for setup on
a new machine. Nothing needs to be installed up front; the skill points you at setup only if
none of the three tiers resolve.

## Versioning

See [`CHANGELOG.md`](CHANGELOG.md) for release history and the repo's
[`docs/CONTRIBUTING.md`](../../docs/CONTRIBUTING.md) for bump criteria and how to add a skill.
