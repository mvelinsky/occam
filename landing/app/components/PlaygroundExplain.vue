<script setup lang="ts">
import { computed, nextTick, onMounted, ref, shallowRef, watch } from 'vue'
import type { Explanation, SentenceExplanation, Token } from '~/utils/occam-types'

const props = defineProps<{
  ready: boolean
  runExplain: (
    text: string,
    opts?: { ruleId?: string | null; pairedTitle?: string | null; treeExpr?: string | null },
  ) => Promise<Explanation>
}>()

const emit = defineEmits<{
  latency: [ms: number | null]
}>()

type DiagramMode = 'both' | 'arcs' | 'tree'

const STARTERS = [
  {
    label: 'CENTIPEDE CLAUSE',
    text: 'Each new model produces fewer of them, and the ones that remain are harder to spot by eye.',
    dsl: 'clause_head >conj noun_starved_verb > anaphor_subject',
  },
  {
    label: 'PERSON WHIPLASH',
    text: 'When you configure the API gateway, an admin must verify each route.',
    dsl: 'second_person .. human_role',
  },
  {
    label: 'PANTOMIME AS-CLAUSE',
    text: 'New support tickets are assigned as they arrive.',
    dsl: "verb .. 'as' < lexical_verb+noun_starved_verb+subordinate_clause >nsubj 'it|they'",
  },
  {
    label: 'UI METRIC',
    text: '0% rejected by the endpoint',
    dsl: '',
  },
]

const text = ref(STARTERS[0]!.text)
const dsl = ref(STARTERS[0]!.dsl)
const diagram = ref<DiagramMode>('both')
const showPunct = ref(true)

const sentences = shallowRef<SentenceExplanation[]>([])
const dslError = ref<string | null>(null)
const loading = ref(false)
const hovered = ref<{ s: number; t: number } | null>(null)
const copiedIdx = ref<number | null>(null)

let timer: ReturnType<typeof setTimeout> | undefined
let ticketSeq = 0

function schedule(delay = 140) {
  clearTimeout(timer)
  timer = setTimeout(execExplain, delay)
}

async function execExplain() {
  const raw = text.value
  if (!raw.trim()) {
    sentences.value = []
    dslError.value = null
    loading.value = false
    emit('latency', null)
    return
  }
  if (!props.ready) return

  const ticket = ++ticketSeq
  loading.value = true
  try {
    const res = await props.runExplain(raw, { treeExpr: dsl.value.trim() || null })
    if (ticket !== ticketSeq) return
    dslError.value = res.dsl_error ?? null
    sentences.value =
      res.sentences ??
      (res.tokens.length
        ? [{ text: raw.trim(), root: res.root, tokens: res.tokens, metrics: res.metrics, matched_tokens: [] }]
        : [])
    emit('latency', res.ms ?? null)
  } catch (err) {
    if (ticket !== ticketSeq) return
    dslError.value = err instanceof Error ? err.message : String(err)
  } finally {
    if (ticket === ticketSeq) loading.value = false
  }
}

watch([text, dsl], () => schedule(140))
watch(
  () => props.ready,
  (isReady) => {
    if (isReady && text.value.trim()) schedule(0)
  },
)

onMounted(() => {
  if (props.ready && text.value.trim()) schedule(0)
})

function loadStarter(s: (typeof STARTERS)[number]) {
  text.value = s.text
  dsl.value = s.dsl
  schedule(0)
}

function toggleDslSnippet(snippet: string) {
  dsl.value = dsl.value.trim() === snippet ? '' : snippet
  schedule(0)
}

interface TreeRow {
  tok: Token
  guide: string
  isRoot: boolean
}

function buildRows(tokens: Token[]): TreeRow[] {
  const byId = new Map(tokens.map((t) => [t.i, t]))
  const kids = new Map<number, Token[]>()
  const roots: Token[] = []
  for (const t of tokens) {
    if (t.head === t.i || !byId.has(t.head)) roots.push(t)
    else kids.set(t.head, [...(kids.get(t.head) ?? []), t])
  }
  const out: TreeRow[] = []
  const walk = (t: Token, prefix: string, last: boolean, top: boolean) => {
    out.push({ tok: t, guide: top ? '' : prefix + (last ? '└─ ' : '├─ '), isRoot: top })
    const children = (kids.get(t.i) ?? []).filter((c) => showPunct.value || c.pos !== 'PUNCT')
    const next = top ? '' : prefix + (last ? '   ' : '│  ')
    children.forEach((c, idx) => walk(c, next, idx === children.length - 1, false))
  }
  roots.forEach((r) => walk(r, '', true, true))
  return out
}

function formatAsciiTree(tokens: Token[]): string {
  const byId = new Map(tokens.map((t) => [t.i, t]))
  const kids = new Map<number, Token[]>()
  const roots: Token[] = []
  for (const t of tokens) {
    if (t.head === t.i || !byId.has(t.head)) roots.push(t)
    else kids.set(t.head, [...(kids.get(t.head) ?? []), t])
  }
  const lines: string[] = []
  const walk = (t: Token, prefix: string, last: boolean, top: boolean) => {
    const conn = top ? '' : last ? '└─' : '├─'
    const edge = top ? '' : `>${t.dep} `
    const aliases = t.aliases.length ? ` {${t.aliases.join(', ')}}` : ''
    lines.push(`${prefix}${conn}${edge}'${t.text}' (@${t.lemma}, POS=${t.pos}, TAG=${t.tag})${aliases}`)
    const children = (kids.get(t.i) ?? []).filter((c) => showPunct.value || c.pos !== 'PUNCT')
    const next = top ? '' : prefix + (last ? '   ' : '│  ')
    children.forEach((c, idx) => walk(c, next, idx === children.length - 1, false))
  }
  roots.forEach((r) => walk(r, '', true, true))
  return lines.join('\n')
}

async function copyTree(sent: SentenceExplanation, idx: number) {
  await navigator.clipboard?.writeText(formatAsciiTree(sent.tokens))
  copiedIdx.value = idx
  setTimeout(() => {
    if (copiedIdx.value === idx) copiedIdx.value = null
  }, 1200)
}

const totalDslMatches = computed(() =>
  sentences.value.reduce((acc, s) => acc + (s.matched_tokens?.length ? 1 : 0), 0),
)

const METRIC_ORDER = [
  'words',
  'clauses',
  'coord_clauses',
  'subord_clauses',
  'tree_depth',
  'verbs',
  'finite_verbs',
  'nouns',
  'pronouns',
  'root_index',
  'tricolons',
  'noun_pile_max',
  'colon_list_items',
  'anaphor_subject_conj',
  'pronoun_starved_conj',
  'person_whiplash',
  'same_noun_count',
  'staccato_sents',
  'heading_sents',
  'section_words',
  'section_has_code',
  'section_has_media',
  'title_overlap',
  'chars',
]

function orderedMetrics(m: Record<string, number>): [string, number][] {
  const rank = (k: string) => {
    const i = METRIC_ORDER.indexOf(k)
    return i === -1 ? 999 : i
  }
  return Object.entries(m).sort(([a], [b]) => rank(a) - rank(b) || a.localeCompare(b))
}

function fmtMetric(v: number): string {
  return Number.isInteger(v) ? String(v) : v.toFixed(2)
}

function inspect(sentence: string, dslExpr = '') {
  text.value = sentence
  dsl.value = dslExpr
  nextTick(() => schedule(0))
}

defineExpose({ inspect })
</script>

<template>
  <div class="pg-explain-wrap">
    <section class="pg-explain-controls">
      <div class="pg-preset-bar">
        <span class="pg-preset-label">SPECIMENS:</span>
        <button
          v-for="s in STARTERS"
          :key="s.label"
          type="button"
          class="pg-chip"
          @click="loadStarter(s)"
        >
          {{ s.label }}
        </button>
        <button v-if="text" type="button" class="pg-chip pg-chip-muted" @click="text = ''">CLEAR</button>
      </div>

      <textarea
        v-model="text"
        rows="3"
        class="pg-explain-input"
        placeholder="Paste a sentence or paragraph to inspect its spaCy dependency tree and span metrics…"
        spellcheck="false"
      />

      <div class="pg-dsl-bar">
        <span class="pg-dsl-tag">TREE DSL</span>
        <input
          v-model="dsl"
          type="text"
          spellcheck="false"
          class="pg-dsl-input"
          placeholder="Live DependencyMatcher pattern, e.g. verb > 'by' > 'eye'  or  ',' . 'the way'"
        />
        <button v-if="dsl" type="button" class="pg-chip pg-chip-muted" @click="dsl = ''">CLEAR DSL</button>
        <span
          v-if="dsl.trim() && !dslError && sentences.length"
          class="pg-dsl-hit"
          :class="{ 'has-hit': totalDslMatches > 0 }"
        >
          {{ totalDslMatches }}/{{ sentences.length }} MATCHED
        </span>

        <div class="pg-dsl-right">
          <button
            type="button"
            class="pg-chip"
            :class="{ 'is-on': showPunct }"
            @click="showPunct = !showPunct"
          >
            PUNCT
          </button>
          <button
            v-for="m in (['both', 'arcs', 'tree'] as const)"
            :key="m"
            type="button"
            class="pg-chip"
            :class="{ 'is-on': diagram === m }"
            @click="diagram = m"
          >
            {{ m.toUpperCase() }}
          </button>
        </div>
      </div>

      <div v-if="dslError" class="pg-dsl-err">{{ dslError }}</div>
    </section>

    <div v-if="!ready" class="pg-empty-box">
      BOOTING WEBASSEMBLY RUNTIME — DEPENDENCY TREES APPEAR AUTOMATICALLY ONCE READY.
    </div>

    <template v-else-if="sentences.length">
      <section v-for="(sent, sIdx) in sentences" :key="sIdx" class="pg-sent-card">
        <header class="pg-sent-head">
          <div class="pg-sent-stats">
            <span v-if="sentences.length > 1" class="pg-rule-chip">#{{ sIdx + 1 }}</span>
            <span><strong>{{ sent.metrics.words ?? 0 }}</strong> WORDS</span>
            <span>·</span>
            <span><strong>{{ sent.metrics.clauses ?? 0 }}</strong> {{ sent.metrics.clauses === 1 ? 'CLAUSE' : 'CLAUSES' }}</span>
            <span>·</span>
            <span>DEPTH <strong>{{ sent.metrics.tree_depth ?? 0 }}</strong></span>
          </div>
          <button type="button" class="pg-chip" @click="copyTree(sent, sIdx)">
            {{ copiedIdx === sIdx ? 'COPIED' : 'COPY ASCII TREE' }}
          </button>
        </header>

        <p class="pg-token-strip">
          <template v-for="t in sent.tokens" :key="t.i"><span
              class="pg-tok-span"
              :class="{
                'is-matched': (sent.matched_tokens ?? []).includes(t.i),
                'is-hovered': hovered?.s === sIdx && hovered.t === t.i,
              }"
              @mouseenter="hovered = { s: sIdx, t: t.i }"
              @mouseleave="hovered = null"
            >{{ t.text }}</span>{{ t.ws }}</template>
        </p>

        <PlaygroundArcs
          v-if="diagram === 'arcs' || diagram === 'both'"
          :tokens="sent.tokens"
          :matched="new Set(sent.matched_tokens ?? [])"
          :hovered="hovered?.s === sIdx ? hovered.t : null"
          :show-punct="showPunct"
          @hover="(tokIdx) => (hovered = tokIdx === null ? null : { s: sIdx, t: tokIdx })"
          @pick-dep="toggleDslSnippet"
        />

        <div v-if="diagram === 'tree' || diagram === 'both'" class="pg-tree-box">
          <div
            v-for="row in buildRows(sent.tokens)"
            :key="row.tok.i"
            class="pg-tree-row"
            :class="{
              'is-hovered': hovered?.s === sIdx && hovered.t === row.tok.i,
              'is-matched': (sent.matched_tokens ?? []).includes(row.tok.i),
            }"
            @mouseenter="hovered = { s: sIdx, t: row.tok.i }"
            @mouseleave="hovered = null"
          >
            <span class="pg-tree-guide">{{ row.guide }}</span>
            <button
              v-if="!row.isRoot"
              type="button"
              class="pg-tree-dep"
              @click="toggleDslSnippet(`any >${row.tok.dep} any`)"
            >&gt;{{ row.tok.dep }}</button>
            <span v-else class="pg-tree-root">ROOT</span>
            <span class="pg-tree-word">'{{ row.tok.text }}'</span>
            <span class="pg-tree-meta">
              (<button type="button" class="pg-tree-lemma" @click="toggleDslSnippet(`@${row.tok.lemma}`)">@{{ row.tok.lemma }}</button>,
              {{ row.tok.pos }}/{{ row.tok.tag }})
            </span>
            <span v-if="row.tok.aliases.length" class="pg-tree-aliases">
              <button
                v-for="alias in row.tok.aliases"
                :key="alias"
                type="button"
                class="pg-alias-btn"
                @click="toggleDslSnippet(alias)"
              >
                {{ alias }}
              </button>
            </span>
          </div>
        </div>

        <div class="pg-metrics-grid">
          <span
            v-for="[name, val] in orderedMetrics(sent.metrics)"
            :key="name"
            class="pg-metric-item"
            :class="{ 'is-zero': val === 0 }"
          >
            {{ name }}=<strong>{{ fmtMetric(val) }}</strong>
          </span>
        </div>
      </section>
    </template>

    <div v-else-if="loading" class="pg-empty-box">PARSING SYNTAX TREE…</div>
  </div>
</template>
