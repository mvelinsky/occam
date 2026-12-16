<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import type { Token } from '../api'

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
    const x1 = xs[hRank] + dir * 4
    const x2 = xs[cRank] - dir * 4
    const span = Math.abs(cRank - hRank)
    const height = Math.min(20 + span * 15, 138)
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
    .map((t) => ({ id: t.i, x: xs[ranks.get(t.i)!] }))
})

const svgHeight = computed(() => {
  const maxH = rawArcs.value.reduce((m, a) => Math.max(m, a.height), 26)
  return maxH + 30
})

const baseY = computed(() => svgHeight.value - 4)

function arcPath(a: Arc): string {
  const left = Math.min(a.x1, a.x2)
  const right = Math.max(a.x1, a.x2)
  const w = Math.max(right - left, 8)
  const s = Math.min(18, w * 0.3)
  const topY = baseY.value - a.height
  const y = baseY.value
  return `M ${left} ${y} C ${left} ${topY}, ${left + s} ${topY}, ${left + s} ${topY} L ${right - s} ${topY} C ${right - s} ${topY}, ${right} ${topY}, ${right} ${y}`
}

function arrowPath(x: number): string {
  const y = baseY.value
  return `M ${x - 3} ${y - 4.5} L ${x} ${y - 0.5} L ${x + 3} ${y - 4.5}`
}

function arcState(a: Arc): 'outgoing' | 'incoming' | 'matched' | 'dim' | 'idle' {
  if (props.hovered !== null) {
    if (a.headId === props.hovered) return 'outgoing'
    if (a.childId === props.hovered) return 'incoming'
    return 'dim'
  }
  if (props.matched.has(a.headId) && props.matched.has(a.childId)) return 'matched'
  return 'idle'
}
</script>

<template>
  <div class="overflow-x-auto rounded-md border border-zinc-800/80 bg-black/30 px-4 pt-2 pb-3">
    <div ref="track" class="relative w-max min-w-full">
      <svg
        v-if="centers.length === visibleTokens.length"
        :width="Math.max(trackWidth, 10)"
        :height="svgHeight"
        class="pointer-events-none block overflow-visible select-none"
      >
        <!-- Root stems -->
        <g v-for="r in roots" :key="`root-${r.id}`" :class="hovered !== null && hovered !== r.id ? 'opacity-25' : ''">
          <line :x1="r.x" :y1="14" :x2="r.x" :y2="baseY - 1" class="stroke-emerald-400/60" stroke-width="1.25" stroke-dasharray="2 2" />
          <path :d="arrowPath(r.x)" fill="none" class="stroke-emerald-400/80" stroke-width="1.25" stroke-linecap="round" stroke-linejoin="round" />
          <text :x="r.x" y="10" text-anchor="middle" class="fill-emerald-400/90 font-mono text-[9.5px] tracking-wider uppercase">root</text>
        </g>

        <!-- Dependency arcs -->
        <g
          v-for="a in rawArcs"
          :key="a.key"
          class="transition-opacity duration-100"
          :class="arcState(a) === 'dim' ? 'opacity-20' : 'opacity-100'"
        >
          <path
            :d="arcPath(a)"
            fill="none"
            stroke-width="1.25"
            :class="{
              'stroke-sky-400': arcState(a) === 'outgoing',
              'stroke-amber-400': arcState(a) === 'incoming' || arcState(a) === 'matched',
              'stroke-zinc-700': arcState(a) === 'idle' || arcState(a) === 'dim',
            }"
          />
          <path
            :d="arrowPath(a.x2)"
            fill="none"
            stroke-width="1.25"
            stroke-linecap="round"
            stroke-linejoin="round"
            :class="{
              'stroke-sky-400': arcState(a) === 'outgoing',
              'stroke-amber-400': arcState(a) === 'incoming' || arcState(a) === 'matched',
              'stroke-zinc-600': arcState(a) === 'idle' || arcState(a) === 'dim',
            }"
          />
          <rect
            :x="a.midX - (a.dep.length * 3.3 + 5)"
            :y="baseY - a.height - 7"
            :width="a.dep.length * 6.6 + 10"
            height="13"
            rx="3"
            class="pointer-events-auto cursor-pointer fill-zinc-950"
            @click="emit('pickDep', `>${a.dep}`)"
          />
          <text
            :x="a.midX"
            :y="baseY - a.height + 2.5"
            text-anchor="middle"
            class="pointer-events-auto cursor-pointer font-mono text-[10px]"
            :class="{
              'fill-sky-300': arcState(a) === 'outgoing',
              'fill-amber-300': arcState(a) === 'incoming' || arcState(a) === 'matched',
              'fill-zinc-400 hover:fill-zinc-200': arcState(a) === 'idle' || arcState(a) === 'dim',
            }"
            @click="emit('pickDep', `>${a.dep}`)"
          >
            {{ a.dep }}
          </text>
        </g>
      </svg>

      <!-- Token columns -->
      <div class="flex items-start gap-3 pt-1">
        <div
          v-for="t in visibleTokens"
          :key="t.i"
          data-arc-tok
          class="flex min-w-[2.25rem] cursor-default flex-col items-center rounded-md px-2 py-1 text-center transition-colors"
          :class="[
            hovered === t.i
              ? 'bg-zinc-800/90 ring-1 ring-zinc-600'
              : hovered !== null && visibleTokens.find((x) => x.i === hovered)?.head === t.i && t.i !== hovered
                ? 'bg-amber-500/10 ring-1 ring-amber-500/30'
                : hovered !== null && t.head === hovered && t.i !== hovered
                  ? 'bg-sky-500/10 ring-1 ring-sky-500/30'
                  : 'hover:bg-zinc-900/70',
          ]"
          @mouseenter="emit('hover', t.i)"
          @mouseleave="emit('hover', null)"
        >
          <span
            class="text-[13px] font-medium whitespace-nowrap"
            :class="[
              matched.has(t.i)
                ? 'sev-warning mark hot'
                : t.pos === 'PUNCT'
                  ? 'text-zinc-500'
                  : 'text-zinc-100',
            ]"
            >{{ t.text }}</span
          >
          <span class="mt-0.5 font-mono text-[10px] text-zinc-500">{{ t.pos }}</span>
          <span class="font-mono text-[9.5px] text-zinc-600">{{ t.tag }}</span>
        </div>
      </div>
    </div>
  </div>
</template>
