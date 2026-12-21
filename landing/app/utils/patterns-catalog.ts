// Auto-generated from OccamEngine + rules/*.yaml + rules/examples.yaml
// Run `python scripts/build_patterns_catalog.py` to regenerate.
import type { Token } from './occam-types'

export interface PatternCondition {
  group?: 'all' | 'any' | 'after'
  kind: 'tree' | 'not_tree' | 'metric'
  expr: string
  values?: Record<string, number>
}

export interface SyntaxPattern {
  id: string
  pack: 'prose' | 'ui' | 'typst'
  severity: 'error' | 'warning' | 'info'
  scope: string[]
  level?: 'sentence' | 'slot'
  minConsecutive?: number
  message: string
  fix: string
  bad: string
  good: string
  matchedText: string
  pairedTitle?: string
  tokens: Token[]
  matchedTokens: number[]
  conditions: PatternCondition[]
}

export const SYNTAX_PATTERNS: SyntaxPattern[] = [
  {
    "id": "prose.heading-pronoun-or-clause",
    "pack": "prose",
    "severity": "error",
    "scope": [
      "prose.heading",
      "ui.title",
      "ui.heading"
    ],
    "message": "Headings belong in a Table of Contents: use standalone nouns, not pronouns ('Where they disagree', 'Can we test the walk?') or chatty clauses.",
    "fix": "Collapse to 1–3 concrete nouns (e.g. 'Differences', 'Architecture', 'Limits').",
    "bad": "Where they disagree about system architecture",
    "good": "Architecture disagreements",
    "matchedText": "they",
    "tokens": [
      {
        "i": 0,
        "text": "Where",
        "ws": " ",
        "lemma": "where",
        "pos": "SCONJ",
        "tag": "WRB",
        "dep": "advmod",
        "head": 2,
        "aliases": []
      },
      {
        "i": 1,
        "text": "they",
        "ws": " ",
        "lemma": "they",
        "pos": "PRON",
        "tag": "PRP",
        "dep": "nsubj",
        "head": 2,
        "aliases": []
      },
      {
        "i": 2,
        "text": "disagree",
        "ws": " ",
        "lemma": "disagree",
        "pos": "VERB",
        "tag": "VBP",
        "dep": "ROOT",
        "head": 2,
        "aliases": []
      },
      {
        "i": 3,
        "text": "about",
        "ws": " ",
        "lemma": "about",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 2,
        "aliases": []
      },
      {
        "i": 4,
        "text": "system",
        "ws": " ",
        "lemma": "system",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "compound",
        "head": 5,
        "aliases": []
      },
      {
        "i": 5,
        "text": "architecture",
        "ws": "",
        "lemma": "architecture",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "pobj",
        "head": 3,
        "aliases": []
      }
    ],
    "matchedTokens": [
      0,
      1
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "'i|me|mine|we|us|our|ours|you|they|them|their|theirs|it|its|this|that|these|those'"
      },
      {
        "kind": "tree",
        "expr": "wh_word"
      },
      {
        "kind": "tree",
        "expr": "subordinator"
      }
    ]
  },
  {
    "id": "prose.heading-comma-aside",
    "pack": "prose",
    "severity": "error",
    "scope": [
      "prose.heading",
      "ui.title",
      "ui.heading"
    ],
    "message": "Comma-detached trailer in heading ('The flow, in one loop', 'Architecture, at a glance') adds magazine-subhead throat-clearing.",
    "fix": "Fold into one noun phrase without a comma ('Single-loop flow', 'Architecture overview') — commas in headings are only for 'A, B, and C' lists.",
    "bad": "The flow, in one loop",
    "good": "Single-loop flow",
    "matchedText": ", in",
    "tokens": [
      {
        "i": 0,
        "text": "The",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 1,
        "aliases": []
      },
      {
        "i": 1,
        "text": "flow",
        "ws": "",
        "lemma": "flow",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "ROOT",
        "head": 1,
        "aliases": []
      },
      {
        "i": 2,
        "text": ",",
        "ws": " ",
        "lemma": ",",
        "pos": "PUNCT",
        "tag": ",",
        "dep": "punct",
        "head": 1,
        "aliases": []
      },
      {
        "i": 3,
        "text": "in",
        "ws": " ",
        "lemma": "in",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 1,
        "aliases": []
      },
      {
        "i": 4,
        "text": "one",
        "ws": " ",
        "lemma": "one",
        "pos": "NUM",
        "tag": "CD",
        "dep": "nummod",
        "head": 5,
        "aliases": []
      },
      {
        "i": 5,
        "text": "loop",
        "ws": "",
        "lemma": "loop",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "pobj",
        "head": 3,
        "aliases": []
      }
    ],
    "matchedTokens": [
      2,
      3
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "',' . *"
      },
      {
        "kind": "tree",
        "expr": "',' . [POS IN (ADP,ADV,VERB,SCONJ)]"
      },
      {
        "kind": "not_tree",
        "expr": "'and|or'"
      }
    ]
  },
  {
    "id": "prose.inanimate-habit",
    "pack": "prose",
    "severity": "warning",
    "scope": [
      "prose.*"
    ],
    "message": "Dead text/code does not have human 'habits' or 'desires' — models and authors do.",
    "fix": "Use 'patterns in LLM text' or attribute the habit to the model/author.",
    "bad": "The documentation contains a belief of file that the user must read every line before execution, causing unexpected behavior when the script processes large datasets.",
    "good": "The documentation states that users must read every line before execution, causing unexpected behavior when the script processes large datasets.",
    "matchedText": "belief of file",
    "tokens": [
      {
        "i": 0,
        "text": "The",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 1,
        "aliases": []
      },
      {
        "i": 1,
        "text": "documentation",
        "ws": " ",
        "lemma": "documentation",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 2,
        "aliases": []
      },
      {
        "i": 2,
        "text": "contains",
        "ws": " ",
        "lemma": "contain",
        "pos": "VERB",
        "tag": "VBZ",
        "dep": "ROOT",
        "head": 2,
        "aliases": []
      },
      {
        "i": 3,
        "text": "a",
        "ws": " ",
        "lemma": "a",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 4,
        "aliases": []
      },
      {
        "i": 4,
        "text": "belief",
        "ws": " ",
        "lemma": "belief",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "dobj",
        "head": 2,
        "aliases": []
      },
      {
        "i": 5,
        "text": "of",
        "ws": " ",
        "lemma": "of",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 4,
        "aliases": []
      },
      {
        "i": 6,
        "text": "file",
        "ws": " ",
        "lemma": "file",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "pobj",
        "head": 5,
        "aliases": []
      },
      {
        "i": 7,
        "text": "that",
        "ws": " ",
        "lemma": "that",
        "pos": "PRON",
        "tag": "WDT",
        "dep": "mark",
        "head": 11,
        "aliases": []
      },
      {
        "i": 8,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 9,
        "aliases": []
      },
      {
        "i": 9,
        "text": "user",
        "ws": " ",
        "lemma": "user",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 11,
        "aliases": []
      },
      {
        "i": 10,
        "text": "must",
        "ws": " ",
        "lemma": "must",
        "pos": "AUX",
        "tag": "MD",
        "dep": "aux",
        "head": 11,
        "aliases": []
      },
      {
        "i": 11,
        "text": "read",
        "ws": " ",
        "lemma": "read",
        "pos": "VERB",
        "tag": "VB",
        "dep": "acl",
        "head": 4,
        "aliases": []
      },
      {
        "i": 12,
        "text": "every",
        "ws": " ",
        "lemma": "every",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 13,
        "aliases": []
      },
      {
        "i": 13,
        "text": "line",
        "ws": " ",
        "lemma": "line",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "dobj",
        "head": 11,
        "aliases": []
      },
      {
        "i": 14,
        "text": "before",
        "ws": " ",
        "lemma": "before",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 11,
        "aliases": []
      },
      {
        "i": 15,
        "text": "execution",
        "ws": "",
        "lemma": "execution",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "pobj",
        "head": 14,
        "aliases": []
      },
      {
        "i": 16,
        "text": ",",
        "ws": " ",
        "lemma": ",",
        "pos": "PUNCT",
        "tag": ",",
        "dep": "punct",
        "head": 11,
        "aliases": []
      },
      {
        "i": 17,
        "text": "causing",
        "ws": " ",
        "lemma": "cause",
        "pos": "VERB",
        "tag": "VBG",
        "dep": "advcl",
        "head": 11,
        "aliases": []
      },
      {
        "i": 18,
        "text": "unexpected",
        "ws": " ",
        "lemma": "unexpected",
        "pos": "ADJ",
        "tag": "JJ",
        "dep": "amod",
        "head": 19,
        "aliases": []
      },
      {
        "i": 19,
        "text": "behavior",
        "ws": " ",
        "lemma": "behavior",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "dobj",
        "head": 17,
        "aliases": []
      },
      {
        "i": 20,
        "text": "when",
        "ws": " ",
        "lemma": "when",
        "pos": "SCONJ",
        "tag": "WRB",
        "dep": "advmod",
        "head": 23,
        "aliases": []
      },
      {
        "i": 21,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 22,
        "aliases": []
      },
      {
        "i": 22,
        "text": "script",
        "ws": " ",
        "lemma": "script",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 23,
        "aliases": []
      },
      {
        "i": 23,
        "text": "processes",
        "ws": " ",
        "lemma": "process",
        "pos": "VERB",
        "tag": "VBZ",
        "dep": "advcl",
        "head": 17,
        "aliases": []
      },
      {
        "i": 24,
        "text": "large",
        "ws": " ",
        "lemma": "large",
        "pos": "ADJ",
        "tag": "JJ",
        "dep": "amod",
        "head": 25,
        "aliases": []
      },
      {
        "i": 25,
        "text": "datasets",
        "ws": "",
        "lemma": "dataset",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "dobj",
        "head": 23,
        "aliases": []
      },
      {
        "i": 26,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 2,
        "aliases": []
      }
    ],
    "matchedTokens": [
      4,
      5,
      6
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "@habit|desire|intention|belief|instinct > 'of' > @text|prose|code|file|document|output|script"
      }
    ]
  },
  {
    "id": "prose.trailing-the-way",
    "pack": "prose",
    "severity": "warning",
    "scope": [
      "prose.body"
    ],
    "message": "Trailing ', the way [X does Y]' bolted onto an already full sentence causes a garden-path reread.",
    "fix": "Split into two sentences or cut the analogy.",
    "bad": "The documentation explains how to configure the database server, the way it handles connection pooling requires careful tuning for production workloads.",
    "good": "The documentation explains how to configure the database server. It handles connection pooling, which requires careful tuning for production workloads.",
    "matchedText": ", the way it handles",
    "tokens": [
      {
        "i": 0,
        "text": "The",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 1,
        "aliases": []
      },
      {
        "i": 1,
        "text": "documentation",
        "ws": " ",
        "lemma": "documentation",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 2,
        "aliases": []
      },
      {
        "i": 2,
        "text": "explains",
        "ws": " ",
        "lemma": "explain",
        "pos": "VERB",
        "tag": "VBZ",
        "dep": "ROOT",
        "head": 2,
        "aliases": []
      },
      {
        "i": 3,
        "text": "how",
        "ws": " ",
        "lemma": "how",
        "pos": "SCONJ",
        "tag": "WRB",
        "dep": "advmod",
        "head": 5,
        "aliases": []
      },
      {
        "i": 4,
        "text": "to",
        "ws": " ",
        "lemma": "to",
        "pos": "PART",
        "tag": "TO",
        "dep": "aux",
        "head": 5,
        "aliases": []
      },
      {
        "i": 5,
        "text": "configure",
        "ws": " ",
        "lemma": "configure",
        "pos": "VERB",
        "tag": "VB",
        "dep": "xcomp",
        "head": 2,
        "aliases": []
      },
      {
        "i": 6,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 8,
        "aliases": []
      },
      {
        "i": 7,
        "text": "database",
        "ws": " ",
        "lemma": "database",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "compound",
        "head": 8,
        "aliases": []
      },
      {
        "i": 8,
        "text": "server",
        "ws": "",
        "lemma": "server",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "dobj",
        "head": 5,
        "aliases": []
      },
      {
        "i": 9,
        "text": ",",
        "ws": " ",
        "lemma": ",",
        "pos": "PUNCT",
        "tag": ",",
        "dep": "punct",
        "head": 8,
        "aliases": []
      },
      {
        "i": 10,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 11,
        "aliases": []
      },
      {
        "i": 11,
        "text": "way",
        "ws": " ",
        "lemma": "way",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 16,
        "aliases": []
      },
      {
        "i": 12,
        "text": "it",
        "ws": " ",
        "lemma": "it",
        "pos": "PRON",
        "tag": "PRP",
        "dep": "nsubj",
        "head": 13,
        "aliases": []
      },
      {
        "i": 13,
        "text": "handles",
        "ws": " ",
        "lemma": "handle",
        "pos": "VERB",
        "tag": "VBZ",
        "dep": "relcl",
        "head": 11,
        "aliases": []
      },
      {
        "i": 14,
        "text": "connection",
        "ws": " ",
        "lemma": "connection",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "compound",
        "head": 15,
        "aliases": []
      },
      {
        "i": 15,
        "text": "pooling",
        "ws": " ",
        "lemma": "pooling",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "dobj",
        "head": 13,
        "aliases": []
      },
      {
        "i": 16,
        "text": "requires",
        "ws": " ",
        "lemma": "require",
        "pos": "VERB",
        "tag": "VBZ",
        "dep": "ccomp",
        "head": 2,
        "aliases": []
      },
      {
        "i": 17,
        "text": "careful",
        "ws": " ",
        "lemma": "careful",
        "pos": "ADJ",
        "tag": "JJ",
        "dep": "amod",
        "head": 18,
        "aliases": []
      },
      {
        "i": 18,
        "text": "tuning",
        "ws": " ",
        "lemma": "tuning",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "dobj",
        "head": 16,
        "aliases": []
      },
      {
        "i": 19,
        "text": "for",
        "ws": " ",
        "lemma": "for",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 18,
        "aliases": []
      },
      {
        "i": 20,
        "text": "production",
        "ws": " ",
        "lemma": "production",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "compound",
        "head": 21,
        "aliases": []
      },
      {
        "i": 21,
        "text": "workloads",
        "ws": "",
        "lemma": "workload",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "pobj",
        "head": 19,
        "aliases": []
      },
      {
        "i": 22,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 2,
        "aliases": []
      }
    ],
    "matchedTokens": [
      9,
      10,
      11,
      13,
      16
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "',' . 'the way' .. finite_verb"
      },
      {
        "kind": "metric",
        "expr": "words >= 18",
        "values": {
          "words": 21
        }
      }
    ]
  },
  {
    "id": "prose.eli5-same-echo",
    "pack": "prose",
    "severity": "warning",
    "scope": [
      "prose.body"
    ],
    "message": "Circular 'same X -> same Y' taboo-game explanation of a standard concept.",
    "fix": "Name the concept directly ('Deterministic:') and state only the new information.",
    "bad": "The same input always produces the same output, which is why deterministic systems are so reliable for production pipelines.",
    "good": "Deterministic systems produce identical outputs from identical inputs, making them reliable for production pipelines.",
    "matchedText": "The same input always produces the same output, which is why deterministic systems are so reliable for production pipelines.",
    "tokens": [
      {
        "i": 0,
        "text": "The",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 2,
        "aliases": []
      },
      {
        "i": 1,
        "text": "same",
        "ws": " ",
        "lemma": "same",
        "pos": "ADJ",
        "tag": "JJ",
        "dep": "amod",
        "head": 2,
        "aliases": []
      },
      {
        "i": 2,
        "text": "input",
        "ws": " ",
        "lemma": "input",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 4,
        "aliases": []
      },
      {
        "i": 3,
        "text": "always",
        "ws": " ",
        "lemma": "always",
        "pos": "ADV",
        "tag": "RB",
        "dep": "advmod",
        "head": 4,
        "aliases": []
      },
      {
        "i": 4,
        "text": "produces",
        "ws": " ",
        "lemma": "produce",
        "pos": "VERB",
        "tag": "VBZ",
        "dep": "ROOT",
        "head": 4,
        "aliases": []
      },
      {
        "i": 5,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 7,
        "aliases": []
      },
      {
        "i": 6,
        "text": "same",
        "ws": " ",
        "lemma": "same",
        "pos": "ADJ",
        "tag": "JJ",
        "dep": "amod",
        "head": 7,
        "aliases": []
      },
      {
        "i": 7,
        "text": "output",
        "ws": "",
        "lemma": "output",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "dobj",
        "head": 4,
        "aliases": []
      },
      {
        "i": 8,
        "text": ",",
        "ws": " ",
        "lemma": ",",
        "pos": "PUNCT",
        "tag": ",",
        "dep": "punct",
        "head": 7,
        "aliases": []
      },
      {
        "i": 9,
        "text": "which",
        "ws": " ",
        "lemma": "which",
        "pos": "PRON",
        "tag": "WDT",
        "dep": "nsubj",
        "head": 10,
        "aliases": []
      },
      {
        "i": 10,
        "text": "is",
        "ws": " ",
        "lemma": "be",
        "pos": "AUX",
        "tag": "VBZ",
        "dep": "relcl",
        "head": 7,
        "aliases": []
      },
      {
        "i": 11,
        "text": "why",
        "ws": " ",
        "lemma": "why",
        "pos": "SCONJ",
        "tag": "WRB",
        "dep": "advmod",
        "head": 14,
        "aliases": []
      },
      {
        "i": 12,
        "text": "deterministic",
        "ws": " ",
        "lemma": "deterministic",
        "pos": "ADJ",
        "tag": "JJ",
        "dep": "amod",
        "head": 13,
        "aliases": []
      },
      {
        "i": 13,
        "text": "systems",
        "ws": " ",
        "lemma": "system",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "nsubj",
        "head": 14,
        "aliases": []
      },
      {
        "i": 14,
        "text": "are",
        "ws": " ",
        "lemma": "be",
        "pos": "AUX",
        "tag": "VBP",
        "dep": "ccomp",
        "head": 10,
        "aliases": []
      },
      {
        "i": 15,
        "text": "so",
        "ws": " ",
        "lemma": "so",
        "pos": "ADV",
        "tag": "RB",
        "dep": "advmod",
        "head": 16,
        "aliases": []
      },
      {
        "i": 16,
        "text": "reliable",
        "ws": " ",
        "lemma": "reliable",
        "pos": "ADJ",
        "tag": "JJ",
        "dep": "acomp",
        "head": 14,
        "aliases": []
      },
      {
        "i": 17,
        "text": "for",
        "ws": " ",
        "lemma": "for",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 16,
        "aliases": []
      },
      {
        "i": 18,
        "text": "production",
        "ws": " ",
        "lemma": "production",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "compound",
        "head": 19,
        "aliases": []
      },
      {
        "i": 19,
        "text": "pipelines",
        "ws": "",
        "lemma": "pipeline",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "pobj",
        "head": 17,
        "aliases": []
      },
      {
        "i": 20,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 4,
        "aliases": []
      }
    ],
    "matchedTokens": [],
    "conditions": [
      {
        "kind": "metric",
        "expr": "same_noun_count >= 2",
        "values": {
          "same_noun_count": 2
        }
      }
    ]
  },
  {
    "id": "prose.clause-centipede",
    "pack": "prose",
    "severity": "warning",
    "scope": [
      "prose.body"
    ],
    "message": "3+ finite clauses duct-taped with ', and' / ', so' / ', but' into one centipede sentence.",
    "fix": "Split at the conjunction.",
    "bad": "The build pipeline compiles the modules, and the test suite runs against them, so the deployment script pushes to production if all checks pass.",
    "good": "The build pipeline compiles the modules. The test suite runs against them, and the deployment script pushes to production if all checks pass.",
    "matchedText": "The build pipeline compiles the modules, and the test suite runs against them, so the deployment script pushes to production if all checks pass.",
    "tokens": [
      {
        "i": 0,
        "text": "The",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 2,
        "aliases": []
      },
      {
        "i": 1,
        "text": "build",
        "ws": " ",
        "lemma": "build",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "compound",
        "head": 2,
        "aliases": []
      },
      {
        "i": 2,
        "text": "pipeline",
        "ws": " ",
        "lemma": "pipeline",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 3,
        "aliases": []
      },
      {
        "i": 3,
        "text": "compiles",
        "ws": " ",
        "lemma": "compile",
        "pos": "VERB",
        "tag": "VBZ",
        "dep": "ROOT",
        "head": 3,
        "aliases": []
      },
      {
        "i": 4,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 5,
        "aliases": []
      },
      {
        "i": 5,
        "text": "modules",
        "ws": "",
        "lemma": "module",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "dobj",
        "head": 3,
        "aliases": []
      },
      {
        "i": 6,
        "text": ",",
        "ws": " ",
        "lemma": ",",
        "pos": "PUNCT",
        "tag": ",",
        "dep": "punct",
        "head": 3,
        "aliases": []
      },
      {
        "i": 7,
        "text": "and",
        "ws": " ",
        "lemma": "and",
        "pos": "CCONJ",
        "tag": "CC",
        "dep": "cc",
        "head": 3,
        "aliases": []
      },
      {
        "i": 8,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 10,
        "aliases": []
      },
      {
        "i": 9,
        "text": "test",
        "ws": " ",
        "lemma": "test",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "compound",
        "head": 10,
        "aliases": []
      },
      {
        "i": 10,
        "text": "suite",
        "ws": " ",
        "lemma": "suite",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 11,
        "aliases": []
      },
      {
        "i": 11,
        "text": "runs",
        "ws": " ",
        "lemma": "run",
        "pos": "VERB",
        "tag": "VBZ",
        "dep": "conj",
        "head": 3,
        "aliases": []
      },
      {
        "i": 12,
        "text": "against",
        "ws": " ",
        "lemma": "against",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 11,
        "aliases": []
      },
      {
        "i": 13,
        "text": "them",
        "ws": "",
        "lemma": "they",
        "pos": "PRON",
        "tag": "PRP",
        "dep": "pobj",
        "head": 12,
        "aliases": []
      },
      {
        "i": 14,
        "text": ",",
        "ws": " ",
        "lemma": ",",
        "pos": "PUNCT",
        "tag": ",",
        "dep": "punct",
        "head": 11,
        "aliases": []
      },
      {
        "i": 15,
        "text": "so",
        "ws": " ",
        "lemma": "so",
        "pos": "SCONJ",
        "tag": "IN",
        "dep": "advmod",
        "head": 19,
        "aliases": []
      },
      {
        "i": 16,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 18,
        "aliases": []
      },
      {
        "i": 17,
        "text": "deployment",
        "ws": " ",
        "lemma": "deployment",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "compound",
        "head": 18,
        "aliases": []
      },
      {
        "i": 18,
        "text": "script",
        "ws": " ",
        "lemma": "script",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 19,
        "aliases": []
      },
      {
        "i": 19,
        "text": "pushes",
        "ws": " ",
        "lemma": "push",
        "pos": "VERB",
        "tag": "VBZ",
        "dep": "conj",
        "head": 11,
        "aliases": []
      },
      {
        "i": 20,
        "text": "to",
        "ws": " ",
        "lemma": "to",
        "pos": "PART",
        "tag": "TO",
        "dep": "aux",
        "head": 21,
        "aliases": []
      },
      {
        "i": 21,
        "text": "production",
        "ws": " ",
        "lemma": "production",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "xcomp",
        "head": 19,
        "aliases": []
      },
      {
        "i": 22,
        "text": "if",
        "ws": " ",
        "lemma": "if",
        "pos": "SCONJ",
        "tag": "IN",
        "dep": "mark",
        "head": 25,
        "aliases": []
      },
      {
        "i": 23,
        "text": "all",
        "ws": " ",
        "lemma": "all",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 24,
        "aliases": []
      },
      {
        "i": 24,
        "text": "checks",
        "ws": " ",
        "lemma": "check",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "nsubj",
        "head": 25,
        "aliases": []
      },
      {
        "i": 25,
        "text": "pass",
        "ws": "",
        "lemma": "pass",
        "pos": "VERB",
        "tag": "VBP",
        "dep": "advcl",
        "head": 19,
        "aliases": []
      },
      {
        "i": 26,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 11,
        "aliases": []
      }
    ],
    "matchedTokens": [],
    "conditions": [
      {
        "kind": "metric",
        "expr": "coord_clauses >= 3",
        "values": {
          "coord_clauses": 3
        }
      },
      {
        "kind": "metric",
        "expr": "coord_clauses >= 2 and clauses >= 4 and words >= 22",
        "values": {
          "coord_clauses": 3,
          "clauses": 4,
          "words": 24
        }
      }
    ]
  },
  {
    "id": "prose.inline-colon-list",
    "pack": "prose",
    "severity": "warning",
    "scope": [
      "prose.body"
    ],
    "message": "Long horizontal 3-item list stuffed after a colon instead of a scannable vertical bullet list.",
    "fix": "Break items after ':' into vertical bullets.",
    "bad": "The system validates input by checking three conditions after the colon: the email must contain an '@' symbol, the domain must have at least two dots, and the username cannot exceed thirty characters.",
    "good": "The system validates input by checking three conditions:\n- The email must contain an '@' symbol\n- The domain must have at least two dots\n- The username cannot exceed thirty characters",
    "matchedText": "The system validates input by checking three conditions after the colon: the email must contain an '@' symbol, the domain must have at least two dots, and the username cannot exceed thirty characters.",
    "tokens": [
      {
        "i": 0,
        "text": "The",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 1,
        "aliases": []
      },
      {
        "i": 1,
        "text": "system",
        "ws": " ",
        "lemma": "system",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 2,
        "aliases": []
      },
      {
        "i": 2,
        "text": "validates",
        "ws": " ",
        "lemma": "validate",
        "pos": "VERB",
        "tag": "VBZ",
        "dep": "ccomp",
        "head": 15,
        "aliases": []
      },
      {
        "i": 3,
        "text": "input",
        "ws": " ",
        "lemma": "input",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "dobj",
        "head": 2,
        "aliases": []
      },
      {
        "i": 4,
        "text": "by",
        "ws": " ",
        "lemma": "by",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 2,
        "aliases": []
      },
      {
        "i": 5,
        "text": "checking",
        "ws": " ",
        "lemma": "check",
        "pos": "VERB",
        "tag": "VBG",
        "dep": "pcomp",
        "head": 4,
        "aliases": []
      },
      {
        "i": 6,
        "text": "three",
        "ws": " ",
        "lemma": "three",
        "pos": "NUM",
        "tag": "CD",
        "dep": "nummod",
        "head": 7,
        "aliases": []
      },
      {
        "i": 7,
        "text": "conditions",
        "ws": " ",
        "lemma": "condition",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "dobj",
        "head": 5,
        "aliases": []
      },
      {
        "i": 8,
        "text": "after",
        "ws": " ",
        "lemma": "after",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 5,
        "aliases": []
      },
      {
        "i": 9,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 10,
        "aliases": []
      },
      {
        "i": 10,
        "text": "colon",
        "ws": "",
        "lemma": "colon",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "pobj",
        "head": 8,
        "aliases": []
      },
      {
        "i": 11,
        "text": ":",
        "ws": " ",
        "lemma": ":",
        "pos": "PUNCT",
        "tag": ":",
        "dep": "punct",
        "head": 15,
        "aliases": []
      },
      {
        "i": 12,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 13,
        "aliases": []
      },
      {
        "i": 13,
        "text": "email",
        "ws": " ",
        "lemma": "email",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 15,
        "aliases": []
      },
      {
        "i": 14,
        "text": "must",
        "ws": " ",
        "lemma": "must",
        "pos": "AUX",
        "tag": "MD",
        "dep": "aux",
        "head": 15,
        "aliases": []
      },
      {
        "i": 15,
        "text": "contain",
        "ws": " ",
        "lemma": "contain",
        "pos": "VERB",
        "tag": "VB",
        "dep": "ROOT",
        "head": 15,
        "aliases": []
      },
      {
        "i": 16,
        "text": "an",
        "ws": " ",
        "lemma": "an",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 20,
        "aliases": []
      },
      {
        "i": 17,
        "text": "'",
        "ws": "",
        "lemma": "'",
        "pos": "PUNCT",
        "tag": "``",
        "dep": "punct",
        "head": 20,
        "aliases": []
      },
      {
        "i": 18,
        "text": "@",
        "ws": "",
        "lemma": "@",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nmod",
        "head": 20,
        "aliases": []
      },
      {
        "i": 19,
        "text": "'",
        "ws": " ",
        "lemma": "'",
        "pos": "PUNCT",
        "tag": "''",
        "dep": "punct",
        "head": 20,
        "aliases": []
      },
      {
        "i": 20,
        "text": "symbol",
        "ws": "",
        "lemma": "symbol",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "dobj",
        "head": 15,
        "aliases": []
      },
      {
        "i": 21,
        "text": ",",
        "ws": " ",
        "lemma": ",",
        "pos": "PUNCT",
        "tag": ",",
        "dep": "punct",
        "head": 25,
        "aliases": []
      },
      {
        "i": 22,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 23,
        "aliases": []
      },
      {
        "i": 23,
        "text": "domain",
        "ws": " ",
        "lemma": "domain",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 25,
        "aliases": []
      },
      {
        "i": 24,
        "text": "must",
        "ws": " ",
        "lemma": "must",
        "pos": "AUX",
        "tag": "MD",
        "dep": "aux",
        "head": 25,
        "aliases": []
      },
      {
        "i": 25,
        "text": "have",
        "ws": " ",
        "lemma": "have",
        "pos": "VERB",
        "tag": "VB",
        "dep": "conj",
        "head": 15,
        "aliases": []
      },
      {
        "i": 26,
        "text": "at",
        "ws": " ",
        "lemma": "at",
        "pos": "ADV",
        "tag": "RB",
        "dep": "advmod",
        "head": 27,
        "aliases": []
      },
      {
        "i": 27,
        "text": "least",
        "ws": " ",
        "lemma": "least",
        "pos": "ADV",
        "tag": "RBS",
        "dep": "advmod",
        "head": 28,
        "aliases": []
      },
      {
        "i": 28,
        "text": "two",
        "ws": " ",
        "lemma": "two",
        "pos": "NUM",
        "tag": "CD",
        "dep": "nummod",
        "head": 29,
        "aliases": []
      },
      {
        "i": 29,
        "text": "dots",
        "ws": "",
        "lemma": "dot",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "dobj",
        "head": 25,
        "aliases": []
      },
      {
        "i": 30,
        "text": ",",
        "ws": " ",
        "lemma": ",",
        "pos": "PUNCT",
        "tag": ",",
        "dep": "punct",
        "head": 25,
        "aliases": []
      },
      {
        "i": 31,
        "text": "and",
        "ws": " ",
        "lemma": "and",
        "pos": "CCONJ",
        "tag": "CC",
        "dep": "cc",
        "head": 25,
        "aliases": []
      },
      {
        "i": 32,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 33,
        "aliases": []
      },
      {
        "i": 33,
        "text": "username",
        "ws": " ",
        "lemma": "username",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 36,
        "aliases": []
      },
      {
        "i": 34,
        "text": "can",
        "ws": "",
        "lemma": "can",
        "pos": "AUX",
        "tag": "MD",
        "dep": "aux",
        "head": 36,
        "aliases": []
      },
      {
        "i": 35,
        "text": "not",
        "ws": " ",
        "lemma": "not",
        "pos": "PART",
        "tag": "RB",
        "dep": "neg",
        "head": 36,
        "aliases": []
      },
      {
        "i": 36,
        "text": "exceed",
        "ws": " ",
        "lemma": "exceed",
        "pos": "VERB",
        "tag": "VB",
        "dep": "conj",
        "head": 25,
        "aliases": []
      },
      {
        "i": 37,
        "text": "thirty",
        "ws": " ",
        "lemma": "thirty",
        "pos": "NUM",
        "tag": "CD",
        "dep": "nummod",
        "head": 38,
        "aliases": []
      },
      {
        "i": 38,
        "text": "characters",
        "ws": "",
        "lemma": "character",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "dobj",
        "head": 36,
        "aliases": []
      },
      {
        "i": 39,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 15,
        "aliases": []
      }
    ],
    "matchedTokens": [],
    "conditions": [
      {
        "kind": "metric",
        "expr": "colon_list_words >= 14 and colon_list_items >= 3",
        "values": {
          "colon_list_words": 22,
          "colon_list_items": 3
        }
      }
    ]
  },
  {
    "id": "prose.pleonasm-recurring-tell",
    "pack": "prose",
    "severity": "warning",
    "scope": [
      "prose.*"
    ],
    "message": "Semantic pleonasm: a 'tell' or 'habit' is already recurring by definition.",
    "fix": "Drop the participle padding ('tells', not 'recurring tells').",
    "bad": "The system logs contain recurring tells about how users consistently navigate the dashboard in predictable patterns.",
    "good": "The system logs show how users navigate the dashboard in predictable patterns.",
    "matchedText": "recurring tells",
    "tokens": [
      {
        "i": 0,
        "text": "The",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 1,
        "aliases": []
      },
      {
        "i": 1,
        "text": "system",
        "ws": " ",
        "lemma": "system",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 2,
        "aliases": []
      },
      {
        "i": 2,
        "text": "logs",
        "ws": " ",
        "lemma": "log",
        "pos": "VERB",
        "tag": "VBZ",
        "dep": "compound",
        "head": 4,
        "aliases": []
      },
      {
        "i": 3,
        "text": "contain",
        "ws": " ",
        "lemma": "contain",
        "pos": "VERB",
        "tag": "VBP",
        "dep": "xcomp",
        "head": 2,
        "aliases": []
      },
      {
        "i": 4,
        "text": "recurring",
        "ws": " ",
        "lemma": "recurring",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "amod",
        "head": 5,
        "aliases": []
      },
      {
        "i": 5,
        "text": "tells",
        "ws": " ",
        "lemma": "tell",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "ROOT",
        "head": 5,
        "aliases": []
      },
      {
        "i": 6,
        "text": "about",
        "ws": " ",
        "lemma": "about",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 5,
        "aliases": []
      },
      {
        "i": 7,
        "text": "how",
        "ws": " ",
        "lemma": "how",
        "pos": "SCONJ",
        "tag": "WRB",
        "dep": "advmod",
        "head": 10,
        "aliases": []
      },
      {
        "i": 8,
        "text": "users",
        "ws": " ",
        "lemma": "user",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "nsubj",
        "head": 10,
        "aliases": []
      },
      {
        "i": 9,
        "text": "consistently",
        "ws": " ",
        "lemma": "consistently",
        "pos": "ADV",
        "tag": "RB",
        "dep": "advmod",
        "head": 10,
        "aliases": []
      },
      {
        "i": 10,
        "text": "navigate",
        "ws": " ",
        "lemma": "navigate",
        "pos": "VERB",
        "tag": "VBP",
        "dep": "pcomp",
        "head": 6,
        "aliases": []
      },
      {
        "i": 11,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 12,
        "aliases": []
      },
      {
        "i": 12,
        "text": "dashboard",
        "ws": " ",
        "lemma": "dashboard",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "dobj",
        "head": 10,
        "aliases": []
      },
      {
        "i": 13,
        "text": "in",
        "ws": " ",
        "lemma": "in",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 12,
        "aliases": []
      },
      {
        "i": 14,
        "text": "predictable",
        "ws": " ",
        "lemma": "predictable",
        "pos": "ADJ",
        "tag": "JJ",
        "dep": "amod",
        "head": 15,
        "aliases": []
      },
      {
        "i": 15,
        "text": "patterns",
        "ws": "",
        "lemma": "pattern",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "pobj",
        "head": 13,
        "aliases": []
      },
      {
        "i": 16,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 5,
        "aliases": []
      }
    ],
    "matchedTokens": [
      4,
      5
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "@tell|habit|pattern > 'recurring|repeated|ongoing|consistent'"
      }
    ]
  },
  {
    "id": "prose.anaphor-seesaw",
    "pack": "prose",
    "severity": "error",
    "scope": [
      "prose.body"
    ],
    "message": "Symmetric ', and' seesaw running on empty pointer words ('the ones that...', 'for the rest') instead of concrete nouns.",
    "fix": "Replace ghost pointers with the actual noun.",
    "bad": "The ones that fail validation are flagged, and the ones for the rest get logged separately.",
    "good": "Failed validations are flagged, while remaining items are logged separately.",
    "matchedText": "for the rest",
    "tokens": [
      {
        "i": 0,
        "text": "The",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 1,
        "aliases": []
      },
      {
        "i": 1,
        "text": "ones",
        "ws": " ",
        "lemma": "one",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "nsubjpass",
        "head": 6,
        "aliases": []
      },
      {
        "i": 2,
        "text": "that",
        "ws": " ",
        "lemma": "that",
        "pos": "PRON",
        "tag": "WDT",
        "dep": "nsubj",
        "head": 3,
        "aliases": []
      },
      {
        "i": 3,
        "text": "fail",
        "ws": " ",
        "lemma": "fail",
        "pos": "VERB",
        "tag": "VBP",
        "dep": "relcl",
        "head": 1,
        "aliases": []
      },
      {
        "i": 4,
        "text": "validation",
        "ws": " ",
        "lemma": "validation",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "dobj",
        "head": 3,
        "aliases": []
      },
      {
        "i": 5,
        "text": "are",
        "ws": " ",
        "lemma": "be",
        "pos": "AUX",
        "tag": "VBP",
        "dep": "auxpass",
        "head": 6,
        "aliases": []
      },
      {
        "i": 6,
        "text": "flagged",
        "ws": "",
        "lemma": "flag",
        "pos": "VERB",
        "tag": "VBN",
        "dep": "ROOT",
        "head": 6,
        "aliases": []
      },
      {
        "i": 7,
        "text": ",",
        "ws": " ",
        "lemma": ",",
        "pos": "PUNCT",
        "tag": ",",
        "dep": "punct",
        "head": 6,
        "aliases": []
      },
      {
        "i": 8,
        "text": "and",
        "ws": " ",
        "lemma": "and",
        "pos": "CCONJ",
        "tag": "CC",
        "dep": "cc",
        "head": 6,
        "aliases": []
      },
      {
        "i": 9,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 10,
        "aliases": []
      },
      {
        "i": 10,
        "text": "ones",
        "ws": " ",
        "lemma": "one",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "nsubjpass",
        "head": 15,
        "aliases": []
      },
      {
        "i": 11,
        "text": "for",
        "ws": " ",
        "lemma": "for",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 10,
        "aliases": []
      },
      {
        "i": 12,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 13,
        "aliases": []
      },
      {
        "i": 13,
        "text": "rest",
        "ws": " ",
        "lemma": "rest",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "pobj",
        "head": 11,
        "aliases": []
      },
      {
        "i": 14,
        "text": "get",
        "ws": " ",
        "lemma": "get",
        "pos": "AUX",
        "tag": "NN",
        "dep": "auxpass",
        "head": 15,
        "aliases": []
      },
      {
        "i": 15,
        "text": "logged",
        "ws": " ",
        "lemma": "log",
        "pos": "VERB",
        "tag": "VBN",
        "dep": "conj",
        "head": 6,
        "aliases": []
      },
      {
        "i": 16,
        "text": "separately",
        "ws": "",
        "lemma": "separately",
        "pos": "ADV",
        "tag": "RB",
        "dep": "advmod",
        "head": 15,
        "aliases": []
      },
      {
        "i": 17,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 15,
        "aliases": []
      }
    ],
    "matchedTokens": [
      0,
      1,
      3,
      11,
      12,
      13
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "'for' > 'rest' > 'the'"
      },
      {
        "kind": "tree",
        "expr": "'ones' (> 'the') (> relative_clause)"
      }
    ]
  },
  {
    "id": "prose.craftsman-idiom",
    "pack": "prose",
    "severity": "warning",
    "scope": [
      "prose.*"
    ],
    "message": "Fake 1890s woodworker idiom ('by eye', 'carry its weight') tacked on for syllable cadence.",
    "fix": "Delete the idiom ('harder to spot', not 'harder to spot by eye').",
    "bad": "The model's performance is harder to spot by eye when debugging edge cases in production.",
    "good": "The model's performance is harder to spot when debugging edge cases in production.",
    "matchedText": "by eye",
    "tokens": [
      {
        "i": 0,
        "text": "The",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 1,
        "aliases": []
      },
      {
        "i": 1,
        "text": "model",
        "ws": "",
        "lemma": "model",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "poss",
        "head": 3,
        "aliases": []
      },
      {
        "i": 2,
        "text": "'s",
        "ws": " ",
        "lemma": "'s",
        "pos": "PART",
        "tag": "POS",
        "dep": "case",
        "head": 1,
        "aliases": []
      },
      {
        "i": 3,
        "text": "performance",
        "ws": " ",
        "lemma": "performance",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 4,
        "aliases": []
      },
      {
        "i": 4,
        "text": "is",
        "ws": " ",
        "lemma": "be",
        "pos": "AUX",
        "tag": "VBZ",
        "dep": "ROOT",
        "head": 4,
        "aliases": []
      },
      {
        "i": 5,
        "text": "harder",
        "ws": " ",
        "lemma": "hard",
        "pos": "ADJ",
        "tag": "JJR",
        "dep": "acomp",
        "head": 4,
        "aliases": []
      },
      {
        "i": 6,
        "text": "to",
        "ws": " ",
        "lemma": "to",
        "pos": "PART",
        "tag": "TO",
        "dep": "aux",
        "head": 7,
        "aliases": []
      },
      {
        "i": 7,
        "text": "spot",
        "ws": " ",
        "lemma": "spot",
        "pos": "VERB",
        "tag": "VB",
        "dep": "xcomp",
        "head": 5,
        "aliases": []
      },
      {
        "i": 8,
        "text": "by",
        "ws": " ",
        "lemma": "by",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 7,
        "aliases": []
      },
      {
        "i": 9,
        "text": "eye",
        "ws": " ",
        "lemma": "eye",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "pobj",
        "head": 8,
        "aliases": []
      },
      {
        "i": 10,
        "text": "when",
        "ws": " ",
        "lemma": "when",
        "pos": "SCONJ",
        "tag": "WRB",
        "dep": "advmod",
        "head": 11,
        "aliases": []
      },
      {
        "i": 11,
        "text": "debugging",
        "ws": " ",
        "lemma": "debug",
        "pos": "VERB",
        "tag": "VBG",
        "dep": "advcl",
        "head": 7,
        "aliases": []
      },
      {
        "i": 12,
        "text": "edge",
        "ws": " ",
        "lemma": "edge",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "compound",
        "head": 13,
        "aliases": []
      },
      {
        "i": 13,
        "text": "cases",
        "ws": " ",
        "lemma": "case",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "dobj",
        "head": 11,
        "aliases": []
      },
      {
        "i": 14,
        "text": "in",
        "ws": " ",
        "lemma": "in",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 11,
        "aliases": []
      },
      {
        "i": 15,
        "text": "production",
        "ws": "",
        "lemma": "production",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "pobj",
        "head": 14,
        "aliases": []
      },
      {
        "i": 16,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 4,
        "aliases": []
      }
    ],
    "matchedTokens": [
      8,
      9
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "'by eye'"
      }
    ]
  },
  {
    "id": "prose.person-whiplash",
    "pack": "prose",
    "severity": "error",
    "scope": [
      "prose.body"
    ],
    "message": "Mid-sentence person whiplash: mixes 3rd-person role nouns ('a writer / user / agent') with 2nd-person ('you / your').",
    "fix": "Address the reader as 'you' from the start and cut the job-title roll call.",
    "bad": "When you configure the API gateway, an admin must verify that each route has a valid timeout setting before deploying to production.",
    "good": "Configure the API gateway, then verify each route has a valid timeout setting before deploying to production.",
    "matchedText": "you … admin",
    "tokens": [
      {
        "i": 0,
        "text": "When",
        "ws": " ",
        "lemma": "when",
        "pos": "SCONJ",
        "tag": "WRB",
        "dep": "advmod",
        "head": 2,
        "aliases": []
      },
      {
        "i": 1,
        "text": "you",
        "ws": " ",
        "lemma": "you",
        "pos": "PRON",
        "tag": "PRP",
        "dep": "nsubj",
        "head": 2,
        "aliases": []
      },
      {
        "i": 2,
        "text": "configure",
        "ws": " ",
        "lemma": "configure",
        "pos": "VERB",
        "tag": "VBP",
        "dep": "advcl",
        "head": 10,
        "aliases": []
      },
      {
        "i": 3,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 5,
        "aliases": []
      },
      {
        "i": 4,
        "text": "API",
        "ws": " ",
        "lemma": "api",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "compound",
        "head": 5,
        "aliases": []
      },
      {
        "i": 5,
        "text": "gateway",
        "ws": "",
        "lemma": "gateway",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "dobj",
        "head": 2,
        "aliases": []
      },
      {
        "i": 6,
        "text": ",",
        "ws": " ",
        "lemma": ",",
        "pos": "PUNCT",
        "tag": ",",
        "dep": "punct",
        "head": 10,
        "aliases": []
      },
      {
        "i": 7,
        "text": "an",
        "ws": " ",
        "lemma": "an",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 8,
        "aliases": []
      },
      {
        "i": 8,
        "text": "admin",
        "ws": " ",
        "lemma": "admin",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 10,
        "aliases": []
      },
      {
        "i": 9,
        "text": "must",
        "ws": " ",
        "lemma": "must",
        "pos": "AUX",
        "tag": "MD",
        "dep": "aux",
        "head": 10,
        "aliases": []
      },
      {
        "i": 10,
        "text": "verify",
        "ws": " ",
        "lemma": "verify",
        "pos": "VERB",
        "tag": "VB",
        "dep": "ROOT",
        "head": 10,
        "aliases": []
      },
      {
        "i": 11,
        "text": "that",
        "ws": " ",
        "lemma": "that",
        "pos": "SCONJ",
        "tag": "IN",
        "dep": "mark",
        "head": 14,
        "aliases": []
      },
      {
        "i": 12,
        "text": "each",
        "ws": " ",
        "lemma": "each",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 13,
        "aliases": []
      },
      {
        "i": 13,
        "text": "route",
        "ws": " ",
        "lemma": "route",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 14,
        "aliases": []
      },
      {
        "i": 14,
        "text": "has",
        "ws": " ",
        "lemma": "have",
        "pos": "VERB",
        "tag": "VBZ",
        "dep": "ccomp",
        "head": 10,
        "aliases": []
      },
      {
        "i": 15,
        "text": "a",
        "ws": " ",
        "lemma": "a",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 17,
        "aliases": []
      },
      {
        "i": 16,
        "text": "valid",
        "ws": " ",
        "lemma": "valid",
        "pos": "ADJ",
        "tag": "JJ",
        "dep": "amod",
        "head": 17,
        "aliases": []
      },
      {
        "i": 17,
        "text": "timeout",
        "ws": " ",
        "lemma": "timeout",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "dobj",
        "head": 14,
        "aliases": []
      },
      {
        "i": 18,
        "text": "setting",
        "ws": " ",
        "lemma": "set",
        "pos": "VERB",
        "tag": "VBG",
        "dep": "acl",
        "head": 17,
        "aliases": []
      },
      {
        "i": 19,
        "text": "before",
        "ws": " ",
        "lemma": "before",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 14,
        "aliases": []
      },
      {
        "i": 20,
        "text": "deploying",
        "ws": " ",
        "lemma": "deploy",
        "pos": "VERB",
        "tag": "VBG",
        "dep": "pcomp",
        "head": 19,
        "aliases": []
      },
      {
        "i": 21,
        "text": "to",
        "ws": " ",
        "lemma": "to",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 20,
        "aliases": []
      },
      {
        "i": 22,
        "text": "production",
        "ws": "",
        "lemma": "production",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "pobj",
        "head": 21,
        "aliases": []
      },
      {
        "i": 23,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 10,
        "aliases": []
      }
    ],
    "matchedTokens": [
      1,
      8
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "second_person .. human_role"
      }
    ]
  },
  {
    "id": "prose.empowerment-closer",
    "pack": "prose",
    "severity": "error",
    "scope": [
      "prose.body"
    ],
    "message": "RLHF billboard closer (', and you decide how...') patting the reader on the head.",
    "fix": "Delete the closing clause completely.",
    "bad": "The system automatically logs all user interactions, and you decide how to interpret the resulting behavioral patterns for your research.",
    "good": "The system automatically logs all user interactions.",
    "matchedText": "and you decide",
    "tokens": [
      {
        "i": 0,
        "text": "The",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 1,
        "aliases": []
      },
      {
        "i": 1,
        "text": "system",
        "ws": " ",
        "lemma": "system",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 3,
        "aliases": []
      },
      {
        "i": 2,
        "text": "automatically",
        "ws": " ",
        "lemma": "automatically",
        "pos": "ADV",
        "tag": "RB",
        "dep": "advmod",
        "head": 3,
        "aliases": []
      },
      {
        "i": 3,
        "text": "logs",
        "ws": " ",
        "lemma": "log",
        "pos": "VERB",
        "tag": "VBZ",
        "dep": "ROOT",
        "head": 3,
        "aliases": []
      },
      {
        "i": 4,
        "text": "all",
        "ws": " ",
        "lemma": "all",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 6,
        "aliases": []
      },
      {
        "i": 5,
        "text": "user",
        "ws": " ",
        "lemma": "user",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "compound",
        "head": 6,
        "aliases": []
      },
      {
        "i": 6,
        "text": "interactions",
        "ws": "",
        "lemma": "interaction",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "dobj",
        "head": 3,
        "aliases": []
      },
      {
        "i": 7,
        "text": ",",
        "ws": " ",
        "lemma": ",",
        "pos": "PUNCT",
        "tag": ",",
        "dep": "punct",
        "head": 3,
        "aliases": []
      },
      {
        "i": 8,
        "text": "and",
        "ws": " ",
        "lemma": "and",
        "pos": "CCONJ",
        "tag": "CC",
        "dep": "cc",
        "head": 3,
        "aliases": []
      },
      {
        "i": 9,
        "text": "you",
        "ws": " ",
        "lemma": "you",
        "pos": "PRON",
        "tag": "PRP",
        "dep": "nsubj",
        "head": 10,
        "aliases": []
      },
      {
        "i": 10,
        "text": "decide",
        "ws": " ",
        "lemma": "decide",
        "pos": "VERB",
        "tag": "VBP",
        "dep": "conj",
        "head": 3,
        "aliases": []
      },
      {
        "i": 11,
        "text": "how",
        "ws": " ",
        "lemma": "how",
        "pos": "SCONJ",
        "tag": "WRB",
        "dep": "advmod",
        "head": 13,
        "aliases": []
      },
      {
        "i": 12,
        "text": "to",
        "ws": " ",
        "lemma": "to",
        "pos": "PART",
        "tag": "TO",
        "dep": "aux",
        "head": 13,
        "aliases": []
      },
      {
        "i": 13,
        "text": "interpret",
        "ws": " ",
        "lemma": "interpret",
        "pos": "VERB",
        "tag": "VB",
        "dep": "xcomp",
        "head": 10,
        "aliases": []
      },
      {
        "i": 14,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 17,
        "aliases": []
      },
      {
        "i": 15,
        "text": "resulting",
        "ws": " ",
        "lemma": "result",
        "pos": "VERB",
        "tag": "VBG",
        "dep": "amod",
        "head": 17,
        "aliases": []
      },
      {
        "i": 16,
        "text": "behavioral",
        "ws": " ",
        "lemma": "behavioral",
        "pos": "ADJ",
        "tag": "JJ",
        "dep": "amod",
        "head": 17,
        "aliases": []
      },
      {
        "i": 17,
        "text": "patterns",
        "ws": " ",
        "lemma": "pattern",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "dobj",
        "head": 13,
        "aliases": []
      },
      {
        "i": 18,
        "text": "for",
        "ws": " ",
        "lemma": "for",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 13,
        "aliases": []
      },
      {
        "i": 19,
        "text": "your",
        "ws": " ",
        "lemma": "your",
        "pos": "PRON",
        "tag": "PRP$",
        "dep": "poss",
        "head": 20,
        "aliases": []
      },
      {
        "i": 20,
        "text": "research",
        "ws": "",
        "lemma": "research",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "pobj",
        "head": 18,
        "aliases": []
      },
      {
        "i": 21,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 10,
        "aliases": []
      }
    ],
    "matchedTokens": [
      8,
      9,
      10
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "'and|so' .. 'you' < @decide|choose|control|own|focus"
      }
    ]
  },
  {
    "id": "prose.comma-plus-bolton",
    "pack": "prose",
    "severity": "warning",
    "scope": [
      "prose.body"
    ],
    "message": "Chatty ', plus ...' bolt-on tacks a spare noun phrase onto the tail instead of subordinating it.",
    "fix": "Replace ', plus' with 'with' or 'and', or split into two sentences.",
    "bad": "The system validates input with regex patterns, plus the database enforces constraints on write operations.",
    "good": "The system validates input with regex patterns, and the database enforces constraints on write operations.",
    "matchedText": ", plus",
    "tokens": [
      {
        "i": 0,
        "text": "The",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 1,
        "aliases": []
      },
      {
        "i": 1,
        "text": "system",
        "ws": " ",
        "lemma": "system",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 2,
        "aliases": []
      },
      {
        "i": 2,
        "text": "validates",
        "ws": " ",
        "lemma": "validate",
        "pos": "VERB",
        "tag": "VBZ",
        "dep": "ROOT",
        "head": 2,
        "aliases": []
      },
      {
        "i": 3,
        "text": "input",
        "ws": " ",
        "lemma": "input",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "dobj",
        "head": 2,
        "aliases": []
      },
      {
        "i": 4,
        "text": "with",
        "ws": " ",
        "lemma": "with",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 3,
        "aliases": []
      },
      {
        "i": 5,
        "text": "regex",
        "ws": " ",
        "lemma": "regex",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "compound",
        "head": 6,
        "aliases": []
      },
      {
        "i": 6,
        "text": "patterns",
        "ws": "",
        "lemma": "pattern",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "pobj",
        "head": 4,
        "aliases": []
      },
      {
        "i": 7,
        "text": ",",
        "ws": " ",
        "lemma": ",",
        "pos": "PUNCT",
        "tag": ",",
        "dep": "punct",
        "head": 2,
        "aliases": []
      },
      {
        "i": 8,
        "text": "plus",
        "ws": " ",
        "lemma": "plus",
        "pos": "CCONJ",
        "tag": "CC",
        "dep": "cc",
        "head": 2,
        "aliases": []
      },
      {
        "i": 9,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 11,
        "aliases": []
      },
      {
        "i": 10,
        "text": "database",
        "ws": " ",
        "lemma": "database",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "compound",
        "head": 11,
        "aliases": []
      },
      {
        "i": 11,
        "text": "enforces",
        "ws": " ",
        "lemma": "enforce",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "compound",
        "head": 12,
        "aliases": []
      },
      {
        "i": 12,
        "text": "constraints",
        "ws": " ",
        "lemma": "constraint",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "conj",
        "head": 2,
        "aliases": []
      },
      {
        "i": 13,
        "text": "on",
        "ws": " ",
        "lemma": "on",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 12,
        "aliases": []
      },
      {
        "i": 14,
        "text": "write",
        "ws": " ",
        "lemma": "write",
        "pos": "ADJ",
        "tag": "JJ",
        "dep": "amod",
        "head": 15,
        "aliases": []
      },
      {
        "i": 15,
        "text": "operations",
        "ws": "",
        "lemma": "operation",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "pobj",
        "head": 13,
        "aliases": []
      },
      {
        "i": 16,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 2,
        "aliases": []
      }
    ],
    "matchedTokens": [
      7,
      8
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "',' . 'plus'"
      },
      {
        "kind": "not_tree",
        "expr": "'plus' . 'or' . 'minus'"
      }
    ]
  },
  {
    "id": "prose.hollow-one-it-seesaw",
    "pack": "prose",
    "severity": "error",
    "scope": [
      "prose.body"
    ],
    "message": "Hollow '... one, and <subj> <verb> about it' seesaw starves both clauses on ghost pointers so 'it' flips meaning mid-sentence.",
    "fix": "State the condition directly ('complain it's missing') and keep 'it' pointing to one referent.",
    "bad": "The system needs one, and the developers complain about it when deployment fails.",
    "good": "The system needs one, and the developers complain about missing components when deployment fails.",
    "matchedText": "one … , … and … complain … about … it",
    "tokens": [
      {
        "i": 0,
        "text": "The",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 1,
        "aliases": []
      },
      {
        "i": 1,
        "text": "system",
        "ws": " ",
        "lemma": "system",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 2,
        "aliases": []
      },
      {
        "i": 2,
        "text": "needs",
        "ws": " ",
        "lemma": "need",
        "pos": "VERB",
        "tag": "VBZ",
        "dep": "ROOT",
        "head": 2,
        "aliases": []
      },
      {
        "i": 3,
        "text": "one",
        "ws": "",
        "lemma": "one",
        "pos": "NUM",
        "tag": "CD",
        "dep": "dobj",
        "head": 2,
        "aliases": []
      },
      {
        "i": 4,
        "text": ",",
        "ws": " ",
        "lemma": ",",
        "pos": "PUNCT",
        "tag": ",",
        "dep": "punct",
        "head": 2,
        "aliases": []
      },
      {
        "i": 5,
        "text": "and",
        "ws": " ",
        "lemma": "and",
        "pos": "CCONJ",
        "tag": "CC",
        "dep": "cc",
        "head": 2,
        "aliases": []
      },
      {
        "i": 6,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 7,
        "aliases": []
      },
      {
        "i": 7,
        "text": "developers",
        "ws": " ",
        "lemma": "developer",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "nsubj",
        "head": 8,
        "aliases": []
      },
      {
        "i": 8,
        "text": "complain",
        "ws": " ",
        "lemma": "complain",
        "pos": "VERB",
        "tag": "VBP",
        "dep": "conj",
        "head": 2,
        "aliases": []
      },
      {
        "i": 9,
        "text": "about",
        "ws": " ",
        "lemma": "about",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 8,
        "aliases": []
      },
      {
        "i": 10,
        "text": "it",
        "ws": " ",
        "lemma": "it",
        "pos": "PRON",
        "tag": "PRP",
        "dep": "pobj",
        "head": 9,
        "aliases": []
      },
      {
        "i": 11,
        "text": "when",
        "ws": " ",
        "lemma": "when",
        "pos": "SCONJ",
        "tag": "WRB",
        "dep": "advmod",
        "head": 13,
        "aliases": []
      },
      {
        "i": 12,
        "text": "deployment",
        "ws": " ",
        "lemma": "deployment",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 13,
        "aliases": []
      },
      {
        "i": 13,
        "text": "fails",
        "ws": "",
        "lemma": "fail",
        "pos": "VERB",
        "tag": "VBZ",
        "dep": "advcl",
        "head": 8,
        "aliases": []
      },
      {
        "i": 14,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 8,
        "aliases": []
      }
    ],
    "matchedTokens": [
      3,
      4,
      5,
      8,
      9,
      10
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "'one' . ',' . 'and|but|so' .. lexical_verb >prep 'about|for|of|with|over' >pobj 'it|them|that'"
      }
    ]
  },
  {
    "id": "prose.except-competitor-foil",
    "pack": "prose",
    "severity": "warning",
    "scope": [
      "prose.body"
    ],
    "message": "'Every competitor except <Product>' puts rivals in the subject slot instead of leading with user pain.",
    "fix": "Lead with your users' problem and close with ', and every competitor already has it'.",
    "bad": "All rival vendors except Acme Corp carry the recurring tell of believing that developers prefer to build their own authentication layer, and our product solves this by offering one-click integration.",
    "good": "Most developers prefer built-in authentication, which is why we offer one-click integration instead of making them build their own layer.",
    "matchedText": "All rival vendors except Acme",
    "tokens": [
      {
        "i": 0,
        "text": "All",
        "ws": " ",
        "lemma": "all",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 2,
        "aliases": []
      },
      {
        "i": 1,
        "text": "rival",
        "ws": " ",
        "lemma": "rival",
        "pos": "ADJ",
        "tag": "JJ",
        "dep": "amod",
        "head": 2,
        "aliases": []
      },
      {
        "i": 2,
        "text": "vendors",
        "ws": " ",
        "lemma": "vendor",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "nsubj",
        "head": 6,
        "aliases": []
      },
      {
        "i": 3,
        "text": "except",
        "ws": " ",
        "lemma": "except",
        "pos": "SCONJ",
        "tag": "IN",
        "dep": "prep",
        "head": 2,
        "aliases": []
      },
      {
        "i": 4,
        "text": "Acme",
        "ws": " ",
        "lemma": "Acme",
        "pos": "PROPN",
        "tag": "NNP",
        "dep": "compound",
        "head": 5,
        "aliases": []
      },
      {
        "i": 5,
        "text": "Corp",
        "ws": " ",
        "lemma": "Corp",
        "pos": "PROPN",
        "tag": "NNP",
        "dep": "pobj",
        "head": 3,
        "aliases": []
      },
      {
        "i": 6,
        "text": "carry",
        "ws": " ",
        "lemma": "carry",
        "pos": "VERB",
        "tag": "VB",
        "dep": "ROOT",
        "head": 6,
        "aliases": []
      },
      {
        "i": 7,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 9,
        "aliases": []
      },
      {
        "i": 8,
        "text": "recurring",
        "ws": " ",
        "lemma": "recur",
        "pos": "VERB",
        "tag": "VBG",
        "dep": "amod",
        "head": 9,
        "aliases": []
      },
      {
        "i": 9,
        "text": "tell",
        "ws": " ",
        "lemma": "tell",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "dobj",
        "head": 6,
        "aliases": []
      },
      {
        "i": 10,
        "text": "of",
        "ws": " ",
        "lemma": "of",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 9,
        "aliases": []
      },
      {
        "i": 11,
        "text": "believing",
        "ws": " ",
        "lemma": "believe",
        "pos": "VERB",
        "tag": "VBG",
        "dep": "pcomp",
        "head": 10,
        "aliases": []
      },
      {
        "i": 12,
        "text": "that",
        "ws": " ",
        "lemma": "that",
        "pos": "SCONJ",
        "tag": "IN",
        "dep": "mark",
        "head": 14,
        "aliases": []
      },
      {
        "i": 13,
        "text": "developers",
        "ws": " ",
        "lemma": "developer",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "nsubj",
        "head": 14,
        "aliases": []
      },
      {
        "i": 14,
        "text": "prefer",
        "ws": " ",
        "lemma": "prefer",
        "pos": "VERB",
        "tag": "VBP",
        "dep": "ccomp",
        "head": 11,
        "aliases": []
      },
      {
        "i": 15,
        "text": "to",
        "ws": " ",
        "lemma": "to",
        "pos": "PART",
        "tag": "TO",
        "dep": "aux",
        "head": 16,
        "aliases": []
      },
      {
        "i": 16,
        "text": "build",
        "ws": " ",
        "lemma": "build",
        "pos": "VERB",
        "tag": "VB",
        "dep": "xcomp",
        "head": 14,
        "aliases": []
      },
      {
        "i": 17,
        "text": "their",
        "ws": " ",
        "lemma": "their",
        "pos": "PRON",
        "tag": "PRP$",
        "dep": "poss",
        "head": 20,
        "aliases": []
      },
      {
        "i": 18,
        "text": "own",
        "ws": " ",
        "lemma": "own",
        "pos": "ADJ",
        "tag": "JJ",
        "dep": "amod",
        "head": 20,
        "aliases": []
      },
      {
        "i": 19,
        "text": "authentication",
        "ws": " ",
        "lemma": "authentication",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "compound",
        "head": 20,
        "aliases": []
      },
      {
        "i": 20,
        "text": "layer",
        "ws": "",
        "lemma": "layer",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "dobj",
        "head": 16,
        "aliases": []
      },
      {
        "i": 21,
        "text": ",",
        "ws": " ",
        "lemma": ",",
        "pos": "PUNCT",
        "tag": ",",
        "dep": "punct",
        "head": 6,
        "aliases": []
      },
      {
        "i": 22,
        "text": "and",
        "ws": " ",
        "lemma": "and",
        "pos": "CCONJ",
        "tag": "CC",
        "dep": "cc",
        "head": 6,
        "aliases": []
      },
      {
        "i": 23,
        "text": "our",
        "ws": " ",
        "lemma": "our",
        "pos": "PRON",
        "tag": "PRP$",
        "dep": "poss",
        "head": 24,
        "aliases": []
      },
      {
        "i": 24,
        "text": "product",
        "ws": " ",
        "lemma": "product",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 25,
        "aliases": []
      },
      {
        "i": 25,
        "text": "solves",
        "ws": " ",
        "lemma": "solve",
        "pos": "VERB",
        "tag": "VBZ",
        "dep": "conj",
        "head": 6,
        "aliases": []
      },
      {
        "i": 26,
        "text": "this",
        "ws": " ",
        "lemma": "this",
        "pos": "PRON",
        "tag": "DT",
        "dep": "dobj",
        "head": 25,
        "aliases": []
      },
      {
        "i": 27,
        "text": "by",
        "ws": " ",
        "lemma": "by",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 25,
        "aliases": []
      },
      {
        "i": 28,
        "text": "offering",
        "ws": " ",
        "lemma": "offer",
        "pos": "VERB",
        "tag": "VBG",
        "dep": "pcomp",
        "head": 27,
        "aliases": []
      },
      {
        "i": 29,
        "text": "one",
        "ws": "",
        "lemma": "one",
        "pos": "NUM",
        "tag": "CD",
        "dep": "nummod",
        "head": 31,
        "aliases": []
      },
      {
        "i": 30,
        "text": "-",
        "ws": "",
        "lemma": "-",
        "pos": "PUNCT",
        "tag": "HYPH",
        "dep": "punct",
        "head": 31,
        "aliases": []
      },
      {
        "i": 31,
        "text": "click",
        "ws": " ",
        "lemma": "click",
        "pos": "VERB",
        "tag": "VB",
        "dep": "compound",
        "head": 32,
        "aliases": []
      },
      {
        "i": 32,
        "text": "integration",
        "ws": "",
        "lemma": "integration",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "dobj",
        "head": 28,
        "aliases": []
      },
      {
        "i": 33,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 25,
        "aliases": []
      }
    ],
    "matchedTokens": [
      0,
      2,
      3,
      4,
      5
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "'every|all|each' < @competitor|rival|vendor|peer|alternative|player|tool|platform >> 'except|but|besides' >> proper_noun"
      }
    ]
  },
  {
    "id": "prose.keynote-axis-fragment",
    "pack": "prose",
    "severity": "warning",
    "scope": [
      "prose.body",
      "ui.title",
      "ui.subtitle",
      "ui.caption",
      "ui.description",
      "ui.hint",
      "ui.card"
    ],
    "message": "Comma-detached ', before and after' / ', with and without' axis sweep throat-clears instead of stating the action or change directly.",
    "fix": "Put subject + verb first and attach the modifier without commas ('The worker flushes metrics before and after each deploy in production.'), or name what changed.",
    "bad": "The same prompts, before and after the recommendations",
    "good": "Improvement on the same task after recommendations are applied",
    "matchedText": ", before and after",
    "tokens": [
      {
        "i": 0,
        "text": "The",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 2,
        "aliases": []
      },
      {
        "i": 1,
        "text": "same",
        "ws": " ",
        "lemma": "same",
        "pos": "ADJ",
        "tag": "JJ",
        "dep": "amod",
        "head": 2,
        "aliases": []
      },
      {
        "i": 2,
        "text": "prompts",
        "ws": "",
        "lemma": "prompt",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "ROOT",
        "head": 2,
        "aliases": []
      },
      {
        "i": 3,
        "text": ",",
        "ws": " ",
        "lemma": ",",
        "pos": "PUNCT",
        "tag": ",",
        "dep": "punct",
        "head": 2,
        "aliases": []
      },
      {
        "i": 4,
        "text": "before",
        "ws": " ",
        "lemma": "before",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 2,
        "aliases": []
      },
      {
        "i": 5,
        "text": "and",
        "ws": " ",
        "lemma": "and",
        "pos": "CCONJ",
        "tag": "CC",
        "dep": "cc",
        "head": 4,
        "aliases": []
      },
      {
        "i": 6,
        "text": "after",
        "ws": " ",
        "lemma": "after",
        "pos": "ADP",
        "tag": "IN",
        "dep": "conj",
        "head": 4,
        "aliases": []
      },
      {
        "i": 7,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 8,
        "aliases": []
      },
      {
        "i": 8,
        "text": "recommendations",
        "ws": "",
        "lemma": "recommendation",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "pobj",
        "head": 6,
        "aliases": []
      }
    ],
    "matchedTokens": [
      3,
      4,
      5,
      6
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "',' . [POS IN (ADP,ADV)] . 'and|or' . preposition"
      },
      {
        "kind": "tree",
        "expr": "',' . 'before|with|inside|in|above|over|on|up' . 'and|or' . 'after|without|outside|out|below|under|off|down'"
      }
    ]
  },
  {
    "id": "prose.as-subject-verbs-it",
    "pack": "prose",
    "severity": "warning",
    "scope": [
      "prose.*",
      "ui.*"
    ],
    "message": "Active-voice pretzel (', as its harness reports them') tacks on a resumptive 'it/them' clause just to dodge a clean participle.",
    "fix": "Collapse to ', as <verb>ed by the <noun>' or '<verb>ed by the <noun>'.",
    "bad": "The tool calls of a coding agent, as its harness reports them.",
    "good": "The tool calls of a coding agent, as reported by the harness.",
    "matchedText": ", as its harness reports them",
    "tokens": [
      {
        "i": 0,
        "text": "The",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 1,
        "aliases": []
      },
      {
        "i": 1,
        "text": "tool",
        "ws": " ",
        "lemma": "tool",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 2,
        "aliases": []
      },
      {
        "i": 2,
        "text": "calls",
        "ws": " ",
        "lemma": "call",
        "pos": "VERB",
        "tag": "VBZ",
        "dep": "ROOT",
        "head": 2,
        "aliases": []
      },
      {
        "i": 3,
        "text": "of",
        "ws": " ",
        "lemma": "of",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 2,
        "aliases": []
      },
      {
        "i": 4,
        "text": "a",
        "ws": " ",
        "lemma": "a",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 6,
        "aliases": []
      },
      {
        "i": 5,
        "text": "coding",
        "ws": " ",
        "lemma": "code",
        "pos": "VERB",
        "tag": "VBG",
        "dep": "amod",
        "head": 6,
        "aliases": []
      },
      {
        "i": 6,
        "text": "agent",
        "ws": "",
        "lemma": "agent",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "pobj",
        "head": 3,
        "aliases": []
      },
      {
        "i": 7,
        "text": ",",
        "ws": " ",
        "lemma": ",",
        "pos": "PUNCT",
        "tag": ",",
        "dep": "punct",
        "head": 2,
        "aliases": []
      },
      {
        "i": 8,
        "text": "as",
        "ws": " ",
        "lemma": "as",
        "pos": "SCONJ",
        "tag": "IN",
        "dep": "mark",
        "head": 11,
        "aliases": []
      },
      {
        "i": 9,
        "text": "its",
        "ws": " ",
        "lemma": "its",
        "pos": "PRON",
        "tag": "PRP$",
        "dep": "poss",
        "head": 10,
        "aliases": []
      },
      {
        "i": 10,
        "text": "harness",
        "ws": " ",
        "lemma": "harness",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 11,
        "aliases": []
      },
      {
        "i": 11,
        "text": "reports",
        "ws": " ",
        "lemma": "report",
        "pos": "VERB",
        "tag": "VBZ",
        "dep": "advcl",
        "head": 2,
        "aliases": []
      },
      {
        "i": 12,
        "text": "them",
        "ws": "",
        "lemma": "they",
        "pos": "PRON",
        "tag": "PRP",
        "dep": "dobj",
        "head": 11,
        "aliases": []
      },
      {
        "i": 13,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 2,
        "aliases": []
      }
    ],
    "matchedTokens": [
      7,
      8,
      10,
      11,
      12
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "',' . 'as' < action_finite_verb (>nsubj noun) (>dobj 'it|them')"
      }
    ]
  },
  {
    "id": "prose.noun-and-wh-clause",
    "pack": "prose",
    "severity": "warning",
    "scope": [
      "prose.*",
      "ui.*"
    ],
    "message": "Zeugma ('reads them and what they use') bolts a lazy 'what/how it <verbs>' clause onto a noun instead of naming the second noun.",
    "fix": "Replace the 'what/how/where it <verbs>' clause with the actual noun ('their dependencies', 'its cost', 'its destination').",
    "bad": "Reads target files and what they import.",
    "good": "Reads target files and their imports.",
    "matchedText": "files and what they import",
    "tokens": [
      {
        "i": 0,
        "text": "Reads",
        "ws": " ",
        "lemma": "read",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "nsubj",
        "head": 1,
        "aliases": []
      },
      {
        "i": 1,
        "text": "target",
        "ws": " ",
        "lemma": "target",
        "pos": "VERB",
        "tag": "VBP",
        "dep": "ROOT",
        "head": 1,
        "aliases": []
      },
      {
        "i": 2,
        "text": "files",
        "ws": " ",
        "lemma": "file",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "dobj",
        "head": 1,
        "aliases": []
      },
      {
        "i": 3,
        "text": "and",
        "ws": " ",
        "lemma": "and",
        "pos": "CCONJ",
        "tag": "CC",
        "dep": "cc",
        "head": 2,
        "aliases": []
      },
      {
        "i": 4,
        "text": "what",
        "ws": " ",
        "lemma": "what",
        "pos": "PRON",
        "tag": "WP",
        "dep": "dobj",
        "head": 6,
        "aliases": []
      },
      {
        "i": 5,
        "text": "they",
        "ws": " ",
        "lemma": "they",
        "pos": "PRON",
        "tag": "PRP",
        "dep": "nsubj",
        "head": 6,
        "aliases": []
      },
      {
        "i": 6,
        "text": "import",
        "ws": "",
        "lemma": "import",
        "pos": "VERB",
        "tag": "VBP",
        "dep": "conj",
        "head": 2,
        "aliases": []
      },
      {
        "i": 7,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 1,
        "aliases": []
      }
    ],
    "matchedTokens": [
      2,
      3,
      4,
      5,
      6
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "[POS IN (NOUN,PROPN,PRON)] . 'and|or' . 'what|where|how|why' . 'it|they' < finite_verb"
      }
    ]
  },
  {
    "id": "prose.comma-then-verbs-it",
    "pack": "prose",
    "severity": "warning",
    "scope": [
      "prose.*",
      "ui.*"
    ],
    "message": "Play-by-play narration ('Finds the files, then reads them') splits one action into two micro-steps glued by 'it/them'.",
    "fix": "State the combined outcome directly ('Reads target files and their dependencies').",
    "bad": "Finds the modified files, then reads them.",
    "good": "Reads modified files directly.",
    "matchedText": ", then reads them",
    "tokens": [
      {
        "i": 0,
        "text": "Finds",
        "ws": " ",
        "lemma": "find",
        "pos": "VERB",
        "tag": "VBZ",
        "dep": "advcl",
        "head": 6,
        "aliases": []
      },
      {
        "i": 1,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 3,
        "aliases": []
      },
      {
        "i": 2,
        "text": "modified",
        "ws": " ",
        "lemma": "modify",
        "pos": "VERB",
        "tag": "VBN",
        "dep": "amod",
        "head": 3,
        "aliases": []
      },
      {
        "i": 3,
        "text": "files",
        "ws": "",
        "lemma": "file",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "dobj",
        "head": 0,
        "aliases": []
      },
      {
        "i": 4,
        "text": ",",
        "ws": " ",
        "lemma": ",",
        "pos": "PUNCT",
        "tag": ",",
        "dep": "punct",
        "head": 6,
        "aliases": []
      },
      {
        "i": 5,
        "text": "then",
        "ws": " ",
        "lemma": "then",
        "pos": "ADV",
        "tag": "RB",
        "dep": "advmod",
        "head": 6,
        "aliases": []
      },
      {
        "i": 6,
        "text": "reads",
        "ws": " ",
        "lemma": "read",
        "pos": "VERB",
        "tag": "VBZ",
        "dep": "ROOT",
        "head": 6,
        "aliases": []
      },
      {
        "i": 7,
        "text": "them",
        "ws": "",
        "lemma": "they",
        "pos": "PRON",
        "tag": "PRP",
        "dep": "dobj",
        "head": 6,
        "aliases": []
      },
      {
        "i": 8,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 6,
        "aliases": []
      }
    ],
    "matchedTokens": [
      4,
      5,
      6,
      7
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "',' . 'then' . [TAG IN (VB,VBP,VBZ)] >dobj 'it|them'"
      }
    ]
  },
  {
    "id": "prose.every-so-recap",
    "pack": "prose",
    "severity": "warning",
    "scope": [
      "prose.body"
    ],
    "message": "Tautological ', so' recap restates a per-item mechanic from the container's POV ('sent on every call, so a run with X pays for it on every call').",
    "fix": "Keep one half: 'Every model call in a turn resends AGENTS.md.' (the reader can multiply).",
    "bad": "The AGENTS.md is sent again with every model call of a turn, so a run with instructions pays for them on every call.",
    "good": "Every model call in a turn resends AGENTS.md.",
    "matchedText": "every … , … so … every",
    "tokens": [
      {
        "i": 0,
        "text": "The",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 1,
        "aliases": []
      },
      {
        "i": 1,
        "text": "AGENTS.md",
        "ws": " ",
        "lemma": "agents.md",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubjpass",
        "head": 3,
        "aliases": []
      },
      {
        "i": 2,
        "text": "is",
        "ws": " ",
        "lemma": "be",
        "pos": "AUX",
        "tag": "VBZ",
        "dep": "auxpass",
        "head": 3,
        "aliases": []
      },
      {
        "i": 3,
        "text": "sent",
        "ws": " ",
        "lemma": "send",
        "pos": "VERB",
        "tag": "VBN",
        "dep": "ROOT",
        "head": 3,
        "aliases": []
      },
      {
        "i": 4,
        "text": "again",
        "ws": " ",
        "lemma": "again",
        "pos": "ADV",
        "tag": "RB",
        "dep": "advmod",
        "head": 3,
        "aliases": []
      },
      {
        "i": 5,
        "text": "with",
        "ws": " ",
        "lemma": "with",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 3,
        "aliases": []
      },
      {
        "i": 6,
        "text": "every",
        "ws": " ",
        "lemma": "every",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 8,
        "aliases": []
      },
      {
        "i": 7,
        "text": "model",
        "ws": " ",
        "lemma": "model",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "compound",
        "head": 8,
        "aliases": []
      },
      {
        "i": 8,
        "text": "call",
        "ws": " ",
        "lemma": "call",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "pobj",
        "head": 5,
        "aliases": []
      },
      {
        "i": 9,
        "text": "of",
        "ws": " ",
        "lemma": "of",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 8,
        "aliases": []
      },
      {
        "i": 10,
        "text": "a",
        "ws": " ",
        "lemma": "a",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 11,
        "aliases": []
      },
      {
        "i": 11,
        "text": "turn",
        "ws": "",
        "lemma": "turn",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "pobj",
        "head": 9,
        "aliases": []
      },
      {
        "i": 12,
        "text": ",",
        "ws": " ",
        "lemma": ",",
        "pos": "PUNCT",
        "tag": ",",
        "dep": "punct",
        "head": 3,
        "aliases": []
      },
      {
        "i": 13,
        "text": "so",
        "ws": " ",
        "lemma": "so",
        "pos": "ADV",
        "tag": "RB",
        "dep": "cc",
        "head": 3,
        "aliases": []
      },
      {
        "i": 14,
        "text": "a",
        "ws": " ",
        "lemma": "a",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 15,
        "aliases": []
      },
      {
        "i": 15,
        "text": "run",
        "ws": " ",
        "lemma": "run",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 18,
        "aliases": []
      },
      {
        "i": 16,
        "text": "with",
        "ws": " ",
        "lemma": "with",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 15,
        "aliases": []
      },
      {
        "i": 17,
        "text": "instructions",
        "ws": " ",
        "lemma": "instruction",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "pobj",
        "head": 16,
        "aliases": []
      },
      {
        "i": 18,
        "text": "pays",
        "ws": " ",
        "lemma": "pay",
        "pos": "VERB",
        "tag": "VBZ",
        "dep": "conj",
        "head": 3,
        "aliases": []
      },
      {
        "i": 19,
        "text": "for",
        "ws": " ",
        "lemma": "for",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 18,
        "aliases": []
      },
      {
        "i": 20,
        "text": "them",
        "ws": " ",
        "lemma": "they",
        "pos": "PRON",
        "tag": "PRP",
        "dep": "pobj",
        "head": 19,
        "aliases": []
      },
      {
        "i": 21,
        "text": "on",
        "ws": " ",
        "lemma": "on",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 18,
        "aliases": []
      },
      {
        "i": 22,
        "text": "every",
        "ws": " ",
        "lemma": "every",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 23,
        "aliases": []
      },
      {
        "i": 23,
        "text": "call",
        "ws": "",
        "lemma": "call",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "pobj",
        "head": 21,
        "aliases": []
      },
      {
        "i": 24,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 18,
        "aliases": []
      }
    ],
    "matchedTokens": [
      5,
      6,
      8,
      12,
      13,
      14,
      15,
      16,
      18,
      19,
      20,
      22
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "'every|each|per' .. ',' . 'so' .. 'every|each|per'"
      },
      {
        "kind": "tree",
        "expr": "preposition >pobj noun (>det 'every|each') .. ',' . 'so' .. action_finite_verb (>nsubj noun) (>prep preposition >pobj 'it|them')"
      },
      {
        "kind": "tree",
        "expr": "',' . 'so' . 'a|an|every|each' < noun (>prep 'with|without') < action_finite_verb >> 'it|them'"
      }
    ]
  },
  {
    "id": "prose.staged-contrast",
    "pack": "prose",
    "severity": "warning",
    "scope": [
      "prose.body"
    ],
    "message": "The contrast delays the main point ('Not a style rule — a build requirement').",
    "fix": "State the requirement directly and drop the foil.",
    "bad": "Not a style rule — a build requirement.",
    "good": "The build fails when the import order is wrong.",
    "matchedText": "Not a style rule —",
    "tokens": [
      {
        "i": 0,
        "text": "Not",
        "ws": " ",
        "lemma": "not",
        "pos": "PART",
        "tag": "RB",
        "dep": "neg",
        "head": 3,
        "aliases": []
      },
      {
        "i": 1,
        "text": "a",
        "ws": " ",
        "lemma": "a",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 3,
        "aliases": []
      },
      {
        "i": 2,
        "text": "style",
        "ws": " ",
        "lemma": "style",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "compound",
        "head": 3,
        "aliases": []
      },
      {
        "i": 3,
        "text": "rule",
        "ws": " ",
        "lemma": "rule",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "ROOT",
        "head": 3,
        "aliases": []
      },
      {
        "i": 4,
        "text": "—",
        "ws": " ",
        "lemma": "—",
        "pos": "PUNCT",
        "tag": ":",
        "dep": "punct",
        "head": 3,
        "aliases": []
      },
      {
        "i": 5,
        "text": "a",
        "ws": " ",
        "lemma": "a",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 7,
        "aliases": []
      },
      {
        "i": 6,
        "text": "build",
        "ws": " ",
        "lemma": "build",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "compound",
        "head": 7,
        "aliases": []
      },
      {
        "i": 7,
        "text": "requirement",
        "ws": "",
        "lemma": "requirement",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "appos",
        "head": 3,
        "aliases": []
      },
      {
        "i": 8,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 3,
        "aliases": []
      }
    ],
    "matchedTokens": [
      0,
      1,
      4
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "[IS_SENT_START=true & LOWER=not] . 'a|an|just|only|merely|primarily|every' .. '—|:'"
      }
    ]
  },
  {
    "id": "prose.vague-criterion",
    "pack": "prose",
    "severity": "warning",
    "scope": [
      "prose.body"
    ],
    "message": "Vague adjective ('appropriate logging', 'reasonable timeout') gives no verifiable criterion.",
    "fix": "Specify the exact value, range, or check.",
    "bad": "Add appropriate logging to the payment handler.",
    "good": "Log the order ID and HTTP status in the payment handler.",
    "matchedText": "Add appropriate logging",
    "tokens": [
      {
        "i": 0,
        "text": "Add",
        "ws": " ",
        "lemma": "add",
        "pos": "VERB",
        "tag": "VB",
        "dep": "ROOT",
        "head": 0,
        "aliases": []
      },
      {
        "i": 1,
        "text": "appropriate",
        "ws": " ",
        "lemma": "appropriate",
        "pos": "ADJ",
        "tag": "JJ",
        "dep": "amod",
        "head": 2,
        "aliases": []
      },
      {
        "i": 2,
        "text": "logging",
        "ws": " ",
        "lemma": "logging",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "dobj",
        "head": 0,
        "aliases": []
      },
      {
        "i": 3,
        "text": "to",
        "ws": " ",
        "lemma": "to",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 2,
        "aliases": []
      },
      {
        "i": 4,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 6,
        "aliases": []
      },
      {
        "i": 5,
        "text": "payment",
        "ws": " ",
        "lemma": "payment",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "compound",
        "head": 6,
        "aliases": []
      },
      {
        "i": 6,
        "text": "handler",
        "ws": "",
        "lemma": "handler",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "pobj",
        "head": 3,
        "aliases": []
      },
      {
        "i": 7,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 0,
        "aliases": []
      }
    ],
    "matchedTokens": [
      0,
      1,
      2
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "@use|add|make|write|provide|ensure|include|keep|set|pick|insert|test|apply|give|replace|retry|run|call|configure|handle >dobj noun >amod 'appropriate|proper|reasonable|suitable|adequate|sensible|nice'"
      }
    ]
  },
  {
    "id": "prose.virtue-no-op",
    "pack": "prose",
    "severity": "info",
    "scope": [
      "prose.body"
    ],
    "message": "Fortune-cookie instruction ('Be thorough', 'Use judgment') asks for a virtue without a concrete check.",
    "fix": "Specify the exact check or acceptance criterion.",
    "bad": "Be thorough when you check the migration.",
    "good": "Run each migration on an empty database and a production snapshot.",
    "matchedText": "Be thorough",
    "tokens": [
      {
        "i": 0,
        "text": "Be",
        "ws": " ",
        "lemma": "be",
        "pos": "AUX",
        "tag": "VB",
        "dep": "ROOT",
        "head": 0,
        "aliases": []
      },
      {
        "i": 1,
        "text": "thorough",
        "ws": " ",
        "lemma": "thorough",
        "pos": "ADJ",
        "tag": "JJ",
        "dep": "acomp",
        "head": 0,
        "aliases": []
      },
      {
        "i": 2,
        "text": "when",
        "ws": " ",
        "lemma": "when",
        "pos": "SCONJ",
        "tag": "WRB",
        "dep": "advmod",
        "head": 4,
        "aliases": []
      },
      {
        "i": 3,
        "text": "you",
        "ws": " ",
        "lemma": "you",
        "pos": "PRON",
        "tag": "PRP",
        "dep": "nsubj",
        "head": 4,
        "aliases": []
      },
      {
        "i": 4,
        "text": "check",
        "ws": " ",
        "lemma": "check",
        "pos": "VERB",
        "tag": "VBP",
        "dep": "advcl",
        "head": 0,
        "aliases": []
      },
      {
        "i": 5,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 6,
        "aliases": []
      },
      {
        "i": 6,
        "text": "migration",
        "ws": "",
        "lemma": "migration",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "dobj",
        "head": 4,
        "aliases": []
      },
      {
        "i": 7,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 0,
        "aliases": []
      }
    ],
    "matchedTokens": [
      0,
      1
    ],
    "conditions": [
      {
        "kind": "not_tree",
        "expr": "'specific' >prep 'about'"
      },
      {
        "kind": "tree",
        "expr": "[IS_SENT_START=true & LOWER=be] > 'systematic|thorough|specific|careful|focused|precise|rigorous|concise|meticulous|methodical|pragmatic|opinionated|skeptical|honest|objective|decisive|direct'"
      }
    ]
  },
  {
    "id": "prose.sales-adjective",
    "pack": "prose",
    "severity": "info",
    "scope": [
      "prose.*"
    ],
    "message": "Promotional filler ('comprehensive', 'seamless', 'leverage') obscures the concrete technical claim.",
    "fix": "State the measurable property or use a plain verb ('use').",
    "bad": "The script gives a comprehensive overview of failed jobs.",
    "good": "The script lists failed jobs from the last 7 days.",
    "matchedText": "comprehensive",
    "tokens": [
      {
        "i": 0,
        "text": "The",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 1,
        "aliases": []
      },
      {
        "i": 1,
        "text": "script",
        "ws": " ",
        "lemma": "script",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 2,
        "aliases": []
      },
      {
        "i": 2,
        "text": "gives",
        "ws": " ",
        "lemma": "give",
        "pos": "VERB",
        "tag": "VBZ",
        "dep": "ROOT",
        "head": 2,
        "aliases": []
      },
      {
        "i": 3,
        "text": "a",
        "ws": " ",
        "lemma": "a",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 5,
        "aliases": []
      },
      {
        "i": 4,
        "text": "comprehensive",
        "ws": " ",
        "lemma": "comprehensive",
        "pos": "ADJ",
        "tag": "JJ",
        "dep": "amod",
        "head": 5,
        "aliases": []
      },
      {
        "i": 5,
        "text": "overview",
        "ws": " ",
        "lemma": "overview",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "dobj",
        "head": 2,
        "aliases": []
      },
      {
        "i": 6,
        "text": "of",
        "ws": " ",
        "lemma": "of",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 5,
        "aliases": []
      },
      {
        "i": 7,
        "text": "failed",
        "ws": " ",
        "lemma": "fail",
        "pos": "VERB",
        "tag": "VBN",
        "dep": "amod",
        "head": 8,
        "aliases": []
      },
      {
        "i": 8,
        "text": "jobs",
        "ws": "",
        "lemma": "job",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "pobj",
        "head": 6,
        "aliases": []
      },
      {
        "i": 9,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 2,
        "aliases": []
      }
    ],
    "matchedTokens": [
      4
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "'comprehensive|rigorous|robust|seamless|seamlessly|powerful|meticulous|meticulously|crucial|pivotal|paramount|invaluable'"
      }
    ]
  },
  {
    "id": "prose.dramatic-fragment",
    "pack": "prose",
    "severity": "info",
    "scope": [
      "prose.body"
    ],
    "message": "Dramatic short fragment ('Always.', 'That's it.', 'No exceptions.') adds chest-thumping emphasis.",
    "fix": "Fold the condition into the preceding sentence.",
    "bad": "Always.",
    "good": "Run the linter before each commit.",
    "matchedText": "Always.",
    "tokens": [
      {
        "i": 0,
        "text": "Always",
        "ws": "",
        "lemma": "always",
        "pos": "ADV",
        "tag": "RB",
        "dep": "ROOT",
        "head": 0,
        "aliases": []
      },
      {
        "i": 1,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 0,
        "aliases": []
      }
    ],
    "matchedTokens": [
      0,
      1
    ],
    "conditions": [
      {
        "kind": "metric",
        "expr": "words <= 4",
        "values": {
          "words": 1
        }
      },
      {
        "kind": "tree",
        "expr": "[IS_SENT_START=true & LOWER IN (always,never,period,ever)] . '.'"
      }
    ]
  },
  {
    "id": "prose.staccato-slogan",
    "pack": "prose",
    "severity": "warning",
    "scope": [
      "prose.*",
      "ui.title",
      "ui.heading",
      "ui.subtitle",
      "ui.caption",
      "ui.description",
      "ui.card"
    ],
    "message": "Keynote staccato slogan ('One platform. Every layer. End to end.') chops verbless ad fragments with periods instead of stating one claim.",
    "fix": "Combine into one concrete sentence with a finite verb, or collapse to a single noun phrase.",
    "bad": "One platform. Every layer. End to end.",
    "good": "Our unified platform delivers consistent performance across every architectural layer.",
    "matchedText": "One platform. Every layer. End to end.",
    "level": "slot",
    "tokens": [
      {
        "i": 0,
        "text": "One",
        "ws": " ",
        "lemma": "one",
        "pos": "NUM",
        "tag": "CD",
        "dep": "nummod",
        "head": 1,
        "aliases": []
      },
      {
        "i": 1,
        "text": "platform",
        "ws": "",
        "lemma": "platform",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "ROOT",
        "head": 1,
        "aliases": []
      },
      {
        "i": 2,
        "text": ".",
        "ws": " ",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 1,
        "aliases": []
      },
      {
        "i": 3,
        "text": "Every",
        "ws": " ",
        "lemma": "every",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 4,
        "aliases": []
      },
      {
        "i": 4,
        "text": "layer",
        "ws": "",
        "lemma": "layer",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "ROOT",
        "head": 4,
        "aliases": []
      },
      {
        "i": 5,
        "text": ".",
        "ws": " ",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 4,
        "aliases": []
      },
      {
        "i": 6,
        "text": "End",
        "ws": " ",
        "lemma": "end",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "ROOT",
        "head": 6,
        "aliases": []
      },
      {
        "i": 7,
        "text": "to",
        "ws": " ",
        "lemma": "to",
        "pos": "PART",
        "tag": "TO",
        "dep": "aux",
        "head": 8,
        "aliases": []
      },
      {
        "i": 8,
        "text": "end",
        "ws": "",
        "lemma": "end",
        "pos": "VERB",
        "tag": "VB",
        "dep": "xcomp",
        "head": 6,
        "aliases": []
      },
      {
        "i": 9,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 6,
        "aliases": []
      }
    ],
    "matchedTokens": [],
    "conditions": [
      {
        "kind": "metric",
        "expr": "staccato_sents >= 2",
        "values": {
          "staccato_sents": 3
        }
      }
    ]
  },
  {
    "id": "prose.copula-drop-slogan",
    "pack": "prose",
    "severity": "warning",
    "scope": [
      "prose.*",
      "ui.title",
      "ui.heading",
      "ui.subtitle",
      "ui.caption",
      "ui.description",
      "ui.card"
    ],
    "message": "Copula-dropped billboard fragment ('Every process visible.', 'Every rule auditable.', 'All traffic encrypted.') deletes 'is/are' for ad-copy gravitas.",
    "fix": "Restore the finite verb in a complete sentence ('Every process is visible and every rule is auditable.') or use a pre-nominal modifier.",
    "bad": "Every process visible and every rule auditable",
    "good": "Every process is visible and every rule is auditable",
    "matchedText": "Every process visible",
    "tokens": [
      {
        "i": 0,
        "text": "Every",
        "ws": " ",
        "lemma": "every",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 1,
        "aliases": []
      },
      {
        "i": 1,
        "text": "process",
        "ws": " ",
        "lemma": "process",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 2,
        "aliases": []
      },
      {
        "i": 2,
        "text": "visible",
        "ws": " ",
        "lemma": "visible",
        "pos": "ADJ",
        "tag": "JJ",
        "dep": "ROOT",
        "head": 2,
        "aliases": []
      },
      {
        "i": 3,
        "text": "and",
        "ws": " ",
        "lemma": "and",
        "pos": "CCONJ",
        "tag": "CC",
        "dep": "cc",
        "head": 2,
        "aliases": []
      },
      {
        "i": 4,
        "text": "every",
        "ws": " ",
        "lemma": "every",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 5,
        "aliases": []
      },
      {
        "i": 5,
        "text": "rule",
        "ws": " ",
        "lemma": "rule",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 6,
        "aliases": []
      },
      {
        "i": 6,
        "text": "auditable",
        "ws": "",
        "lemma": "auditable",
        "pos": "ADJ",
        "tag": "JJ",
        "dep": "conj",
        "head": 2,
        "aliases": []
      }
    ],
    "matchedTokens": [
      0,
      1,
      2,
      4,
      5,
      6
    ],
    "conditions": [
      {
        "kind": "metric",
        "expr": "finite_verbs == 0",
        "values": {
          "finite_verbs": 0
        }
      },
      {
        "kind": "not_tree",
        "expr": "infinitive"
      },
      {
        "kind": "not_tree",
        "expr": "adjective >prep preposition"
      },
      {
        "kind": "not_tree",
        "expr": "past_participle >prep preposition"
      },
      {
        "kind": "tree",
        "expr": "'every|each|all' < noun . adjective"
      }
    ]
  },
  {
    "id": "prose.contact-clause-echo",
    "pack": "prose",
    "severity": "warning",
    "scope": [
      "prose.*",
      "ui.title",
      "ui.heading",
      "ui.subtitle",
      "ui.caption",
      "ui.description",
      "ui.card"
    ],
    "message": "Bongo-drum slogan ('People you know. Context you keep.') stacks bare '<Noun> you <verb>.' fragments back-to-back.",
    "fix": "State what the product does in one complete sentence.",
    "bad": "Users you trust. Context you preserve.",
    "good": "Trust users and preserve their context.",
    "matchedText": "Users you trust. Context you preserve.",
    "minConsecutive": 2,
    "tokens": [
      {
        "i": 0,
        "text": "Users",
        "ws": " ",
        "lemma": "user",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "npadvmod",
        "head": 2,
        "aliases": []
      },
      {
        "i": 1,
        "text": "you",
        "ws": " ",
        "lemma": "you",
        "pos": "PRON",
        "tag": "PRP",
        "dep": "nsubj",
        "head": 2,
        "aliases": []
      },
      {
        "i": 2,
        "text": "trust",
        "ws": "",
        "lemma": "trust",
        "pos": "VERB",
        "tag": "VBP",
        "dep": "ROOT",
        "head": 2,
        "aliases": []
      },
      {
        "i": 3,
        "text": ".",
        "ws": " ",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 2,
        "aliases": []
      },
      {
        "i": 4,
        "text": "Context",
        "ws": " ",
        "lemma": "context",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "npadvmod",
        "head": 6,
        "aliases": []
      },
      {
        "i": 5,
        "text": "you",
        "ws": " ",
        "lemma": "you",
        "pos": "PRON",
        "tag": "PRP",
        "dep": "nsubj",
        "head": 6,
        "aliases": []
      },
      {
        "i": 6,
        "text": "preserve",
        "ws": "",
        "lemma": "preserve",
        "pos": "VERB",
        "tag": "VBP",
        "dep": "ROOT",
        "head": 6,
        "aliases": []
      },
      {
        "i": 7,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 6,
        "aliases": []
      }
    ],
    "matchedTokens": [
      0,
      1,
      2,
      4,
      5,
      6
    ],
    "conditions": [
      {
        "kind": "metric",
        "expr": "words <= 5",
        "values": {
          "words": 3
        }
      },
      {
        "kind": "not_tree",
        "expr": "object"
      },
      {
        "kind": "tree",
        "expr": "[IS_SENT_START=true & POS IN (NOUN,PROPN)] . 'you|we' < action_finite_verb"
      }
    ]
  },
  {
    "id": "prose.negation-do-micdrop",
    "pack": "prose",
    "severity": "warning",
    "scope": [
      "prose.*",
      "ui.title",
      "ui.heading",
      "ui.subtitle",
      "ui.caption",
      "ui.description",
      "ui.card"
    ],
    "message": "Two-sentence LinkedIn mic-drop ('Ideas don't change lives. Launched products do.') stages a negative foil for a '<Subject> do.' punchline.",
    "fix": "Fold into one direct sentence ('Launched products change lives, not ideas.').",
    "bad": "Ideas don't change lives. Launched products do.",
    "good": "Launched products change lives, not ideas.",
    "matchedText": "Ideas don't change lives. Launched products do.",
    "tokens": [
      {
        "i": 0,
        "text": "Ideas",
        "ws": " ",
        "lemma": "idea",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "nsubj",
        "head": 3,
        "aliases": []
      },
      {
        "i": 1,
        "text": "do",
        "ws": "",
        "lemma": "do",
        "pos": "AUX",
        "tag": "VBP",
        "dep": "aux",
        "head": 3,
        "aliases": []
      },
      {
        "i": 2,
        "text": "n't",
        "ws": " ",
        "lemma": "not",
        "pos": "PART",
        "tag": "RB",
        "dep": "neg",
        "head": 3,
        "aliases": []
      },
      {
        "i": 3,
        "text": "change",
        "ws": " ",
        "lemma": "change",
        "pos": "VERB",
        "tag": "VB",
        "dep": "ROOT",
        "head": 3,
        "aliases": []
      },
      {
        "i": 4,
        "text": "lives",
        "ws": "",
        "lemma": "life",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "dobj",
        "head": 3,
        "aliases": []
      },
      {
        "i": 5,
        "text": ".",
        "ws": " ",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 3,
        "aliases": []
      },
      {
        "i": 6,
        "text": "Launched",
        "ws": " ",
        "lemma": "launch",
        "pos": "VERB",
        "tag": "VBN",
        "dep": "amod",
        "head": 7,
        "aliases": []
      },
      {
        "i": 7,
        "text": "products",
        "ws": " ",
        "lemma": "product",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "nsubj",
        "head": 8,
        "aliases": []
      },
      {
        "i": 8,
        "text": "do",
        "ws": "",
        "lemma": "do",
        "pos": "VERB",
        "tag": "VBP",
        "dep": "ROOT",
        "head": 8,
        "aliases": []
      },
      {
        "i": 9,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 8,
        "aliases": []
      }
    ],
    "matchedTokens": [
      2,
      7,
      8
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "[DEP=neg]",
        "group": "after"
      },
      {
        "kind": "metric",
        "expr": "words <= 4",
        "values": {
          "words": 3
        }
      },
      {
        "kind": "tree",
        "expr": "root+@do|can|will >nsubj noun"
      },
      {
        "kind": "not_tree",
        "expr": "object"
      },
      {
        "kind": "not_tree",
        "expr": "[DEP=neg]"
      }
    ]
  },
  {
    "id": "prose.trailing-as-clause",
    "pack": "prose",
    "severity": "warning",
    "scope": [
      "prose.body",
      "prose.caption",
      "ui.hint",
      "ui.subtitle",
      "ui.caption",
      "ui.description",
      "ui.card"
    ],
    "message": "Pantomime 'as it/they <verb>' tail ('assigned as they arrive', 'logged as they happen') stages a 3-word puppet clause instead of using one adverb.",
    "fix": "Replace the 'as it/they <verb>' clause with a single adverb or modifier ('automatically', 'live', 'at runtime').",
    "bad": "New support tickets are assigned as they arrive.",
    "good": "New support tickets are assigned automatically.",
    "matchedText": "are assigned as they arrive",
    "tokens": [
      {
        "i": 0,
        "text": "New",
        "ws": " ",
        "lemma": "new",
        "pos": "ADJ",
        "tag": "JJ",
        "dep": "amod",
        "head": 2,
        "aliases": []
      },
      {
        "i": 1,
        "text": "support",
        "ws": " ",
        "lemma": "support",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "compound",
        "head": 2,
        "aliases": []
      },
      {
        "i": 2,
        "text": "tickets",
        "ws": " ",
        "lemma": "ticket",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "nsubjpass",
        "head": 4,
        "aliases": []
      },
      {
        "i": 3,
        "text": "are",
        "ws": " ",
        "lemma": "be",
        "pos": "AUX",
        "tag": "VBP",
        "dep": "auxpass",
        "head": 4,
        "aliases": []
      },
      {
        "i": 4,
        "text": "assigned",
        "ws": " ",
        "lemma": "assign",
        "pos": "VERB",
        "tag": "VBN",
        "dep": "ROOT",
        "head": 4,
        "aliases": []
      },
      {
        "i": 5,
        "text": "as",
        "ws": " ",
        "lemma": "as",
        "pos": "SCONJ",
        "tag": "IN",
        "dep": "mark",
        "head": 7,
        "aliases": []
      },
      {
        "i": 6,
        "text": "they",
        "ws": " ",
        "lemma": "they",
        "pos": "PRON",
        "tag": "PRP",
        "dep": "nsubj",
        "head": 7,
        "aliases": []
      },
      {
        "i": 7,
        "text": "arrive",
        "ws": "",
        "lemma": "arrive",
        "pos": "VERB",
        "tag": "VBP",
        "dep": "advcl",
        "head": 4,
        "aliases": []
      },
      {
        "i": 8,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 4,
        "aliases": []
      }
    ],
    "matchedTokens": [
      3,
      4,
      5,
      6,
      7
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "verb .. 'as' < lexical_verb+noun_starved_verb+subordinate_clause >nsubj 'it|they'"
      }
    ]
  },
  {
    "id": "prose.multi-sentence-heading",
    "pack": "prose",
    "severity": "error",
    "scope": [
      "prose.heading",
      "ui.title",
      "ui.heading"
    ],
    "message": "Multi-sentence heading ('Edited footage. CGI unproven.') packs a two-part slogan or telegram into a single title.",
    "fix": "Collapse into one noun phrase ('Edited footage without proven CGI') or move the second claim into body text.",
    "bad": "Edited footage. CGI unproven.",
    "good": "Edited footage without proven CGI",
    "matchedText": "Edited footage. CGI unproven.",
    "level": "slot",
    "tokens": [
      {
        "i": 0,
        "text": "Edited",
        "ws": " ",
        "lemma": "edit",
        "pos": "VERB",
        "tag": "VBN",
        "dep": "amod",
        "head": 1,
        "aliases": []
      },
      {
        "i": 1,
        "text": "footage",
        "ws": "",
        "lemma": "footage",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "ROOT",
        "head": 1,
        "aliases": []
      },
      {
        "i": 2,
        "text": ".",
        "ws": " ",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 1,
        "aliases": []
      },
      {
        "i": 3,
        "text": "CGI",
        "ws": " ",
        "lemma": "CGI",
        "pos": "PROPN",
        "tag": "NNP",
        "dep": "ROOT",
        "head": 3,
        "aliases": []
      },
      {
        "i": 4,
        "text": "unproven",
        "ws": "",
        "lemma": "unproven",
        "pos": "ADV",
        "tag": "RB",
        "dep": "advmod",
        "head": 3,
        "aliases": []
      },
      {
        "i": 5,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 3,
        "aliases": []
      }
    ],
    "matchedTokens": [],
    "conditions": [
      {
        "kind": "metric",
        "expr": "heading_sents >= 2",
        "values": {
          "heading_sents": 2
        }
      }
    ]
  },
  {
    "id": "prose.vague-count-heading",
    "pack": "prose",
    "severity": "warning",
    "scope": [
      "prose.heading",
      "ui.title",
      "ui.heading"
    ],
    "message": "Vague '[number] different/key [nouns]' heading ('Two different scenes', 'Three key takeaways') over a short blurb states a count without naming the subject.",
    "fix": "Name the concrete items ('Skinny Bob vs. Crash Scene') or specify what is counted ('3 types of agent actions').",
    "bad": "## Two different scenes\n\nAligned 100 deduplicated frames from each upload.",
    "good": "## Scene pair comparison\n\nAligned 100 deduplicated frames from each upload.",
    "matchedText": "Two different scenes",
    "tokens": [
      {
        "i": 0,
        "text": "Two",
        "ws": " ",
        "lemma": "two",
        "pos": "NUM",
        "tag": "CD",
        "dep": "nummod",
        "head": 2,
        "aliases": []
      },
      {
        "i": 1,
        "text": "different",
        "ws": " ",
        "lemma": "different",
        "pos": "ADJ",
        "tag": "JJ",
        "dep": "amod",
        "head": 2,
        "aliases": []
      },
      {
        "i": 2,
        "text": "scenes",
        "ws": "",
        "lemma": "scene",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "ROOT",
        "head": 2,
        "aliases": []
      }
    ],
    "matchedTokens": [
      0,
      1,
      2
    ],
    "conditions": [
      {
        "kind": "metric",
        "expr": "section_words < 50",
        "values": {
          "section_words": 7
        }
      },
      {
        "kind": "tree",
        "expr": "noun+root (>nummod number) (>amod 'different|separate|distinct|various|key|main|simple|core|basic|major')"
      },
      {
        "kind": "not_tree",
        "expr": "noun+root >prep 'of'"
      }
    ]
  },
  {
    "id": "prose.heading-over-short-section",
    "pack": "prose",
    "severity": "warning",
    "scope": [
      "prose.heading",
      "ui.title",
      "ui.heading"
    ],
    "message": "4+ word heading over a tiny (<40-word) prose-only blurb ('A clue in the grain') inflates a stub or bullet point into a full section.",
    "fix": "Shorten the heading to 1–3 words ('Grain clue', 'Blink lag'), expand the section past 40 words, or collapse stub sections into a bullet list.",
    "bad": "## A clue in the grain\n\nAligned 100 deduplicated frames from each upload.",
    "good": "## Grain clue\n\nAligned 100 deduplicated frames from each upload.",
    "matchedText": "A clue in the grain",
    "level": "slot",
    "tokens": [
      {
        "i": 0,
        "text": "A",
        "ws": " ",
        "lemma": "a",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 1,
        "aliases": []
      },
      {
        "i": 1,
        "text": "clue",
        "ws": " ",
        "lemma": "clue",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "ROOT",
        "head": 1,
        "aliases": []
      },
      {
        "i": 2,
        "text": "in",
        "ws": " ",
        "lemma": "in",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 1,
        "aliases": []
      },
      {
        "i": 3,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 4,
        "aliases": []
      },
      {
        "i": 4,
        "text": "grain",
        "ws": "",
        "lemma": "grain",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "pobj",
        "head": 2,
        "aliases": []
      }
    ],
    "matchedTokens": [],
    "conditions": [
      {
        "kind": "metric",
        "expr": "words > 3 and section_words > 0 and section_words < 40 and section_has_code == 0 and section_has_media == 0",
        "values": {
          "words": 5,
          "section_words": 7,
          "section_has_code": 0,
          "section_has_media": 0
        }
      }
    ]
  },
  {
    "id": "ui.no-verbs-in-kpi",
    "pack": "ui",
    "severity": "error",
    "scope": [
      "ui.kpi",
      "ui.stat",
      "ui.badge"
    ],
    "message": "KPI microcopy wants '[number] [noun]', never verbs or prepositional actor tails ('rejected by the endpoint', 'served from cache').",
    "fix": "Use pure nouns: '0 failures', '0% rejections', '0% cache hits'.",
    "bad": "0 requests rejected by the endpoint",
    "good": "0 rejections",
    "matchedText": "rejected by",
    "tokens": [
      {
        "i": 0,
        "text": "0",
        "ws": " ",
        "lemma": "0",
        "pos": "NUM",
        "tag": "CD",
        "dep": "nummod",
        "head": 1,
        "aliases": []
      },
      {
        "i": 1,
        "text": "requests",
        "ws": " ",
        "lemma": "request",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "ROOT",
        "head": 1,
        "aliases": []
      },
      {
        "i": 2,
        "text": "rejected",
        "ws": " ",
        "lemma": "reject",
        "pos": "VERB",
        "tag": "VBN",
        "dep": "acl",
        "head": 1,
        "aliases": []
      },
      {
        "i": 3,
        "text": "by",
        "ws": " ",
        "lemma": "by",
        "pos": "ADP",
        "tag": "IN",
        "dep": "agent",
        "head": 2,
        "aliases": []
      },
      {
        "i": 4,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 5,
        "aliases": []
      },
      {
        "i": 5,
        "text": "endpoint",
        "ws": "",
        "lemma": "endpoint",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "pobj",
        "head": 3,
        "aliases": []
      }
    ],
    "matchedTokens": [
      2,
      3
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "participle > preposition"
      }
    ]
  },
  {
    "id": "ui.digits-not-prose-quantifiers",
    "pack": "ui",
    "severity": "error",
    "scope": [
      "ui.kpi",
      "ui.stat"
    ],
    "message": "Spell metrics with digits ('0', '1', '100%'), not literary prose words ('None failed', 'One square per pair', 'Every call priced').",
    "fix": "Use digits ('0 failures', '1 square per pair') — or delete if stating table-stakes behavior.",
    "bad": "One square per pair of changes",
    "good": "1 square per pair",
    "matchedText": "One",
    "tokens": [
      {
        "i": 0,
        "text": "One",
        "ws": " ",
        "lemma": "one",
        "pos": "NUM",
        "tag": "CD",
        "dep": "nummod",
        "head": 1,
        "aliases": []
      },
      {
        "i": 1,
        "text": "square",
        "ws": " ",
        "lemma": "square",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "ROOT",
        "head": 1,
        "aliases": []
      },
      {
        "i": 2,
        "text": "per",
        "ws": " ",
        "lemma": "per",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 1,
        "aliases": []
      },
      {
        "i": 3,
        "text": "pair",
        "ws": " ",
        "lemma": "pair",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "pobj",
        "head": 2,
        "aliases": []
      },
      {
        "i": 4,
        "text": "of",
        "ws": " ",
        "lemma": "of",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 3,
        "aliases": []
      },
      {
        "i": 5,
        "text": "changes",
        "ws": "",
        "lemma": "change",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "pobj",
        "head": 4,
        "aliases": []
      }
    ],
    "matchedTokens": [
      0
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "'none|every|all|no|zero|one'"
      }
    ]
  },
  {
    "id": "ui.no-clauses-in-subtitle",
    "pack": "ui",
    "severity": "error",
    "scope": [
      "ui.subtitle",
      "ui.caption",
      "ui.description"
    ],
    "message": "UI subtitles must not contain finite verbs, relative clauses ('the day they started', 'the work it was made for'), or 3-part slogans.",
    "fix": "Delete the subtitle prop, or fold 1–2 qualifier words into the title ('Runs by start day (UTC)').",
    "bad": "The work it was made for, the results they produced when tested, and the users who found it useful",
    "good": "Work-tested results",
    "matchedText": "made",
    "tokens": [
      {
        "i": 0,
        "text": "The",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 1,
        "aliases": []
      },
      {
        "i": 1,
        "text": "work",
        "ws": " ",
        "lemma": "work",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "ROOT",
        "head": 1,
        "aliases": []
      },
      {
        "i": 2,
        "text": "it",
        "ws": " ",
        "lemma": "it",
        "pos": "PRON",
        "tag": "PRP",
        "dep": "nsubjpass",
        "head": 4,
        "aliases": []
      },
      {
        "i": 3,
        "text": "was",
        "ws": " ",
        "lemma": "be",
        "pos": "AUX",
        "tag": "VBD",
        "dep": "auxpass",
        "head": 4,
        "aliases": []
      },
      {
        "i": 4,
        "text": "made",
        "ws": " ",
        "lemma": "make",
        "pos": "VERB",
        "tag": "VBN",
        "dep": "relcl",
        "head": 1,
        "aliases": []
      },
      {
        "i": 5,
        "text": "for",
        "ws": "",
        "lemma": "for",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 4,
        "aliases": []
      },
      {
        "i": 6,
        "text": ",",
        "ws": " ",
        "lemma": ",",
        "pos": "PUNCT",
        "tag": ",",
        "dep": "punct",
        "head": 1,
        "aliases": []
      },
      {
        "i": 7,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 8,
        "aliases": []
      },
      {
        "i": 8,
        "text": "results",
        "ws": " ",
        "lemma": "result",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "appos",
        "head": 1,
        "aliases": []
      },
      {
        "i": 9,
        "text": "they",
        "ws": " ",
        "lemma": "they",
        "pos": "PRON",
        "tag": "PRP",
        "dep": "nsubj",
        "head": 10,
        "aliases": []
      },
      {
        "i": 10,
        "text": "produced",
        "ws": " ",
        "lemma": "produce",
        "pos": "VERB",
        "tag": "VBD",
        "dep": "relcl",
        "head": 8,
        "aliases": []
      },
      {
        "i": 11,
        "text": "when",
        "ws": " ",
        "lemma": "when",
        "pos": "SCONJ",
        "tag": "WRB",
        "dep": "advmod",
        "head": 12,
        "aliases": []
      },
      {
        "i": 12,
        "text": "tested",
        "ws": "",
        "lemma": "test",
        "pos": "VERB",
        "tag": "VBN",
        "dep": "advcl",
        "head": 10,
        "aliases": []
      },
      {
        "i": 13,
        "text": ",",
        "ws": " ",
        "lemma": ",",
        "pos": "PUNCT",
        "tag": ",",
        "dep": "punct",
        "head": 10,
        "aliases": []
      },
      {
        "i": 14,
        "text": "and",
        "ws": " ",
        "lemma": "and",
        "pos": "CCONJ",
        "tag": "CC",
        "dep": "cc",
        "head": 8,
        "aliases": []
      },
      {
        "i": 15,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 16,
        "aliases": []
      },
      {
        "i": 16,
        "text": "users",
        "ws": " ",
        "lemma": "user",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "conj",
        "head": 8,
        "aliases": []
      },
      {
        "i": 17,
        "text": "who",
        "ws": " ",
        "lemma": "who",
        "pos": "PRON",
        "tag": "WP",
        "dep": "nsubj",
        "head": 18,
        "aliases": []
      },
      {
        "i": 18,
        "text": "found",
        "ws": " ",
        "lemma": "find",
        "pos": "VERB",
        "tag": "VBD",
        "dep": "relcl",
        "head": 16,
        "aliases": []
      },
      {
        "i": 19,
        "text": "it",
        "ws": " ",
        "lemma": "it",
        "pos": "PRON",
        "tag": "PRP",
        "dep": "dobj",
        "head": 18,
        "aliases": []
      },
      {
        "i": 20,
        "text": "useful",
        "ws": "",
        "lemma": "useful",
        "pos": "ADJ",
        "tag": "JJ",
        "dep": "amod",
        "head": 1,
        "aliases": []
      }
    ],
    "matchedTokens": [
      3,
      4,
      10,
      18
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "relative_clause"
      },
      {
        "kind": "tree",
        "expr": "finite_verb"
      }
    ]
  },
  {
    "id": "ui.subtitle-echoes-title",
    "pack": "ui",
    "severity": "warning",
    "scope": [
      "ui.subtitle",
      "ui.caption",
      "ui.description"
    ],
    "message": "Subtitle repeats words already in its paired title — classic empty prop-filling.",
    "fix": "Delete the subtitle or move the single new detail (e.g. 'UTC') into the title.",
    "bad": "Error rate analysis for API failures during peak hours.",
    "good": "Peak hour failure patterns",
    "matchedText": "Error rate analysis for API failures during peak hours.",
    "pairedTitle": "Error Rate",
    "tokens": [
      {
        "i": 0,
        "text": "Error",
        "ws": " ",
        "lemma": "error",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "compound",
        "head": 1,
        "aliases": []
      },
      {
        "i": 1,
        "text": "rate",
        "ws": " ",
        "lemma": "rate",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "compound",
        "head": 2,
        "aliases": []
      },
      {
        "i": 2,
        "text": "analysis",
        "ws": " ",
        "lemma": "analysis",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "ROOT",
        "head": 2,
        "aliases": []
      },
      {
        "i": 3,
        "text": "for",
        "ws": " ",
        "lemma": "for",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 2,
        "aliases": []
      },
      {
        "i": 4,
        "text": "API",
        "ws": " ",
        "lemma": "api",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "compound",
        "head": 5,
        "aliases": []
      },
      {
        "i": 5,
        "text": "failures",
        "ws": " ",
        "lemma": "failure",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "pobj",
        "head": 3,
        "aliases": []
      },
      {
        "i": 6,
        "text": "during",
        "ws": " ",
        "lemma": "during",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 2,
        "aliases": []
      },
      {
        "i": 7,
        "text": "peak",
        "ws": " ",
        "lemma": "peak",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "compound",
        "head": 8,
        "aliases": []
      },
      {
        "i": 8,
        "text": "hours",
        "ws": "",
        "lemma": "hour",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "pobj",
        "head": 6,
        "aliases": []
      },
      {
        "i": 9,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 2,
        "aliases": []
      }
    ],
    "matchedTokens": [],
    "conditions": [
      {
        "kind": "metric",
        "expr": "title_overlap >= 1",
        "values": {
          "title_overlap": 2
        }
      }
    ]
  },
  {
    "id": "ui.affordance-mansplain",
    "pack": "ui",
    "severity": "error",
    "scope": [
      "ui.*"
    ],
    "message": "UI is mansplaining how filters, clicks, or time windows work ('Filters apply to every figure below', 'Select one to filter the page by it').",
    "fix": "Delete the explanation — the filter bar and active pills already show affordance.",
    "bad": "Select the time window in order to filter the page by it",
    "good": "Select a time window",
    "matchedText": "Select … filter … page",
    "tokens": [
      {
        "i": 0,
        "text": "Select",
        "ws": " ",
        "lemma": "select",
        "pos": "VERB",
        "tag": "VB",
        "dep": "ROOT",
        "head": 0,
        "aliases": []
      },
      {
        "i": 1,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 3,
        "aliases": []
      },
      {
        "i": 2,
        "text": "time",
        "ws": " ",
        "lemma": "time",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "compound",
        "head": 3,
        "aliases": []
      },
      {
        "i": 3,
        "text": "window",
        "ws": " ",
        "lemma": "window",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "dobj",
        "head": 0,
        "aliases": []
      },
      {
        "i": 4,
        "text": "in",
        "ws": " ",
        "lemma": "in",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 0,
        "aliases": []
      },
      {
        "i": 5,
        "text": "order",
        "ws": " ",
        "lemma": "order",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "pobj",
        "head": 4,
        "aliases": []
      },
      {
        "i": 6,
        "text": "to",
        "ws": " ",
        "lemma": "to",
        "pos": "PART",
        "tag": "TO",
        "dep": "aux",
        "head": 7,
        "aliases": []
      },
      {
        "i": 7,
        "text": "filter",
        "ws": " ",
        "lemma": "filter",
        "pos": "VERB",
        "tag": "VB",
        "dep": "acl",
        "head": 5,
        "aliases": []
      },
      {
        "i": 8,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 9,
        "aliases": []
      },
      {
        "i": 9,
        "text": "page",
        "ws": " ",
        "lemma": "page",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "dobj",
        "head": 7,
        "aliases": []
      },
      {
        "i": 10,
        "text": "by",
        "ws": " ",
        "lemma": "by",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 7,
        "aliases": []
      },
      {
        "i": 11,
        "text": "it",
        "ws": "",
        "lemma": "it",
        "pos": "PRON",
        "tag": "PRP",
        "dep": "pobj",
        "head": 10,
        "aliases": []
      }
    ],
    "matchedTokens": [
      0,
      7,
      9,
      10,
      11
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "@select|click >> @filter >> 'page'"
      },
      {
        "kind": "tree",
        "expr": "'by' > 'it'"
      }
    ]
  },
  {
    "id": "ui.every-sweep",
    "pack": "ui",
    "severity": "warning",
    "scope": [
      "ui.*"
    ],
    "message": "Dramatic 'Every ...' quantifier repeated 3+ times across the same UI view.",
    "fix": "Strip sweeping 'Every' phrasing from dashboard chrome.",
    "bad": "Every click updates every widget | Every scroll loads every new section",
    "good": "Each click updates each widget | Each scroll loads each new section",
    "matchedText": "Every",
    "tokens": [
      {
        "i": 0,
        "text": "Every",
        "ws": " ",
        "lemma": "every",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 1,
        "aliases": []
      },
      {
        "i": 1,
        "text": "click",
        "ws": " ",
        "lemma": "click",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 2,
        "aliases": []
      },
      {
        "i": 2,
        "text": "updates",
        "ws": " ",
        "lemma": "update",
        "pos": "VERB",
        "tag": "VBZ",
        "dep": "ROOT",
        "head": 2,
        "aliases": []
      },
      {
        "i": 3,
        "text": "every",
        "ws": " ",
        "lemma": "every",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 4,
        "aliases": []
      },
      {
        "i": 4,
        "text": "widget",
        "ws": " ",
        "lemma": "widget",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "dobj",
        "head": 2,
        "aliases": []
      },
      {
        "i": 5,
        "text": "|",
        "ws": " ",
        "lemma": "|",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "advmod",
        "head": 8,
        "aliases": []
      },
      {
        "i": 6,
        "text": "Every",
        "ws": " ",
        "lemma": "every",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 7,
        "aliases": []
      },
      {
        "i": 7,
        "text": "scroll",
        "ws": " ",
        "lemma": "scroll",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 8,
        "aliases": []
      },
      {
        "i": 8,
        "text": "loads",
        "ws": " ",
        "lemma": "load",
        "pos": "VERB",
        "tag": "VBZ",
        "dep": "ccomp",
        "head": 2,
        "aliases": []
      },
      {
        "i": 9,
        "text": "every",
        "ws": " ",
        "lemma": "every",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 11,
        "aliases": []
      },
      {
        "i": 10,
        "text": "new",
        "ws": " ",
        "lemma": "new",
        "pos": "ADJ",
        "tag": "JJ",
        "dep": "amod",
        "head": 11,
        "aliases": []
      },
      {
        "i": 11,
        "text": "section",
        "ws": "",
        "lemma": "section",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "dobj",
        "head": 8,
        "aliases": []
      }
    ],
    "matchedTokens": [
      0,
      3,
      6,
      9
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "'every'"
      }
    ]
  },
  {
    "id": "ui.clause-or-punchline-in-title",
    "pack": "ui",
    "severity": "error",
    "scope": [
      "ui.title",
      "ui.heading"
    ],
    "message": "UI titles are noun/gerund labels, not declarative sentences ('The pose changes', '100 images make 99 changes'), questions ('Was the blink reused?'), or imperative commands ('Shift one sequence').",
    "fix": "Use a standalone noun or gerund phrase ('Pose shift', 'Sequence lag', 'Agent failure hotspots'); put action verbs on data-occam=\"button\".",
    "bad": "The second change lasts longer",
    "good": "Blink duration delta",
    "matchedText": "The second change lasts",
    "tokens": [
      {
        "i": 0,
        "text": "The",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 2,
        "aliases": []
      },
      {
        "i": 1,
        "text": "second",
        "ws": " ",
        "lemma": "second",
        "pos": "ADJ",
        "tag": "JJ",
        "dep": "amod",
        "head": 2,
        "aliases": []
      },
      {
        "i": 2,
        "text": "change",
        "ws": " ",
        "lemma": "change",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 3,
        "aliases": []
      },
      {
        "i": 3,
        "text": "lasts",
        "ws": " ",
        "lemma": "last",
        "pos": "VERB",
        "tag": "VBZ",
        "dep": "ROOT",
        "head": 3,
        "aliases": []
      },
      {
        "i": 4,
        "text": "longer",
        "ws": "",
        "lemma": "long",
        "pos": "ADJ",
        "tag": "JJR",
        "dep": "advmod",
        "head": 3,
        "aliases": []
      }
    ],
    "matchedTokens": [
      0,
      1,
      2,
      3,
      4
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "verb > subject > [POS IN (DET,NUM,ADJ,PRON)]"
      },
      {
        "kind": "tree",
        "expr": "verb (> subject) (> [DEP IN (dobj,obj,attr,acomp,prep,advmod,prt,xcomp,ccomp,oprd,agent)])"
      }
    ]
  },
  {
    "id": "ui.button-bloated-copy",
    "pack": "ui",
    "severity": "error",
    "scope": [
      "ui.button"
    ],
    "message": "Button copy must be a terse '[Verb] ([Noun])' action ('Save changes', 'Export CSV'), never 'Click here to...', polite filler, or multi-clause prose.",
    "fix": "Name the direct action in 1–4 words ('Save changes', 'Create API key', 'Open Playground').",
    "bad": "Click here to save changes",
    "good": "Save changes",
    "matchedText": "Click here",
    "level": "slot",
    "tokens": [
      {
        "i": 0,
        "text": "Click",
        "ws": " ",
        "lemma": "click",
        "pos": "VERB",
        "tag": "VB",
        "dep": "ROOT",
        "head": 0,
        "aliases": []
      },
      {
        "i": 1,
        "text": "here",
        "ws": " ",
        "lemma": "here",
        "pos": "ADV",
        "tag": "RB",
        "dep": "advmod",
        "head": 0,
        "aliases": []
      },
      {
        "i": 2,
        "text": "to",
        "ws": " ",
        "lemma": "to",
        "pos": "PART",
        "tag": "TO",
        "dep": "aux",
        "head": 3,
        "aliases": []
      },
      {
        "i": 3,
        "text": "save",
        "ws": " ",
        "lemma": "save",
        "pos": "VERB",
        "tag": "VB",
        "dep": "advcl",
        "head": 0,
        "aliases": []
      },
      {
        "i": 4,
        "text": "changes",
        "ws": "",
        "lemma": "change",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "dobj",
        "head": 3,
        "aliases": []
      }
    ],
    "matchedTokens": [
      0,
      1,
      3
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "@click|tap|press . 'here|now|below'"
      },
      {
        "kind": "tree",
        "expr": "subordinate_clause"
      }
    ]
  },
  {
    "id": "typst.meta-signposting",
    "pack": "typst",
    "severity": "info",
    "scope": [
      "prose.body"
    ],
    "message": "Meta-signposting ('As we will show later', 'In this section we...') delays the actual claim.",
    "fix": "State the claim directly or cite the section.",
    "bad": "As we will show later in Section 3, the proposed algorithm achieves linear time complexity for sparse matrix operations.",
    "good": "The proposed algorithm achieves linear time complexity for sparse matrix operations (Section 3).",
    "matchedText": "As we will show",
    "tokens": [
      {
        "i": 0,
        "text": "As",
        "ws": " ",
        "lemma": "as",
        "pos": "SCONJ",
        "tag": "IN",
        "dep": "mark",
        "head": 3,
        "aliases": []
      },
      {
        "i": 1,
        "text": "we",
        "ws": " ",
        "lemma": "we",
        "pos": "PRON",
        "tag": "PRP",
        "dep": "nsubj",
        "head": 3,
        "aliases": []
      },
      {
        "i": 2,
        "text": "will",
        "ws": " ",
        "lemma": "will",
        "pos": "AUX",
        "tag": "MD",
        "dep": "aux",
        "head": 3,
        "aliases": []
      },
      {
        "i": 3,
        "text": "show",
        "ws": " ",
        "lemma": "show",
        "pos": "VERB",
        "tag": "VB",
        "dep": "advcl",
        "head": 12,
        "aliases": []
      },
      {
        "i": 4,
        "text": "later",
        "ws": " ",
        "lemma": "later",
        "pos": "ADV",
        "tag": "RB",
        "dep": "advmod",
        "head": 3,
        "aliases": []
      },
      {
        "i": 5,
        "text": "in",
        "ws": " ",
        "lemma": "in",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 3,
        "aliases": []
      },
      {
        "i": 6,
        "text": "Section",
        "ws": " ",
        "lemma": "Section",
        "pos": "PROPN",
        "tag": "NNP",
        "dep": "pobj",
        "head": 5,
        "aliases": []
      },
      {
        "i": 7,
        "text": "3",
        "ws": "",
        "lemma": "3",
        "pos": "NUM",
        "tag": "CD",
        "dep": "nummod",
        "head": 6,
        "aliases": []
      },
      {
        "i": 8,
        "text": ",",
        "ws": " ",
        "lemma": ",",
        "pos": "PUNCT",
        "tag": ",",
        "dep": "punct",
        "head": 12,
        "aliases": []
      },
      {
        "i": 9,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 11,
        "aliases": []
      },
      {
        "i": 10,
        "text": "proposed",
        "ws": " ",
        "lemma": "propose",
        "pos": "VERB",
        "tag": "VBN",
        "dep": "amod",
        "head": 11,
        "aliases": []
      },
      {
        "i": 11,
        "text": "algorithm",
        "ws": " ",
        "lemma": "algorithm",
        "pos": "PROPN",
        "tag": "NNP",
        "dep": "nsubj",
        "head": 12,
        "aliases": []
      },
      {
        "i": 12,
        "text": "achieves",
        "ws": " ",
        "lemma": "achieve",
        "pos": "VERB",
        "tag": "VBZ",
        "dep": "ROOT",
        "head": 12,
        "aliases": []
      },
      {
        "i": 13,
        "text": "linear",
        "ws": " ",
        "lemma": "linear",
        "pos": "ADJ",
        "tag": "JJ",
        "dep": "amod",
        "head": 14,
        "aliases": []
      },
      {
        "i": 14,
        "text": "time",
        "ws": " ",
        "lemma": "time",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "compound",
        "head": 15,
        "aliases": []
      },
      {
        "i": 15,
        "text": "complexity",
        "ws": " ",
        "lemma": "complexity",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "dobj",
        "head": 12,
        "aliases": []
      },
      {
        "i": 16,
        "text": "for",
        "ws": " ",
        "lemma": "for",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 15,
        "aliases": []
      },
      {
        "i": 17,
        "text": "sparse",
        "ws": " ",
        "lemma": "sparse",
        "pos": "ADJ",
        "tag": "JJ",
        "dep": "amod",
        "head": 19,
        "aliases": []
      },
      {
        "i": 18,
        "text": "matrix",
        "ws": " ",
        "lemma": "matrix",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "compound",
        "head": 19,
        "aliases": []
      },
      {
        "i": 19,
        "text": "operations",
        "ws": "",
        "lemma": "operation",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "pobj",
        "head": 16,
        "aliases": []
      },
      {
        "i": 20,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 12,
        "aliases": []
      }
    ],
    "matchedTokens": [
      0,
      1,
      2,
      3
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "'as' . 'we' . 'will' . @show|see|discuss|demonstrate"
      }
    ]
  },
  {
    "id": "typst.hedge-stack",
    "pack": "typst",
    "severity": "warning",
    "scope": [
      "prose.*"
    ],
    "message": "Double hedge ('could potentially', 'might possibly'): the modal already hedges.",
    "fix": "Keep only the modal ('could', 'may') or state the bound.",
    "bad": "The system might possibly fail under high load conditions.",
    "good": "The system may fail under high load conditions.",
    "matchedText": "might possibly",
    "tokens": [
      {
        "i": 0,
        "text": "The",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 1,
        "aliases": []
      },
      {
        "i": 1,
        "text": "system",
        "ws": " ",
        "lemma": "system",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "nsubj",
        "head": 4,
        "aliases": []
      },
      {
        "i": 2,
        "text": "might",
        "ws": " ",
        "lemma": "might",
        "pos": "AUX",
        "tag": "MD",
        "dep": "aux",
        "head": 4,
        "aliases": []
      },
      {
        "i": 3,
        "text": "possibly",
        "ws": " ",
        "lemma": "possibly",
        "pos": "ADV",
        "tag": "RB",
        "dep": "advmod",
        "head": 4,
        "aliases": []
      },
      {
        "i": 4,
        "text": "fail",
        "ws": " ",
        "lemma": "fail",
        "pos": "VERB",
        "tag": "VB",
        "dep": "ROOT",
        "head": 4,
        "aliases": []
      },
      {
        "i": 5,
        "text": "under",
        "ws": " ",
        "lemma": "under",
        "pos": "ADP",
        "tag": "IN",
        "dep": "prep",
        "head": 4,
        "aliases": []
      },
      {
        "i": 6,
        "text": "high",
        "ws": " ",
        "lemma": "high",
        "pos": "ADJ",
        "tag": "JJ",
        "dep": "amod",
        "head": 8,
        "aliases": []
      },
      {
        "i": 7,
        "text": "load",
        "ws": " ",
        "lemma": "load",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "compound",
        "head": 8,
        "aliases": []
      },
      {
        "i": 8,
        "text": "conditions",
        "ws": "",
        "lemma": "condition",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "pobj",
        "head": 5,
        "aliases": []
      },
      {
        "i": 9,
        "text": ".",
        "ws": "",
        "lemma": ".",
        "pos": "PUNCT",
        "tag": ".",
        "dep": "punct",
        "head": 4,
        "aliases": []
      }
    ],
    "matchedTokens": [
      2,
      3
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "'may|might|could' . 'potentially|possibly|perhaps|arguably'"
      }
    ]
  },
  {
    "id": "typst.caption-clause-tail",
    "pack": "typst",
    "severity": "warning",
    "scope": [
      "prose.caption"
    ],
    "message": "Figure caption drags a subordinate or relative clause tail.",
    "fix": "Keep figure captions to a crisp noun phrase ('Tool calls reported by the harness').",
    "bad": "The tool calls reported by the harness when it runs",
    "good": "Tool calls reported by the harness",
    "matchedText": "runs",
    "tokens": [
      {
        "i": 0,
        "text": "The",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 2,
        "aliases": []
      },
      {
        "i": 1,
        "text": "tool",
        "ws": " ",
        "lemma": "tool",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "compound",
        "head": 2,
        "aliases": []
      },
      {
        "i": 2,
        "text": "calls",
        "ws": " ",
        "lemma": "call",
        "pos": "NOUN",
        "tag": "NNS",
        "dep": "ROOT",
        "head": 2,
        "aliases": []
      },
      {
        "i": 3,
        "text": "reported",
        "ws": " ",
        "lemma": "report",
        "pos": "VERB",
        "tag": "VBN",
        "dep": "acl",
        "head": 2,
        "aliases": []
      },
      {
        "i": 4,
        "text": "by",
        "ws": " ",
        "lemma": "by",
        "pos": "ADP",
        "tag": "IN",
        "dep": "agent",
        "head": 3,
        "aliases": []
      },
      {
        "i": 5,
        "text": "the",
        "ws": " ",
        "lemma": "the",
        "pos": "DET",
        "tag": "DT",
        "dep": "det",
        "head": 6,
        "aliases": []
      },
      {
        "i": 6,
        "text": "harness",
        "ws": " ",
        "lemma": "harness",
        "pos": "NOUN",
        "tag": "NN",
        "dep": "pobj",
        "head": 4,
        "aliases": []
      },
      {
        "i": 7,
        "text": "when",
        "ws": " ",
        "lemma": "when",
        "pos": "SCONJ",
        "tag": "WRB",
        "dep": "advmod",
        "head": 9,
        "aliases": []
      },
      {
        "i": 8,
        "text": "it",
        "ws": " ",
        "lemma": "it",
        "pos": "PRON",
        "tag": "PRP",
        "dep": "nsubj",
        "head": 9,
        "aliases": []
      },
      {
        "i": 9,
        "text": "runs",
        "ws": "",
        "lemma": "run",
        "pos": "VERB",
        "tag": "VBZ",
        "dep": "advcl",
        "head": 3,
        "aliases": []
      }
    ],
    "matchedTokens": [
      9
    ],
    "conditions": [
      {
        "kind": "tree",
        "expr": "subordinate_clause+finite_verb"
      }
    ]
  }
]
