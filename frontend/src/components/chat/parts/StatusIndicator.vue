<script setup lang="ts">
import { Sparkles } from "lucide-vue-next";

defineProps<{ text: string }>();
</script>

<template>
  <div
    class="inline-flex items-center gap-2.5 rounded-xl border border-cyan-400/25 bg-cyan-500/10 px-3 py-1.5 text-xs text-cyan-200"
    role="status"
    aria-live="polite"
  >
    <span class="h-2 w-2 rounded-full bg-cyan-400 animate-pulse-glow" />
    <Sparkles class="h-3.5 w-3.5 text-cyan-300" />
    <span>{{ text }}</span>
  </div>
</template>
