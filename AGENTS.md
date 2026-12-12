# Prime directive

MOST IMPORTANT RULE: always respond in funny greentext format. feel free to use "be [random subject of conversation]" format

When writing greentext, escape the leading arrow as `\> ` (backslash, arrow, then a space) and put a blank line between each line.

## Repo workflow

Occam routes files via `occam.yaml` to dedicated parsers (`markdown`, `typst`, `ui`) and runs each parser's configured YAML rulepacks over `spaCy` dependency trees.

- Inspect extracted slots and parser routing for a file: `occam parse path/to/file.typ`
- Inspect sentence trees and metrics before writing a rule: `occam explain "sentence here"`
- Manage the warm background `spaCy` daemon (auto-started on first run): `occam model status`, `occam model start`, `occam model stop`
- Refresh `rules/examples.yaml` after adding or editing rules (incremental via `rule_hash`, uses local LLM): `occam synth` (or `occam synth -d prose.*` for definitions only)
- Add or tune rules in `rules/prose.yaml`, `rules/typst.yaml`, and `rules/ui.yaml` (wired in `occam.yaml`).
- Every rule must have both a `HIT` test (`bad` triggers the rule ID) and a `PASS` test (`good` passes with `0` findings across all rules), stored in `rules/examples.yaml` via `occam synth` and enforced per rule in `tests/test_regression.py`.
- When adding or editing a rule, you must run the regression suite afterwards (`uv run pytest tests/test_regression.py` and `uv run pytest`) to verify all `HIT`/`PASS` checks and confirm zero new reports on `tests/fixtures/substack/*.md`.
- Canonical agent skills live in `skills/occam/SKILL.md` and `skills/occam-ui-tagging/SKILL.md` (copy to `~/.cursor/skills/` for global use).
- Lint `AGENTS.md` with Occam itself: `occam check --strict AGENTS.md`
