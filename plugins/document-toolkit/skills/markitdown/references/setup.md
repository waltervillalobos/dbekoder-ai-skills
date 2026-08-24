# MarkItDown environment setup

`scripts/resolve_markitdown.sh` resolves a working `markitdown` in three tiers: PATH, then a
pyenv virtualenv named `markitdown-env`, then `uvx markitdown`. This file covers tier 2 in
depth — it's the recommended setup (an editable local clone, full extras, the YouTube fix
below) — plus tier 3's tradeoffs and the shared troubleshooting that applies regardless of
which tier resolved.

## Tier 3: `uvx markitdown` (zero setup)

If `uv` is installed, the resolver falls back to `uvx markitdown` with no environment to
build. Trade-off: `MD_PY` comes back empty, so `extract_article.py` (needs `bs4`) is not
usable — URL conversion falls back to full-page output. Fine for occasional single-file
conversions; not a substitute for tier 2 if URL article extraction or the YouTube fix below
matters to you.

## Tier 2: pyenv virtualenv `markitdown-env`

Target on any machine: a pyenv virtualenv named `markitdown-env` (Python 3.12), holding an
**editable** install of a locally cloned `microsoft/markitdown`. Nothing in this section
hardcodes where the clone or pyenv itself live — everything is resolved at run time.

**One convention this tier assumes:** the virtualenv is named exactly `markitdown-env`. That's
the single thing to reproduce if you set this up by hand on a new machine — the resolver script
looks for that exact name.

### 1. Verify first

Before changing anything, check whether it already works:

```bash
pyenv prefix markitdown-env && "$(pyenv prefix markitdown-env)/bin/markitdown" --version
```

Expected: prints a path, then `markitdown 0.1.7` (or newer). **If both succeed, stop —
nothing to do.**

To find the clone this install is editable against (derived from the install itself, not
assumed):

```bash
"$(pyenv prefix markitdown-env)/bin/python" -c \
  "import markitdown,pathlib;print(pathlib.Path(markitdown.__file__).resolve().parents[4])"
```

To confirm the install is genuinely editable (not a stale PyPI copy):

```bash
cat "$(pyenv prefix markitdown-env)"/lib/python*/site-packages/markitdown-*.dist-info/direct_url.json
```

Expected: `"dir_info": {"editable": true}` and a `file://` URL under the clone path printed
above.

To self-check the YouTube path specifically (no network call, just the pinned-version bug from
§4/§7):

```bash
"$(pyenv prefix markitdown-env)/bin/python" -c \
  "import youtube_transcript_api as y; print(y.__version__)"   # want >= 1.1
```

### 2. Prerequisites

`pyenv` + the `pyenv-virtualenv` plugin. If missing:

```bash
brew install pyenv pyenv-virtualenv
```

And in your shell rc (`~/.zshrc` or equivalent), if not already present:

```bash
eval "$(pyenv init -)"
eval "$(pyenv virtualenv-init -)"
```

MarkItDown requires Python ≥ 3.10 (README); this setup standardizes on 3.12.

### 3. Bootstrap on a machine with no clone yet

Clone the public repo anywhere you like — `MARKITDOWN_REPO` here is just a shell variable for
this session, not something the skill depends on persisting:

```bash
MARKITDOWN_REPO=~/Workspaces/utils/markitdown   # pick any path
git clone https://github.com/microsoft/markitdown.git "$MARKITDOWN_REPO"
```

HTTPS works without any setup. If SSH is already configured on this machine (check with
`ssh -T git@github.com`), you can use the SSH remote instead — no functional difference,
just avoids re-entering credentials on future `git pull`/`push`:

```bash
git clone git@github.com:microsoft/markitdown.git "$MARKITDOWN_REPO"
```

### 4. Create the env and install editable

```bash
pyenv install -s 3.12.13
pyenv virtualenv 3.12.13 markitdown-env
pyenv activate markitdown-env
cd "$MARKITDOWN_REPO"
pip install -e 'packages/markitdown[all]'
```

Quote the extras (`'packages/markitdown[all]'`) — zsh glob-expands unquoted `[...]`.

**Post-install override (required for YouTube).** Upstream's `pyproject.toml` pins
`youtube-transcript-api~=1.0.0`, but 1.0.x fetches captions from the legacy `timedtext`
endpoint, which YouTube now answers with an empty body — every YouTube conversion dies with
`no element found: line 1, column 0`. Versions `>=1.1` moved to the InnerTube API. Always
follow the editable install with:
```bash
pip install -U 'youtube-transcript-api>=1.2,<2'
```
The clone's `packages/markitdown/pyproject.toml` line pinning `youtube-transcript-api~=1.0.0`
can also be relaxed directly to `>=1.1,<2` so a plain `pip install -e .` stops re-pinning it —
but a `git pull` in the clone will revert that edit, so re-apply the `pip install -U` above
after any pull as the durable fix.

If `markitdown-env` already exists but is broken, remove and recreate it:

```bash
pyenv uninstall -f markitdown-env
# then repeat this block
```

### 5. Living with the editable install

- `git pull` (or any local edit) in the clone takes effect immediately — no reinstall needed.
- Re-run `pip install -e 'packages/markitdown[all]'` only when `pyproject.toml` /
  dependencies change, or after switching branches with different deps.

### 6. Optional dependency groups

`[all]` (used above) installs everything. For a narrower footprint, install extras
individually, e.g. `pip install -e 'packages/markitdown[pdf,docx,pptx]'`:

| Extra | Enables |
|---|---|
| `[all]` | everything below |
| `[pdf]` | PDF files |
| `[docx]` | Word files |
| `[pptx]` | PowerPoint files |
| `[xlsx]` | Excel files |
| `[xls]` | older Excel files |
| `[outlook]` | Outlook `.msg` messages |
| `[az-doc-intel]` | Azure Document Intelligence |
| `[az-content-understanding]` | Azure Content Understanding |
| `[audio-transcription]` | speech transcription for wav/mp3 |
| `[youtube-transcription]` | YouTube transcript fetching — ⚠ pulls a pinned, broken `youtube-transcript-api`; see the §4 override |

### 7. Troubleshooting

- **`command not found: markitdown`** — expected; nothing is on PATH by default. Use
  `"$(pyenv prefix markitdown-env)/bin/markitdown"`, or `pyenv activate markitdown-env` first.
- **`pyenv: markitdown: command not found` even though `command -v markitdown` found
  something** — that's a pyenv shim, not the real binary. pyenv puts a shim on PATH for every
  executable in every installed env, whether or not that env is currently active; the shim
  only works if `markitdown-env` (or a version containing it) is the active pyenv version. The
  resolver script accounts for this by actually invoking the candidate before trusting it, but
  if you're troubleshooting by hand, don't stop at `command -v` — run `--version` too.
- **`pyenv prefix markitdown-env` itself fails** — the virtualenv doesn't exist on this
  machine yet; go back to step 3.
- **`UnsupportedFormatException` / missing converter** — the extra for that format wasn't
  installed; install it per the table above (or just use `[all]`).
- **`pyenv activate: command not found`** — `virtualenv-init` isn't wired into the shell rc;
  add the line from step 2 and restart the shell.
- **Editable install not picking up code changes** — dependency changes need a reinstall
  (step 5); code changes should be instant. If they aren't, confirm `direct_url.json`
  (step 1) actually points at the clone you're editing.
- **`no element found: line 1, column 0` on a YouTube URL** — not a network problem by itself.
  Check `pip show youtube-transcript-api`; if it's 1.0.x, apply the §4 override and retry.
  Confirm with:
  ```bash
  "$(pyenv prefix markitdown-env)/bin/python" -c \
    "from youtube_transcript_api import YouTubeTranscriptApi as A; print(len(A().list('<video_id>').find_transcript(['es','en']).fetch()))"
  ```
- **`IpBlocked` / `RequestBlocked` / HTTP 429 from `youtube_transcript_api` or `yt-dlp`** — a
  genuine block on this machine's IP, not a version or code bug; upgrading
  `youtube-transcript-api` does not fix it (it just makes the failure explicit instead of an
  empty-body `ParseError`). Fall back to `yt-dlp`, which uses a different request path and is
  often not blocked the same way:
  ```bash
  PY="$(pyenv prefix markitdown-env)/bin/python"
  "$PY" -m pip install yt-dlp   # once per env
  YTDLP="$(pyenv prefix markitdown-env)/bin/yt-dlp"
  "$YTDLP" --skip-download --write-auto-subs --sub-langs es --convert-subs vtt \
    -o 'transcript.%(ext)s' 'https://www.youtube.com/watch?v=VIDEO_ID'
  ```
  If `yt-dlp` itself hits HTTP 429 / "Sign in to confirm you're not a bot", it needs a real
  browser session: add `--cookies-from-browser chrome` (or `safari`/`firefox` — whichever
  browser is logged into YouTube). If that then fails on `n challenge solving failed` /
  "The page needs to be reloaded", `yt-dlp` also needs a JS runtime and its solver component:
  add `--js-runtimes node:$(which node)` (or install `deno`, which it prefers by default) and
  `--remote-components ejs:github` (downloads a solver script from GitHub on first use). Once
  captions are downloaded, markitdown has no native `.vtt` converter — feed the file through as
  text, keeping timestamp cues:
  ```bash
  MD_BIN="$(pyenv prefix markitdown-env)/bin/markitdown"
  "$MD_BIN" transcript.es.vtt -x .txt -c utf-8 -o transcript.md
  ```
  This whole chain (cookies → JS runtime → remote component) was needed end-to-end on at least
  one real machine — treat each flag as conditional (only add it once the simpler command
  actually fails with the matching error), not as something to apply pre-emptively.

### 8. Optional: PATH convenience

Not required (the resolver script always finds it via `pyenv prefix`), but if you want a bare
`markitdown` command in every shell — which also promotes you to tier 1 of the resolver — add
to your shell rc:

```bash
alias markitdown="$(pyenv prefix markitdown-env)/bin/markitdown"
```
