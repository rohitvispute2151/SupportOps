<script setup lang="ts">
import { ArrowLeft, Ticket } from "lucide-vue-next";
import { onMounted, ref } from "vue";
import { RouterLink } from "vue-router";
import { apiClient } from "@/api";
import StatusPill from "@/components/cards/StatusPill.vue";
import type { CustomerTicketDetail, CustomerTicketSummary, TicketStatus } from "@/types/ticket";

const statusTabs: Array<{ key: TicketStatus | "all"; label: string }> = [
  { key: "all", label: "All" },
  { key: "open", label: "Open" },
  { key: "pending", label: "Pending" },
  { key: "in_progress", label: "In Progress" },
  { key: "resolved", label: "Resolved" },
  { key: "closed", label: "Closed" },
];

const selectedStatus = ref<TicketStatus | "all">("all");
const tickets = ref<CustomerTicketSummary[]>([]);
const total = ref(0);
const hasMore = ref(false);
const selectedDetail = ref<CustomerTicketDetail | null>(null);
const isLoading = ref(false);
const isLoadingDetail = ref(false);
const error = ref<string | null>(null);

async function loadTickets(reset = true) {
  isLoading.value = true;
  error.value = null;
  try {
    const offset = reset ? 0 : tickets.value.length;
    const res = await apiClient.listMyTickets(selectedStatus.value, 15, offset);
    tickets.value = reset ? res.items : [...tickets.value, ...res.items];
    total.value = res.total;
    hasMore.value = res.hasMore;
    if (reset && res.items[0]) {
      await selectTicket(res.items[0].id);
    } else if (reset) {
      selectedDetail.value = null;
    }
  } catch (err) {
    error.value = err instanceof Error ? err.message : "Failed to load tickets.";
  } finally {
    isLoading.value = false;
  }
}

async function selectTicket(id: string) {
  isLoadingDetail.value = true;
  try {
    selectedDetail.value = await apiClient.getMyTicket(id);
  } catch (err) {
    error.value = err instanceof Error ? err.message : "Failed to load ticket details.";
  } finally {
    isLoadingDetail.value = false;
  }
}

async function changeStatus(status: TicketStatus | "all") {
  selectedStatus.value = status;
  await loadTickets(true);
}

onMounted(() => {
  void loadTickets(true);
});
</script>

<template>
  <div class="relative z-10 flex h-full flex-col gap-3 p-3 sm:p-4">
    <header class="glass-panel flex flex-wrap items-center justify-between gap-3 rounded-2xl px-4 py-2.5">
      <div class="flex items-center gap-3">
        <RouterLink
          to="/"
          class="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-subtle)] px-3 text-xs font-medium text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
        >
          <ArrowLeft class="h-4 w-4" />
          <span>Back to Chat</span>
        </RouterLink>
        <div class="flex items-center gap-2">
          <Ticket class="h-4 w-4" style="color: var(--accent-cyan)" />
          <h1 class="text-sm font-bold text-[var(--text-primary)]">My Tickets</h1>
        </div>
      </div>

      <span class="font-mono text-xs text-[var(--text-muted)]">
        {{ tickets.length }} of {{ total }} tickets
      </span>
    </header>

    <div class="flex flex-wrap gap-2" role="tablist" aria-label="Filter tickets by status">
      <button
        v-for="tab in statusTabs"
        :key="tab.key"
        type="button"
        role="tab"
        :aria-selected="selectedStatus === tab.key"
        class="min-h-[40px] rounded-xl border px-3.5 py-1.5 text-xs font-medium transition"
        :style="
          selectedStatus === tab.key
            ? {
                borderColor: 'var(--chip-cyan-border)',
                backgroundColor: 'var(--chip-cyan-bg)',
                color: 'var(--chip-cyan-text)',
              }
            : {
                borderColor: 'var(--border-subtle)',
                backgroundColor: 'var(--surface-subtle)',
                color: 'var(--text-secondary)',
              }
        "
        @click="changeStatus(tab.key)"
      >
        {{ tab.label }}
      </button>
    </div>

    <div
      v-if="error"
      class="rounded-xl border px-4 py-2.5 text-xs"
      style="
        border-color: var(--chip-rose-border);
        background-color: var(--chip-rose-bg);
        color: var(--chip-rose-text);
      "
      role="alert"
    >
      {{ error }}
    </div>

    <div class="flex min-h-0 flex-1 flex-col gap-3 lg:flex-row">
      <aside class="glass-panel flex w-full flex-col rounded-2xl p-3 lg:w-96">
        <div v-if="isLoading && tickets.length === 0" class="space-y-2">
          <div class="skeleton-shimmer h-20 rounded-xl" />
          <div class="skeleton-shimmer h-20 rounded-xl" />
        </div>

        <div v-else class="flex-1 space-y-2 overflow-y-auto pr-1">
          <button
            v-for="t in tickets"
            :key="t.id"
            type="button"
            class="w-full rounded-xl border p-3.5 text-left transition"
            :style="
              selectedDetail?.id === t.id
                ? {
                    borderColor: 'var(--chip-cyan-border)',
                    backgroundColor: 'var(--surface-subtle)',
                  }
                : { borderColor: 'var(--border-subtle)' }
            "
            @click="selectTicket(t.id)"
          >
            <div class="flex items-center justify-between gap-2">
              <span class="font-mono text-[11px]" style="color: var(--chip-cyan-text)">
                {{ t.ticketNumber }}
              </span>
              <StatusPill :status="t.status" />
            </div>
            <p class="mt-1.5 text-xs font-semibold text-[var(--text-primary)]">{{ t.subject }}</p>
            <div class="mt-2 flex items-center justify-between text-[11px] text-[var(--text-muted)]">
              <span>{{ t.category || "general" }}</span>
              <span>{{ new Date(t.createdAt).toLocaleDateString() }}</span>
            </div>
          </button>

          <p
            v-if="tickets.length === 0 && !isLoading"
            class="py-10 text-center text-xs text-[var(--text-muted)]"
          >
            No tickets found for this status.
          </p>

          <button
            v-if="hasMore"
            type="button"
            :disabled="isLoading"
            class="mt-2 min-h-[40px] w-full rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-subtle)] px-3 py-1.5 text-xs font-medium text-[var(--text-secondary)]"
            @click="loadTickets(false)"
          >
            {{ isLoading ? "Loading..." : "Load more tickets" }}
          </button>
        </div>
      </aside>

      <section class="glass-panel flex min-w-0 flex-1 flex-col overflow-hidden rounded-2xl p-5">
        <div v-if="isLoadingDetail" class="space-y-3">
          <div class="skeleton-shimmer h-10 w-1/2 rounded-xl" />
          <div class="skeleton-shimmer h-32 rounded-xl" />
        </div>

        <div
          v-else-if="!selectedDetail"
          class="flex flex-1 items-center justify-center text-sm text-[var(--text-muted)]"
        >
          Select a ticket to view its details and updates.
        </div>

        <template v-else>
          <div class="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--border-subtle)] pb-4">
            <div>
              <div class="flex items-center gap-2">
                <span class="font-mono text-xs" style="color: var(--chip-cyan-text)">
                  {{ selectedDetail.ticketNumber }}
                </span>
                <StatusPill :status="selectedDetail.status" />
                <StatusPill :status="selectedDetail.priority" />
              </div>
              <h2 class="mt-1.5 text-base font-bold text-[var(--text-primary)]">
                {{ selectedDetail.subject }}
              </h2>
            </div>
            <span class="font-mono text-xs text-[var(--text-muted)]">
              Created {{ new Date(selectedDetail.createdAt).toLocaleString() }}
            </span>
          </div>

          <div class="mt-4 flex-1 space-y-4 overflow-y-auto pr-1">
            <div class="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-subtle)] p-4">
              <p class="font-mono text-[11px] uppercase tracking-wider text-[var(--text-muted)]">
                Description
              </p>
              <p class="mt-1.5 text-sm text-[var(--text-primary)]">
                {{ selectedDetail.description }}
              </p>
            </div>

            <div
              v-if="selectedDetail.resolutionSummary || selectedDetail.aiSummary"
              class="rounded-xl border p-4"
              style="
                border-color: var(--chip-violet-border);
                background-color: var(--chip-violet-bg);
              "
            >
              <p class="font-mono text-[11px] uppercase tracking-wider" style="color: var(--chip-violet-text)">
                {{ selectedDetail.resolutionSummary ? "Resolution" : "AI Investigation Summary" }}
              </p>
              <p class="mt-1.5 text-sm text-[var(--text-primary)]">
                {{ selectedDetail.resolutionSummary || selectedDetail.aiSummary }}
              </p>
            </div>

            <div v-if="selectedDetail.messages.length > 0" class="space-y-2.5">
              <p class="font-mono text-[11px] uppercase tracking-wider text-[var(--text-muted)]">
                Updates
              </p>
              <article
                v-for="msg in selectedDetail.messages"
                :key="msg.id"
                class="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-subtle)] p-3.5"
              >
                <div class="flex items-center justify-between text-xs">
                  <span class="font-semibold capitalize text-[var(--text-primary)]">
                    {{ msg.authorType }}
                  </span>
                  <span class="font-mono text-[10px] text-[var(--text-muted)]">
                    {{ new Date(msg.createdAt).toLocaleString() }}
                  </span>
                </div>
                <p class="mt-1.5 text-sm text-[var(--text-secondary)]">{{ msg.body }}</p>
              </article>
            </div>
          </div>
        </template>
      </section>
    </div>
  </div>
</template>
