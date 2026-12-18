<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import type { Finding, Mode, Page } from './api'
import Editor from './components/Editor.vue'
import ExplainView from './components/ExplainView.vue'
import FindingCard from './components/FindingCard.vue'
import Preview from './components/Preview.vue'
import RulesPanel from './components/RulesPanel.vue'
import TopBar from './components/TopBar.vue'
import { useOccam } from './composables/useOccam'
import { buildSamples, type Sample } from './lib/samples'

const o = useOccam()
const { text, mode, uiScope, visible, keys, activeKey, hoveredKey, status, result } = o

function readPageFromLocation(): Page {
  const path = window.location.pathname.replace(/\/+$/, '')
  return path === '/explain' || window.location.hash === '#explain' ? 'explain' : 'check'
}

const page = ref<Page>(readPageFromLocation())
const explainMs = ref<number | null>(null)
const explainRef = ref<InstanceType<typeof ExplainView>>()

watch(page, (p) => {
  const target = p === 'explain' ? '/explain' : '/'
  if (window.location.pathname !== target) window.history.pushState(null, '', target)
  if (p === 'check') nextTick(measure)
})

function onPopState() {
  page.value = readPageFromLocation()
}

function inspectFinding(f: Finding) {
  const rule = o.rulesById.value.get(f.rule_id)
  const firstTree = rule?.conditions.find((c) => c.kind === 'tree' && c.group !== 'after')?.expr ?? rule?.conditions.find((c) => c.kind === 'tree')?.expr ?? ''
  page.value = 'explain'
  nextTick(() => explainRef.value?.inspect(f.context_text, firstTree))
}

const tab = ref<'findings' | 'rules'>('findings')
const editor = ref<InstanceType<typeof Editor> | InstanceType<typeof Preview>>()
const scroller = ref<HTMLElement>()
const cards = ref<HTMLElement>()

const samples = computed(() => buildSamples(o.rules.value))
const detected = computed(() => (text.value.trim() ? (result.value?.mode ?? null) : null))
const extractor = computed(() => (text.value.trim() ? (result.value?.extractor ?? null) : null))
const code = computed(() => extractor.value === 'ui')

const view = ref<'write' | 'read'>(localStorage.getItem('occam.view') === 'read' ? 'read' : 'write')
watch(view, (v) => localStorage.setItem('occam.view', v))
const canRead = computed(() => detected.value === 'markdown')
const reading = computed(() => view.value === 'read' && canRead.value)
watch(reading, () => {
  hoveredKey.value = null
  nextTick(measure)
})
const words = computed(() => (text.value.match(/[A-Za-z0-9’']+/g) ?? []).length)

function loadSample(s: Sample) {
  text.value = s.text
  mode.value = 'auto'
  activeKey.value = null
  editor.value?.focus()
}

// First visit shows the engine working instead of describing it.
if (localStorage.getItem('occam.text') === null) {
  const stop = watch(samples, (s) => {
    if (s.length && !text.value) loadSample(s[0])
    if (s.length) stop()
  })
}

function activate(key: string, from: 'editor' | 'panel' | 'keys') {
  activeKey.value = activeKey.value === key && from !== 'keys' ? null : key
  tab.value = 'findings'
  if (activeKey.value && from !== 'editor') editor.value?.reveal(activeKey.value)
}

watch(activeKey, (k) => {
  if (!k) return
  nextTick(() => {
    const el = cards.value?.querySelector<HTMLElement>(`[data-card="${keys.value.indexOf(k)}"]`)
    el?.scrollIntoView({ block: 'nearest', behavior: 'smooth' })
  })
})

function onKey(e: KeyboardEvent) {
  if (page.value !== 'check') return
  if ((e.altKey && (e.key === 'ArrowDown' || e.key === 'ArrowUp')) || e.key === 'F8') {
    e.preventDefault()
    o.step(e.key === 'ArrowUp' || (e.key === 'F8' && e.shiftKey) ? -1 : 1)
    if (activeKey.value) activate(activeKey.value, 'keys')
  } else if (e.key === 'Escape' && activeKey.value) {
    activeKey.value = null
  } else if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'e' && canRead.value) {
    e.preventDefault()
    view.value = view.value === 'read' ? 'write' : 'read'
  }
}

// Overview ruler: where findings sit in long documents.
const ticks = ref<{ key: string; top: number; severity: string }[]>([])
function measure() {
  const sc = scroller.value
  const mirror = editor.value?.surface
  if (!sc || !mirror || sc.scrollHeight <= sc.clientHeight * 1.15) return (ticks.value = [])
  const base = sc.getBoundingClientRect().top - sc.scrollTop
  ticks.value = visible.value.flatMap((f, i) => {
    const el = mirror.querySelector<HTMLElement>(`[data-f~="${i}"]`)
    if (!el) return []
    const top = (el.getBoundingClientRect().top - base) / sc.scrollHeight
    return [{ key: keys.value[i], top: top * 100, severity: f.severity }]
  })
}
watch([visible, () => text.value.length], () => nextTick(measure))
let ro: ResizeObserver | undefined

onMounted(() => {
  window.addEventListener('keydown', onKey)
  window.addEventListener('popstate', onPopState)
  ro = new ResizeObserver(() => measure())
  if (scroller.value) ro.observe(scroller.value)
})
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKey)
  window.removeEventListener('popstate', onPopState)
  ro?.disconnect()
})

// Drop a file to check it with the parser its extension routes to.
const dragging = ref(false)
const EXT_MODE: Record<string, Mode> = {
  md: 'markdown', mdx: 'markdown', txt: 'markdown', typ: 'typst',
  tsx: 'ui', jsx: 'ui', vue: 'ui', svelte: 'ui', html: 'ui', htm: 'ui',
}
async function onDrop(e: DragEvent) {
  dragging.value = false
  const file = e.dataTransfer?.files[0]
  if (!file) return
  text.value = await file.text()
  mode.value = EXT_MODE[file.name.split('.').pop()?.toLowerCase() ?? ''] ?? 'auto'
  activeKey.value = null
}

const cleanState = computed(
  () => text.value.trim() && status.value === 'idle' && result.value && !visible.value.length,
)
</script>

<template>
  <div class="flex h-full flex-col">
    <TopBar
      v-model:page="page"
      v-model:mode="mode"
      v-model:ui-scope="uiScope"
      :detected="detected"
      :extractor="extractor"
      :counts="o.counts.value"
      :hidden="o.hiddenSeverities.value"
      :status="status"
      :model="o.health.value?.model ?? null"
      :ms="page === 'explain' ? explainMs : text.trim() ? (result?.ms ?? null) : null"
      :error="o.error.value"
      @toggle-severity="o.toggleSeverity"
    />

    <ExplainView
      v-if="page === 'explain'"
      ref="explainRef"
      :status="status"
      @latency="explainMs = $event"
    />

    <div v-show="page === 'check'" class="flex min-h-0 flex-1 flex-col md:flex-row">
      <main
        class="relative min-h-0 min-w-0 flex-1"
        @dragover.prevent="dragging = true"
        @dragleave.self="dragging = false"
        @drop.prevent="onDrop"
      >
        <div ref="scroller" data-scroller class="h-full overflow-y-auto" @scroll.passive="measure">
          <div class="mx-auto px-8 pt-14 pb-[40vh]" :class="code ? 'max-w-[110ch]' : 'max-w-[70ch]'">
            <div class="relative">
              <Preview
                v-if="reading"
                ref="editor"
                :text="text"
                :findings="visible"
                :keys="keys"
                :active-key="activeKey"
                :hovered-key="hoveredKey"
                @activate="activate($event, 'editor')"
                @hover="hoveredKey = $event"
              />
              <Editor
                v-else
                ref="editor"
                v-model="text"
                :findings="visible"
                :keys="keys"
                :skipped="o.skipped.value"
                :active-key="activeKey"
                :hovered-key="hoveredKey"
                :code="code"
                @activate="activate($event, 'editor')"
                @hover="hoveredKey = $event"
              />
              <div v-if="!text" class="pointer-events-none absolute inset-x-0 top-0 select-none">
                <p class="editor-prose text-zinc-600">Paste or drop text.</p>
                <p class="mt-2 text-[13px] leading-relaxed text-zinc-600">
                  Markdown, Typst, JSX / Vue / HTML tagged with <code class="font-mono text-zinc-500">data-occam</code>, or
                  plain UI strings, one per line.
                </p>
                <div v-if="samples.length" class="pointer-events-auto mt-6 flex items-center gap-1 text-[13px]">
                  <span class="mr-1 text-zinc-600">Try</span>
                  <button
                    v-for="s in samples"
                    :key="s.label"
                    class="rounded-md border border-zinc-800 px-2.5 py-1 text-zinc-400 transition-colors hover:border-zinc-700 hover:bg-zinc-900 hover:text-zinc-200"
                    @click="loadSample(s)"
                  >
                    {{ s.label }}
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div
          v-if="canRead"
          class="absolute top-3 right-5 z-10 flex items-center rounded-md bg-zinc-900/90 p-0.5 text-[12px] backdrop-blur"
          title="Toggle with ⌘E"
        >
          <button
            v-for="v in (['write', 'read'] as const)"
            :key="v"
            class="rounded-[5px] px-2.5 py-1 capitalize transition-colors"
            :class="view === v ? 'bg-zinc-800 text-zinc-100 shadow-sm' : 'text-zinc-500 hover:text-zinc-300'"
            @click="view = v"
          >
            {{ v }}
          </button>
        </div>

        <div v-if="ticks.length" class="pointer-events-none absolute top-0 right-0 bottom-0 w-2.5">
          <button
            v-for="t in ticks"
            :key="t.key"
            class="pointer-events-auto absolute right-0.5 h-[3px] w-1.5 rounded-full opacity-70 transition-opacity hover:opacity-100"
            :class="[`sev-${t.severity}`, t.key === activeKey ? 'w-2 opacity-100' : '']"
            :style="{ top: `calc(${t.top}% )`, background: 'var(--sev)' }"
            @click="activate(t.key, 'panel')"
          />
        </div>

        <Transition enter-from-class="opacity-0" enter-active-class="transition" leave-to-class="opacity-0" leave-active-class="transition">
          <div
            v-if="dragging"
            class="pointer-events-none absolute inset-3 grid place-items-center rounded-xl border border-dashed border-zinc-700 bg-zinc-950/85 text-[13px] text-zinc-400"
          >
            Drop to check — the extension picks the parser
          </div>
        </Transition>
      </main>

      <aside class="flex h-[45%] min-h-0 shrink-0 flex-col border-t border-zinc-800/70 md:h-auto md:w-[400px] md:border-t-0 md:border-l">
        <div class="flex h-11 shrink-0 items-center gap-1 px-3 text-[12.5px]">
          <button
            v-for="t in (['findings', 'rules'] as const)"
            :key="t"
            class="rounded-md px-2.5 py-1 capitalize transition-colors"
            :class="tab === t ? 'bg-zinc-900 text-zinc-100' : 'text-zinc-500 hover:text-zinc-300'"
            @click="tab = t"
          >
            {{ t }}
            <span class="ml-1 font-mono text-[11px] text-zinc-500">{{
              t === 'findings' ? visible.length : o.rules.value.length
            }}</span>
          </button>
        </div>

        <div ref="cards" class="min-h-0 flex-1 overflow-y-auto">
          <template v-if="tab === 'findings'">
            <div v-if="status === 'offline'" class="space-y-3 px-5 pt-6 text-[13px] leading-relaxed text-zinc-500">
              <p class="text-zinc-300">The Occam engine isn’t running.</p>
              <p>From the repo root:</p>
              <pre class="rounded-md border border-zinc-800 bg-black/40 px-3 py-2 font-mono text-[12px] text-zinc-300">occam ui</pre>
              <p>This panel reconnects on its own.</p>
            </div>

            <div v-else-if="cleanState" class="px-5 pt-16 text-center">
              <svg viewBox="0 0 24 24" class="mx-auto size-8 text-emerald-400/80" fill="none" stroke="currentColor" stroke-width="1.5">
                <path d="M5 12.5 10 17 19 7" stroke-linecap="round" stroke-linejoin="round" />
              </svg>
              <p class="mt-3 text-[14px] text-zinc-200">Razor clean</p>
              <p class="mt-1 text-[12px] text-zinc-500">
                {{ result?.slots.length }} {{ result?.slots.length === 1 ? 'slot' : 'slots' }} · {{ words }} words · 0 findings
              </p>
              <p v-if="result?.slots.length === 0 && result?.extractor === 'ui'" class="mx-auto mt-4 max-w-[30ch] text-[12px] leading-relaxed text-zinc-500">
                No <code class="font-mono text-zinc-400">data-occam</code> attributes found, so nothing was read.
              </p>
            </div>

            <div v-else-if="!text.trim()" class="px-5 pt-6 text-[13px] text-zinc-600">Findings show up here as you type.</div>

            <div v-else class="space-y-0.5 px-2 pb-10">
              <FindingCard
                v-for="(f, i) in visible"
                :key="keys[i]"
                :data-card="i"
                :finding="f"
                :active="keys[i] === activeKey"
                :hovered="keys[i] === hoveredKey"
                :explanation="keys[i] === activeKey ? o.explanation(f) : undefined"
                @select="activate(keys[i], 'panel')"
                @hover="hoveredKey = $event ? keys[i] : null"
                @inspect="inspectFinding(f)"
              />
            </div>
          </template>

          <RulesPanel
            v-else
            :rules="o.rules.value"
            :disabled="o.disabled.value"
            :counts="o.countsByRule.value"
            :parser="detected"
            @toggle="o.toggleRule"
            @enable-all="o.disabled.value = []"
          />
        </div>

        <footer class="flex h-9 shrink-0 items-center gap-3 border-t border-zinc-800/70 px-4 text-[11px] text-zinc-600">
          <span><kbd>⌥</kbd><kbd>↓</kbd> next</span>
          <span><kbd>⌥</kbd><kbd>↑</kbd> prev</span>
          <span><kbd>esc</kbd> close</span>
          <span class="ml-auto tabular-nums">{{ words }} words</span>
        </footer>
      </aside>
    </div>
  </div>
</template>
