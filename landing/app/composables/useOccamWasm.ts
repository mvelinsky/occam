import { computed, onBeforeUnmount, onMounted, reactive, ref, shallowRef, watch } from 'vue'
import {
  SAMPLE_PRESETS,
  severityRank,
  type BootState,
  type CheckResult,
  type Explanation,
  type Finding,
  type Health,
  type Mode,
  type Range,
  type Rule,
  type Severity,
} from '~/utils/occam-types'
import { complement, diffEdit, rebase } from '~/utils/ranges'

const CHECK_DEBOUNCE_MS = 160

export function useOccamWasm() {
  const text = ref(SAMPLE_PRESETS[0]!.text)
  const mode = ref<Mode>('auto')
  const uiScope = ref('text')
  const disabled = ref<string[]>([])
  const hiddenSeverities = ref<Severity[]>([])

  const boot = reactive<BootState>({
    ready: false,
    pct: 0,
    stage: 'Initializing WebAssembly worker…',
    detail: '100% browser-local · zero server calls',
    bootMs: null,
    error: null,
  })

  const health = ref<Health | null>(null)
  const rules = shallowRef<Rule[]>([])
  const checking = ref(false)
  const error = ref<string | null>(null)
  const result = shallowRef<CheckResult | null>(null)
  const findings = shallowRef<Finding[]>([])
  const skipped = shallowRef<Range[]>([])

  const activeKey = ref<string | null>(null)
  const hoveredKey = ref<string | null>(null)

  let worker: Worker | null = null
  let rpcSeq = 0
  let checkTicket = 0
  let timer: ReturnType<typeof setTimeout> | undefined
  const pending = new Map<number, { resolve: (v: unknown) => void; reject: (e: Error) => void }>()

  function callWorker<T>(method: 'check' | 'explain', params: Record<string, unknown>): Promise<T> {
    if (!worker) return Promise.reject(new Error('Worker unavailable'))
    const id = ++rpcSeq
    return new Promise<T>((resolve, reject) => {
      pending.set(id, { resolve: resolve as (v: unknown) => void, reject })
      worker!.postMessage({ type: 'rpc', id, method, params })
    })
  }

  function startWorker() {
    if (!import.meta.client || worker) return
    const base = useRuntimeConfig().app.baseURL || '/'
    const workerUrl = `${base.replace(/\/+$/, '')}/wasm/worker.mjs`
    worker = new Worker(workerUrl, { type: 'module' })

    worker.onmessage = (ev: MessageEvent) => {
      const msg = ev.data
      if (!msg || typeof msg !== 'object') return

      if (msg.type === 'boot') {
        boot.pct = msg.pct
        boot.stage = msg.stage
        boot.detail = msg.detail || ''
        return
      }

      if (msg.type === 'ready') {
        boot.ready = true
        boot.pct = 100
        boot.bootMs = msg.bootMs
        boot.error = null
        health.value = msg.health
        rules.value = msg.rules
        scheduleCheck(0)
        return
      }

      if (msg.type === 'boot-error') {
        boot.error = msg.error || 'Failed to boot WebAssembly runtime'
        error.value = boot.error
        return
      }

      if (msg.type === 'rpc-ok') {
        const entry = pending.get(msg.id)
        if (entry) {
          pending.delete(msg.id)
          entry.resolve(msg.result)
        }
        return
      }

      if (msg.type === 'rpc-err') {
        const entry = pending.get(msg.id)
        if (entry) {
          pending.delete(msg.id)
          entry.reject(new Error(msg.error || 'Worker RPC failed'))
        }
      }
    }

    worker.onerror = (ev) => {
      boot.error = ev.message || 'Web Worker crashed'
      error.value = boot.error
    }

    worker.postMessage({ type: 'init' })
  }

  onMounted(() => {
    try {
      const savedText = localStorage.getItem('occam.wasm.text')
      const savedMode = localStorage.getItem('occam.wasm.mode') as Mode | null
      if (savedText !== null) text.value = savedText
      if (savedMode && ['auto', 'markdown', 'typst', 'ui'].includes(savedMode)) mode.value = savedMode
    } catch {
      /* ignore storage errors */
    }
    lastText = text.value
    startWorker()
  })

  onBeforeUnmount(() => {
    clearTimeout(timer)
    worker?.terminate()
    worker = null
    pending.clear()
  })

  let lastText = text.value

  watch(text, (next) => {
    if (import.meta.client) {
      try {
        localStorage.setItem('occam.wasm.text', next)
      } catch {
        /* ignore */
      }
    }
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
    scheduleCheck()
  })

  watch([mode, uiScope], () => {
    if (import.meta.client) {
      try {
        localStorage.setItem('occam.wasm.mode', mode.value)
      } catch {
        /* ignore */
      }
    }
    scheduleCheck(0)
  })

  function scheduleCheck(delay = CHECK_DEBOUNCE_MS) {
    clearTimeout(timer)
    timer = setTimeout(runCheck, delay)
  }

  async function runCheck() {
    const sent = text.value
    if (!sent.trim()) {
      result.value = null
      findings.value = []
      skipped.value = []
      checking.value = false
      return
    }
    if (!boot.ready) return

    const ticket = ++checkTicket
    checking.value = true
    try {
      const r = await callWorker<CheckResult>('check', {
        text: sent,
        mode: mode.value,
        uiScope: uiScope.value,
      })
      if (ticket !== checkTicket || sent !== text.value) return
      result.value = r
      findings.value = r.findings
      skipped.value = complement(r.slots, sent.length)
      error.value = null
    } catch (e) {
      if (ticket !== checkTicket) return
      error.value = e instanceof Error ? e.message : String(e)
    } finally {
      if (ticket === checkTicket) checking.value = false
    }
  }

  async function explain(
    sentence: string,
    opts: { ruleId?: string | null; pairedTitle?: string | null; treeExpr?: string | null } = {},
  ): Promise<Explanation> {
    return callWorker<Explanation>('explain', {
      text: sentence,
      ruleId: opts.ruleId ?? null,
      pairedTitle: opts.pairedTitle ?? null,
      treeExpr: opts.treeExpr ?? null,
    })
  }

  const rulesById = computed(() => new Map(rules.value.map((r) => [r.id, r])))
  const enabledFindings = computed(() => findings.value.filter((f) => !disabled.value.includes(f.rule_id)))

  const counts = computed(() => {
    const c: Record<Severity, number> = { error: 0, warning: 0, info: 0 }
    for (const f of enabledFindings.value) c[f.severity]++
    return c
  })

  const countsByRule = computed(() => {
    const c = new Map<string, number>()
    for (const f of findings.value) c.set(f.rule_id, (c.get(f.rule_id) ?? 0) + 1)
    return c
  })

  const visible = computed(() =>
    enabledFindings.value
      .filter((f) => !hiddenSeverities.value.includes(f.severity))
      .sort((a, b) => a.marks[0]![0] - b.marks[0]![0] || severityRank[a.severity] - severityRank[b.severity]),
  )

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
    activeKey.value = keys.value[next]!
  }

  function toggleRule(id: string) {
    disabled.value = disabled.value.includes(id)
      ? disabled.value.filter((x) => x !== id)
      : [...disabled.value, id]
  }

  function toggleSeverity(s: Severity) {
    hiddenSeverities.value = hiddenSeverities.value.includes(s)
      ? hiddenSeverities.value.filter((x) => x !== s)
      : [...hiddenSeverities.value, s]
  }

  const explanations = reactive(new Map<string, Explanation | 'loading' | 'error'>())
  const explainKey = (f: Finding) => `${f.rule_id}\u0000${f.context_text}\u0000${f.paired_title ?? ''}`
  const explanationFor = (f: Finding) => explanations.get(explainKey(f))

  watch([activeIndex, () => boot.ready], ([i, isReady]) => {
    if (!isReady || i < 0) return
    const f = visible.value[i]
    if (!f) return
    const k = explainKey(f)
    if (explanations.has(k) && explanations.get(k) !== 'error') return
    explanations.set(k, 'loading')
    explain(f.context_text, { ruleId: f.rule_id, pairedTitle: f.paired_title }).then(
      (res) => explanations.set(k, res),
      () => explanations.set(k, 'error'),
    )
  })

  return {
    text,
    mode,
    uiScope,
    disabled,
    hiddenSeverities,
    boot,
    health,
    rules,
    rulesById,
    checking,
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
    explanationFor,
    explain,
    recheck: () => scheduleCheck(0),
  }
}
