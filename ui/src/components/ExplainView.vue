<script setup lang="ts">
import { computed, nextTick, onMounted, ref, shallowRef, watch } from 'vue'
import { api, type SentenceExplanation, type Token } from '../api'
import type { Status } from '../composables/useOccam'
import DependencyArcs from './DependencyArcs.vue'

const props = defineProps<{
  status: Status
}>()

const emit = defineEmits<{
  latency: [ms: number | null]
}>()

type DiagramMode = 'tree' | 'arcs' | 'both'

const STARTERS = [
  {
    label: 'centipede clause',
    text: 'Each new model produces fewer of them, and the ones that remain are harder to spot by eye.',
  },
  {
    label: 'person whiplash',
    text: 'When you configure the API gateway, an admin must verify each route.',
  },
  {
    label: 'pantomime as-clause',
    text: 'New support tickets are assigned as they arrive.',
  },
  {
    label: 'UI metric',
    text: '0% rejected by the endpoint',
  },
]

function loadStored<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key)
    if (raw !== null) return JSON.parse(raw) as T
  } catch {
    /* ignore */
  }
  return fallback
}

const isFirstVisit = localStorage.getItem('occam.explain.text') === null
const text = ref<string>(isFirstVisit ? STARTERS[0].text : loadStored('occam.explain.text', ''))
const dsl = ref<string>(loadStored('occam.explain.dsl', ''))
const diagram = ref<DiagramMode>(loadStored('occam.explain.diagram', 'tree'))
const showPunct = ref<boolean>(loadStored('occam.explain.punct', true))

watch(text, (v) => localStorage.setItem('occam.explain.text', JSON.stringify(v)))
watch(dsl, (v) => localStorage.setItem('occam.explain.dsl', JSON.stringify(v)))
watch(diagram, (v) => localStorage.setItem('occam.explain.diagram', JSON.stringify(v)))
watch(showPunct, (v) => localStorage.setItem('occam.explain.punct', JSON.stringify(v)))

const inputEl = ref<HTMLTextAreaElement>()
const sentences = shallowRef<SentenceExplanation[]>([])
const dslError = ref<string | null>(null)
const loading = ref(false)
const hovered = ref<{ s: number; t: number } | null>(null)
const copiedIdx = ref<number | null>(null)

function resizeInput() {
  const el = inputEl.value
  if (!el) return
  el.style.height = 'auto'
  el.style.height = `${Math.max(el.scrollHeight, 76)}px`
}

watch(text, () => nextTick(resizeInput))

let timer: ReturnType<typeof setTimeout> | undefined
let inflight: AbortController | null = null

function schedule(delay = 180) {
  clearTimeout(timer)
  timer = setTimeout(runExplain, delay)
}

async function runExplain() {
  inflight?.abort()
  const raw = text.value
  if (!raw.trim()) {
    sentences.value = []
    dslError.value = null
    loading.value = false
    emit('latency', null)
    return
  }
  if (props.status === 'offline' || props.status === 'connecting') return

  const ctrl = new AbortController()
  inflight = ctrl
  loading.value = true
  try {
    const res = await api.explain(raw, { treeExpr: dsl.value.trim() || null }, ctrl.signal)
    if (ctrl.signal.aborted) return
    dslError.value = res.dsl_error ?? null
    sentences.value =
      res.sentences ??
      (res.tokens.length
        ? [{ text: raw.trim(), root: res.root, tokens: res.tokens, metrics: res.metrics, matched_tokens: [] }]
        : [])
    emit('latency', res.ms ?? null)
  } catch {
    if (ctrl.signal.aborted) return
  } finally {
    if (!ctrl.signal.aborted) loading.value = false
  }
}

watch([text, dsl], () => schedule(180))
watch(
  () => props.status,
  (st) => {
    if (st === 'idle' && text.value.trim()) schedule(0)
  },
)

onMounted(() => {
  resizeInput()
  inputEl.value?.focus()
  if (text.value.trim()) schedule(0)
})

function onPaste() {
  nextTick(() => {
    resizeInput()
    schedule(0)
  })
}

function loadStarter(s: string) {
  text.value = s
  nextTick(() => {
    resizeInput()
    inputEl.value?.focus()
    schedule(0)
  })
}

function clearText() {
  text.value = ''
  nextTick(() => {
    resizeInput()
    inputEl.value?.focus()
  })
}

function toggleDslToken(snippet: string) {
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
  const ascii = formatAsciiTree(sent.tokens)
  await navigator.clipboard?.writeText(ascii)
  copiedIdx.value = idx
  setTimeout(() => {
    if (copiedIdx.value === idx) copiedIdx.value = null
  }, 1400)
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
  'colon_list_words',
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

const SIGNAL_METRICS = new Set([
  'tricolons',
  'colon_list_items',
  'anaphor_subject_conj',
  'pronoun_starved_conj',
  'person_whiplash',
  'same_noun_count',
  'staccato_sents',
  'title_overlap',
])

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

function relationToHovered(sentIdx: number, tok: Token, tokens: Token[]): 'self' | 'head' | 'child' | null {
  const h = hovered.value
  if (!h || h.s !== sentIdx) return null
  if (h.t === tok.i) return 'self'
  const hoveredTok = tokens.find((x) => x.i === h.t)
  if (hoveredTok && hoveredTok.head === tok.i && hoveredTok.i !== tok.i) return 'head'
  if (tok.head === h.t && tok.i !== h.t) return 'child'
  return null
}

function inspect(sentence: string, dslExpr = '') {
  text.value = sentence
  dsl.value = dslExpr
  nextTick(() => {
    resizeInput()
    inputEl.value?.focus()
    schedule(0)
  })
}

defineExpose({ inspect, focus: () => inputEl.value?.focus() })
</script>

<template>
  <div class="min-h-0 flex-1 overflow-y-auto">
    <div class="mx-auto max-w-5xl space-y-6 px-6 pt-8 pb-24">
      <!-- Input & toolbar card -->
      <section class="rounded-xl border border-zinc-800/80 bg-zinc-900/35 transition-colors focus-within:border-zinc-700/90">
        <div class="relative px-4 pt-3.5 pb-3">
          <textarea
            ref="inputEl"
            v-model="text"
            rows="2"
            placeholder="Paste a sentence or paragraph to inspect its syntax tree…"
            spellcheck="false"
            autocapitalize="off"
            autocomplete="off"
            class="w-full resize-none bg-transparent pr-14 text-[16px] leading-[1.65] text-zinc-100 placeholder:text-zinc-600 focus:outline-none"
            @input="resizeInput"
            @paste="onPaste"
          />
          <button
            v-if="text"
            class="absolute top-3 right-3 rounded-md px-2 py-0.5 text-[11.5px] text-zinc-500 transition-colors hover:bg-zinc-800 hover:text-zinc-200"
            @click="clearText"
          >
            Clear
          </button>

          <div v-if="!text.trim()" class="mt-2 flex flex-wrap items-center gap-1.5 text-[12.5px]">
            <span class="mr-1 text-zinc-600">Try</span>
            <button
              v-for="s in STARTERS"
              :key="s.label"
              class="rounded-md border border-zinc-800 px-2.5 py-0.5 text-zinc-400 transition-colors hover:border-zinc-700 hover:bg-zinc-900 hover:text-zinc-200"
              @click="loadStarter(s.text)"
            >
              {{ s.label }}
            </button>
          </div>
        </div>

        <!-- Controls bar -->
        <div class="flex flex-wrap items-center gap-3 border-t border-zinc-800/70 px-4 py-2 text-[12px]">
          <div class="flex min-w-[220px] flex-1 items-center gap-2">
            <span class="font-mono text-[11px] text-zinc-500 select-none">dsl</span>
            <input
              v-model="dsl"
              type="text"
              spellcheck="false"
              placeholder="Match pattern, e.g. second_person .. human_role or ',' . 'the way'"
              class="min-w-0 flex-1 bg-transparent font-mono text-[12px] text-zinc-200 placeholder:text-zinc-600 focus:outline-none"
            />
            <button
              v-if="dsl"
              class="rounded px-1.5 py-0.5 font-mono text-[11px] text-zinc-500 hover:bg-zinc-800 hover:text-zinc-300"
              @click="dsl = ''"
            >
              ×
            </button>
            <span
              v-if="dsl.trim() && !dslError && sentences.length"
              class="shrink-0 rounded px-1.5 py-0.5 font-mono text-[11px]"
              :class="totalDslMatches ? 'bg-amber-500/15 text-amber-300' : 'bg-zinc-800/80 text-zinc-500'"
            >
              {{ totalDslMatches }}/{{ sentences.length }} matched
            </span>
          </div>

          <div class="ml-auto flex items-center gap-2">
            <button
              class="rounded-md border px-2 py-0.5 font-mono text-[11px] transition-colors"
              :class="
                showPunct
                  ? 'border-zinc-700/80 bg-zinc-800/80 text-zinc-200'
                  : 'border-zinc-800/80 text-zinc-500 hover:text-zinc-300'
              "
              @click="showPunct = !showPunct"
            >
              punct
            </button>

            <div class="flex items-center rounded-md bg-zinc-900/90 p-0.5 font-mono text-[11px]">
              <button
                v-for="m in (['tree', 'arcs', 'both'] as const)"
                :key="m"
                class="rounded-[4px] px-2 py-0.5 capitalize transition-colors"
                :class="diagram === m ? 'bg-zinc-800 text-zinc-100 shadow-sm' : 'text-zinc-500 hover:text-zinc-300'"
                @click="diagram = m"
              >
                {{ m }}
              </button>
            </div>
          </div>
        </div>

        <div v-if="dslError" class="border-t border-rose-500/20 bg-rose-500/5 px-4 py-1.5 font-mono text-[11.5px] text-rose-300">
          {{ dslError }}
        </div>
      </section>

      <!-- Offline state -->
      <div v-if="status === 'offline'" class="rounded-xl border border-zinc-800/80 bg-zinc-900/30 p-5 text-[13px] text-zinc-400">
        <p class="text-zinc-200">The Occam engine isn’t running.</p>
        <pre class="mt-2 inline-block rounded-md border border-zinc-800 bg-black/40 px-3 py-1.5 font-mono text-[12px] text-zinc-300">uv run occam ui</pre>
      </div>

      <!-- Parsed sentences -->
      <template v-else-if="sentences.length">
        <section
          v-for="(sent, sIdx) in sentences"
          :key="sIdx"
          class="space-y-4 rounded-xl border border-zinc-800/75 bg-zinc-900/25 p-5"
        >
          <!-- Sentence header + token ribbon -->
          <header class="flex flex-wrap items-center justify-between gap-2">
            <div class="flex items-center gap-3 text-[11.5px] text-zinc-500">
              <span v-if="sentences.length > 1" class="font-mono text-zinc-400">#{{ sIdx + 1 }}</span>
              <span><span class="font-mono text-zinc-200">{{ sent.metrics.words ?? 0 }}</span> words</span>
              <span>·</span>
              <span>
                <span class="font-mono text-zinc-200">{{ sent.metrics.clauses ?? 0 }}</span>
                {{ sent.metrics.clauses === 1 ? 'clause' : 'clauses' }}
              </span>
              <span>·</span>
              <span>depth <span class="font-mono text-zinc-200">{{ sent.metrics.tree_depth ?? 0 }}</span></span>
            </div>

            <div class="flex items-center gap-3 text-[11px]">
              <span v-if="hovered?.s === sIdx" class=" hidden items-center gap-2.5 font-mono text-zinc-500 sm:flex">
                <span><span class="inline-block size-1.5 rounded-full bg-amber-400 align-middle" /> head</span>
                <span><span class="inline-block size-1.5 rounded-full bg-sky-400 align-middle" /> child</span>
              </span>
              <button
                class="rounded-md border border-zinc-800 px-2 py-0.5 font-mono text-zinc-400 transition-colors hover:border-zinc-700 hover:bg-zinc-900 hover:text-zinc-200"
                @click="copyTree(sent, sIdx)"
              >
                {{ copiedIdx === sIdx ? 'Copied' : 'Copy tree' }}
              </button>
            </div>
          </header>

          <!-- Interactive sentence token strip -->
          <p class="text-[14.5px] leading-[1.85] text-zinc-300">
            <template v-for="t in sent.tokens" :key="t.i"
              ><span
                class="cursor-default rounded-[3px] px-[2px] py-px transition-colors"
                :class="[
                  (sent.matched_tokens ?? []).includes(t.i) ? 'sev-warning mark hot' : '',
                  relationToHovered(sIdx, t, sent.tokens) === 'self'
                    ? 'bg-zinc-700/80 text-zinc-50'
                    : relationToHovered(sIdx, t, sent.tokens) === 'head'
                      ? 'bg-amber-500/20 text-amber-200'
                      : relationToHovered(sIdx, t, sent.tokens) === 'child'
                        ? 'bg-sky-500/20 text-sky-200'
                        : '',
                ]"
                @mouseenter="hovered = { s: sIdx, t: t.i }"
                @mouseleave="hovered = null"
                >{{ t.text }}</span
              >{{ t.ws }}</template
            >
          </p>

          <!-- Dependency arcs diagram -->
          <DependencyArcs
            v-if="diagram === 'arcs' || diagram === 'both'"
            :tokens="sent.tokens"
            :matched="new Set(sent.matched_tokens ?? [])"
            :hovered="hovered?.s === sIdx ? hovered.t : null"
            :show-punct="showPunct"
            @hover="(tokIdx) => (hovered = tokIdx === null ? null : { s: sIdx, t: tokIdx })"
            @pick-dep="(dep) => toggleDslToken(`any ${dep} any`)"
          />

          <!-- Indented dependency tree -->
          <div
            v-if="diagram === 'tree' || diagram === 'both'"
            class="overflow-x-auto rounded-md border border-zinc-800/80 bg-black/35 px-3.5 py-3"
          >
            <div class="w-max min-w-full font-mono text-[12px] leading-[1.78]">
              <div
                v-for="row in buildRows(sent.tokens)"
                :key="row.tok.i"
                class="flex items-baseline gap-2 rounded-[3px] px-1.5 whitespace-pre transition-colors"
                :class="[
                  relationToHovered(sIdx, row.tok, sent.tokens) === 'self'
                    ? 'bg-zinc-800/80'
                    : relationToHovered(sIdx, row.tok, sent.tokens) === 'head'
                      ? 'bg-amber-500/10'
                      : relationToHovered(sIdx, row.tok, sent.tokens) === 'child'
                        ? 'bg-sky-500/10'
                        : '',
                ]"
                @mouseenter="hovered = { s: sIdx, t: row.tok.i }"
                @mouseleave="hovered = null"
              >
                <!-- Box-drawing guide + >dep + 'token' -->
                <span>
                  <span class="text-zinc-700 select-none">{{ row.guide }}</span
                  ><button
                    v-if="!row.isRoot"
                    class="mr-1.5 text-amber-400/85 hover:text-amber-300 hover:underline"
                    :title="`Filter by >${row.tok.dep}`"
                    @click="toggleDslToken(`any >${row.tok.dep} any`)"
                  >&gt;{{ row.tok.dep }}</button
                  ><span v-else class="mr-1.5 text-emerald-400/90">root</span><span
                    class="font-medium"
                    :class="[
                      (sent.matched_tokens ?? []).includes(row.tok.i)
                        ? 'sev-warning mark hot'
                        : row.tok.pos === 'PUNCT'
                          ? 'text-zinc-400'
                          : 'text-zinc-100',
                    ]"
                    >‘{{ row.tok.text }}’</span
                  >
                </span>

                <!-- (@lemma, POS, TAG) -->
                <span class="text-[11px] text-zinc-500">
                  (<button
                    class="hover:text-zinc-300 hover:underline"
                    :title="`Match lemma @${row.tok.lemma}`"
                    @click="toggleDslToken(`@${row.tok.lemma}`)"
                  >@{{ row.tok.lemma }}</button
                  >, {{ row.tok.pos }}<span class="text-zinc-600">/{{ row.tok.tag }}</span>)
                </span>

                <!-- Occam DSL aliases -->
                <span v-if="row.tok.aliases.length" class="flex items-center gap-1">
                  <button
                    v-for="alias in row.tok.aliases"
                    :key="alias"
                    class="rounded bg-sky-500/10 px-1.5 py-px text-[10.5px] leading-tight text-sky-300/90 transition-colors hover:bg-sky-500/20"
                    :title="`Match DSL alias '${alias}'`"
                    @click="toggleDslToken(alias)"
                  >
                    {{ alias }}
                  </button>
                </span>

                <!-- Head / child indicator when hovering a related node -->
                <span
                  v-if="relationToHovered(sIdx, row.tok, sent.tokens) === 'head'"
                  class="ml-auto pl-3 text-[10px] text-amber-400/90"
                >
                  ↑ head
                </span>
                <span
                  v-else-if="relationToHovered(sIdx, row.tok, sent.tokens) === 'child'"
                  class="ml-auto pl-3 text-[10px] text-sky-400/90"
                >
                  ↓ child
                </span>
              </div>
            </div>
          </div>

          <!-- Span metrics -->
          <div class="flex flex-wrap gap-x-4 gap-y-1.5 pt-0.5 font-mono text-[11px]">
            <span
              v-for="[name, val] in orderedMetrics(sent.metrics)"
              :key="name"
              :class="val === 0 ? 'text-zinc-600' : 'text-zinc-400'"
            >
              {{ name }}=<span
                :class="
                  val === 0
                    ? 'text-zinc-600'
                    : SIGNAL_METRICS.has(name)
                      ? 'font-medium text-amber-300'
                      : 'text-zinc-200'
                "
                >{{ fmtMetric(val) }}</span
              >
            </span>
          </div>
        </section>
      </template>

      <!-- Loading skeleton when initial parse is in-flight -->
      <div v-else-if="loading && text.trim()" class="space-y-3 rounded-xl border border-zinc-800/70 bg-zinc-900/20 p-5">
        <div class="h-3.5 w-2/3 animate-pulse rounded bg-zinc-800/70" />
        <div class="h-28 w-full animate-pulse rounded bg-zinc-800/50" />
      </div>
    </div>
  </div>
</template>
