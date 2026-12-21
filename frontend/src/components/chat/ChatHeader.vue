<script setup lang="ts">
import { Headphones, Menu, PanelRight } from "lucide-vue-next";

defineProps<{
  isStreaming: boolean;
}>();

const emit = defineEmits<{
  toggleSidebar: [];
  toggleContext: [];
  talkToHuman: [];
}>();
</script>

<template>
  <header class="flex items-center justify-between gap-3 border-b border-[var(--border-subtle)] px-4 py-3">
    <div class="flex items-center gap-3">
      <button
        type="button"
        class="inline-flex min-h-[44px] min-w-[44px] items-center justify-center rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-subtle)] text-[var(--text-secondary)] lg:hidden"
        aria-label="Open conversations menu"
        @click="emit('toggleSidebar')"
      >
        <Menu class="h-5 w-5" />
      </button>

      <div class="flex items-center gap-2.5">
        <span
          class="h-2.5 w-2.5 rounded-full"
          :class="isStreaming ? 'bg-cyan-400 animate-pulse-glow' : 'bg-emerald-500'"
        />
        <div>
          <h2 class="text-sm font-semibold text-[var(--text-primary)]">SupportOps Agent</h2>
          <p class="font-mono text-[11px] text-[var(--text-muted)]">
            {{ isStreaming ? "Investigating live records..." : "Ready · Evidence-backed AI" }}
          </p>
        </div>
      </div>
    </div>

    <div class="flex items-center gap-2">
      <button
        type="button"
        :disabled="isStreaming"
        class="inline-flex min-h-[44px] items-center gap-2 rounded-xl border px-3.5 py-2 text-xs font-semibold transition hover:brightness-110 disabled:opacity-50"
        style="
          border-color: var(--chip-fuchsia-border);
          background-color: var(--chip-fuchsia-bg);
          color: var(--chip-fuchsia-text);
        "
        @click="emit('talkToHuman')"
      >
        <Headphones class="h-4 w-4" />
        <span>Talk to a human</span>
      </button>

      <button
        type="button"
        class="inline-flex min-h-[44px] min-w-[44px] items-center justify-center rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-subtle)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
        aria-label="Toggle context panel"
        @click="emit('toggleContext')"
      >
        <PanelRight class="h-4 w-4" />
      </button>
    </div>
  </header>
</template>
