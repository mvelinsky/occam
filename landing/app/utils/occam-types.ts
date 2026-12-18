export type Severity = 'error' | 'warning' | 'info'
export type Mode = 'auto' | 'markdown' | 'typst' | 'ui'
export type PlaygroundTab = 'check' | 'explain'
export type Range = [number, number]

export interface Example {
  bad: string
  good: string
  matched_text?: string
  paired_title?: string
}

export interface Finding {
  rule_id: string
  severity: Severity
  scope: string
  message: string
  fix: string | null
  example: Example | null
  matched_text: string
  context_text: string
  paired_title: string | null
  line: number
  range: Range
  marks: Range[]
}

export interface CheckResult {
  mode: Exclude<Mode, 'auto'>
  extractor: 'markdown' | 'typst' | 'ui' | 'ui-lines'
  model: string
  slots: Range[]
  findings: Finding[]
  ms: number
}

export interface Token {
  i: number
  text: string
  ws: string
  lemma: string
  pos: string
  tag: string
  dep: string
  head: number
  aliases: string[]
}

export interface Condition {
  group: 'all' | 'any' | 'after'
  kind: 'tree' | 'not_tree' | 'metric'
  expr: string
  passed?: boolean
  tokens?: number[]
  values?: Record<string, number>
}

export interface SentenceExplanation {
  text: string
  root: number
  tokens: Token[]
  metrics: Record<string, number>
  matched_tokens?: number[]
}

export interface Explanation {
  root: number
  tokens: Token[]
  metrics: Record<string, number>
  conditions: Condition[]
  sentences?: SentenceExplanation[]
  dsl_error?: string | null
  ms?: number
}

export interface Rule {
  id: string
  severity: Severity
  scope: string[]
  level: 'sentence' | 'slot'
  min_consecutive?: number
  after_rule_id?: string | null
  once_per_file?: boolean
  message: string
  fix: string | null
  examples: Example[]
  conditions: Condition[]
  parsers: string[]
  source: string | null
}

export interface Health {
  ok: boolean
  model: string
  rules: number
}

export interface BootState {
  ready: boolean
  pct: number
  stage: string
  detail: string
  bootMs: number | null
  error: string | null
}

export interface SamplePreset {
  id: string
  label: string
  mode: Mode
  text: string
}

export const SEVERITIES: Severity[] = ['error', 'warning', 'info']
export const severityRank: Record<Severity, number> = { error: 0, warning: 1, info: 2 }

export const SAMPLE_PRESETS: SamplePreset[] = [
  {
    id: 'prose',
    label: 'PROSE SLOP',
    mode: 'markdown',
    text: [
      '# Architecture Notes',
      '',
      'It is not merely a syntax linter — it is a structural weapon that parses every sentence into a dependency tree, the way a compiler checks code.',
      '',
      'Each new model produces fewer obvious buzzwords, and the ones that remain are harder to spot by eye, so teams miss them during review.',
      '',
      '```sh',
      'occam check --strict docs/   # fenced code is skipped',
      '```',
      '',
      'New conversations are assigned as they arrive. People you know. Context you keep.',
      '',
      'Occam logs every finding in CI, and you decide which edits matter most for your team.',
      '',
    ].join('\n'),
  },
  {
    id: 'ui',
    label: 'UI MICROCOPY',
    mode: 'ui',
    text: `<section class="settings-card">
  <h2 data-occam="title">Workspace Settings</h2>
  <p data-occam="subtitle">Manage your workspace settings and preferences from this page.</p>
  <p data-occam="description">A unified view of requests that failed and how filters apply to every chart below.</p>
  <span data-occam="kpi">0% rejected by the endpoint</span>
  <button data-occam="button">Click here to save changes</button>
</section>
`,
  },
  {
    id: 'typst',
    label: 'TYPST PAPER',
    mode: 'typst',
    text: `#set page(width: 16cm)

= Introduction

In this section we will potentially examine how the baseline behaves under load. The architecture is not merely faster — it routes tokens in constant memory, and the ones for long sequences stay bounded by eye.

#figure(
  rect(width: 8cm, height: 3cm),
  caption: [This figure illustrates how latency scales across batch sizes when caching is enabled.],
)
`,
  },
  {
    id: 'clean',
    label: 'RAZOR CLEAN',
    mode: 'markdown',
    text: `# Loopback Daemon

Occam loads spaCy once in a background process and reuses the pipeline across runs.

Single-file checks finish in 55 ms. Strict mode exits 1 on any warning or error.
`,
  },
]
