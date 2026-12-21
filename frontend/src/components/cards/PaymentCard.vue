<script setup lang="ts">
import { AlertTriangle, CreditCard } from "lucide-vue-next";
import StatusPill from "@/components/cards/StatusPill.vue";
import type { PaymentCardData } from "@/types/chat";

defineProps<{ card: PaymentCardData }>();
</script>

<template>
  <div class="glass-elevated rounded-2xl p-4">
    <div class="flex items-start justify-between gap-3">
      <div class="flex items-center gap-2.5">
        <div class="flex h-9 w-9 items-center justify-center rounded-xl bg-cyan-500/15 text-cyan-300">
          <CreditCard class="h-4 w-4" />
        </div>
        <div>
          <p class="font-mono text-xs text-[var(--text-muted)]">PAYMENT · {{ card.provider }}</p>
          <p class="text-sm font-semibold text-[var(--text-primary)]">{{ card.maskedMethod }}</p>
        </div>
      </div>
      <StatusPill :status="card.status" />
    </div>

    <div
      v-if="card.failureCode || card.failureMessage"
      class="mt-3 flex items-start gap-2 rounded-xl border border-rose-400/30 bg-rose-500/10 p-2.5 text-xs text-rose-200"
    >
      <AlertTriangle class="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
      <div>
        <span v-if="card.failureCode" class="font-mono font-semibold">{{ card.failureCode }}: </span>
        <span>{{ card.failureMessage }}</span>
      </div>
    </div>

    <div class="mt-3 flex items-center justify-between border-t border-white/10 pt-3 text-xs">
      <span class="text-[var(--text-muted)]">
        {{ new Date(card.attemptedAt).toLocaleString() }}
      </span>
      <span class="font-mono text-sm font-semibold text-[var(--text-primary)]">
        {{ card.currency }} {{ card.amount }}
      </span>
    </div>
  </div>
</template>
