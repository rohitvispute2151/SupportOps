<script setup lang="ts">
import { BookOpen, Cpu, Send, UserCheck } from "lucide-vue-next";
import { ref, watch } from "vue";
import StatusPill from "@/components/cards/StatusPill.vue";
import type { TicketDetail } from "@/types/ticket";

const props = defineProps<{
  ticket: TicketDetail | null;
  isSending: boolean;
}>();

const emit = defineEmits<{
  sendSuggested: [reply: string];
}>();

const editableReply = ref("");

watch(
  () => props.ticket,
  (t) => {
    editableReply.value = t?.suggestedReply ?? "";
  },
  { immediate: true },
);
</script>

<template>
  <aside class="glass-panel flex h-full w-full flex-col gap-4 overflow-y-auto rounded-2xl p-4 xl:w-96">
    <div v-if="!ticket" class="py-10 text-center text-xs text-[var(--text-muted)]">
      No ticket selected.
    </div>

    <template v-else>
      <div class="rounded-xl border border-white/10 bg-white/[0.03] p-3.5">
        <div class="flex items-center gap-2 text-xs font-semibold text-[var(--text-primary)]">
          <UserCheck class="h-4 w-4 text-cyan-300" />
          <span>Customer & Account</span>
        </div>
        <p class="mt-2 text-sm font-medium text-[var(--text-primary)]">{{ ticket.customerName }}</p>
        <p class="font-mono text-xs text-[var(--text-muted)]">{{ ticket.customerEmail }}</p>
        <div class="mt-2.5 flex items-center justify-between border-t border-white/10 pt-2.5 text-xs">
          <span class="text-[var(--text-secondary)]">{{ ticket.planName }}</span>
          <StatusPill :status="ticket.subscriptionStatus" />
        </div>
      </div>

      <div class="rounded-xl border border-violet-400/25 bg-violet-500/10 p-3.5">
        <div class="flex items-center justify-between">
          <span class="inline-flex items-center gap-2 text-xs font-semibold text-violet-200">
            <Cpu class="h-4 w-4" />
            AI Findings
          </span>
          <span class="font-mono text-xs text-cyan-300">
            {{ Math.round(ticket.aiFindings.confidence * 100) }}% conf
          </span>
        </div>
        <p class="mt-2 font-mono text-[11px] text-violet-200">
          Intent: {{ ticket.aiFindings.intent }}
        </p>
        <p class="mt-1 text-xs leading-relaxed text-[var(--text-secondary)]">
          {{ ticket.aiFindings.summary }}
        </p>
        <p class="mt-2 text-xs font-medium text-cyan-200">
          Suggested: {{ ticket.aiFindings.suggestedAction }}
        </p>
      </div>

      <div>
        <p class="inline-flex items-center gap-1.5 text-xs font-semibold text-[var(--text-secondary)]">
          <BookOpen class="h-3.5 w-3.5 text-cyan-300" />
          Sources used
        </p>
        <div class="mt-2 flex flex-wrap gap-1.5">
          <span
            v-for="src in ticket.sourcesUsed"
            :key="src.id"
            class="rounded-full border border-white/15 bg-white/[0.04] px-2.5 py-1 text-[11px] text-[var(--text-secondary)]"
          >
            {{ src.title }}
          </span>
        </div>
      </div>

      <div class="mt-auto border-t border-white/10 pt-3">
        <label for="suggested-reply" class="text-xs font-semibold text-[var(--text-primary)]">
          Suggested reply
        </label>
        <textarea
          id="suggested-reply"
          v-model="editableReply"
          rows="4"
          class="mt-2 w-full rounded-xl border border-white/15 bg-black/30 p-3 text-xs leading-relaxed text-[var(--text-primary)]"
        />
        <button
          type="button"
          :disabled="isSending || !editableReply.trim()"
          class="mt-2 flex min-h-[44px] w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-cyan-400 to-violet-500 px-4 text-xs font-semibold text-slate-950 disabled:opacity-40"
          @click="emit('sendSuggested', editableReply)"
        >
          <Send class="h-3.5 w-3.5" />
          <span>Send Suggested Reply</span>
        </button>
      </div>
    </template>
  </aside>
</template>
