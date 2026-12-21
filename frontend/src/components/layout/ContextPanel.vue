<script setup lang="ts">
import { Activity, X } from "lucide-vue-next";
import EntityCardRenderer from "@/components/cards/EntityCardRenderer.vue";
import type { CardPayload } from "@/types/chat";

defineProps<{
  card: CardPayload | null;
  mobile?: boolean;
}>();

const emit = defineEmits<{
  close: [];
}>();
</script>

<template>
  <aside class="glass-panel flex h-full w-80 flex-col rounded-2xl p-4">
    <div class="flex items-center justify-between border-b border-white/10 pb-3">
      <div class="flex items-center gap-2">
        <Activity class="h-4 w-4 text-cyan-300" />
        <h3 class="text-xs font-semibold uppercase tracking-wider text-[var(--text-secondary)]">
          Live Context
        </h3>
      </div>
      <button
        v-if="mobile"
        type="button"
        class="inline-flex min-h-[44px] min-w-[44px] items-center justify-center rounded-xl text-[var(--text-muted)] hover:text-[var(--text-primary)]"
        aria-label="Close context panel"
        @click="emit('close')"
      >
        <X class="h-4 w-4" />
      </button>
    </div>

    <div class="mt-4 flex-1 overflow-y-auto">
      <EntityCardRenderer v-if="card" :card="card" />
      <div
        v-else
        class="rounded-2xl border border-dashed border-white/15 p-5 text-center text-xs text-[var(--text-muted)]"
      >
        When the agent inspects your order, subscription, or payment, the live record card
        appears here.
      </div>
    </div>
  </aside>
</template>
