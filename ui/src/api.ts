export type Severity = 'error' | 'warning' | 'info'
export type Mode = 'auto' | 'markdown' | 'typst' | 'ui'
export type Page = 'check' | 'explain'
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

async function request<T>(path: string, body?: unknown, signal?: AbortSignal): Promise<T> {
  const res = await fetch(path, {
    method: body === undefined ? 'GET' : 'POST',
    headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
    signal,
  })
  const data = await res.json().catch(() => null)
  // Non-JSON means the dev proxy answered for a dead engine; callers treat TypeError as offline.
  if (data === null) throw new TypeError(`engine unreachable (HTTP ${res.status})`)
  if (!res.ok) throw new Error(data.error ?? `HTTP ${res.status}`)
  return data as T
}

export const api = {
  health: () => request<Health>('/api/health'),
  rules: () => request<{ rules: Rule[] }>('/api/rules').then((r) => r.rules),
  check: (text: string, mode: Mode, uiScope: string, signal?: AbortSignal) =>
    request<CheckResult>('/api/check', { text, mode, ui_scope: uiScope }, signal),
  explain: (
    text: string,
    opts: { ruleId?: string | null; pairedTitle?: string | null; treeExpr?: string | null } = {},
    signal?: AbortSignal,
  ) =>
    request<Explanation>(
      '/api/explain',
      {
        text,
        rule_id: opts.ruleId ?? null,
        paired_title: opts.pairedTitle ?? null,
        tree_expr: opts.treeExpr ?? null,
      },
      signal,
    ),
}

export const SEVERITIES: Severity[] = ['error', 'warning', 'info']
export const severityRank: Record<Severity, number> = { error: 0, warning: 1, info: 2 }
