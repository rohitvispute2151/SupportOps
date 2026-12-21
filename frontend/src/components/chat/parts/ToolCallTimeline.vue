<script setup lang="ts">
import { CheckCircle2, ChevronDown, ChevronRight, Cpu, XCircle } from "lucide-vue-next";
import { ref } from "vue";
import type { ToolCallStep } from "@/types/chat";

const props = defineProps<{
  steps: ToolCallStep[];
  defaultExpanded?: boolean;
  title?: string;
}>();

const isExpanded = ref(Boolean(props.defaultExpanded));
</script>

<template>
  <div class="rounded-xl border border-white/10 bg-black/20">
    <button
      type="button"
      class="flex min-h-[44px] w-full items-center justify-between gap-2 px-3 py-2 text-left text-xs font-medium text-[var(--text-secondary)] transition hover:text-[var(--text-primary)]"
      :aria-expanded="isExpanded"
      @click="isExpanded = !isExpanded"
    >
      <span class="inline-flex items-center gap-2">
        <Cpu class="h-3.5 w-3.5 text-violet-400" />
        <span>{{ title ? `${title} (${steps.length})` : `How I figured this out (${steps.length} steps)` }}</span>
      </span>
      <ChevronDown v-if="isExpanded" class="h-4 w-4 text-[var(--text-muted)]" />
      <ChevronRight v-else class="h-4 w-4 text-[var(--text-muted)]" />
    </button>

    <ol
      v-if="isExpanded"
      class="space-y-2 border-t border-white/10 px-3 py-2.5 text-xs"
    >
      <li
        v-for="step in steps"
        :key="step.id"
        class="flex items-start justify-between gap-3 rounded-lg bg-white/[0.03] px-2.5 py-2"
      >
        <div class="flex items-start gap-2">
          <CheckCircle2
            v-if="step.success"
            class="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-400"
          />
          <XCircle v-else class="mt-0.5 h-3.5 w-3.5 shrink-0 text-rose-400" />
          <div>
            <p class="text-xs font-medium text-cyan-300">{{ step.toolName }}</p>
            <p class="text-[var(--text-secondary)]">{{ step.summary }}</p>
          </div>
        </div>
        <span class="shrink-0 font-mono text-[11px] text-[var(--text-muted)]">
          {{ step.durationMs }}ms
        </span>
      </li>
    </ol>
  </div>
</template>
