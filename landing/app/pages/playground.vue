<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import type PlaygroundEditor from '~/components/PlaygroundEditor.vue'
import type PlaygroundExplain from '~/components/PlaygroundExplain.vue'
import {
  SAMPLE_PRESETS,
  SEVERITIES,
  type Explanation,
  type Finding,
  type Mode,
  type PlaygroundTab,
  type SamplePreset,
  type Token,
} from '~/utils/occam-types'

useHead({
  title: 'OCCAM — WebAssembly Linter Playground',
})

const o = useOccamWasm()
const { text, mode, uiScope, visible, keys, activeKey, hoveredKey, boot, result } = o

const tab = ref<PlaygroundTab>('check')
const sideTab = ref<'findings' | 'rules'>('findings')
const openRuleId = ref<string | null>(null)
const explainMs = ref<number | null>(null)
const dragging = ref(false)

const editorRef = ref<InstanceType<typeof PlaygroundEditor>>()
const explainRef = ref<InstanceType<typeof PlaygroundExplain>>()
const fileInputRef = ref<HTMLInputElement>()

const MODES: { id: Mode; label: string }[] = [
  { id: 'auto', label: 'AUTO' },
  { id: 'markdown', label: 'MARKDOWN' },
  { id: 'typst', label: 'TYPST' },
  { id: 'ui', label: 'UI' },
]

const UI_SCOPES = ['text', 'title', 'subtitle', 'caption', 'kpi', 'label', 'button', 'hint']

const EXT_MODE: Record<string, Mode> = {
  md: 'markdown',
  mdx: 'markdown',
  txt: 'markdown',
  typ: 'typst',
  tsx: 'ui',
  jsx: 'ui',
  vue: 'ui',
  svelte: 'ui',
  html: 'ui',
  htm: 'ui',
}

const detected = computed(() => (text.value.trim() ? (result.value?.mode ?? null) : null))
const extractor = computed(() => (text.value.trim() ? (result.value?.extractor ?? null) : null))
const isCodeMode = computed(() => extractor.value === 'ui' || detected.value === 'ui' || mode.value === 'ui')
const words = computed(() => (text.value.match(/[A-Za-z0-9'’]+/g) ?? []).length)

const activeMs = computed(() => {
  if (tab.value === 'explain') return explainMs.value
  return text.value.trim() ? (result.value?.ms ?? null) : null
})

const cleanState = computed(
  () => Boolean(text.value.trim() && boot.ready && !o.checking.value && result.value && visible.value.length === 0),
)

const ruleGroups = computed(() => {
  const m = new Map<string, typeof o.rules.value>()
  for (const r of o.rules.value) {
    const k = r.source ?? 'rules'
    m.set(k, [...(m.get(k) ?? []), r])
  }
  return [...m.entries()]
})

function loadPreset(p: SamplePreset) {
  text.value = p.text
  mode.value = p.mode
  activeKey.value = null
  tab.value = 'check'
  nextTick(() => editorRef.value?.focus())
}

function activate(key: string, from: 'editor' | 'panel' | 'keys') {
  activeKey.value = activeKey.value === key && from !== 'keys' ? null : key
  sideTab.value = 'findings'
  if (activeKey.value && from !== 'editor') {
    editorRef.value?.reveal(activeKey.value)
  }
}

function inspectFinding(f: Finding) {
  const rule = o.rulesById.value.get(f.rule_id)
  const firstTree = rule?.conditions.find((c) => c.kind === 'tree' && c.group !== 'after')?.expr ?? rule?.conditions.find((c) => c.kind === 'tree')?.expr ?? ''
  tab.value = 'explain'
  nextTick(() => explainRef.value?.inspect(f.context_text, firstTree))
}

async function handleFile(file: File | undefined) {
  if (!file) return
  text.value = await file.text()
  const ext = file.name.split('.').pop()?.toLowerCase() ?? ''
  mode.value = EXT_MODE[ext] ?? 'auto'
  activeKey.value = null
  tab.value = 'check'
}

function onDrop(e: DragEvent) {
  dragging.value = false
  void handleFile(e.dataTransfer?.files[0])
}

function onPickFile(e: Event) {
  const target = e.target as HTMLInputElement
  void handleFile(target.files?.[0])
  target.value = ''
}

function onKeyDown(e: KeyboardEvent) {
  if (tab.value !== 'check') return
  if ((e.altKey && (e.key === 'ArrowDown' || e.key === 'ArrowUp')) || e.key === 'F8') {
    e.preventDefault()
    o.step(e.key === 'ArrowUp' || (e.key === 'F8' && e.shiftKey) ? -1 : 1)
    if (activeKey.value) activate(activeKey.value, 'keys')
  } else if (e.key === 'Escape' && activeKey.value) {
    activeKey.value = null
  }
}

onMounted(() => window.addEventListener('keydown', onKeyDown))
onBeforeUnmount(() => window.removeEventListener('keydown', onKeyDown))

function compactTree(exp: Explanation): { guide: string; tok: Token; evidence: boolean }[] {
  const ev = new Set<number>()
  for (const c of exp.conditions) {
    if (c.passed && c.tokens) c.tokens.forEach((t) => ev.add(t))
  }
  const byId = new Map(exp.tokens.map((t) => [t.i, t]))
  const kids = new Map<number, Token[]>()
  const roots: Token[] = []
  for (const t of exp.tokens) {
    if (t.head === t.i || !byId.has(t.head)) roots.push(t)
    else kids.set(t.head, [...(kids.get(t.head) ?? []), t])
  }
  const rows: { guide: string; tok: Token; evidence: boolean }[] = []
  const walk = (t: Token, prefix: string, last: boolean, top: boolean) => {
    rows.push({
      tok: t,
      guide: top ? '' : prefix + (last ? '└─ ' : '├─ '),
      evidence: ev.has(t.i),
    })
    const children = (kids.get(t.i) ?? []).filter((c) => c.pos !== 'PUNCT')
    const next = top ? '' : prefix + (last ? '   ' : '│  ')
    children.forEach((c, idx) => walk(c, next, idx === children.length - 1, false))
  }
  roots.forEach((r) => walk(r, '', true, true))
  return rows
}
</script>

<template>
  <div class="frame pg-frame">
    <!-- Topbar -->
    <header class="topbar">
      <div class="pg-topbar-left">
        <NuxtLink to="/" class="brand brand-link">
          <span class="brand-mark" aria-hidden="true">
            <svg viewBox="0 0 20 20" width="16" height="16">
              <path d="M4 16 L16 4" stroke="currentColor" stroke-width="3.2" stroke-linecap="square" />
            </svg>
          </span>
          <span>OCCAM</span>
        </NuxtLink>

        <nav class="pg-mode-tabs" aria-label="Workspace view">
          <button
            type="button"
            class="pg-top-btn"
            :class="{ 'is-active': tab === 'check' }"
            @click="tab = 'check'"
          >
            CHECK
          </button>
          <button
            type="button"
            class="pg-top-btn"
            :class="{ 'is-active': tab === 'explain' }"
            @click="tab = 'explain'"
          >
            EXPLAIN TREE
          </button>
        </nav>
      </div>

      <div class="topbar-meta">
        <span class="topbar-tag" data-occam="kpi">100% browser WASM · 0 servers</span>

        <span class="pg-engine-pill">
          <span class="pg-dot" :class="{ 'is-ready': boot.ready, 'is-err': Boolean(boot.error) }" />
          <template v-if="boot.error">WASM ERROR</template>
          <template v-else-if="!boot.ready">BOOT {{ boot.pct }}%</template>
          <template v-else>
            {{ health?.model ?? 'en_core_web_sm' }}
            <template v-if="activeMs !== null"> · {{ Math.round(activeMs) }} MS</template>
          </template>
        </span>

        <span
          class="topbar-status"
          :class="{ 'is-clean': cleanState }"
        >
          <template v-if="!boot.ready">LOADING</template>
          <template v-else>{{ visible.length }} {{ visible.length === 1 ? 'FINDING' : 'FINDINGS' }}</template>
        </span>
      </div>
    </header>

    <!-- WASM Cold-Boot Progress Bar -->
    <div v-if="!boot.ready || boot.error" class="pg-boot-banner" :class="{ 'is-error': Boolean(boot.error) }">
      <div class="pg-boot-row">
        <div class="pg-boot-stage">
          <strong>{{ boot.error ? 'WASM BOOT FAILED' : `LOADING LOCAL ENGINE [${boot.pct}%]` }}</strong>
          <span>{{ boot.error ?? boot.stage }}</span>
        </div>
        <span class="pg-boot-detail">{{ boot.detail }}</span>
      </div>
      <div class="pg-boot-track">
        <div class="pg-boot-fill" :style="{ width: `${boot.pct}%` }" />
      </div>
    </div>

    <!-- Explain Tab -->
    <PlaygroundExplain
      v-if="tab === 'explain'"
      ref="explainRef"
      :ready="boot.ready"
      :run-explain="o.explain"
      @latency="explainMs = $event"
    />

    <!-- Check Tab -->
    <div v-show="tab === 'check'" class="pg-workspace">
      <!-- Left: Editor Column -->
      <main
        class="pg-main"
        @dragover.prevent="dragging = true"
        @dragleave.self="dragging = false"
        @drop.prevent="onDrop"
      >
        <div class="pg-toolbar">
          <div class="pg-toolbar-group">
            <span class="pg-preset-label">PARSER:</span>
            <button
              v-for="m in MODES"
              :key="m.id"
              type="button"
              class="pg-chip"
              :class="{ 'is-on': mode === m.id }"
              @click="mode = m.id"
            >
              {{ m.label }}<template v-if="m.id === 'auto' && mode === 'auto' && detected"> · {{ detected.toUpperCase() }}</template>
            </button>

            <label v-if="extractor === 'ui-lines'" class="pg-scope-picker">
              <span>LINE SCOPE:</span>
              <select v-model="uiScope" class="pg-select">
                <option v-for="sc in UI_SCOPES" :key="sc" :value="sc">ui.{{ sc }}</option>
              </select>
            </label>
          </div>

          <div class="pg-toolbar-group">
            <span class="pg-preset-label">SPECIMENS:</span>
            <button
              v-for="p in SAMPLE_PRESETS"
              :key="p.id"
              type="button"
              class="pg-chip"
              @click="loadPreset(p)"
            >
              {{ p.label }}
            </button>
            <button type="button" class="pg-chip" @click="fileInputRef?.click()">OPEN FILE</button>
            <button v-if="text" type="button" class="pg-chip pg-chip-muted" @click="text = ''">CLEAR</button>
            <input
              ref="fileInputRef"
              type="file"
              accept=".md,.mdx,.txt,.typ,.tsx,.jsx,.vue,.svelte,.html,.htm"
              hidden
              @change="onPickFile"
            />
          </div>
        </div>

        <div class="pg-editor-scroll">
          <PlaygroundEditor
            ref="editorRef"
            v-model="text"
            :findings="visible"
            :keys="keys"
            :skipped="o.skipped.value"
            :active-key="activeKey"
            :hovered-key="hoveredKey"
            :code="isCodeMode"
            @activate="activate($event, 'editor')"
            @hover="hoveredKey = $event"
          />

          <div v-if="!text" class="pg-placeholder">
            <p data-occam="title">Paste Markdown, Typst, or UI markup</p>
            <span>Drop any .md, .typ, .vue, .tsx, or .html file directly onto this pane. Everything runs locally in WebAssembly.</span>
          </div>
        </div>

        <footer class="pg-status-strip">
          <span>PARSER: <strong>{{ (detected ?? mode).toUpperCase() }}</strong></span>
          <span>SLOTS: <strong>{{ result?.slots.length ?? 0 }}</strong></span>
          <span>WORDS: <strong>{{ words }}</strong></span>
          <span v-if="boot.bootMs !== null" class="pg-status-right">
            COLD BOOT {{ (boot.bootMs / 1000).toFixed(1) }}S · CHECK {{ result ? `${Math.round(result.ms)} MS` : '—' }}
          </span>
        </footer>

        <div v-if="dragging" class="pg-drop-overlay">
          DROP FILE TO CHECK — EXTENSION ROUTES PARSER AUTOMATICALLY
        </div>
      </main>

      <!-- Right: Findings & Rules Inspector -->
      <aside class="pg-aside">
        <div class="pg-aside-tabs">
          <button
            type="button"
            class="pg-aside-tab"
            :class="{ 'is-on': sideTab === 'findings' }"
            @click="sideTab = 'findings'"
          >
            FINDINGS <span>{{ visible.length }}</span>
          </button>
          <button
            type="button"
            class="pg-aside-tab"
            :class="{ 'is-on': sideTab === 'rules' }"
            @click="sideTab = 'rules'"
          >
            RULES <span>{{ o.rules.value.length || 40 }}</span>
          </button>

          <div v-if="sideTab === 'findings'" class="pg-sev-filters">
            <button
              v-for="sev in SEVERITIES"
              :key="sev"
              type="button"
              class="pg-sev-btn"
              :class="[`is-${sev}`, { 'is-off': o.hiddenSeverities.value.includes(sev) }]"
              :title="`Toggle ${sev} findings`"
              @click="o.toggleSeverity(sev)"
            >
              {{ sev[0]!.toUpperCase() }}:{{ o.counts.value[sev] }}
            </button>
          </div>
        </div>

        <div class="pg-aside-body">
          <!-- Findings List -->
          <template v-if="sideTab === 'findings'">
            <div v-if="!boot.ready" class="pg-aside-empty">
              <strong data-occam="title">Warming spaCy WASM</strong>
              <p>Downloading NER-stripped <code>en_core_web_sm</code> (6.8 MB) and compiling syntax rules inside a Web Worker.</p>
            </div>

            <div v-else-if="cleanState" class="pg-clean-stamp">
              <span class="pg-clean-badge" data-occam="kpi">0 findings</span>
              <h3 data-occam="title">Razor clean</h3>
              <p>
                {{ result?.slots.length ?? 0 }} {{ result?.slots.length === 1 ? 'slot' : 'slots' }} checked · {{ words }} words · {{ Math.round(result?.ms ?? 0) }} ms
              </p>
              <p v-if="result?.slots.length === 0 && result?.extractor === 'ui'" class="pg-ui-hint">
                Add <code>data-occam="title|subtitle|kpi|prose.body"</code> attributes to HTML/JSX/Vue elements, or enter plain lines prefixed with <code>subtitle: ...</code>.
              </p>
            </div>

            <div v-else-if="!text.trim()" class="pg-aside-empty">
              <strong data-occam="title">Awaiting specimen</strong>
              <p>Findings appear live as you type.</p>
            </div>

            <div v-else class="pg-card-list">
              <article
                v-for="(f, i) in visible"
                :key="keys[i]"
                class="pg-card"
                :class="{
                  'is-active': keys[i] === activeKey,
                  'is-hovered': keys[i] === hoveredKey,
                }"
                @click="activate(keys[i]!, 'panel')"
                @mouseenter="hoveredKey = keys[i]!"
                @mouseleave="hoveredKey = null"
              >
                <div class="pg-card-top">
                  <span class="pg-rule-chip" :class="`is-${f.severity}`">{{ f.rule_id }}</span>
                  <span class="pg-card-loc">{{ f.scope }} · L{{ f.line }}</span>
                </div>

                <p class="pg-card-quote">
                  "<span class="squiggle">{{ f.matched_text }}</span>"
                </p>

                <p class="pg-card-msg">{{ f.message }}</p>

                <div v-if="keys[i] === activeKey" class="pg-card-detail" @click.stop>
                  <div v-if="f.fix" class="pg-detail-block">
                    <span class="pg-detail-label">RAZOR FIX</span>
                    <p class="pg-detail-fix">{{ f.fix }}</p>
                  </div>

                  <div v-if="f.example" class="pg-detail-block">
                    <span class="pg-detail-label">SPECIMEN DIFF</span>
                    <div class="pg-diff-bad">− <span class="squiggle">{{ f.example.bad }}</span></div>
                    <div class="pg-diff-good">+ {{ f.example.good }}</div>
                  </div>

                  <div class="pg-detail-block">
                    <div class="pg-detail-row">
                      <span class="pg-detail-label">DEPENDENCY EVIDENCE</span>
                      <button type="button" class="pg-chip" @click="inspectFinding(f)">
                        OPEN IN EXPLAIN →
                      </button>
                    </div>

                    <template v-if="o.explanationFor(f) && typeof o.explanationFor(f) === 'object'">
                      <div class="pg-cond-list">
                        <div
                          v-for="(c, ck) in (o.explanationFor(f) as Explanation).conditions"
                          :key="ck"
                          class="pg-cond-row"
                          :class="{ 'is-pass': c.passed }"
                        >
                          <span>{{ c.passed ? '■' : '□' }}</span>
                          <code>{{ c.group === 'after' ? 'after: ' : '' }}{{ c.kind === 'not_tree' ? 'not ' : '' }}{{ c.expr }}</code>
                        </div>
                      </div>

                      <div class="pg-mini-tree">
                        <div
                          v-for="row in compactTree(o.explanationFor(f) as Explanation)"
                          :key="row.tok.i"
                          class="pg-mini-row"
                          :class="{ 'is-ev': row.evidence }"
                        >
                          <span class="pg-tree-guide">{{ row.guide }}</span>
                          <strong>{{ row.tok.text }}</strong>
                          <span class="pg-mini-dep">{{ row.tok.dep === 'ROOT' ? 'root' : row.tok.dep }} · {{ row.tok.pos.toLowerCase() }}</span>
                        </div>
                      </div>
                    </template>
                    <div v-else class="pg-mini-loading">PARSING SENTENCE…</div>
                  </div>
                </div>
              </article>
            </div>
          </template>

          <!-- Rules Catalog -->
          <template v-else>
            <div class="pg-rules-head">
              <span>{{ o.rules.value.length - o.disabled.value.length }} / {{ o.rules.value.length }} ACTIVE</span>
              <button
                v-if="o.disabled.value.length"
                type="button"
                class="pg-chip"
                @click="o.disabled.value = []"
              >
                ENABLE ALL
              </button>
            </div>

            <section v-for="[source, list] in ruleGroups" :key="source" class="pg-rule-group">
              <div class="pg-rule-source">{{ source }}</div>
              <div v-for="r in list" :key="r.id" class="pg-rule-item">
                <div class="pg-rule-row">
                  <button
                    type="button"
                    class="pg-rule-toggle"
                    :class="{ 'is-off': o.disabled.value.includes(r.id) }"
                    @click="o.toggleRule(r.id)"
                  >
                    {{ o.disabled.value.includes(r.id) ? 'OFF' : 'ON' }}
                  </button>
                  <button
                    type="button"
                    class="pg-rule-name"
                    :class="{ 'is-off': o.disabled.value.includes(r.id) }"
                    @click="openRuleId = openRuleId === r.id ? null : r.id"
                  >
                    <span>{{ r.id }}</span>
                    <span v-if="o.countsByRule.value.get(r.id)" class="pg-rule-hits">
                      {{ o.countsByRule.value.get(r.id) }}
                    </span>
                  </button>
                </div>

                <div v-if="openRuleId === r.id" class="pg-rule-expanded">
                  <p>{{ r.message }}</p>
                  <p v-if="r.fix" class="pg-detail-fix">RAZOR: {{ r.fix }}</p>
                  <div v-if="r.min_consecutive && r.min_consecutive >= 2" class="pg-rule-cond">
                    <code>[sequence] min_consecutive: {{ r.min_consecutive }}</code>
                  </div>
                  <div v-if="r.after_rule_id" class="pg-rule-cond">
                    <code>[after] {{ r.after_rule_id }}</code>
                  </div>
                  <div v-for="(c, ck) in r.conditions" :key="ck" class="pg-rule-cond">
                    <code>[{{ c.group }}] {{ c.kind === 'not_tree' ? 'not ' : '' }}{{ c.expr }}</code>
                  </div>
                </div>
              </div>
            </section>
          </template>
        </div>

        <footer class="pg-aside-foot">
          <span>ALT+↓ NEXT</span>
          <span>ALT+↑ PREV</span>
          <span>ESC CLOSE</span>
        </footer>
      </aside>
    </div>
  </div>
</template>
