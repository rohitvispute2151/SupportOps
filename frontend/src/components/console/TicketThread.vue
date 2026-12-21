<script setup lang="ts">
import { Bot, Lock, Send, User } from "lucide-vue-next";
import { ref } from "vue";
import StatusPill from "@/components/cards/StatusPill.vue";
import type { TicketDetail } from "@/types/ticket";

defineProps<{
  ticket: TicketDetail | null;
  isSending: boolean;
}>();

const emit = defineEmits<{
  send: [body: string, isInternal: boolean];
}>();

const noteText = ref("");
const isInternal = ref(false);

function handleSend() {
  if (!noteText.value.trim()) return;
  emit("send", noteText.value, isInternal.value);
  noteText.value = "";
}
</script>

<template>
  <section class="glass-panel flex min-w-0 flex-1 flex-col overflow-hidden rounded-2xl">
    <div v-if="!ticket" class="flex flex-1 items-center justify-center p-6 text-sm text-[var(--text-muted)]">
      Select a ticket from the queue to inspect the thread.
    </div>

    <template v-else>
      <header class="flex flex-wrap items-center justify-between gap-3 border-b border-white/10 px-5 py-3.5">
        <div>
          <div class="flex items-center gap-2">
            <span class="font-mono text-xs text-cyan-300">{{ ticket.ticketNumber }}</span>
            <StatusPill :status="ticket.status" />
            <StatusPill :status="ticket.priority" />
          </div>
          <h1 class="mt-1 text-base font-semibold text-[var(--text-primary)]">
            {{ ticket.subject }}
          </h1>
        </div>
      </header>

      <div class="flex-1 space-y-3 overflow-y-auto p-5">
        <article
          v-for="msg in ticket.messages"
          :key="msg.id"
          class="rounded-2xl border p-4"
          :class="
            msg.isInternal
              ? 'border-amber-400/35 bg-amber-500/10'
              : msg.authorType === 'customer'
                ? 'border-white/10 bg-white/[0.03]'
                : 'border-cyan-400/25 bg-cyan-500/10'
          "
        >
          <header class="flex items-center justify-between gap-2 text-xs">
            <div class="flex items-center gap-2">
              <Bot v-if="msg.authorType === 'ai'" class="h-4 w-4 text-violet-300" />
              <User v-else class="h-4 w-4 text-cyan-300" />
              <span class="font-semibold text-[var(--text-primary)]">{{ msg.authorName }}</span>
              <span
                v-if="msg.isInternal"
                class="inline-flex items-center gap-1 rounded-md border border-amber-400/40 bg-amber-500/20 px-1.5 py-0.5 font-mono text-[10px] uppercase text-amber-200"
              >
                <Lock class="h-2.5 w-2.5" />
                Internal
              </span>
            </div>
            <span class="font-mono text-[10px] text-[var(--text-muted)]">
              {{ new Date(msg.createdAt).toLocaleString() }}
            </span>
          </header>
          <p class="mt-2 text-sm leading-relaxed text-[var(--text-secondary)]">{{ msg.body }}</p>
        </article>
      </div>

      <form class="border-t border-white/10 p-4" @submit.prevent="handleSend">
        <div class="mb-2 flex items-center justify-between">
          <label class="inline-flex cursor-pointer items-center gap-2 text-xs text-[var(--text-secondary)]">
            <input v-model="isInternal" type="checkbox" class="rounded border-white/20" />
            <span>Post as internal note</span>
          </label>
        </div>
        <div class="flex gap-2">
          <textarea
            v-model="noteText"
            rows="2"
            placeholder="Write a reply or internal note..."
            class="min-h-[44px] flex-1 resize-none rounded-xl border border-white/15 bg-black/30 p-3 text-sm text-[var(--text-primary)] placeholder:text-[var(--text-muted)]"
          />
          <button
            type="submit"
            :disabled="isSending || !noteText.trim()"
            class="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-gradient-to-r from-cyan-400 to-violet-500 px-4 text-xs font-semibold text-slate-950 disabled:opacity-40"
          >
            <Send class="h-4 w-4" />
            <span>Send</span>
          </button>
        </div>
      </form>
    </template>
  </section>
</template>
