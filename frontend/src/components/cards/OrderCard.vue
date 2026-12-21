<script setup lang="ts">
import { Package } from "lucide-vue-next";
import StatusPill from "@/components/cards/StatusPill.vue";
import type { OrderCardData } from "@/types/chat";

defineProps<{ card: OrderCardData }>();
</script>

<template>
  <div class="glass-elevated rounded-2xl p-4 transition duration-200 hover:border-cyan-400/30">
    <div class="flex items-start justify-between gap-3">
      <div class="flex items-center gap-2.5">
        <div class="flex h-9 w-9 items-center justify-center rounded-xl bg-cyan-500/15 text-cyan-300">
          <Package class="h-4 w-4" />
        </div>
        <div>
          <p class="font-mono text-xs text-[var(--text-muted)]">ORDER</p>
          <p class="font-mono text-sm font-semibold text-[var(--text-primary)]">
            {{ card.orderNumber }}
          </p>
        </div>
      </div>
      <StatusPill :status="card.status" />
    </div>

    <p class="mt-3 text-sm text-[var(--text-secondary)]">{{ card.itemsSummary }}</p>

    <div class="mt-3 flex items-center justify-between border-t border-white/10 pt-3 text-xs">
      <span class="text-[var(--text-muted)]">
        Placed {{ new Date(card.placedAt).toLocaleDateString() }}
      </span>
      <span class="font-mono text-sm font-semibold text-[var(--text-primary)]">
        {{ card.currency }} {{ card.total }}
      </span>
    </div>
  </div>
</template>
