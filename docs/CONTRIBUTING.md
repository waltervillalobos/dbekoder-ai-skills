# Contributing

This repo is both a plugin marketplace and a monorepo of plugins: one GitHub repository,
catalogued by `.claude-plugin/marketplace.json`, containing one or more plugins under
`plugins/`. That gives versioning, distribution, and updates for free from the Claude Code
plugin system instead of a homemade convention. Read this before adding or changing a skill.

## Skill anatomy

- `SKILL.md` is an index, not a manual — keep it **under 500 lines**. It should tell the model
  what the skill does, when to reach for it, and where to look for more.
- Heavy detail (setup guides, API references, troubleshooting) goes in `references/`, loaded
  on demand rather than always in context.
- Anything deterministic — parsing, scoring, network calls — belongs in `scripts/`, not
  described in prose for the model to re-derive every time.

## Language

All code, descriptions, and docs in this repository are written in **English**, regardless of
the author's own language.

## Paths

Always resolve paths through `${CLAUDE_PLUGIN_ROOT}`, **never** relative to the current working
directory, and never hardcoded to a personal `$HOME` path. Plugins are copied into an install
cache at install time — a skill cannot reference `../shared-utils` or assume it still lives
under `~/.claude/skills/<name>`.

## `allowed-tools`

Every skill's frontmatter must declare `allowed-tools` to bound its blast radius. Grant only
the tools the skill actually uses; don't default to a broad set for convenience.

## Secrets

No secrets in the repo, ever — not in code, not in examples, not in `references/`. If a skill
needs a credential, declare it in the plugin's `plugin.json` under `userConfig` with
`"sensitive": true`; it is stored in the OS keychain and exposed to the skill as
`${user_config.KEY}`. Never invent an env var and document "set this yourself" instead —
`userConfig` is the mechanism.

## Versioning

Each plugin carries its own SemVer in `plugins/<plugin>/.claude-plugin/plugin.json`
(`"version"`). This is the actual distribution gate: if you don't bump it, no installed copy
receives your change. The same version must also be reflected in the matching entry of
`.claude-plugin/marketplace.json` — CI (`scripts/check_version_sync.sh`) fails the build if
they diverge.

Git tags are scoped per plugin, using the `{name}--v{version}` convention (e.g.
`document-toolkit--v1.0.0`). One repo, independent version lines per plugin. Cut the tag with
`claude plugin tag`, not a hand-rolled `git tag` — it validates that `plugin.json` and the
enclosing `marketplace.json` entry agree before tagging:

```bash
claude plugin tag ./plugins/document-toolkit --dry-run   # inspect first
claude plugin tag ./plugins/document-toolkit --push -m "document-toolkit %s"
```

### Bump criteria (skills, not APIs)

- **patch** — wording, examples, fixing a step, non-behavioral cleanup.
- **minor** — a new skill added, a new reference file, a genuinely new capability.
- **major** — the `description` frontmatter changes in a way that alters *when* the skill
  fires; a skill is renamed or removed; `allowed-tools` changes.

`description` is the trigger surface the model matches against — treat any change to its
meaning as a breaking change, not a wording tweak.

## Commits

Use [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`,
`chore:`, etc.), scoped to the plugin when relevant, e.g. `feat(document-toolkit): add epub
support`. This repo bumps versions and writes changelogs by hand for now, but conventional
commit history is what lets that move to `release-please` or `changesets` later without
rewriting history.

## Adding a new plugin

1. `plugins/<plugin-name>/.claude-plugin/plugin.json` — name, version, description, author.
2. `plugins/<plugin-name>/skills/<skill-name>/SKILL.md` (+ `references/`, `scripts/` as
   needed).
3. `plugins/<plugin-name>/CHANGELOG.md`, seeded with an initial `## [1.0.0]` entry.
4. Add the plugin to `.claude-plugin/marketplace.json`'s `plugins` array with a matching
   version.
5. Run `claude plugin validate ./plugins/<plugin-name> --strict` locally before opening a PR.

## CI

`.github/workflows/validate.yml` runs on every push and PR:

- `claude plugin validate . --strict` — the marketplace manifest.
- `claude plugin validate ./plugins/<plugin> --strict` — each plugin.
- `scripts/check_version_sync.sh` — `plugin.json` vs `marketplace.json` version parity.
- Syntax checks for any Python/shell scripts under `plugins/*/skills/*/scripts/`.

`--strict` is deliberate: it fails CI on unrecognized fields and missing metadata that the
runtime otherwise tolerates, since this repo's whole point is to be a clean distribution
surface.
