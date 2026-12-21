<script setup lang="ts">
import { BookOpen, ChevronDown, ChevronRight } from "lucide-vue-next";
import { ref } from "vue";
import type { SourceItem } from "@/types/chat";

defineProps<{ items: SourceItem[] }>();

const isOpen = ref(false);
</script>

<template>
  <div
    v-if="items.length > 0"
    class="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-subtle)]"
  >
    <button
      type="button"
      class="flex min-h-[40px] w-full items-center justify-between gap-2 px-3 py-2 text-left text-xs font-medium text-[var(--text-secondary)] transition hover:text-[var(--text-primary)]"
      :aria-expanded="isOpen"
      @click="isOpen = !isOpen"
    >
      <span class="inline-flex items-center gap-2">
        <BookOpen class="h-3.5 w-3.5" style="color: var(--accent-violet)" />
        <span>Sources ({{ items.length }})</span>
      </span>
      <ChevronDown v-if="isOpen" class="h-4 w-4 text-[var(--text-muted)]" />
      <ChevronRight v-else class="h-4 w-4 text-[var(--text-muted)]" />
    </button>

    <div
      v-if="isOpen"
      class="flex flex-wrap gap-2 border-t border-[var(--border-subtle)] px-3 py-2.5"
      aria-label="Knowledge base sources"
    >
      <span
        v-for="src in items"
        :key="src.id"
        class="inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs"
        style="
          border-color: var(--chip-violet-border);
          background-color: var(--chip-violet-bg);
          color: var(--chip-violet-text);
        "
      >
        <span>{{ src.title }}</span>
        <span class="font-mono text-[10px] opacity-80">{{ src.category }}</span>
        <span
          v-if="src.score !== undefined"
          class="font-mono text-[10px]"
          style="color: var(--chip-cyan-text)"
        >
          {{ Math.round(src.score * 100) }}%
        </span>
      </span>
    </div>
  </div>
</template>
