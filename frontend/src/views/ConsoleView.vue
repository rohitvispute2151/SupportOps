<script setup lang="ts">
import { ArrowLeft } from "lucide-vue-next";
import { onMounted } from "vue";
import { RouterLink } from "vue-router";
import ConsoleContextPanel from "@/components/console/ConsoleContextPanel.vue";
import TicketQueue from "@/components/console/TicketQueue.vue";
import TicketThread from "@/components/console/TicketThread.vue";
import { useConsoleStore } from "@/stores/consoleStore";

const consoleStore = useConsoleStore();

onMounted(() => {
  void consoleStore.fetchQueue();
});
</script>

<template>
  <div class="relative z-10 flex h-full flex-col gap-3 p-3 sm:p-4">
    <header class="glass-panel flex items-center justify-between rounded-2xl px-4 py-2.5">
      <div class="flex items-center gap-3">
        <RouterLink
          to="/"
          class="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl border border-white/15 bg-white/[0.04] px-3 text-xs font-medium text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
        >
          <ArrowLeft class="h-4 w-4" />
          <span>Customer Chat</span>
        </RouterLink>
        <h1 class="text-sm font-bold text-[var(--text-primary)]">Agent Console</h1>
      </div>
      <span class="font-mono text-xs text-cyan-300">
        {{ consoleStore.queue.length }} tickets
      </span>
    </header>

    <div class="flex min-h-0 flex-1 flex-col gap-3 lg:flex-row">
      <TicketQueue
        :tickets="consoleStore.queue"
        :selected-id="consoleStore.selectedTicket?.id ?? null"
        :filters="consoleStore.filters"
        :is-loading="consoleStore.isLoadingQueue"
        @select="(id) => consoleStore.selectTicket(id)"
        @filter-change="consoleStore.fetchQueue()"
      />

      <TicketThread
        :ticket="consoleStore.selectedTicket"
        :is-sending="consoleStore.isSendingReply"
        @send="(body, isInternal) => consoleStore.sendReply(body, isInternal)"
      />

      <ConsoleContextPanel
        :ticket="consoleStore.selectedTicket"
        :is-sending="consoleStore.isSendingReply"
        @send-suggested="(reply) => consoleStore.sendReply(reply, false)"
      />
    </div>
  </div>
</template>
