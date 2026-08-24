# dbekoder-ai-skills

A [Claude Code plugin](https://docs.claude.com/en/docs/claude-code/plugins) marketplace and
monorepo, in one repository: skills grouped by domain into plugins, versioned and distributed
through Claude Code's own plugin system rather than a homemade convention.

## Install

```
/plugin marketplace add waltervillalobos/dbekoder-ai-skills
/plugin install document-toolkit@dbekoder-ai-skills
```

Updates land the same way any plugin update does — bump the plugin's version, and installed
copies pick it up.

## Plugins

| Plugin | Description | Version |
|---|---|---|
| [`document-toolkit`](plugins/document-toolkit/README.md) | Document ingestion and conversion skills: turn PDFs, Office files, media and web pages into Markdown. | [`1.0.0`](plugins/document-toolkit/CHANGELOG.md) |

## Repository layout

```
dbekoder-ai-skills/
├── .claude-plugin/marketplace.json   # the catalog: name, owner, plugins[]
├── plugins/
│   └── <plugin>/
│       ├── .claude-plugin/plugin.json
│       ├── skills/<skill>/SKILL.md, references/, scripts/
│       ├── CHANGELOG.md
│       └── README.md
├── .github/workflows/validate.yml    # claude plugin validate + version-sync check
├── scripts/check_version_sync.sh
└── docs/CONTRIBUTING.md              # how to write a skill here, versioning rules
```

## Contributing

See [`docs/CONTRIBUTING.md`](docs/CONTRIBUTING.md) for skill structure, path conventions
(`${CLAUDE_PLUGIN_ROOT}`, never a hardcoded path), secret handling (`userConfig`, never
committed), and SemVer bump criteria for skills.

## License

[MIT](LICENSE)
