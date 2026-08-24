# Changelog

All notable changes to the `document-toolkit` plugin are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this plugin
adheres to [Semantic Versioning](https://semver.org/) — see `docs/CONTRIBUTING.md` for the
bump criteria used for skills specifically.

## [1.0.0] - 2026-08-24

### Added

- `markitdown` skill: convert documents (PDF, DOCX, PPTX, XLSX/XLS, images, audio, HTML,
  CSV/JSON/XML, ZIP, EPub, Outlook `.msg`, YouTube URLs) to Markdown via the MarkItDown CLI.
  - Three-tier binary resolver (`scripts/resolve_markitdown.sh`): PATH, pyenv
    `markitdown-env`, `uvx markitdown`.
  - `scripts/extract_article.py`: readability-style boilerplate stripping for URL input.
  - `references/setup.md`: environment bootstrap and troubleshooting.
  - `references/python-api.md`: Python API for cases the CLI can't cover (LLM image
    descriptions, OCR plugin, scripted batch conversion, Azure integrations).
