<script setup lang="ts">
import { BookOpen } from "lucide-vue-next";
import type { SourceItem } from "@/types/chat";

defineProps<{ items: SourceItem[] }>();
</script>

<template>
  <div class="flex flex-wrap items-center gap-2" aria-label="Knowledge base sources">
    <span class="inline-flex items-center gap-1 text-[11px] font-medium uppercase tracking-wider text-[var(--text-muted)]">
      <BookOpen class="h-3 w-3" />
      Sources
    </span>
    <span
      v-for="src in items"
      :key="src.id"
      class="inline-flex items-center gap-1.5 rounded-full border border-violet-400/25 bg-violet-500/10 px-2.5 py-1 text-xs text-violet-200"
    >
      <span>{{ src.title }}</span>
      <span class="font-mono text-[10px] text-violet-300/80">{{ src.category }}</span>
      <span v-if="src.score !== undefined" class="font-mono text-[10px] text-cyan-300">
        {{ Math.round(src.score * 100) }}%
      </span>
    </span>
  </div>
</template>
