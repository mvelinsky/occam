<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import type { Finding, Range } from '~/utils/occam-types'
import { markClasses, segment, type Segment } from '~/utils/ranges'

const props = defineProps<{
  findings: Finding[]
  keys: string[]
  skipped: Range[]
  activeKey: string | null
  hoveredKey: string | null
  code: boolean
}>()

const text = defineModel<string>({ required: true })
const emit = defineEmits<{
  activate: [key: string]
  hover: [key: string | null]
}>()

const root = ref<HTMLElement>()
const mirror = ref<HTMLElement>()
const input = ref<HTMLTextAreaElement>()

const activeIdx = computed(() => (props.activeKey ? props.keys.indexOf(props.activeKey) : -1))
const hoveredIdx = computed(() => (props.hoveredKey ? props.keys.indexOf(props.hoveredKey) : -1))

const segments = computed(() => {
  const marks = props.findings.flatMap((f, index) => f.marks.map((range) => ({ index, range })))
  const ctx = activeIdx.value >= 0 ? props.findings[activeIdx.value]!.range : null
  return segment(text.value.length, marks, props.skipped, ctx)
})

function segClass(seg: Segment): string[] {
  const cls: string[] = []
  if (seg.skipped) cls.push('pg-skipped')
  if (seg.context && !seg.findings.length) cls.push('pg-ctx')
  if (seg.findings.length) {
    cls.push(...markClasses(seg.findings, props.findings, activeIdx.value, hoveredIdx.value))
  }
  return cls
}

interface TooltipState {
  idx: number
  x: number
  y: number
  below: boolean
}

const tooltip = ref<TooltipState | null>(null)
let raf = 0

function hitTest(x: number, y: number) {
  if (!mirror.value) return null
  let best: { idx: number; rect: DOMRect; len: number } | null = null
  for (const el of mirror.value.querySelectorAll<HTMLElement>('[data-f]')) {
    for (const rect of el.getClientRects()) {
      if (x < rect.left || x > rect.right || y < rect.top - 3 || y > rect.bottom + 3) continue
      for (const idx of el.dataset.f!.split(' ').map(Number)) {
        const f = props.findings[idx]
        if (!f) continue
        const len = Math.min(...f.marks.map((m) => m[1] - m[0]))
        if (!best || len < best.len) best = { idx, rect, len }
      }
    }
  }
  return best
}

function onMove(e: MouseEvent) {
  cancelAnimationFrame(raf)
  raf = requestAnimationFrame(() => {
    const hit = hitTest(e.clientX, e.clientY)
    const key = hit ? (props.keys[hit.idx] ?? null) : null
    if (key !== props.hoveredKey) emit('hover', key)
    if (!hit || !root.value || key === props.activeKey) {
      tooltip.value = null
      return
    }
    const box = root.value.getBoundingClientRect()
    const below = hit.rect.top - box.top < 110
    tooltip.value = {
      idx: hit.idx,
      x: Math.min(Math.max(hit.rect.left - box.left, 0), Math.max(box.width - 340, 0)),
      y: (below ? hit.rect.bottom : hit.rect.top) - box.top,
      below,
    }
  })
}

function onLeave() {
  cancelAnimationFrame(raf)
  tooltip.value = null
  emit('hover', null)
}

function onUp() {
  const el = input.value
  if (el && el.selectionStart === el.selectionEnd && props.hoveredKey) {
    emit('activate', props.hoveredKey)
  }
}

function reveal(key: string) {
  const idx = props.keys.indexOf(key)
  nextTick(() => {
    const el = mirror.value?.querySelector<HTMLElement>(`[data-f~="${idx}"]`)
    if (!el) return
    el.scrollIntoView({ block: 'center', behavior: 'smooth' })
  })
}

watch([() => props.findings, () => props.activeKey], () => {
  tooltip.value = null
})

defineExpose({
  reveal,
  focus: () => input.value?.focus(),
})
</script>

<template>
  <div ref="root" class="pg-editor-root">
    <div class="pg-editor-stack">
      <div
        ref="mirror"
        aria-hidden="true"
        class="pg-editor-layer pg-editor-mirror"
        :class="code ? 'pg-editor-code' : 'pg-editor-prose'"
      ><span
          v-for="seg in segments"
          :key="seg.start"
          :class="segClass(seg)"
          :data-f="seg.findings.length ? seg.findings.join(' ') : undefined"
        >{{ text.slice(seg.start, seg.end) }}</span>&#8203;</div>

      <textarea
        ref="input"
        v-model="text"
        class="pg-editor-layer pg-editor-textarea"
        :class="code ? 'pg-editor-code' : 'pg-editor-prose'"
        spellcheck="false"
        autocapitalize="off"
        autocomplete="off"
        aria-label="Document input for Occam syntax-tree linter"
        @mousemove="onMove"
        @mouseleave="onLeave"
        @mouseup="onUp"
        @scroll="onLeave"
      />
    </div>

    <div
      v-if="tooltip && findings[tooltip.idx]"
      class="pg-hover-card"
      :style="{
        left: `${tooltip.x}px`,
        top: `${tooltip.y}px`,
        transform: tooltip.below ? 'translateY(8px)' : 'translateY(calc(-100% - 8px))',
      }"
    >
      <div class="pg-hover-head">
        <span class="pg-rule-chip">{{ findings[tooltip.idx]!.rule_id }}</span>
        <span class="pg-hover-line">L{{ findings[tooltip.idx]!.line }}</span>
      </div>
      <p class="pg-hover-msg">{{ findings[tooltip.idx]!.message }}</p>
      <p v-if="findings[tooltip.idx]!.fix" class="pg-hover-fix">
        RAZOR: {{ findings[tooltip.idx]!.fix }}
      </p>
    </div>
  </div>
</template>
