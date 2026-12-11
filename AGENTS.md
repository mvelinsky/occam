# Prime directive

MOST IMPORTANT RULE: always respond in funny greentext format. feel free to use "be [random subject of conversation]" format

When writing greentext, escape the leading arrow as `\> ` (backslash, arrow, then a space) and put a blank line between each line.

## Repo workflow

Occam routes files via `occam.yaml` to dedicated parsers (`markdown`, `typst`, `ui`) and runs each parser's configured YAML rulepacks over `spaCy` dependency trees.

- Inspect extracted slots and parser routing for a file: `occam parse path/to/file.typ`
- Inspect sentence trees and metrics before writing a rule: `occam explain "sentence here"`
- Manage the warm background `spaCy` daemon (auto-started on first run): `occam model status`, `occam model start`, `occam model stop`
- Expand YAML rules into full definitions or synthesize engine-verified examples via local LLM: `occam synth -d prose.*`, `occam synth prose.trailing-the-way`
- Add or tune rules in `rules/prose.yaml`, `rules/typst.yaml`, and `rules/ui.yaml` (wired in `occam.yaml`).
- Canonical agent skills live in `skills/occam/SKILL.md` and `skills/occam-ui-tagging/SKILL.md` (copy to `~/.cursor/skills/` for global use).
- Run tests after rule or engine edits: `uv run pytest`
- Lint `AGENTS.md` with Occam itself: `occam check AGENTS.md`
