<script setup lang="ts">
import type { Finding } from '../api'
import type { CardPlacement } from '../composables/useMarkHover'

defineProps<{ card: CardPlacement | null; findings: Finding[] }>()
</script>

<template>
  <Transition
    enter-from-class="opacity-0 translate-y-0.5"
    enter-active-class="transition duration-150 ease-out"
    leave-to-class="opacity-0"
    leave-active-class="transition duration-75"
  >
    <div
      v-if="card && findings[card.idx]"
      class="pointer-events-none absolute z-20 w-[340px]"
      :style="{ left: card.x + 'px', top: card.y + 'px', transform: card.below ? 'translateY(10px)' : 'translateY(calc(-100% - 8px))' }"
    >
      <div
        class="rounded-lg border border-zinc-800 bg-zinc-900/95 px-3 py-2.5 shadow-2xl shadow-black/60 backdrop-blur"
        :class="`sev-${findings[card.idx].severity}`"
      >
        <div class="flex items-center gap-2 font-mono text-[11px] text-zinc-500">
          <span class="size-1.5 rounded-full bg-(--sev)" />
          {{ findings[card.idx].rule_id }}
        </div>
        <p class="mt-1 text-[13px] leading-snug text-zinc-200">{{ findings[card.idx].message }}</p>
        <p v-if="findings[card.idx].fix" class="mt-1.5 text-[12px] leading-snug text-zinc-400">
          <span class="text-good/80">→</span> {{ findings[card.idx].fix }}
        </p>
      </div>
    </div>
  </Transition>
</template>
