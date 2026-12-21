import { ref } from "vue";
import { apiClient } from "@/api";
import { useChatStore } from "@/stores/chatStore";
import type { ChatMessage } from "@/types/chat";
import { applySSEEvent } from "@/utils/messageReducer";

export function useChatStream() {
  const chatStore = useChatStore();
  const isStreaming = ref(false);
  const streamError = ref<string | null>(null);
  const activeMessage = ref<ChatMessage | null>(null);
  const lastFailedInput = ref<string | null>(null);
  let abortController: AbortController | null = null;

  async function sendMessage(text: string) {
    const trimmed = text.trim();
    if (!trimmed || isStreaming.value) return;

    streamError.value = null;
    lastFailedInput.value = null;

    const userMsg: ChatMessage = {
      id: `user-${crypto.randomUUID().slice(0, 8)}`,
      role: "user",
      createdAt: new Date().toISOString(),
      parts: [{ type: "text", content: trimmed }],
    };
    chatStore.appendMessage(userMsg);

    const draftAssistant: ChatMessage = {
      id: `asst-${crypto.randomUUID().slice(0, 8)}`,
      role: "assistant",
      createdAt: new Date().toISOString(),
      parts: [{ type: "status", text: "Connecting to SupportOps Agent..." }],
      isStreaming: true,
    };
    activeMessage.value = draftAssistant;
    isStreaming.value = true;
    abortController = new AbortController();

    try {
      await apiClient.streamChat(
        {
          conversation_id: chatStore.activeConversationId ?? undefined,
          message: trimmed,
        },
        {
          signal: abortController.signal,
          onEvent: (evt) => {
            if (!activeMessage.value) return;
            activeMessage.value = applySSEEvent(activeMessage.value, evt);
            if (evt.event === "done") {
              chatStore.activeConversationId = evt.data.conversationId;
              chatStore.upsertConversationSummary(evt.data.conversationId, trimmed);
            }
          },
        },
      );

      if (activeMessage.value) {
        const finalized: ChatMessage = {
          ...activeMessage.value,
          isStreaming: false,
          parts: activeMessage.value.parts.filter((p) => p.type !== "status"),
        };
        chatStore.appendMessage(finalized);
      }
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") {
        if (activeMessage.value) {
          chatStore.appendMessage({
            ...activeMessage.value,
            isStreaming: false,
            parts: activeMessage.value.parts.filter((p) => p.type !== "status"),
          });
        }
      } else {
        streamError.value =
          err instanceof Error ? err.message : "Connection lost while streaming response.";
        lastFailedInput.value = trimmed;
      }
    } finally {
      activeMessage.value = null;
      isStreaming.value = false;
      abortController = null;
    }
  }

  function stopStream() {
    abortController?.abort();
  }

  async function retryLast() {
    if (!lastFailedInput.value) return;
    const retryText = lastFailedInput.value;
    await sendMessage(retryText);
  }

  return {
    isStreaming,
    streamError,
    activeMessage,
    lastFailedInput,
    sendMessage,
    stopStream,
    retryLast,
  };
}
