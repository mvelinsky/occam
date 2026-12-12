<script setup lang="ts">
import { computed, ref } from 'vue'
import type { Finding, Range } from '../api'
import { useMarkHover } from '../composables/useMarkHover'
import { markClasses } from '../lib/marks'
import { segment, type Segment } from '../lib/ranges'
import HoverCard from './HoverCard.vue'

const props = defineProps<{
  findings: Finding[]
  keys: string[]
  skipped: Range[]
  activeKey: string | null
  hoveredKey: string | null
  code: boolean
}>()
const text = defineModel<string>({ required: true })
const emit = defineEmits<{ activate: [key: string]; hover: [key: string | null] }>()

const root = ref<HTMLElement>()
const mirror = ref<HTMLElement>()
const input = ref<HTMLTextAreaElement>()

const activeIdx = computed(() => (props.activeKey ? props.keys.indexOf(props.activeKey) : -1))
const hoveredIdx = computed(() => (props.hoveredKey ? props.keys.indexOf(props.hoveredKey) : -1))

const segments = computed(() => {
  const marks = props.findings.flatMap((f, index) => f.marks.map((range) => ({ index, range })))
  const ctx = activeIdx.value >= 0 ? props.findings[activeIdx.value].range : null
  return segment(text.value.length, marks, props.skipped, ctx)
})

function segClass(seg: Segment) {
  const cls: string[] = []
  if (seg.skipped) cls.push('text-zinc-600')
  if (seg.context && !seg.findings.length) cls.push('bg-white/[0.04] rounded-[2px]')
  if (seg.findings.length) cls.push(...markClasses(seg.findings, props.findings, activeIdx.value, hoveredIdx.value))
  return cls
}

// The textarea sits on top and swallows pointer events; hover resolves via mirror rects.
const { card, onMove, onLeave, reveal } = useMarkHover({
  root,
  surface: mirror,
  findings: () => props.findings,
  keys: () => props.keys,
  activeKey: () => props.activeKey,
  hoveredKey: () => props.hoveredKey,
  onHover: (k) => emit('hover', k),
})

function onUp() {
  const el = input.value
  if (el && el.selectionStart === el.selectionEnd && props.hoveredKey) emit('activate', props.hoveredKey)
}

defineExpose({ reveal, surface: mirror, focus: () => input.value?.focus() })
</script>

<template>
  <div ref="root" class="relative">
    <div class="grid min-h-[calc(100vh-14rem)]">
      <div
        ref="mirror"
        aria-hidden="true"
        class="editor-text pointer-events-none col-start-1 row-start-1 text-zinc-200"
        :class="code ? 'editor-code' : 'editor-prose'"
      ><span
          v-for="seg in segments"
          :key="seg.start"
          :class="segClass(seg)"
          :data-f="seg.findings.length ? seg.findings.join(' ') : undefined"
        >{{ text.slice(seg.start, seg.end) }}</span>&#8203;</div>
      <textarea
        ref="input"
        v-model="text"
        class="editor-text editor-input col-start-1 row-start-1 w-full"
        :class="code ? 'editor-code' : 'editor-prose'"
        spellcheck="false"
        autocapitalize="off"
        autocomplete="off"
        autofocus
        @mousemove="onMove"
        @mouseleave="onLeave"
        @mouseup="onUp"
        @scroll="onLeave"
      />
    </div>
    <HoverCard :card="card" :findings="findings" />
  </div>
</template>
