import { defineStore } from "pinia";
import { ref } from "vue";
import { apiClient } from "@/api";
import type { TicketDetail, TicketFilters, TicketQueueItem } from "@/types/ticket";

export const useConsoleStore = defineStore("console", () => {
  const queue = ref<TicketQueueItem[]>([]);
  const selectedTicket = ref<TicketDetail | null>(null);
  const filters = ref<TicketFilters>({
    status: "all",
    priority: "all",
    category: "all",
  });
  const isLoadingQueue = ref(false);
  const isLoadingDetail = ref(false);
  const isSendingReply = ref(false);
  const error = ref<string | null>(null);

  async function fetchQueue() {
    isLoadingQueue.value = true;
    error.value = null;
    try {
      queue.value = await apiClient.listTickets(filters.value);
      if (!selectedTicket.value && queue.value[0]) {
        await selectTicket(queue.value[0].id);
      }
    } catch (err) {
      error.value = err instanceof Error ? err.message : "Failed to load tickets.";
    } finally {
      isLoadingQueue.value = false;
    }
  }

  async function selectTicket(ticketId: string) {
    isLoadingDetail.value = true;
    error.value = null;
    try {
      selectedTicket.value = await apiClient.getTicket(ticketId);
    } catch (err) {
      error.value = err instanceof Error ? err.message : "Failed to load ticket.";
    } finally {
      isLoadingDetail.value = false;
    }
  }

  async function sendReply(body: string, isInternal = false) {
    if (!selectedTicket.value || !body.trim()) return;
    isSendingReply.value = true;
    error.value = null;
    try {
      const msg = await apiClient.postTicketMessage(selectedTicket.value.id, body, isInternal);
      selectedTicket.value.messages.push(msg);
      if (!isInternal && selectedTicket.value.status === "open") {
        selectedTicket.value.status = "in_progress";
        const qItem = queue.value.find((q) => q.id === selectedTicket.value?.id);
        if (qItem) qItem.status = "in_progress";
      }
    } catch (err) {
      error.value = err instanceof Error ? err.message : "Failed to send message.";
    } finally {
      isSendingReply.value = false;
    }
  }

  return {
    queue,
    selectedTicket,
    filters,
    isLoadingQueue,
    isLoadingDetail,
    isSendingReply,
    error,
    fetchQueue,
    selectTicket,
    sendReply,
  };
});
