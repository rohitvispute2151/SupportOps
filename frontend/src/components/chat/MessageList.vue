<script setup lang="ts">
import { ArrowDown } from "lucide-vue-next";
import { ref, watch } from "vue";
import MessageItem from "@/components/chat/MessageItem.vue";
import { useAutoScroll } from "@/composables/useAutoScroll";
import type { ChatMessage, FeedbackRating } from "@/types/chat";

const props = defineProps<{
  messages: ChatMessage[];
  activeMessage: ChatMessage | null;
  isLoading: boolean;
}>();

const emit = defineEmits<{
  triggerAction: [prompt: string];
  resolveConfirmation: [messageId: string, confirmationId: string, approved: boolean];
  feedback: [messageId: string, rating: FeedbackRating];
}>();

const scrollContainer = ref<HTMLElement | null>(null);
const { showJumpToLatest, handleScroll, scrollToBottom } = useAutoScroll(scrollContainer);

watch(
  () => [props.messages.length, props.activeMessage?.parts],
  () => {
    void scrollToBottom(false);
  },
  { deep: true },
);
</script>

<template>
  <div class="relative flex-1 overflow-hidden">
    <div
      ref="scrollContainer"
      class="h-full space-y-5 overflow-y-auto px-4 py-6 sm:px-6"
      aria-live="polite"
      aria-label="Conversation messages"
      @scroll="handleScroll"
    >
      <div v-if="isLoading" class="space-y-4">
        <div class="skeleton-shimmer h-20 w-3/4 rounded-2xl" />
        <div class="skeleton-shimmer ml-auto h-14 w-1/2 rounded-2xl" />
        <div class="skeleton-shimmer h-28 w-4/5 rounded-2xl" />
      </div>

      <template v-else>
        <MessageItem
          v-for="msg in messages"
          :key="msg.id"
          :message="msg"
          :is-busy="Boolean(activeMessage)"
          @trigger-action="(p) => emit('triggerAction', p)"
          @resolve-confirmation="(mId, cId, ok) => emit('resolveConfirmation', mId, cId, ok)"
          @feedback="(mId, r) => emit('feedback', mId, r)"
        />

        <MessageItem
          v-if="activeMessage"
          :key="activeMessage.id"
          :message="activeMessage"
          :is-busy="true"
        />
      </template>
    </div>

    <button
      v-if="showJumpToLatest"
      type="button"
      class="glass-elevated neon-border absolute bottom-4 left-1/2 flex min-h-[44px] -translate-x-1/2 items-center gap-2 rounded-full px-4 py-2 text-xs font-medium text-cyan-200 transition hover:scale-105"
      @click="scrollToBottom(true)"
    >
      <ArrowDown class="h-3.5 w-3.5" />
      <span>Jump to latest</span>
    </button>
  </div>
</template>
