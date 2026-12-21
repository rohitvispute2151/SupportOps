<script setup lang="ts">
import { computed } from "vue";

const props = defineProps<{
  status: string;
}>();

const toneStyle = computed(() => {
  const s = props.status.toLowerCase();
  if (["active", "paid", "fulfilled", "succeeded", "resolved"].includes(s)) {
    return {
      backgroundColor: "var(--chip-emerald-bg)",
      borderColor: "var(--chip-emerald-border)",
      color: "var(--chip-emerald-text)",
    };
  }
  if (["pending", "trialing", "in_progress", "open", "paused", "draft"].includes(s)) {
    return {
      backgroundColor: "var(--chip-amber-bg)",
      borderColor: "var(--chip-amber-border)",
      color: "var(--chip-amber-text)",
    };
  }
  if (["failed", "past_due", "canceled", "cancelled", "uncollectible", "urgent", "high"].includes(s)) {
    return {
      backgroundColor: "var(--chip-rose-bg)",
      borderColor: "var(--chip-rose-border)",
      color: "var(--chip-rose-text)",
    };
  }
  return {
    backgroundColor: "var(--chip-cyan-bg)",
    borderColor: "var(--chip-cyan-border)",
    color: "var(--chip-cyan-text)",
  };
});
</script>

<template>
  <span
    class="inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 font-mono text-[11px] font-medium uppercase tracking-wider"
    :style="toneStyle"
  >
    <span class="h-1.5 w-1.5 rounded-full bg-current" />
    {{ status.replace(/_/g, " ") }}
  </span>
</template>
