<script setup lang="ts">
import { Check, ShieldAlert, X } from "lucide-vue-next";
import { ref } from "vue";
import type { ConfirmationPart } from "@/types/chat";

const props = defineProps<{
  part: ConfirmationPart;
}>();

const emit = defineEmits<{
  resolve: [confirmationId: string, approved: boolean];
}>();

const isSubmitting = ref(false);

async function handleDecision(approved: boolean) {
  if (isSubmitting.value || props.part.status !== "pending") return;
  isSubmitting.value = true;
  emit("resolve", props.part.confirmationId, approved);
}
</script>

<template>
  <div
    class="rounded-2xl border p-4 transition"
    :class="
      part.status === 'pending'
        ? 'border-amber-400/40 bg-amber-500/10'
        : part.status === 'approved'
          ? 'border-emerald-400/35 bg-emerald-500/10'
          : 'border-white/15 bg-white/[0.04]'
    "
    role="region"
    aria-label="Action confirmation"
  >
    <div class="flex items-start gap-3">
      <ShieldAlert class="mt-0.5 h-5 w-5 shrink-0 text-amber-300" />
      <div class="flex-1">
        <p class="text-sm font-semibold text-[var(--text-primary)]">{{ part.prompt }}</p>
        <p v-if="part.resultMessage" class="mt-1 text-xs text-[var(--text-secondary)]">
          {{ part.resultMessage }}
        </p>

        <div v-if="part.status === 'pending'" class="mt-3 flex flex-wrap gap-2">
          <button
            type="button"
            :disabled="isSubmitting"
            class="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-cyan-400 px-4 py-2 text-xs font-semibold text-slate-950 transition hover:bg-cyan-300 disabled:opacity-50"
            @click="handleDecision(true)"
          >
            <Check class="h-3.5 w-3.5" />
            <span>{{ part.actionLabel }}</span>
          </button>
          <button
            type="button"
            :disabled="isSubmitting"
            class="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl border border-white/15 bg-white/[0.05] px-4 py-2 text-xs font-medium text-[var(--text-secondary)] transition hover:bg-white/[0.1] disabled:opacity-50"
            @click="handleDecision(false)"
          >
            <X class="h-3.5 w-3.5" />
            <span>Cancel</span>
          </button>
        </div>

        <p
          v-else
          class="mt-2 font-mono text-[11px] uppercase tracking-wider"
          :class="part.status === 'approved' ? 'text-emerald-300' : 'text-[var(--text-muted)]'"
        >
          Status: {{ part.status }}
        </p>
      </div>
    </div>
  </div>
</template>
