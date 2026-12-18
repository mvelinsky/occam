<script setup lang="ts">
import { computed, ref } from 'vue'
import type { Rule } from '../api'
import ExampleDiff from './ExampleDiff.vue'

const props = defineProps<{
  rules: Rule[]
  disabled: string[]
  counts: Map<string, number>
  parser: string | null
}>()
const emit = defineEmits<{ toggle: [id: string]; enableAll: [] }>()

const open = ref<string | null>(null)

const groups = computed(() => {
  const m = new Map<string, Rule[]>()
  for (const r of props.rules) {
    const k = r.source ?? 'rules'
    m.set(k, [...(m.get(k) ?? []), r])
  }
  return [...m.entries()]
})

const applies = (r: Rule) => !props.parser || r.parsers.includes(props.parser)
</script>

<template>
  <div class="space-y-6 px-3 pb-10">
    <div class="flex items-center justify-between px-1.5 text-[11.5px] text-zinc-500">
      <span>
        <span class="text-zinc-300">{{ rules.length - disabled.length }}</span> of {{ rules.length }} on
      </span>
      <button
        v-if="disabled.length"
        class="rounded px-1.5 py-0.5 text-zinc-400 transition-colors hover:bg-zinc-800 hover:text-zinc-200"
        @click="emit('enableAll')"
      >
        Enable all
      </button>
    </div>

    <section v-for="[source, list] in groups" :key="source">
      <h3 class="mb-1 px-1.5 font-mono text-[10.5px] text-zinc-600">{{ source }}</h3>
      <div
        v-for="r in list"
        :key="r.id"
        class="rounded-lg transition-colors"
        :class="[`sev-${r.severity}`, open === r.id ? 'bg-zinc-900' : 'hover:bg-zinc-900/40', applies(r) ? '' : 'opacity-40']"
      >
        <div class="flex items-center gap-2.5 px-1.5 py-1.5">
          <button
            role="switch"
            :aria-checked="!disabled.includes(r.id)"
            :title="disabled.includes(r.id) ? 'Enable rule' : 'Disable rule'"
            class="relative h-3.5 w-6 shrink-0 rounded-full transition-colors"
            :class="disabled.includes(r.id) ? 'bg-zinc-800' : 'bg-zinc-500'"
            @click="emit('toggle', r.id)"
          >
            <span
              class="absolute top-0.5 left-0.5 size-2.5 rounded-full bg-zinc-950 transition-transform"
              :class="disabled.includes(r.id) ? '' : 'translate-x-2.5'"
            />
          </button>
          <button class="flex min-w-0 flex-1 items-center gap-2 text-left" @click="open = open === r.id ? null : r.id">
            <span class="size-1.5 shrink-0 rounded-full bg-(--sev)" :class="disabled.includes(r.id) ? 'opacity-30' : ''" />
            <span
              class="truncate font-mono text-[12px]"
              :class="disabled.includes(r.id) ? 'text-zinc-600 line-through' : 'text-zinc-300'"
              >{{ r.id.replace(/^[a-z]+\./, '') }}</span
            >
            <span v-if="counts.get(r.id)" class="ml-auto font-mono text-[11px] text-(--sev)">{{ counts.get(r.id) }}</span>
          </button>
        </div>

        <div v-if="open === r.id" class="space-y-4 px-1.5 pt-1 pb-3.5 pl-[3.25rem]">
          <p class="text-[12.5px] leading-relaxed text-zinc-400">{{ r.message }}</p>
          <p v-if="r.fix" class="text-[12.5px] leading-relaxed text-zinc-200"><span class="text-good/80">→</span> {{ r.fix }}</p>
          <ExampleDiff v-for="(ex, k) in r.examples" :key="k" :example="ex" />
          <div class="space-y-1 font-mono text-[11px] text-zinc-500">
            <div v-if="r.after_rule_id" class="break-all">
              <span class="text-zinc-700">after</span> {{ r.after_rule_id }}
            </div>
            <div v-for="(c, k) in r.conditions" :key="k" class="break-all">
              <span class="text-zinc-700">{{ c.group }}</span> {{ c.kind === 'not_tree' ? 'not ' : '' }}{{ c.expr }}
            </div>
            <div v-if="r.min_consecutive && r.min_consecutive >= 2" class="text-zinc-700">
              min_consecutive {{ r.min_consecutive }}
            </div>
            <div v-if="r.level === 'slot'" class="text-zinc-700">level slot</div>
            <div class="text-zinc-700">scope {{ r.scope.join(', ') }}</div>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>
