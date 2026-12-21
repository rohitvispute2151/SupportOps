<script setup lang="ts">
import { FileText } from "lucide-vue-next";
import StatusPill from "@/components/cards/StatusPill.vue";
import type { InvoiceCardData } from "@/types/chat";

defineProps<{ card: InvoiceCardData }>();
</script>

<template>
  <div class="glass-elevated rounded-2xl p-4">
    <div class="flex items-start justify-between gap-3">
      <div class="flex items-center gap-2.5">
        <div class="flex h-9 w-9 items-center justify-center rounded-xl bg-violet-500/15 text-violet-300">
          <FileText class="h-4 w-4" />
        </div>
        <div>
          <p class="font-mono text-xs text-[var(--text-muted)]">INVOICE</p>
          <p class="font-mono text-sm font-semibold text-[var(--text-primary)]">
            {{ card.invoiceNumber }}
          </p>
        </div>
      </div>
      <StatusPill :status="card.status" />
    </div>

    <div class="mt-3 grid grid-cols-2 gap-3 border-t border-white/10 pt-3 text-xs">
      <div>
        <p class="text-[var(--text-muted)]">Amount due</p>
        <p class="font-mono text-sm font-semibold text-[var(--text-primary)]">
          {{ card.currency }} {{ card.amountDue }}
        </p>
      </div>
      <div>
        <p class="text-[var(--text-muted)]">Due date</p>
        <p class="font-mono text-sm text-[var(--text-secondary)]">
          {{ new Date(card.dueDate).toLocaleDateString() }}
        </p>
      </div>
    </div>
  </div>
</template>
