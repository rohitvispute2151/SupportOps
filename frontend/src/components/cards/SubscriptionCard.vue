<script setup lang="ts">
import { Tv } from "lucide-vue-next";
import StatusPill from "@/components/cards/StatusPill.vue";
import type { SubscriptionCardData } from "@/types/chat";

defineProps<{ card: SubscriptionCardData }>();
</script>

<template>
  <div class="glass-elevated rounded-2xl p-4">
    <div class="flex items-start justify-between gap-3">
      <div class="flex items-center gap-2.5">
        <div class="flex h-9 w-9 items-center justify-center rounded-xl bg-violet-500/15 text-violet-300">
          <Tv class="h-4 w-4" />
        </div>
        <div>
          <p class="font-mono text-xs text-[var(--text-muted)]">SUBSCRIPTION</p>
          <p class="text-sm font-semibold text-[var(--text-primary)]">{{ card.planName }}</p>
        </div>
      </div>
      <StatusPill :status="card.status" />
    </div>

    <div class="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-white/10 pt-3 text-xs">
      <span class="font-mono text-sm font-semibold text-[var(--text-primary)]">
        {{ card.currency }} {{ card.priceAmount }} / {{ card.billingInterval }}
      </span>
      <span class="text-[var(--text-muted)]">
        Renews {{ new Date(card.currentPeriodEnd).toLocaleDateString() }}
      </span>
    </div>
  </div>
</template>
