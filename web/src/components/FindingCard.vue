<script setup lang="ts">
import { computed } from 'vue'
import type { Explanation, Finding } from '../api'
import ExampleDiff from './ExampleDiff.vue'
import StructureView from './StructureView.vue'

const props = defineProps<{
  finding: Finding
  active: boolean
  hovered: boolean
  explanation?: Explanation | 'loading' | 'error'
}>()
defineEmits<{ select: []; hover: [on: boolean]; inspect: [] }>()

const quote = computed(() => {
  const q = props.finding.matched_text.replace(/\s+/g, ' ').trim()
  return q.length > 90 ? q.slice(0, 88) + '…' : q
})

const whole = computed(() => props.finding.matched_text.trim() === props.finding.context_text.trim())
</script>

<template>
  <article
    class="group relative cursor-default rounded-lg border px-3.5 py-3 transition-colors"
    :class="[
      `sev-${finding.severity}`,
      active
        ? 'border-zinc-700/80 bg-zinc-900'
        : hovered
          ? 'border-zinc-800 bg-zinc-900/60'
          : 'border-transparent hover:bg-zinc-900/40',
    ]"
    @click="$emit('select')"
    @mouseenter="$emit('hover', true)"
    @mouseleave="$emit('hover', false)"
  >
    <header class="flex items-start gap-2.5">
      <span class="mt-[7px] size-1.5 shrink-0 rounded-full bg-(--sev)" />
      <div class="min-w-0 flex-1">
        <p class="truncate text-[13.5px] text-zinc-100" :class="whole ? 'text-zinc-300' : ''">
          <template v-if="whole">{{ quote }}</template>
          <template v-else>“{{ quote }}”</template>
        </p>
        <p class="mt-0.5 text-[12.5px] leading-snug text-zinc-400" :class="active ? '' : 'line-clamp-2'">
          {{ finding.message }}
        </p>
      </div>
      <span class="mt-0.5 shrink-0 font-mono text-[10.5px] text-zinc-600">L{{ finding.line }}</span>
    </header>

    <div v-if="active" class="mt-4 space-y-5 pl-4" @click.stop>
      <section v-if="finding.fix">
        <h4 class="mb-1.5 text-[10px] font-medium tracking-[0.12em] text-zinc-600 uppercase">Razor</h4>
        <p class="text-[13px] leading-relaxed text-zinc-200">{{ finding.fix }}</p>
      </section>

      <section v-if="finding.example">
        <h4 class="mb-1.5 text-[10px] font-medium tracking-[0.12em] text-zinc-600 uppercase">Example</h4>
        <ExampleDiff :example="finding.example" />
      </section>

      <section>
        <h4 class="mb-2 flex items-center justify-between text-[10px] font-medium tracking-[0.12em] text-zinc-600 uppercase">
          <span>Why it fired</span>
          <span class="flex items-center gap-2 font-mono tracking-normal normal-case">
            <span class="text-zinc-700">{{ finding.rule_id }}</span>
            <button
              class="rounded px-1.5 py-0.5 text-[11px] text-zinc-500 transition-colors hover:bg-zinc-800 hover:text-zinc-200"
              @click="$emit('inspect')"
            >
              Explain →
            </button>
          </span>
        </h4>
        <StructureView v-if="explanation && typeof explanation === 'object'" :explanation="explanation" />
        <p v-else-if="explanation === 'error'" class="text-[12px] text-zinc-500">Couldn’t parse this sentence.</p>
        <div v-else class="space-y-2">
          <div class="h-3 w-4/5 animate-pulse rounded bg-zinc-800/70" />
          <div class="h-3 w-3/5 animate-pulse rounded bg-zinc-800/70" />
        </div>
      </section>
    </div>
  </article>
</template>
