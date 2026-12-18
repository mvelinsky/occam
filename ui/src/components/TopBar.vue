<script setup lang="ts">
import { SEVERITIES, type Mode, type Page, type Severity } from '../api'
import type { Status } from '../composables/useOccam'

defineProps<{
  detected: string | null
  extractor: string | null
  counts: Record<Severity, number>
  hidden: Severity[]
  status: Status
  model: string | null
  ms: number | null
  error: string | null
}>()
const page = defineModel<Page>('page', { required: true })
const mode = defineModel<Mode>('mode', { required: true })
const uiScope = defineModel<string>('uiScope', { required: true })
defineEmits<{ toggleSeverity: [s: Severity] }>()

const PAGES: { id: Page; label: string }[] = [
  { id: 'check', label: 'Check' },
  { id: 'explain', label: 'Explain' },
]
const MODES: { id: Mode; label: string }[] = [
  { id: 'auto', label: 'Auto' },
  { id: 'markdown', label: 'Markdown' },
  { id: 'typst', label: 'Typst' },
  { id: 'ui', label: 'UI' },
]
const SCOPES = ['text', 'title', 'subtitle', 'caption', 'kpi', 'label', 'button', 'hint']
const SHORT: Record<string, string> = { markdown: 'md', typst: 'typ', ui: 'ui' }
</script>

<template>
  <header class="flex h-12 shrink-0 items-center gap-4 border-b border-zinc-800/70 px-4">
    <div class="flex items-center gap-2 select-none">
      <svg viewBox="0 0 20 20" class="size-[18px]" aria-hidden="true">
        <rect width="20" height="20" rx="5" class="fill-zinc-100" />
        <path d="M6 14 14 6" class="stroke-zinc-950" stroke-width="2" stroke-linecap="round" />
      </svg>
      <span class="text-[14px] font-medium tracking-tight text-zinc-100">occam</span>
    </div>

    <nav class="flex items-center rounded-md border border-zinc-800/80 bg-zinc-900/60 p-0.5 text-[12px]">
      <button
        v-for="p in PAGES"
        :key="p.id"
        class="rounded-[5px] px-2.5 py-1 transition-colors"
        :class="page === p.id ? 'bg-zinc-800 text-zinc-100 shadow-sm' : 'text-zinc-500 hover:text-zinc-300'"
        @click="page = p.id"
      >
        {{ p.label }}
      </button>
    </nav>

    <template v-if="page === 'check'">
      <div class="h-4 w-px bg-zinc-800/80" />

      <nav class="flex items-center rounded-md bg-zinc-900/80 p-0.5 text-[12px]">
        <button
          v-for="m in MODES"
          :key="m.id"
          class="rounded-[5px] px-2.5 py-1 transition-colors"
          :class="mode === m.id ? 'bg-zinc-800 text-zinc-100 shadow-sm' : 'text-zinc-500 hover:text-zinc-300'"
          @click="mode = m.id"
        >
          {{ m.label }}<span v-if="m.id === 'auto' && mode === 'auto' && detected" class="ml-1 text-zinc-500">· {{ SHORT[detected] }}</span>
        </button>
      </nav>

      <label v-if="extractor === 'ui-lines'" class="flex items-center gap-1.5 text-[12px] text-zinc-500">
        unprefixed lines are
        <select
          v-model="uiScope"
          class="rounded-md border border-zinc-800 bg-zinc-900 px-1.5 py-0.5 font-mono text-[11.5px] text-zinc-300 outline-none focus:border-zinc-600"
        >
          <option v-for="s in SCOPES" :key="s" :value="s">{{ s }}</option>
        </select>
      </label>
    </template>

    <div class="ml-auto flex items-center gap-4">
      <div v-if="page === 'check'" class="flex items-center gap-1">
        <button
          v-for="s in SEVERITIES"
          :key="s"
          :class="[`sev-${s}`, hidden.includes(s) ? 'opacity-35' : '', counts[s] ? '' : 'opacity-40']"
          :title="`${hidden.includes(s) ? 'Show' : 'Hide'} ${s}s`"
          class="flex items-center gap-1.5 rounded-md px-2 py-1 font-mono text-[12px] tabular-nums transition hover:bg-zinc-900"
          @click="$emit('toggleSeverity', s)"
        >
          <span class="size-1.5 rounded-full bg-(--sev)" :class="hidden.includes(s) ? 'bg-transparent ring-1 ring-(--sev)' : ''" />
          <span :class="hidden.includes(s) ? 'text-zinc-500 line-through' : 'text-zinc-300'">{{ counts[s] }}</span>
        </button>
      </div>

      <div class="flex items-center gap-2 font-mono text-[11px] text-zinc-500" :title="error ?? undefined">
        <span
          class="size-1.5 rounded-full"
          :class="{
            'bg-emerald-400/80': status === 'idle',
            'animate-pulse bg-zinc-400': status === 'checking' || status === 'connecting',
            'bg-error': status === 'offline' || status === 'error',
          }"
        />
        <template v-if="status === 'offline'">engine offline</template>
        <template v-else-if="status === 'error'">error</template>
        <template v-else-if="model">
          {{ model }}<span v-if="ms !== null" class="text-zinc-600"> · {{ Math.round(ms) }} ms</span>
        </template>
        <template v-else>connecting</template>
      </div>
    </div>
  </header>
</template>
