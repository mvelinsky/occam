<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import type { Finding } from '../api'
import { useMarkHover } from '../composables/useMarkHover'
import { renderWithSentinels, wrapSentinels } from '../lib/markdown'
import { markClasses } from '../lib/marks'
import HoverCard from './HoverCard.vue'

const props = defineProps<{
  text: string
  findings: Finding[]
  keys: string[]
  activeKey: string | null
  hoveredKey: string | null
}>()
const emit = defineEmits<{ activate: [key: string]; hover: [key: string | null] }>()

const root = ref<HTMLElement>()
const surface = ref<HTMLElement>()

const activeIdx = computed(() => (props.activeKey ? props.keys.indexOf(props.activeKey) : -1))
const hoveredIdx = computed(() => (props.hoveredKey ? props.keys.indexOf(props.hoveredKey) : -1))

const html = computed(() =>
  renderWithSentinels(
    props.text,
    props.findings.flatMap((f, index) => f.marks.map((range) => ({ index, range }))),
    activeIdx.value >= 0 ? props.findings[activeIdx.value].range : null,
  ),
)

let spans: HTMLSpanElement[] = []

function paint() {
  for (const span of spans) {
    const ids = span.dataset.f ? span.dataset.f.split(' ').map(Number) : []
    const cls = ids.length ? markClasses(ids, props.findings, activeIdx.value, hoveredIdx.value) : []
    if ('ctx' in span.dataset && !ids.length) cls.push('bg-white/[0.04]', 'rounded-[2px]')
    span.className = cls.join(' ')
  }
}

function build() {
  if (!surface.value) return
  surface.value.innerHTML = html.value
  spans = wrapSentinels(surface.value)
  paint()
}

watch(html, () => nextTick(build))
watch(hoveredIdx, paint)
onMounted(build)

const { card, onMove, onLeave, reveal } = useMarkHover({
  root,
  surface,
  findings: () => props.findings,
  keys: () => props.keys,
  activeKey: () => props.activeKey,
  hoveredKey: () => props.hoveredKey,
  onHover: (k) => emit('hover', k),
})

function onClick(e: MouseEvent) {
  if ((e.target as HTMLElement).closest('a')) return
  if (props.hoveredKey && !window.getSelection()?.toString()) emit('activate', props.hoveredKey)
}

defineExpose({ reveal, surface, focus: () => {} })
</script>

<template>
  <div ref="root" class="relative" @mousemove="onMove" @mouseleave="onLeave" @click="onClick">
    <article
      ref="surface"
      class="prose prose-invert prose-zinc min-h-[calc(100vh-14rem)] max-w-none text-[16.5px] leading-[1.8] prose-headings:font-semibold prose-headings:tracking-tight prose-headings:text-zinc-100 prose-p:text-zinc-200 prose-a:text-zinc-100 prose-a:underline-offset-4 prose-strong:text-zinc-50 prose-code:rounded prose-code:bg-zinc-900 prose-code:px-1 prose-code:py-0.5 prose-code:font-normal prose-code:before:content-none prose-code:after:content-none prose-pre:border prose-pre:border-zinc-800/80 prose-pre:bg-black/40 prose-li:text-zinc-200 prose-li:marker:text-zinc-600 prose-hr:border-zinc-800"
    />
    <HoverCard :card="card" :findings="findings" />
  </div>
</template>
