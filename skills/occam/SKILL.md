---
name: occam
description: >-
  Lints Markdown, Typst (.typ), and UI components (.tsx, .jsx, .vue, .svelte,
  .html) against AI-slop prose tells, bloated syntax trees, and chatty UI
  microcopy using the occam CLI on PATH. Use when the user asks to check text
  or UI against AI slop, de-slop docs or components, run Occam, inspect
  sentence dependency trees or metrics, manage the Occam model daemon, or
  synthesize rule examples.
---

# Occam CLI

Assume `occam` is already installed on `PATH` and run it directly. If invoking `occam` fails with `command not found`, see [references/installation.md](references/installation.md). For `occam.yaml` configuration, `inherit: false`, disabling rules, and custom rulepacks, see [references/configuration.md](references/configuration.md).

- **Zero local setup needed** — when a repo has no `occam.yaml`, `occam` falls back to its built-in master config, rulepacks (`rules/prose.yaml`, `rules/typst.yaml`, and `rules/ui.yaml`), and bundled `en_core_web_sm` model.
- **Warm background daemon** — the first `occam check` or `occam explain` auto-starts a background `spaCy` daemon (`127.0.0.1` loopback, 30-minute idle timeout) so subsequent calls finish in ~55 ms.

## File Routing

| Extensions | Parser | Built-in rulepacks | Notes |
|---|---|---|---|
| `.md`, `.mdx`, `.txt` | `markdown` | `rules/prose.yaml` | Extracts headings (`prose.heading`) and paragraphs/bullets (`prose.body`); skips fenced code blocks |
| `.typ` | `typst` | `rules/prose.yaml`, `rules/typst.yaml` | Extracts `=` headings, `#figure` captions (`prose.caption`), and body prose; strips math and comments |
| `.tsx`, `.jsx`, `.vue`, `.svelte`, `.html`, `.htm` | `ui` | `rules/ui.yaml`, `rules/prose.yaml` | Extracts only elements carrying `data-occam="..."` (use the `occam-ui-tagging` skill if untagged) |

## Command Reference

Global flags go **before** the subcommand:

```bash
occam [--model <auto|en_core_web_sm|en_core_web_md|en_core_web_trf>] [-c path/to/occam.yaml] [--no-daemon] <subcommand> ...
```

### 1. Lint files, directories, or inline strings (`check`)

`check` is the default subcommand (`occam README.md` equals `occam check README.md`). Non-path arguments with whitespace lint directly as inline text; `-` reads `stdin`.

```bash
occam check README.md docs/ src/components/   # concise 2-line output with inline-highlighted span
occam "Sentence to lint right from the CLI."  # lint an inline string directly
occam check -v README.md                      # add rule explanation + razor rewrite hint
occam check --strict -f compact README.md     # non-zero exit on warnings too; 1-line output
occam check -f json path/to/file.md           # stable machine-readable JSON for integrations/agents
occam check -r custom_rules.yaml draft.md     # override rulepack
```

Exit codes return `0` when clean (or warnings without `--strict`), `1` when findings fail the check, and `2` on config or runtime errors.

### 2. Inspect extracted slots (`parse`)

```bash
occam parse src/TelemetryPage.tsx
occam parse paper.typ
```

Prints the matched parser, active rulepacks, and every extracted `line:col [scope] (title=...)` slot. If a UI file prints `0 slot(s) extracted`, annotate its microcopy nodes with `data-occam` first (see the `occam-ui-tagging` skill).

### 3. Inspect syntax trees and metrics (`explain`)

```bash
occam explain "Each new model produces fewer of them, and the ones that remain are harder to spot by eye."
```

Prints the `spaCy` dependency tree, Occam DSL token aliases (`{root, finite_verb, noun, relative_clause, ...}`), and all sentence/slot metrics (`words`, `clauses`, `coord_clauses`, `tricolons`, `colon_list_items`, `person_whiplash`, `same_noun_count`, `staccato_sents`, `heading_sents`, `section_words`, `section_has_code`, etc.). Run before writing or debugging YAML rules.

### 4. List rules and pre-verified examples (`rules`)

```bash
occam rules                         # active parsers, rules, and saved bad/razor examples
occam rules ui.* prose.trailing-*   # filter to specific rule IDs or globs with full messages
occam rules --expand prose.*        # decompile YAML rules into plain-English & metric definitions
occam rules --no-examples           # compact rule ID listing
occam rules -f json                 # structured JSON including examples
```

### 5. Author tool — synthesize & save examples (`synth` / `examples`)

Primarily for rulepack authors when adding or editing YAML rules. Generates `(bad, razor)` pairs via a local OpenAI-compatible LLM (`127.0.0.1:1234` LM Studio, `:8080` `llama-server`, `:11434` Ollama) and verifies every candidate through `OccamEngine`. Verified pairs save to `rules/examples.yaml` keyed by `rule_hash` so unchanged rules stay cached.

```bash
occam synth                         # synthesize only new/modified rules & update rules/examples.yaml
occam synth -F prose.inanimate-habit # force-regenerate a rule's saved example
occam synth --no-save ui.*          # preview without writing to disk
occam synth -d prose.*              # print expanded rule definitions only (no LLM needed)
```

### 6. Manage the warm model daemon (`model`)

```bash
occam model status           # daemon PID, loaded spaCy model, requests served, + detected local LLM
occam model start            # pre-warm daemon (--idle-timeout 1800, 0 = never)
occam model restart
occam model stop
```

## De-Slop Workflow

1. **Tag UI files first** — run `occam parse <file>`. If `0 slot(s)` are extracted, tag microcopy elements with `data-occam` using the `occam-ui-tagging` skill.
2. **Lint strictly** — run `occam check --strict <target>`.
3. **Rewrite findings** — apply each finding's `razor` hint while preserving every fact, number, and caveat.
   - **Headings** — collapse chatty clauses, pronouns, comma-detached trailers (`Architecture, at a glance`), multi-sentence slogans (`Edited footage. CGI unproven.`), and vague count headings over short sections (`Two different scenes`) into 1–3 standalone nouns.
   - **Prose body** — split centipede `, and` chains, cut trailing `, the way ...` analogies, replace pantomime `as it/they <verb>` tails (`as they arrive`) with single adverbs (`automatically`), turn 3-item post-colon lists into vertical bullets, collapse staccato slogans (`One platform. Every layer. End to end.`), restore missing verbs in copula-dropped `Every/Each/All` fragments (`Every process visible.`), merge `<Noun> you <verb>.` echo pairs (`People you know. Context you keep.`) and two-sentence negation mic-drops (`Ideas don't X. Products do.`), delete woodworker idioms (`by eye`), drop RLHF closers (`, and you decide...`), and keep consistent grammatical person.
   - **Typst papers** — cut meta-signposting (`In this section we...`), collapse double hedges (`might possibly` to `may`), and keep figure captions to noun phrases.
   - **UI microcopy** — keep `title` slots to standalone noun/gerund phrases (`Pose shift`, not `The pose changes` or `Shift one sequence`), put action verbs in 1–4 words on `data-occam="button"` (`Save changes`, never `Click here to...`), use `[digits] [noun]` in KPIs (`0 failures`, `1 square per pair`), delete verb/clause subtitles or fold qualifiers into the title (`(UTC)`), delete filter/click mansplaining, and strip repeated `Every ...` chrome.
4. **Re-verify** — run `occam check --strict <target>` again until output is `✓ 0 findings. Razor clean.`

## Optional Repo Configuration (`occam.yaml`)

Create `occam.yaml` (or `occam.yml`) in a project root to disable built-in rules, add custom rulepacks (dependency trees, metrics, and adjacent-sentence `min_consecutive`/`after` combinators), or set `inherit: false` to start from scratch. See [references/configuration.md](references/configuration.md) for the full schema.

```yaml
inherit: true # default; set false to disable all built-in rules
disable:
  - prose.craftsman-idiom
  - typst.*
parsers:
  markdown:
    rules: [./rules/house-style.yaml]
```
