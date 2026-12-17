<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import type { Token } from '~/utils/occam-types'

const props = defineProps<{
  tokens: Token[]
  matched: Set<number>
  hovered: number | null
  showPunct: boolean
}>()

const emit = defineEmits<{
  hover: [tokIdx: number | null]
  pickDep: [dep: string]
}>()

const track = ref<HTMLElement>()
const centers = ref<number[]>([])
const trackWidth = ref(0)

const visibleTokens = computed(() =>
  props.tokens.filter((t) => props.showPunct || t.pos !== 'PUNCT' || t.head === t.i),
)

const rankById = computed(() => {
  const m = new Map<number, number>()
  visibleTokens.value.forEach((t, idx) => m.set(t.i, idx))
  return m
})

function measure() {
  const el = track.value
  if (!el) return
  const nodes = el.querySelectorAll<HTMLElement>('[data-arc-tok]')
  const xs: number[] = []
  nodes.forEach((n) => {
    xs.push(n.offsetLeft + n.offsetWidth / 2)
  })
  centers.value = xs
  trackWidth.value = el.scrollWidth
}

let ro: ResizeObserver | undefined
onMounted(() => {
  measure()
  ro = new ResizeObserver(() => measure())
  if (track.value) ro.observe(track.value)
})
onBeforeUnmount(() => ro?.disconnect())

watch(
  () => [visibleTokens.value.length, props.showPunct, props.tokens.map((t) => t.text).join('\u0000')],
  () => nextTick(measure),
)

interface Arc {
  key: string
  headId: number
  childId: number
  dep: string
  x1: number
  x2: number
  midX: number
  height: number
}

const rawArcs = computed<Arc[]>(() => {
  const xs = centers.value
  const ranks = rankById.value
  if (xs.length !== visibleTokens.value.length) return []
  const out: Arc[] = []
  for (const tok of visibleTokens.value) {
    if (tok.head === tok.i) continue
    const hRank = ranks.get(tok.head)
    const cRank = ranks.get(tok.i)
    if (hRank === undefined || cRank === undefined) continue
    const dir = cRank > hRank ? 1 : -1
    const x1 = xs[hRank]! + dir * 4
    const x2 = xs[cRank]! - dir * 4
    const span = Math.abs(cRank - hRank)
    const height = Math.min(22 + span * 15, 140)
    out.push({
      key: `${tok.head}-${tok.i}-${tok.dep}`,
      headId: tok.head,
      childId: tok.i,
      dep: tok.dep,
      x1,
      x2,
      midX: (x1 + x2) / 2,
      height,
    })
  }
  return out
})

const roots = computed(() => {
  const xs = centers.value
  const ranks = rankById.value
  if (xs.length !== visibleTokens.value.length) return []
  return visibleTokens.value
    .filter((t) => t.head === t.i || !ranks.has(t.head))
    .map((t) => ({ id: t.i, x: xs[ranks.get(t.i)!]! }))
})

const svgHeight = computed(() => {
  const maxH = rawArcs.value.reduce((m, a) => Math.max(m, a.height), 28)
  return maxH + 32
})

const baseY = computed(() => svgHeight.value - 4)

function arcPath(a: Arc): string {
  const left = Math.min(a.x1, a.x2)
  const right = Math.max(a.x1, a.x2)
  const topY = baseY.value - a.height
  const y = baseY.value
  return `M ${left} ${y} L ${left} ${topY} L ${right} ${topY} L ${right} ${y}`
}

function arrowPath(x: number): string {
  const y = baseY.value
  return `M ${x - 3.5} ${y - 5} L ${x} ${y - 0.5} L ${x + 3.5} ${y - 5}`
}

function arcState(a: Arc): 'hot' | 'dim' | 'idle' {
  if (props.hovered !== null) {
    if (a.headId === props.hovered || a.childId === props.hovered) return 'hot'
    return 'dim'
  }
  if (props.matched.has(a.headId) && props.matched.has(a.childId)) return 'hot'
  return 'idle'
}
</script>

<template>
  <div class="pg-arcs-box">
    <div ref="track" class="pg-arcs-track">
      <svg
        v-if="centers.length === visibleTokens.length"
        :width="Math.max(trackWidth, 10)"
        :height="svgHeight"
        class="pg-arcs-svg"
      >
        <g v-for="r in roots" :key="`root-${r.id}`" :opacity="hovered !== null && hovered !== r.id ? 0.25 : 1">
          <line :x1="r.x" :y1="15" :x2="r.x" :y2="baseY - 1" stroke="#ff2a00" stroke-width="1.5" stroke-dasharray="3 2" />
          <path :d="arrowPath(r.x)" fill="none" stroke="#ff2a00" stroke-width="1.5" />
          <text :x="r.x" y="11" text-anchor="middle" fill="#ff2a00" class="pg-arc-root-label">ROOT</text>
        </g>

        <g
          v-for="a in rawArcs"
          :key="a.key"
          :opacity="arcState(a) === 'dim' ? 0.2 : 1"
        >
          <path
            :d="arcPath(a)"
            fill="none"
            :stroke="arcState(a) === 'hot' ? '#ff2a00' : '#0a0a0a'"
            :stroke-width="arcState(a) === 'hot' ? 2 : 1.25"
          />
          <path
            :d="arrowPath(a.x2)"
            fill="none"
            :stroke="arcState(a) === 'hot' ? '#ff2a00' : '#0a0a0a'"
            :stroke-width="arcState(a) === 'hot' ? 2 : 1.25"
          />
          <rect
            :x="a.midX - (a.dep.length * 3.5 + 5)"
            :y="baseY - a.height - 7"
            :width="a.dep.length * 7 + 10"
            height="14"
            :fill="arcState(a) === 'hot' ? '#ff2a00' : '#0a0a0a'"
            class="pg-arc-pill"
            @click="emit('pickDep', `any >${a.dep} any`)"
          />
          <text
            :x="a.midX"
            :y="baseY - a.height + 3"
            text-anchor="middle"
            fill="#f6f5f0"
            class="pg-arc-dep"
            @click="emit('pickDep', `any >${a.dep} any`)"
          >
            {{ a.dep }}
          </text>
        </g>
      </svg>

      <div class="pg-arc-tokens">
        <div
          v-for="t in visibleTokens"
          :key="t.i"
          data-arc-tok
          class="pg-arc-tok"
          :class="{
            'is-hovered': hovered === t.i,
            'is-matched': matched.has(t.i),
          }"
          @mouseenter="emit('hover', t.i)"
          @mouseleave="emit('hover', null)"
        >
          <span class="pg-arc-word">{{ t.text }}</span>
          <span class="pg-arc-pos">{{ t.pos }}</span>
          <span class="pg-arc-tag">{{ t.tag }}</span>
        </div>
      </div>
    </div>
  </div>
</template>
