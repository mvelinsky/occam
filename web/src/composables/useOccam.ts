import { computed, reactive, ref, shallowRef, watch, type Ref } from 'vue'
import { api, severityRank, type CheckResult, type Explanation, type Finding, type Health, type Mode, type Range, type Rule, type Severity } from '../api'
import { complement, diffEdit, rebase } from '../lib/ranges'

function stored<T>(key: string, initial: T): Ref<T> {
  let value = initial
  try {
    const raw = localStorage.getItem(key)
    if (raw !== null) value = JSON.parse(raw) as T
  } catch {
    /* ignore corrupt storage */
  }
  const r = ref(value) as Ref<T>
  watch(r, (v) => localStorage.setItem(key, JSON.stringify(v)), { deep: true })
  return r
}

export type Status = 'connecting' | 'idle' | 'checking' | 'offline' | 'error'

const CHECK_DELAY = 280

export function useOccam() {
  const text = stored('occam.text', '')
  const mode = stored<Mode>('occam.mode', 'auto')
  const uiScope = stored('occam.uiScope', 'text')
  const disabled = stored<string[]>('occam.disabled', [])
  const hiddenSeverities = stored<Severity[]>('occam.hiddenSeverities', [])

  const health = ref<Health | null>(null)
  const rules = shallowRef<Rule[]>([])
  const status = ref<Status>('connecting')
  const error = ref<string | null>(null)
  const result = shallowRef<CheckResult | null>(null)
  const findings = shallowRef<Finding[]>([])
  const skipped = shallowRef<Range[]>([])

  const activeKey = ref<string | null>(null)
  const hoveredKey = ref<string | null>(null)

  let lastText = text.value
  let timer: ReturnType<typeof setTimeout> | undefined
  let inflight: AbortController | null = null

  watch(text, (next) => {
    const edit = diffEdit(lastText, next)
    lastText = next
    if (edit) {
      findings.value = findings.value.flatMap((f) => {
        const range = rebase(f.range, edit)
        if (!range) return []
        const marks = f.marks.map((m) => rebase(m, edit)).filter((m): m is Range => !!m)
        return [{ ...f, range, marks: marks.length ? marks : [range] }]
      })
      skipped.value = skipped.value.map((r) => rebase(r, edit)).filter((r): r is Range => !!r)
    }
    schedule()
  })
  watch([mode, uiScope], () => schedule(0))

  function schedule(delay = CHECK_DELAY) {
    clearTimeout(timer)
    timer = setTimeout(runCheck, delay)
  }

  async function runCheck() {
    inflight?.abort()
    const sent = text.value
    if (!sent.trim()) {
      result.value = null
      findings.value = []
      skipped.value = []
      if (status.value !== 'offline') status.value = 'idle'
      return
    }
    if (status.value === 'offline' || status.value === 'connecting') return
    const ctrl = new AbortController()
    inflight = ctrl
    status.value = 'checking'
    try {
      const r = await api.check(sent, mode.value, uiScope.value, ctrl.signal)
      if (ctrl.signal.aborted || sent !== text.value) return
      result.value = r
      findings.value = r.findings
      skipped.value = complement(r.slots, sent.length)
      error.value = null
      status.value = 'idle'
    } catch (e) {
      if (ctrl.signal.aborted) return
      if (e instanceof TypeError) {
        status.value = 'offline'
        pollHealth()
      } else {
        status.value = 'error'
        error.value = (e as Error).message
      }
    }
  }

  let polling = false
  async function pollHealth() {
    if (polling) return
    polling = true
    for (;;) {
      try {
        health.value = await api.health()
        rules.value = await api.rules()
        status.value = 'idle'
        polling = false
        schedule(0)
        return
      } catch {
        status.value = 'offline'
        await new Promise((r) => setTimeout(r, 2500))
      }
    }
  }
  pollHealth()

  const rulesById = computed(() => new Map(rules.value.map((r) => [r.id, r])))

  const enabled = computed(() => findings.value.filter((f) => !disabled.value.includes(f.rule_id)))

  const counts = computed(() => {
    const c: Record<Severity, number> = { error: 0, warning: 0, info: 0 }
    for (const f of enabled.value) c[f.severity]++
    return c
  })

  const countsByRule = computed(() => {
    const c = new Map<string, number>()
    for (const f of findings.value) c.set(f.rule_id, (c.get(f.rule_id) ?? 0) + 1)
    return c
  })

  const visible = computed(() =>
    enabled.value
      .filter((f) => !hiddenSeverities.value.includes(f.severity))
      .sort((a, b) => a.marks[0][0] - b.marks[0][0] || severityRank[a.severity] - severityRank[b.severity]),
  )

  /** Stable identity across re-checks: positions shift while typing, rule + text does not. */
  const keys = computed(() => {
    const seen = new Map<string, number>()
    return visible.value.map((f) => {
      const base = `${f.rule_id}\u0000${f.context_text}\u0000${f.matched_text}`
      const n = seen.get(base) ?? 0
      seen.set(base, n + 1)
      return `${base}\u0000${n}`
    })
  })

  watch(keys, (ks) => {
    if (activeKey.value && !ks.includes(activeKey.value)) activeKey.value = null
    if (hoveredKey.value && !ks.includes(hoveredKey.value)) hoveredKey.value = null
  })

  const activeIndex = computed(() => (activeKey.value ? keys.value.indexOf(activeKey.value) : -1))

  function step(dir: 1 | -1) {
    const n = keys.value.length
    if (!n) return
    const i = activeIndex.value
    const next = i < 0 ? (dir === 1 ? 0 : n - 1) : (i + dir + n) % n
    activeKey.value = keys.value[next]
  }

  function toggleRule(id: string) {
    disabled.value = disabled.value.includes(id) ? disabled.value.filter((x) => x !== id) : [...disabled.value, id]
  }

  function toggleSeverity(s: Severity) {
    hiddenSeverities.value = hiddenSeverities.value.includes(s)
      ? hiddenSeverities.value.filter((x) => x !== s)
      : [...hiddenSeverities.value, s]
  }

  const explanations = reactive(new Map<string, Explanation | 'loading' | 'error'>())
  const explainKey = (f: Finding) => `${f.rule_id}\u0000${f.context_text}\u0000${f.paired_title ?? ''}`
  const explanation = (f: Finding) => explanations.get(explainKey(f))

  watch(activeIndex, (i) => {
    const f = visible.value[i]
    if (!f) return
    const k = explainKey(f)
    if (explanations.has(k) && explanations.get(k) !== 'error') return
    explanations.set(k, 'loading')
    api.explain(f.context_text, { ruleId: f.rule_id, pairedTitle: f.paired_title }).then(
      (e) => explanations.set(k, e),
      () => explanations.set(k, 'error'),
    )
  })

  return {
    text,
    mode,
    uiScope,
    disabled,
    hiddenSeverities,
    health,
    rules,
    rulesById,
    status,
    error,
    result,
    skipped,
    visible,
    keys,
    counts,
    countsByRule,
    activeKey,
    activeIndex,
    hoveredKey,
    step,
    toggleRule,
    toggleSeverity,
    explanation,
    recheck: () => schedule(0),
  }
}

export type Occam = ReturnType<typeof useOccam>
