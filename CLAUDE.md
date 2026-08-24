# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

A single GitHub repo that is simultaneously a **Claude Code plugin marketplace** and a
**monorepo of plugins**. `.claude-plugin/marketplace.json` is the catalog; each entry under
`plugins/` is an installable plugin containing one or more skills. Versioning, distribution,
and updates come from the Claude Code plugin system itself — there is no custom packaging
layer.

## Commands

```bash
# Validate the marketplace manifest
claude plugin validate . --strict

# Validate a specific plugin (and its skills)
claude plugin validate ./plugins/<plugin-name> --strict

# Check that plugin.json version matches its marketplace.json entry
bash scripts/check_version_sync.sh

# Syntax-check scripts before committing
python3 -m py_compile plugins/*/skills/*/scripts/*.py
bash -n plugins/*/skills/*/scripts/*.sh
```

`--strict` fails on unrecognized fields and missing metadata that the runtime otherwise
tolerates — always use it here, since this repo's whole purpose is to be a clean distribution
surface. CI (`.github/workflows/validate.yml`) runs all of the above on every push/PR.

There is no build step, no app to run, and no test suite beyond the validation/syntax checks
above — skills are prompt+script bundles, not compiled code.

## Structure

```
dbekoder-ai-skills/
├── .claude-plugin/marketplace.json   # catalog: name, owner, plugins[]
├── plugins/
│   └── <plugin>/
│       ├── .claude-plugin/plugin.json   # per-plugin SemVer, author, description
│       ├── skills/<skill>/
│       │   ├── SKILL.md                 # index/entry point, <500 lines
│       │   ├── references/              # heavy detail, loaded on demand
│       │   └── scripts/                 # deterministic logic, not prose
│       ├── CHANGELOG.md
│       └── README.md
├── scripts/check_version_sync.sh
└── docs/CONTRIBUTING.md
```

Plugins group skills **by domain**, not one plugin per skill (e.g. `document-toolkit` is meant
to hold multiple document-related skills over time, `markitdown` being the first).

## Conventions that matter here

These are the load-bearing rules — see `docs/CONTRIBUTING.md` for full detail and rationale.

- **Paths**: always `${CLAUDE_PLUGIN_ROOT}`, never relative to cwd, never a hardcoded `$HOME`
  path. Plugins are copied to an install cache at install time, so `../shared-utils`-style
  relative references silently break.
- **`allowed-tools`**: every `SKILL.md` frontmatter must declare it, scoped to what the skill
  actually uses.
- **Secrets**: none in the repo. A skill needing a credential declares it in `plugin.json`
  under `userConfig` with `"sensitive": true`, exposed at runtime as `${user_config.KEY}`.
- **Versioning**: SemVer lives in each plugin's `plugin.json` and must be mirrored in
  `marketplace.json` — `scripts/check_version_sync.sh` enforces this in CI. Git tags are
  scoped per plugin using `{name}--v{version}` (e.g. `document-toolkit--v1.0.0`), cut with
  `claude plugin tag` rather than a hand-rolled `git tag`, since it validates `plugin.json`
  against the marketplace entry. Multiple plugins keep independent version lines in one repo.
  Bump criteria are specific to skills, not APIs:
  - **patch** — wording, examples, fixing a step
  - **minor** — new skill, new reference, added capability
  - **major** — `description` changes such that it alters *when* the skill triggers (it's the
    model's match surface), a skill is renamed/removed, or `allowed-tools` changes
- **Commits**: Conventional Commits, scoped to the plugin when relevant (e.g.
  `feat(document-toolkit): add epub support`) — this is what would let a future move to
  `release-please`/`changesets` automate bump + changelog without rewriting history. Not
  automated yet; bumps and changelogs are currently manual.
- **Language**: all code, descriptions, and docs are English, regardless of author.

## Adding a new skill or plugin

Follow `docs/CONTRIBUTING.md` §"Adding a new plugin" — in short: create
`plugins/<name>/.claude-plugin/plugin.json`, the skill under `skills/<skill>/SKILL.md` (+
`references/`, `scripts/` as needed), a seeded `CHANGELOG.md`, register the plugin in
`.claude-plugin/marketplace.json` with a matching version, then validate with
`claude plugin validate ./plugins/<name> --strict` before opening a PR.

A porting pattern worth knowing: when moving a skill in from a personal (non-plugin)
`~/.claude/skills/` setup, watch for two things that silently break portability —
hardcoded fallback paths to the original skill folder (must become `${CLAUDE_PLUGIN_ROOT}`),
and any assumed local environment (e.g. a specific virtualenv name) that won't exist on
another machine. The `markitdown` skill's `scripts/resolve_markitdown.sh` is the reference
example: it resolves its binary through a tiered fallback (PATH → a named pyenv env → `uvx`)
instead of assuming one setup, and documents what capability is lost on the weakest tier.
