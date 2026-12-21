<script setup lang="ts">
import {
  ChevronDown,
  LogOut,
  MessageSquare,
  Moon,
  Plus,
  ShieldCheck,
  Sun,
  Ticket,
  X,
} from "lucide-vue-next";
import { RouterLink } from "vue-router";
import type { ThemeMode } from "@/stores/uiStore";
import type { AuthCustomer } from "@/types/auth";
import type { ConversationSummary } from "@/types/chat";

defineProps<{
  conversations: ConversationSummary[];
  activeId: string | null;
  totalConversations: number;
  hasMore: boolean;
  isLoadingMore: boolean;
  theme: ThemeMode;
  customer: AuthCustomer | null;
  mobile?: boolean;
}>();

const emit = defineEmits<{
  select: [id: string];
  newChat: [];
  loadMore: [];
  toggleTheme: [];
  logout: [];
  close: [];
}>();
</script>

<template>
  <aside class="glass-panel flex h-full w-72 flex-col rounded-2xl p-3">
    <div class="flex items-center justify-between gap-2 px-1 pb-3">
      <div class="flex items-center gap-2">
        <div
          class="flex h-8 w-8 items-center justify-center rounded-xl bg-gradient-to-br from-cyan-500 to-violet-600 text-xs font-bold text-white"
        >
          SO
        </div>
        <span class="text-sm font-bold tracking-tight text-[var(--text-primary)]">
          SupportOps
        </span>
      </div>
      <button
        v-if="mobile"
        type="button"
        class="inline-flex min-h-[44px] min-w-[44px] items-center justify-center rounded-xl text-[var(--text-muted)] hover:text-[var(--text-primary)]"
        aria-label="Close sidebar"
        @click="emit('close')"
      >
        <X class="h-4 w-4" />
      </button>
    </div>

    <button
      type="button"
      class="mb-3 flex min-h-[44px] w-full items-center justify-center gap-2 rounded-xl border px-3 py-2 text-xs font-semibold transition hover:brightness-110"
      style="
        border-color: var(--chip-cyan-border);
        background-color: var(--chip-cyan-bg);
        color: var(--chip-cyan-text);
      "
      @click="emit('newChat')"
    >
      <Plus class="h-4 w-4" />
      <span>New chat</span>
    </button>

    <div class="mb-1.5 flex items-center justify-between px-2">
      <span class="font-mono text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
        Chat History
      </span>
      <span class="font-mono text-[10px] text-[var(--text-muted)]">
        {{ conversations.length }} / {{ totalConversations }}
      </span>
    </div>

    <nav class="flex-1 space-y-1 overflow-y-auto pr-1" aria-label="Conversation history">
      <button
        v-for="conv in conversations"
        :key="conv.id"
        type="button"
        class="flex min-h-[44px] w-full items-start gap-2.5 rounded-xl border px-3 py-2.5 text-left transition"
        :style="
          conv.id === activeId
            ? {
                borderColor: 'var(--chip-cyan-border)',
                backgroundColor: 'var(--surface-subtle)',
              }
            : { borderColor: 'transparent' }
        "
        :class="
          conv.id === activeId
            ? 'text-[var(--text-primary)]'
            : 'text-[var(--text-secondary)] hover:bg-[var(--surface-subtle)]'
        "
        @click="emit('select', conv.id)"
      >
        <MessageSquare class="mt-0.5 h-4 w-4 shrink-0" style="color: var(--accent-cyan)" />
        <div class="min-w-0 flex-1">
          <p class="truncate text-xs font-medium">{{ conv.title }}</p>
          <p class="mt-0.5 truncate text-[11px] text-[var(--text-muted)]">{{ conv.preview }}</p>
        </div>
      </button>

      <p
        v-if="conversations.length === 0"
        class="px-3 py-6 text-center text-xs text-[var(--text-muted)]"
      >
        No past conversations yet.
      </p>

      <button
        v-if="hasMore"
        type="button"
        :disabled="isLoadingMore"
        class="mt-2 flex min-h-[40px] w-full items-center justify-center gap-1.5 rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-subtle)] px-3 py-1.5 text-xs font-medium text-[var(--text-secondary)] transition hover:text-[var(--text-primary)] disabled:opacity-50"
        @click="emit('loadMore')"
      >
        <ChevronDown class="h-3.5 w-3.5" />
        <span>{{ isLoadingMore ? "Loading..." : "Load older chats" }}</span>
      </button>
    </nav>

    <div class="mt-3 space-y-1 border-t border-[var(--border-subtle)] pt-3">
      <RouterLink
        to="/tickets"
        class="flex min-h-[44px] items-center gap-2 rounded-xl px-3 py-2 text-xs font-medium text-[var(--text-secondary)] transition hover:bg-[var(--surface-subtle)] hover:text-[var(--text-primary)]"
      >
        <Ticket class="h-4 w-4" style="color: var(--accent-cyan)" />
        <span>My Tickets</span>
      </RouterLink>

      <RouterLink
        to="/console"
        class="flex min-h-[44px] items-center gap-2 rounded-xl px-3 py-2 text-xs font-medium text-[var(--text-secondary)] transition hover:bg-[var(--surface-subtle)] hover:text-[var(--text-primary)]"
      >
        <ShieldCheck class="h-4 w-4" style="color: var(--accent-violet)" />
        <span>Agent Console</span>
      </RouterLink>

      <button
        type="button"
        class="flex min-h-[44px] w-full items-center justify-between rounded-xl px-3 py-2 text-xs font-medium text-[var(--text-secondary)] transition hover:bg-[var(--surface-subtle)] hover:text-[var(--text-primary)]"
        @click="emit('toggleTheme')"
      >
        <span>{{ theme === "dark" ? "Dark theme" : "Light theme" }}</span>
        <Moon v-if="theme === 'dark'" class="h-4 w-4" style="color: var(--accent-cyan)" />
        <Sun v-else class="h-4 w-4 text-amber-500" />
      </button>

      <div
        v-if="customer"
        class="mt-1 flex items-center justify-between gap-2 rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-subtle)] px-3 py-2"
      >
        <div class="min-w-0">
          <p class="truncate text-xs font-semibold text-[var(--text-primary)]">
            {{ customer.fullName }}
          </p>
          <p class="truncate font-mono text-[10px] text-[var(--text-muted)]">
            {{ customer.email }}
          </p>
        </div>
        <button
          type="button"
          class="inline-flex min-h-[36px] min-w-[36px] items-center justify-center rounded-lg text-[var(--text-muted)] transition hover:text-[var(--text-primary)]"
          aria-label="Sign out"
          title="Sign out"
          @click="emit('logout')"
        >
          <LogOut class="h-4 w-4" />
        </button>
      </div>
    </div>
  </aside>
</template>
