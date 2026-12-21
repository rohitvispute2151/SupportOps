<script setup lang="ts">
import { Ticket } from "lucide-vue-next";
import StatusPill from "@/components/cards/StatusPill.vue";
import type { TicketCardData } from "@/types/chat";

defineProps<{ card: TicketCardData }>();
</script>

<template>
  <div class="glass-elevated rounded-2xl p-4">
    <div class="flex items-start justify-between gap-3">
      <div class="flex items-center gap-2.5">
        <div class="flex h-9 w-9 items-center justify-center rounded-xl bg-fuchsia-500/15 text-fuchsia-300">
          <Ticket class="h-4 w-4" />
        </div>
        <div>
          <p class="font-mono text-xs text-[var(--text-muted)]">{{ card.ticketNumber }}</p>
          <p class="text-sm font-semibold text-[var(--text-primary)]">{{ card.subject }}</p>
        </div>
      </div>
      <div class="flex items-center gap-1.5">
        <StatusPill :status="card.priority" />
        <StatusPill :status="card.status" />
      </div>
    </div>
    <p class="mt-3 text-xs leading-relaxed text-[var(--text-secondary)]">{{ card.summary }}</p>
  </div>
</template>
