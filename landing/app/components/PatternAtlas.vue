<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { SYNTAX_PATTERNS, type SyntaxPattern } from '~/utils/patterns-catalog'

type PackFilter = 'all' | 'prose' | 'ui' | 'typst'

const BUZZWORD_RE =
  /\b(delve|delves|delving|tapestry|testament|landscape|underscore|underscores|pivotal|crucial|comprehensive|seamless|seamlessly|meticulous|meticulously|robust|invaluable|paramount)\b/gi

const PACK_TABS: { id: PackFilter; label: string; count: number }[] = [
  { id: 'all', label: 'ALL', count: SYNTAX_PATTERNS.length },
  { id: 'prose', label: 'PROSE', count: SYNTAX_PATTERNS.filter((p) => p.pack === 'prose').length },
  { id: 'ui', label: 'UI', count: SYNTAX_PATTERNS.filter((p) => p.pack === 'ui').length },
  { id: 'typst', label: 'TYPST', count: SYNTAX_PATTERNS.filter((p) => p.pack === 'typst').length },
]

const pack = ref<PackFilter>('all')
const selectedId = ref<string>('prose.anaphor-seesaw')
const hoveredTok = ref<number | null>(null)
const stageRef = ref<HTMLElement>()

const filtered = computed<SyntaxPattern[]>(() =>
  pack.value === 'all' ? SYNTAX_PATTERNS : SYNTAX_PATTERNS.filter((p) => p.pack === pack.value),
)

watch(pack, () => {
  if (!filtered.value.some((p) => p.id === selectedId.value) && filtered.value[0]) {
    selectedId.value = filtered.value[0].id
  }
  hoveredTok.value = null
})

const activeIndex = computed(() => {
  const idx = filtered.value.findIndex((p) => p.id === selectedId.value)
  return idx >= 0 ? idx : 0
})

const active = computed<SyntaxPattern>(() => filtered.value[activeIndex.value] ?? SYNTAX_PATTERNS[0]!)

const matchedSet = computed(() => new Set<number>(active.value.matchedTokens))

const regexHits = computed(() => {
  const m = active.value.bad.match(BUZZWORD_RE)
  return m ? m.length : 0
})

interface TextPart {
  text: string
  hit: boolean
}

const badParts = computed<TextPart[]>(() => {
  const src = active.value.bad
  const raw = active.value.matchedText?.trim()
  if (!raw) return [{ text: src, hit: true }]

  const needles = raw
    .split(/\s*…\s*/)
    .map((s) => s.trim())
    .filter(Boolean)
  if (!needles.length) return [{ text: src, hit: true }]

  const out: TextPart[] = []
  let cursor = 0
  const lowerSrc = src.toLowerCase()

  for (const needle of needles) {
    const pos = lowerSrc.indexOf(needle.toLowerCase(), cursor)
    if (pos === -1) continue
    if (pos > cursor) {
      out.push({ text: src.slice(cursor, pos), hit: false })
    }
    out.push({ text: src.slice(pos, pos + needle.length), hit: true })
    cursor = pos + needle.length
  }

  if (!out.length) {
    return [{ text: src, hit: true }]
  }
  if (cursor < src.length) {
    out.push({ text: src.slice(cursor), hit: false })
  }
  return out
})

function selectPattern(id: string) {
  if (!filtered.value.some((p) => p.id === id)) {
    pack.value = 'all'
  }
  selectedId.value = id
  hoveredTok.value = null
  const el = stageRef.value
  if (el && el.getBoundingClientRect().top < 12) {
    el.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }
}

function step(delta: number) {
  const list = filtered.value
  if (!list.length) return
  const next = (activeIndex.value + delta + list.length) % list.length
  selectedId.value = list[next]!.id
  hoveredTok.value = null
}

function shortName(id: string): string {
  const dot = id.indexOf('.')
  return dot >= 0 ? id.slice(dot + 1) : id
}

function globalNumber(id: string): string {
  const idx = SYNTAX_PATTERNS.findIndex((p) => p.id === id)
  return String(idx + 1).padStart(2, '0')
}

function formatValues(vals?: Record<string, number>): string {
  if (!vals) return ''
  return Object.entries(vals)
    .map(([k, v]) => `${k}=${v}`)
    .join(' · ')
}
function jumpToPattern(id: string) {
  if (!filtered.value.some((p) => p.id === id)) {
    pack.value = 'all'
  }
  selectedId.value = id
  hoveredTok.value = null
  stageRef.value?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

defineExpose({ jumpToPattern })
</script>

<template>
  <section class="slab-section atlas">
    <div class="sec-head">
      <div class="sec-eyebrow">
        <span class="sec-num">03</span>
        <span class="sec-label">{{ SYNTAX_PATTERNS.length }} Syntax Patterns</span>
      </div>
      <NuxtLink to="/playground" class="sec-link">Open WASM Playground →</NuxtLink>
    </div>

    <p class="atlas-intro" data-occam="prose.body">
      <strong class="atlas-lead">Occam is not just <span class="accent">dumb regex.</span></strong>
      <span class="atlas-copy">
        It runs a custom DSL over <code>spaCy</code> that checks the actual sentence structure. And it interrogates the
        agent until he delivers something that passes.
      </span>
    </p>

    <!-- Full-width live sentence dissection stage -->
    <div ref="stageRef" class="atlas-stage">
      <!-- Dark control + proof header (ties directly into 01 & 02 slabs) -->
      <div class="atlas-stage-head">
        <div class="atlas-tabs" role="tablist" aria-label="Syntax pattern rulepacks">
          <button
            v-for="t in PACK_TABS"
            :key="t.id"
            type="button"
            class="atlas-tab"
            :class="{ 'is-active': pack === t.id }"
            @click="pack = t.id"
          >
            {{ t.label }} {{ t.count }}
          </button>
        </div>

        <div class="atlas-stepper">
          <button type="button" class="atlas-step-btn" aria-label="Previous pattern" @click="step(-1)">←</button>
          <span class="atlas-step-pos">
            {{ String(activeIndex + 1).padStart(2, '0') }}/{{ String(filtered.length).padStart(2, '0') }}
          </span>
          <button type="button" class="atlas-step-btn" aria-label="Next pattern" @click="step(1)">→</button>
        </div>
      </div>

      <!-- Contrast strip: Regex vs Dependency Tree -->
      <div class="versus-bar">
        <div class="versus-cell versus-regex">
          <span class="versus-kind">REGEX</span>
          <code class="versus-expr">/delve|tapestry|landscape|seamless/i</code>
          <span class="versus-tag" :class="{ 'is-blind': regexHits === 0 }">
            {{ regexHits }} {{ regexHits === 1 ? 'HIT' : 'HITS' }}
          </span>
        </div>

        <div class="versus-cell versus-tree">
          <span class="versus-kind">SYNTAX TREE</span>
          <code class="versus-expr">{{ active.id }}</code>
          <span class="versus-tag is-hit">{{ active.severity.toUpperCase() }}</span>
        </div>
      </div>

      <!-- Full-width spaCy dependency graph -->
      <div class="atlas-graph-wrap">
        <PlaygroundArcs
          :tokens="active.tokens"
          :matched="matchedSet"
          :hovered="hoveredTok"
          :show-punct="false"
          @hover="hoveredTok = $event"
        />
      </div>

      <!-- AI vs FIX specimen pair -->
      <div class="atlas-specimens">
        <div class="atlas-line atlas-line-bad">
          <span class="atlas-badge badge-bad">AI</span>
          <p class="atlas-quote">
            <span v-if="active.pairedTitle" class="atlas-paired">title: "{{ active.pairedTitle }}" → </span>
            <template v-for="(part, idx) in badParts" :key="idx">
              <span v-if="part.hit" class="squiggle">{{ part.text }}</span>
              <template v-else>{{ part.text }}</template>
            </template>
          </p>
        </div>

        <div class="atlas-line atlas-line-good">
          <span class="atlas-badge badge-good">FIX</span>
          <p class="atlas-quote">{{ active.good }}</p>
        </div>
      </div>

      <!-- Compiled DSL + terse rule spec -->
      <div class="atlas-dsl">
        <div v-for="(c, idx) in active.conditions" :key="idx" class="atlas-cond">
          <span class="atlas-cond-kind">{{
            c.group === 'after'
              ? c.kind === 'not_tree'
                ? 'AFTER NOT'
                : 'AFTER'
              : c.kind === 'metric'
                ? 'METRIC'
                : c.kind === 'not_tree'
                  ? 'NOT'
                  : 'TREE'
          }}</span>
          <code class="atlas-cond-expr">{{ c.expr }}</code>
          <span v-if="c.values" class="atlas-cond-vals">{{ formatValues(c.values) }}</span>
        </div>

        <div class="atlas-meta-foot">
          <span>{{ active.message }}</span>
          <span class="atlas-scopes">
            <code v-if="active.minConsecutive && active.minConsecutive >= 2">×{{ active.minConsecutive }} consecutive</code>
            <code v-if="active.level === 'slot'">slot-level</code>
            <code v-for="s in active.scope" :key="s">{{ s }}</code>
          </span>
        </div>
      </div>
    </div>

    <!-- Full-width 4-column matrix of all syntax patterns (zero inner scrollbars!) -->
    <div class="atlas-matrix" role="listbox" :aria-label="`${SYNTAX_PATTERNS.length} AI syntax patterns`">
      <button
        v-for="p in filtered"
        :key="p.id"
        type="button"
        class="atlas-chip"
        :class="{ 'is-active': p.id === active.id }"
        @click="selectPattern(p.id)"
      >
        <span class="atlas-num">{{ globalNumber(p.id) }}</span>
        <span class="atlas-slug">{{ shortName(p.id) }}</span>
        <span class="atlas-sev-dot" :class="`sev-${p.severity}`" :title="`${p.pack} · ${p.severity}`" />
      </button>
    </div>
  </section>
</template>
