<script setup lang="ts">
import { Activity, X } from "lucide-vue-next";
import EntityCardRenderer from "@/components/cards/EntityCardRenderer.vue";
import StatusIndicator from "@/components/chat/parts/StatusIndicator.vue";
import ToolCallTimeline from "@/components/chat/parts/ToolCallTimeline.vue";
import type { CardPayload, ToolCallStep } from "@/types/chat";

defineProps<{
  card: CardPayload | null;
  steps?: ToolCallStep[];
  statusText?: string | null;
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

    <div class="mt-4 flex-1 space-y-4 overflow-y-auto">
      <StatusIndicator v-if="statusText" :text="statusText" class="w-full" />

      <ToolCallTimeline
        v-if="steps && steps.length > 0"
        :steps="steps"
        default-expanded
        title="Progress"
      />

      <EntityCardRenderer v-if="card" :card="card" />

      <div
        v-if="!card && (!steps || steps.length === 0) && !statusText"
        class="rounded-2xl border border-dashed border-white/15 p-5 text-center text-xs text-[var(--text-muted)]"
      >
        When the agent investigates your issue or inspects your order, subscription, or payment,
        live agent steps and record cards appear here.
      </div>
    </div>
  </aside>
</template>
