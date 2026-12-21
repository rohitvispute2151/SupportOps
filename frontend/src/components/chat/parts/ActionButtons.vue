<script setup lang="ts">
import { ArrowUpRight, MessageSquarePlus } from "lucide-vue-next";
import type { ActionItem } from "@/types/chat";

defineProps<{
  items: ActionItem[];
  disabled?: boolean;
}>();

const emit = defineEmits<{
  trigger: [prompt: string];
}>();
</script>

<template>
  <div class="flex flex-wrap gap-2">
    <button
      v-for="item in items"
      :key="item.id"
      type="button"
      :disabled="disabled"
      class="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl border px-3.5 py-2 text-xs font-medium transition duration-150 disabled:cursor-not-allowed disabled:opacity-50"
      :class="
        item.kind === 'action'
          ? 'border-cyan-400/35 bg-cyan-500/12 text-cyan-200 hover:bg-cyan-500/20'
          : 'border-white/15 bg-white/[0.04] text-[var(--text-secondary)] hover:border-white/25 hover:text-[var(--text-primary)]'
      "
      @click="emit('trigger', item.prompt)"
    >
      <ArrowUpRight v-if="item.kind === 'action'" class="h-3.5 w-3.5" />
      <MessageSquarePlus v-else class="h-3.5 w-3.5" />
      <span>{{ item.label }}</span>
    </button>
  </div>
</template>
