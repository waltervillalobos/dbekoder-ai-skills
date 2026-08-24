#!/usr/bin/env bash
# Resolve a working `markitdown` binary across machines.
#
# Usage (SOURCE this file, do not execute it — it exports into your shell):
#   . "${CLAUDE_PLUGIN_ROOT}/skills/markitdown/scripts/resolve_markitdown.sh"
#   "$MD_BIN" input.pdf -o output.md
#
# Exports on success:
#   MD_BIN  - path (or wrapper) to run for `markitdown`. Always set.
#   MD_PY   - path to the matching python interpreter. May be EMPTY (uvx tier) —
#             callers needing extract_article.py (which imports bs4) must check
#             this is non-empty before relying on it, and fall back to full-page
#             conversion with a warning if it's empty.
#
# Returns non-zero (via `return`, since this is meant to be sourced) if no
# tier resolves, after printing a one-line pointer to setup.md on stderr.
#
# Resolution order, first hit wins:
#   1. `markitdown` already on PATH
#   2. pyenv virtualenv named `markitdown-env` (this repo's recommended setup)
#   3. `uvx markitdown` (zero-setup fallback; MD_PY left empty — see caveat above)

_md_resolve() {
    MD_BIN=""
    MD_PY=""

    # Tier 1: already on PATH. A pyenv shim can satisfy `command -v` while
    # still failing to run (e.g. its target env isn't the active pyenv
    # version) — pyenv shims exist for every installed env's executables
    # regardless of activation, so presence on PATH doesn't mean it works.
    # Actually invoke it before trusting this tier.
    if command -v markitdown >/dev/null 2>&1; then
        local candidate
        candidate="$(command -v markitdown)"
        if "$candidate" --version >/dev/null 2>&1; then
            MD_BIN="$candidate"
            # Recover the interpreter from the script's shebang, if it's a script.
            local shebang
            shebang="$(head -n1 "$MD_BIN" 2>/dev/null)"
            case "$shebang" in
                "#!"*python*) MD_PY="${shebang#\#!}" ;;
            esac
            return 0
        fi
    fi

    # Tier 2: pyenv virtualenv `markitdown-env`.
    if command -v pyenv >/dev/null 2>&1; then
        local prefix
        prefix="$(pyenv prefix markitdown-env 2>/dev/null)"
        if [ -n "$prefix" ] && [ -x "$prefix/bin/markitdown" ]; then
            MD_BIN="$prefix/bin/markitdown"
            MD_PY="$prefix/bin/python"
            return 0
        fi
    fi

    # Tier 3: uvx, zero-setup fallback. No dedicated interpreter to expose —
    # extract_article.py's `bs4` dependency is not reachable this way.
    if command -v uvx >/dev/null 2>&1; then
        MD_BIN="uvx markitdown"
        MD_PY=""
        return 0
    fi

    echo "markitdown: no binary found (checked PATH, pyenv markitdown-env, uvx)." >&2
    echo "See references/setup.md in this skill for bootstrap instructions." >&2
    return 1
}

_md_resolve
unset -f _md_resolve
