# Configuring Occam (`occam.yaml`)

Occam works with zero config by falling back to its built-in rulepacks. Place an `occam.yaml` (or `occam.yml`, `.occam.yaml`, `.occam.yml`) in a repository root when you want to customize rules, disable specific checks, or add house-style rulepacks.

Occam discovers the nearest config file walking upward from the checked path, or you can pass `-c path/to/occam.yaml`.

## Inheriting vs. Replacing Built-in Rules (`inherit`)

By default, `inherit: true` merges your project config on top of Occam's built-in parsers and rulepacks:

```yaml
# occam.yaml (inherit: true is the default)
disable:
  - prose.craftsman-idiom
  - typst.*

parsers:
  markdown:
    rules: [./rules/house-style.yaml]
```

- Built-in parsers (`markdown`, `typst`, `ui`) and their default rulepacks stay active.
- Extra `rules:` entries are appended to the built-in rules for that parser.
- `disable:` and `ignore:` entries merge with the built-in defaults.

Set `inherit: false` to start from a blank slate with **zero** built-in rules or parsers:

```yaml
inherit: false

parsers:
  markdown:
    extensions: [.md, .mdx]
    rules: [./rules/house-style.yaml]
```

## Disabling Rules (`disable`)

Disable rules globally under top-level `disable:` or per parser under `parsers.<kind>.disable:`. Both exact rule IDs and `fnmatch` globs are supported:

```yaml
disable:
  - prose.craftsman-idiom
  - prose.trailing-*
  - typst.*
```

Run `occam rules --no-examples` to list all active rule IDs after config resolution.

## Writing Custom Rules

You can define custom rules directly inline under top-level `rules:` in `occam.yaml`, or load separate YAML rulepack files via `parsers.<kind>.rules:`:

```yaml
rules:
  - id: house.no-synergy
    severity: error
    scope: [prose.body, prose.heading]
    tree: "@synergy|leverage"
    message: "Drop corporate buzzwords."
    fix: "Name the concrete mechanism."
```

Inspect any sentence's dependency tree and available metrics before authoring a rule:

```bash
occam explain "Your example sentence here."
```

## Tree DSL Reference (`tree` / `not_tree`)

Occam compiles readable syntax-tree expressions into `spaCy` `DependencyMatcher` patterns.

### Token Selectors

| Syntax | Meaning | Example |
|---|---|---|
| `'word'` / `'a\|b'` | Lowercase exact token or alternation | `'and\|so\|but'`, `'by eye'` (multi-word phrase) |
| `@lemma` / `@a\|b` | Lemma match (hits all inflections) | `@leverage\|synergize` |
| `/regex/` | Regex on lowercase token text | `/^(foo\|bar)$/` |
| `alias` | Built-in grammar alias | `finite_verb`, `noun`, `relative_clause` |
| `a+b` | Intersect selectors on one token | `lexical_verb+@leverage`, `noun+subject` |
| `[ATTR=VAL]` | Raw spaCy escape hatch (UPPERCASE keys) | `[POS IN (ADP,ADV)]` |

Built-in grammar and semantic aliases:

```text
any (*)  word  punct  number
noun  common_noun  proper_noun  concrete_noun  human_role
verb  lexical_verb  aux  finite_verb  clause_head  noun_starved_verb  past_verb  action_finite_verb
participle  past_participle  gerund  infinitive
pronoun  second_person  empty_anaphor  anaphor_subject  slogan_lead
adjective  adverb  preposition  determiner  conjunction  subordinator  wh_word
root  subject  passive_subject  object
relative_clause  subordinate_clause  clause_modifier  bare_adverbial_np
```

### Operators & Branching

| Operator | Meaning |
|---|---|
| `>` / `>dep` / `>d1\|d2` | Direct syntactic child (optionally filtered by `dep`, e.g. `>dobj`, `>prep`, `>nsubj\|nsubjpass`) |
| `>>` / `>>dep` | Descendant anywhere in subtree |
| `<` / `<<` | Direct head / ancestor |
| `.` | Immediately followed by next token |
| `..` (or `.*`) | Followed later in sentence |
| `~+` | Right sibling under a shared head |
| `( ... )` | Attach multiple branches to one node: `'ones' (> 'the') (> relative_clause)` |

### Combining Conditions & Metrics (`all` / `any` / `metric`)

Use top-level `tree:` for single-pattern rules, or `all:` (AND) and `any:` (OR) with `tree`, `not_tree`, and `metric` entries:

```yaml
rules:
  - id: house.comma-plus
    severity: warning
    scope: [prose.body]
    all:
      - tree: "',' . 'plus'"
      - not_tree: "'plus' . 'or' . 'minus'"
      - metric: "words >= 10"
    message: "Avoid bolted-on ', plus' clauses."
    fix: "Start a new sentence."
```

Available `metric` variables and functions:

```text
words  chars  clauses  coord_clauses  subord_clauses
verbs  finite_verbs  nouns  pronouns  root_index  tree_depth
tricolons  colon_list_words  colon_list_items  noun_pile_max
anaphor_subject_conj  pronoun_starved_conj  person_whiplash
same_noun_count  staccato_sents  title_overlap
view_lemma_count('x')  view_word_count('x')
```

### Multi-Sentence Sequences (`min_consecutive` and `after`)

By default, sentence-level rules inspect one sentence at a time. Two optional keys match patterns across immediately adjacent sentences inside the same slot (including `ui.*` slots):

- `min_consecutive: 2` (or higher integer) holds fire unless 2+ consecutive sentences in a row match the rule's conditions:

```yaml
rules:
  - id: house.contact-clause-echo
    scope: [prose.*, ui.*]
    severity: warning
    min_consecutive: 2
    all:
      - metric: "words <= 5"
      - not_tree: "object"
      - tree: "[IS_SENT_START=true & POS IN (NOUN,PROPN)] . 'you|we' < action_finite_verb"
    message: "Repeated '<Noun> you <verb>.' fragments back-to-back."
    fix: "State the action in one complete sentence."
```

- `after:` requires the immediately preceding sentence (`sents[i - 1]`) to match either an inline condition block (`tree`, `not_tree`, `metric`, `all`, `any`) or another rule's ID string:

```yaml
rules:
  - id: house.negation-do-micdrop
    scope: [prose.*, ui.*]
    severity: warning
    after:
      tree: "[DEP=neg]"
    all:
      - metric: "words <= 4"
      - tree: "root+@do|can|will >nsubj noun"
      - not_tree: "object"
      - not_tree: "[DEP=neg]"
    message: "Two-sentence setup-and-payoff ('X don't Y. Z do.')."
    fix: "Fold into one direct sentence."

  - id: house.followup-after-rule
    scope: [prose.body]
    after: prose.dramatic-fragment
    tree: "root+noun"
    message: "Noun fragment immediately after a dramatic fragment."
```

## Rule Schema Reference

| Key | Default | Description |
|---|---|---|
| `id` | required | Unique dotted identifier (`prose.my-rule`, `house.no-foo`) |
| `scope` | `["prose.*"]` | Target slot globs (`prose.body`, `prose.heading`, `prose.caption`, `ui.*`, etc.) |
| `severity` | `"warning"` | `"error"`, `"warning"`, or `"info"` |
| `level` | `"sentence"` | `"sentence"` (per `doc.sents` span) or `"slot"` (entire paragraph/slot span at once) |
| `once_per_file` | `false` | Emit at most one finding per file for this rule |
| `min_consecutive` | `1` | Require \(N \ge 2\) adjacent sentences in the same slot to match in a row |
| `after` | `null` | Require `sents[i - 1]` to match an inline `{tree, not_tree, metric, all, any}` block or a rule ID string |
| `tree` / `not_tree` / `metric` | `null` | Single-condition shorthand (normalized into `all`) |
| `all` / `any` | `[]` | Boolean AND / OR lists of `{tree}` / `{not_tree}` / `{metric}` conditions |
| `allow` | `[]` | Case-insensitive substring exceptions suppressing the rule |
| `message` | required | Diagnostic explanation shown in `occam check -v` and `occam rules` |
| `fix` | `null` | Actionable `razor:` rewrite guidance |

## Config Schema Reference

| Key | Default | Description |
|---|---|---|
| `inherit` | `true` | Merge with built-in parsers and rules (`false` disables all built-ins) |
| `model` | `auto` | Preferred spaCy model (`auto`, `en_core_web_sm`, `en_core_web_md`, `en_core_web_trf`) |
| `rules` | `[]` | Inline custom rule definitions applied to matching parser scopes |
| `parsers.<kind>.extensions` | built-in | File extensions routed to `markdown`, `typst`, or `ui` |
| `parsers.<kind>.rules` | built-in | List of rule YAML paths (resolved relative to `occam.yaml`, then built-in root) |
| `parsers.ui.attribute` | `data-occam` | HTML/JSX/Vue attribute marking linted UI microcopy slots |
| `parsers.<kind>.disable` | `[]` | Rule IDs or globs disabled for that parser only |
| `disable` | `[]` | Rule IDs or globs disabled across all parsers |
| `ignore` | `[node_modules, .venv, dist, build, target]` | Directory or path segments skipped during recursive checks |
