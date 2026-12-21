import { useLocalStorage } from "@vueuse/core";
import { defineStore } from "pinia";
import { computed, ref } from "vue";
import { apiClient } from "@/api";
import type {
  CardPayload,
  ChatMessage,
  ConversationSummary,
  FeedbackRating,
} from "@/types/chat";

const PAGE_SIZE = 15;

export const useChatStore = defineStore("chat", () => {
  const activeConversationId = useLocalStorage<string | null>(
    "supportops-active-conversation",
    null,
  );
  const conversations = ref<ConversationSummary[]>([]);
  const totalConversations = ref(0);
  const hasMoreConversations = ref(false);
  const isLoadingMore = ref(false);
  const messages = ref<ChatMessage[]>([]);
  const isLoadingHistory = ref(false);
  const error = ref<string | null>(null);

  const latestContextCard = computed<CardPayload | null>(() => {
    for (let i = messages.value.length - 1; i >= 0; i -= 1) {
      const msg = messages.value[i];
      if (!msg) continue;
      for (let j = msg.parts.length - 1; j >= 0; j -= 1) {
        const part = msg.parts[j];
        if (part && part.type === "card") {
          return part.card;
        }
      }
    }
    return null;
  });

  async function init() {
    isLoadingHistory.value = true;
    error.value = null;
    try {
      const page = await apiClient.listConversations(PAGE_SIZE, 0);
      conversations.value = page.items;
      totalConversations.value = page.total;
      hasMoreConversations.value = page.hasMore;

      if (activeConversationId.value) {
        try {
          messages.value = await apiClient.getConversationMessages(activeConversationId.value);
        } catch {
          activeConversationId.value = null;
          messages.value = [];
        }
      }
    } catch (err) {
      error.value = err instanceof Error ? err.message : "Failed to load conversations.";
    } finally {
      isLoadingHistory.value = false;
    }
  }

  async function loadMoreConversations() {
    if (isLoadingMore.value || !hasMoreConversations.value) return;
    isLoadingMore.value = true;
    try {
      const page = await apiClient.listConversations(PAGE_SIZE, conversations.value.length);
      const existingIds = new Set(conversations.value.map((c) => c.id));
      for (const item of page.items) {
        if (!existingIds.has(item.id)) {
          conversations.value.push(item);
        }
      }
      totalConversations.value = page.total;
      hasMoreConversations.value = page.hasMore;
    } catch (err) {
      error.value = err instanceof Error ? err.message : "Failed to load more conversations.";
    } finally {
      isLoadingMore.value = false;
    }
  }

  async function selectConversation(conversationId: string) {
    activeConversationId.value = conversationId;
    isLoadingHistory.value = true;
    error.value = null;
    try {
      messages.value = await apiClient.getConversationMessages(conversationId);
    } catch (err) {
      error.value = err instanceof Error ? err.message : "Failed to load messages.";
    } finally {
      isLoadingHistory.value = false;
    }
  }

  function startNewChat() {
    activeConversationId.value = null;
    messages.value = [];
    error.value = null;
  }

  function appendMessage(msg: ChatMessage) {
    messages.value.push(msg);
  }

  function upsertConversationSummary(id: string, preview: string) {
    const existing = conversations.value.find((c) => c.id === id);
    if (existing) {
      existing.updatedAt = new Date().toISOString();
      existing.preview = preview;
    } else {
      conversations.value.unshift({
        id,
        title: preview.slice(0, 42) + (preview.length > 42 ? "..." : ""),
        updatedAt: new Date().toISOString(),
        status: "active",
        preview,
      });
      totalConversations.value += 1;
    }
  }

  async function resolveConfirmation(
    messageId: string,
    confirmationId: string,
    approved: boolean,
  ) {
    const msg = messages.value.find((m) => m.id === messageId);
    if (!msg) return;

    const part = msg.parts.find(
      (p) => p.type === "confirmation" && p.confirmationId === confirmationId,
    );
    if (!part || part.type !== "confirmation" || part.status !== "pending") return;

    try {
      const res = await apiClient.confirmAction({
        confirmation_id: confirmationId,
        approved,
      });
      part.status = res.approved ? "approved" : "cancelled";
      part.resultMessage = res.message;
      if (res.card) {
        msg.parts.push({ type: "card", card: res.card });
      }
    } catch (err) {
      part.status = "error";
      part.resultMessage =
        err instanceof Error ? err.message : "Failed to submit confirmation.";
    }
  }

  async function setFeedback(messageId: string, rating: FeedbackRating) {
    const msg = messages.value.find((m) => m.id === messageId);
    if (!msg) return;
    msg.feedback = rating;
    try {
      await apiClient.submitFeedback({ message_id: messageId, rating });
    } catch {
      // Keep optimistic UI rating
    }
  }

  return {
    activeConversationId,
    conversations,
    totalConversations,
    hasMoreConversations,
    isLoadingMore,
    messages,
    isLoadingHistory,
    error,
    latestContextCard,
    init,
    loadMoreConversations,
    selectConversation,
    startNewChat,
    appendMessage,
    upsertConversationSummary,
    resolveConfirmation,
    setFeedback,
  };
});
