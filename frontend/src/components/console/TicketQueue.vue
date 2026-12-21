<script setup lang="ts">
import StatusPill from "@/components/cards/StatusPill.vue";
import type { TicketFilters, TicketQueueItem } from "@/types/ticket";

defineProps<{
  tickets: TicketQueueItem[];
  selectedId: string | null;
  filters: TicketFilters;
  isLoading: boolean;
}>();

const emit = defineEmits<{
  select: [id: string];
  filterChange: [];
}>();
</script>

<template>
  <aside class="glass-panel flex h-full w-full flex-col rounded-2xl p-3 lg:w-80">
    <div class="border-b border-white/10 pb-3">
      <h2 class="text-sm font-semibold text-[var(--text-primary)]">Ticket Queue</h2>
      <div class="mt-2.5 grid grid-cols-3 gap-1.5">
        <select
          v-model="filters.status"
          aria-label="Filter by status"
          class="min-h-[38px] rounded-lg border border-white/15 bg-black/30 px-2 text-[11px] text-[var(--text-secondary)]"
          @change="emit('filterChange')"
        >
          <option value="all">All status</option>
          <option value="open">Open</option>
          <option value="in_progress">In progress</option>
          <option value="resolved">Resolved</option>
        </select>
        <select
          v-model="filters.priority"
          aria-label="Filter by priority"
          class="min-h-[38px] rounded-lg border border-white/15 bg-black/30 px-2 text-[11px] text-[var(--text-secondary)]"
          @change="emit('filterChange')"
        >
          <option value="all">All priority</option>
          <option value="urgent">Urgent</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
          <option value="low">Low</option>
        </select>
        <select
          v-model="filters.category"
          aria-label="Filter by category"
          class="min-h-[38px] rounded-lg border border-white/15 bg-black/30 px-2 text-[11px] text-[var(--text-secondary)]"
          @change="emit('filterChange')"
        >
          <option value="all">All cats</option>
          <option value="billing">Billing</option>
          <option value="playback">Playback</option>
          <option value="refund">Refund</option>
        </select>
      </div>
    </div>

    <div v-if="isLoading" class="mt-3 space-y-2.5">
      <div class="skeleton-shimmer h-20 rounded-xl" />
      <div class="skeleton-shimmer h-20 rounded-xl" />
    </div>

    <div v-else class="mt-3 flex-1 space-y-2 overflow-y-auto pr-1">
      <button
        v-for="t in tickets"
        :key="t.id"
        type="button"
        class="w-full rounded-xl border p-3 text-left transition"
        :class="
          t.id === selectedId
            ? 'border-cyan-400/40 bg-white/[0.08]'
            : 'border-white/10 bg-white/[0.02] hover:bg-white/[0.05]'
        "
        @click="emit('select', t.id)"
      >
        <div class="flex items-center justify-between gap-2">
          <span class="font-mono text-[11px] text-cyan-300">{{ t.ticketNumber }}</span>
          <StatusPill :status="t.priority" />
        </div>
        <p class="mt-1.5 line-clamp-2 text-xs font-semibold text-[var(--text-primary)]">
          {{ t.subject }}
        </p>
        <div class="mt-2 flex items-center justify-between text-[11px] text-[var(--text-muted)]">
          <span>{{ t.customerName }}</span>
          <span>{{ t.status.replace("_", " ") }}</span>
        </div>
      </button>

      <p v-if="tickets.length === 0" class="py-8 text-center text-xs text-[var(--text-muted)]">
        No tickets match the selected filters.
      </p>
    </div>
  </aside>
</template>
