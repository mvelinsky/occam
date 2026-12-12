<script setup lang="ts">
import { computed } from 'vue'
import type { Example } from '../api'

const props = defineProps<{ example: Example }>()

const badParts = computed(() => {
  const { bad, matched_text } = props.example
  const needle = matched_text?.split(' … ')[0]
  if (!needle || needle === bad) return null
  const at = bad.toLowerCase().indexOf(needle.toLowerCase())
  if (at < 0) return null
  return [bad.slice(0, at), bad.slice(at, at + needle.length), bad.slice(at + needle.length)]
})
</script>

<template>
  <div class="space-y-1 text-[13px] leading-relaxed">
    <div v-if="example.paired_title" class="flex gap-2.5 text-zinc-500">
      <span class="w-3 shrink-0 text-center font-mono">#</span>
      <span>{{ example.paired_title }}</span>
    </div>
    <div class="flex gap-2.5">
      <span class="w-3 shrink-0 text-center font-mono text-error/70">−</span>
      <span class="text-zinc-400">
        <template v-if="badParts">{{ badParts[0] }}<span class="mark hot">{{ badParts[1] }}</span>{{ badParts[2] }}</template>
        <span v-else class="decoration-error/40 line-through decoration-1">{{ example.bad }}</span>
      </span>
    </div>
    <div class="flex gap-2.5">
      <span class="w-3 shrink-0 text-center font-mono text-good/70">+</span>
      <span class="whitespace-pre-line text-zinc-200">{{ example.good }}</span>
    </div>
  </div>
</template>
