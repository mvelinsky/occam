<script setup lang="ts">
import { computed, ref } from 'vue'
import type { Explanation, Token } from '../api'

const props = defineProps<{ explanation: Explanation }>()

const hovered = ref<number | null>(null)

const evidence = computed(() => {
  const ids = new Set<number>()
  for (const c of props.explanation.conditions) if (c.passed && c.tokens) c.tokens.forEach((t) => ids.add(t))
  return ids
})

interface Row {
  tok: Token
  guide: string
}

const rows = computed<Row[]>(() => {
  const toks = props.explanation.tokens
  const byId = new Map(toks.map((t) => [t.i, t]))
  const kids = new Map<number, Token[]>()
  const roots: Token[] = []
  for (const t of toks) {
    if (t.head === t.i || !byId.has(t.head)) roots.push(t)
    else kids.set(t.head, [...(kids.get(t.head) ?? []), t])
  }
  const out: Row[] = []
  const walk = (t: Token, prefix: string, last: boolean, top: boolean) => {
    out.push({ tok: t, guide: top ? '' : prefix + (last ? '└─ ' : '├─ ') })
    const children = (kids.get(t.i) ?? []).filter((c) => c.pos !== 'PUNCT')
    const next = top ? '' : prefix + (last ? '   ' : '│  ')
    children.forEach((c, k) => walk(c, next, k === children.length - 1, false))
  }
  roots.forEach((r) => walk(r, '', true, true))
  return out
})

function fmt(n: number) {
  return Number.isInteger(n) ? String(n) : n.toFixed(2)
}

const tokenText = (ids: number[] = []) =>
  ids.map((i) => props.explanation.tokens.find((t) => t.i === i)?.text ?? '').join(' · ')

const summary = computed(() => {
  const m = props.explanation.metrics
  return [
    [m.words, 'words'],
    [m.clauses, m.clauses === 1 ? 'clause' : 'clauses'],
    [m.tree_depth, 'deep'],
  ].filter(([n]) => n !== undefined)
})
</script>

<template>
  <div class="space-y-4">
    <!-- Sentence as the parser tokenized it, with the rule's evidence lit -->
    <p class="text-[13px] leading-relaxed text-zinc-400">
      <template v-for="t in explanation.tokens" :key="t.i"
        ><span
          class="rounded-[2px] transition-colors"
          :class="[
            evidence.has(t.i) ? 'mark hot' : '',
            hovered === t.i ? 'bg-white/10 text-zinc-100' : '',
          ]"
          @mouseenter="hovered = t.i"
          @mouseleave="hovered = null"
          >{{ t.text }}</span
        >{{ t.ws }}</template
      >
    </p>

    <!-- Conditions: exactly what fired -->
    <div v-if="explanation.conditions.length" class="space-y-1.5">
      <div
        v-for="(c, k) in explanation.conditions"
        :key="k"
        class="grid grid-cols-[2.25rem_1fr] gap-x-2 text-[12px]"
      >
        <span class="pt-px font-mono text-[10px] tracking-wider text-zinc-600 uppercase">
          {{ k === 0 || explanation.conditions[k - 1].group !== c.group ? c.group : '' }}
        </span>
        <div class="min-w-0" :class="c.passed ? '' : 'opacity-45'">
          <div class="flex items-baseline gap-2">
            <span class="font-mono" :class="c.passed ? 'text-(--sev)' : 'text-zinc-600'">{{ c.passed ? '●' : '○' }}</span>
            <code class="min-w-0 font-mono break-all text-zinc-300">{{ c.kind === 'not_tree' ? 'not ' : '' }}{{ c.expr }}</code>
          </div>
          <div v-if="c.passed && c.tokens?.length" class="ml-4 text-zinc-500">{{ tokenText(c.tokens) }}</div>
          <div v-if="c.values" class="ml-4 flex flex-wrap gap-x-3 font-mono text-zinc-500">
            <span v-for="(v, name) in c.values" :key="name">{{ name }} <span class="text-zinc-200">{{ fmt(v) }}</span></span>
          </div>
        </div>
      </div>
    </div>

    <!-- Dependency tree -->
    <div class="overflow-x-auto rounded-md border border-zinc-800/80 bg-black/30 px-3 py-2.5">
      <div class="w-max min-w-full font-mono text-[11.5px] leading-[1.7]">
        <div
          v-for="row in rows"
          :key="row.tok.i"
          class="flex items-baseline gap-2 whitespace-pre rounded-sm"
          :class="hovered === row.tok.i ? 'bg-white/[0.06]' : ''"
          @mouseenter="hovered = row.tok.i"
          @mouseleave="hovered = null"
        >
          <span>
            <span class="text-zinc-700">{{ row.guide }}</span
            ><span
              :class="evidence.has(row.tok.i) ? 'text-(--sev)' : row.tok.dep === 'ROOT' ? 'text-zinc-100' : 'text-zinc-300'"
              >{{ row.tok.text }}</span
            >
          </span>
          <span class="text-zinc-500">{{ row.tok.dep === 'ROOT' ? 'root' : row.tok.dep }}</span>
          <span class="text-zinc-700" :title="row.tok.aliases.join(', ')">{{ row.tok.pos.toLowerCase() }}</span>
        </div>
      </div>
    </div>

    <div class="flex gap-3 text-[11px] text-zinc-500">
      <span v-for="([n, label]) in summary" :key="label"><span class="text-zinc-300">{{ n }}</span> {{ label }}</span>
    </div>
  </div>
</template>
