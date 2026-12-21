<script setup lang="ts">
import { AlertCircle, RotateCcw } from "lucide-vue-next";
import { computed, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import ChatComposer from "@/components/chat/ChatComposer.vue";
import ChatHeader from "@/components/chat/ChatHeader.vue";
import MessageList from "@/components/chat/MessageList.vue";
import WelcomeState from "@/components/chat/WelcomeState.vue";
import ContextPanel from "@/components/layout/ContextPanel.vue";
import ConversationSidebar from "@/components/layout/ConversationSidebar.vue";
import { useChatStream } from "@/composables/useChatStream";
import { useAuthStore } from "@/stores/authStore";
import { useChatStore } from "@/stores/chatStore";
import { useUiStore } from "@/stores/uiStore";

const router = useRouter();
const authStore = useAuthStore();
const chatStore = useChatStore();
const uiStore = useUiStore();
const { isStreaming, streamError, activeMessage, sendMessage, stopStream, retryLast } =
  useChatStream();

import type { CardPayload, ToolCallStep } from "@/types/chat";

const draftInput = ref("");

const liveStatusText = computed<string | null>(() => {
  if (!activeMessage.value) return null;
  for (let i = activeMessage.value.parts.length - 1; i >= 0; i -= 1) {
    const part = activeMessage.value.parts[i];
    if (part && part.type === "status") {
      return part.text;
    }
  }
  return null;
});

const liveAgentSteps = computed<ToolCallStep[]>(() => {
  if (activeMessage.value) {
    const part = activeMessage.value.parts.find((p) => p.type === "tool_call");
    if (part && part.type === "tool_call") {
      return part.steps;
    }
  }
  for (let i = chatStore.messages.length - 1; i >= 0; i -= 1) {
    const msg = chatStore.messages[i];
    if (!msg) continue;
    const part = msg.parts.find((p) => p.type === "tool_call");
    if (part && part.type === "tool_call") {
      return part.steps;
    }
  }
  return [];
});

const liveContextCard = computed<CardPayload | null>(() => {
  if (activeMessage.value) {
    for (let i = activeMessage.value.parts.length - 1; i >= 0; i -= 1) {
      const part = activeMessage.value.parts[i];
      if (part && part.type === "card") {
        return part.card;
      }
    }
  }
  return chatStore.latestContextCard;
});

onMounted(() => {
  void authStore.fetchCurrentCustomer();
  void chatStore.init();
});

async function handleSend() {
  const text = draftInput.value;
  if (!text.trim()) return;
  draftInput.value = "";
  await sendMessage(text);
}

async function handleSelectTopic(prompt: string) {
  draftInput.value = "";
  await sendMessage(prompt);
}

async function handleTriggerAction(prompt: string) {
  await sendMessage(prompt);
}

async function handleTalkToHuman() {
  await sendMessage("Please escalate this issue to a human support representative.");
}

function handleToggleContext() {
  if (window.innerWidth < 1280) {
    uiStore.isMobileContextOpen = !uiStore.isMobileContextOpen;
  } else {
    uiStore.isContextOpen = !uiStore.isContextOpen;
  }
}

async function handleLogout() {
  authStore.logout();
  chatStore.startNewChat();
  await router.push("/login");
}
</script>

<template>
  <div class="relative z-10 flex h-full gap-3 p-2 sm:p-4">
    <!-- Desktop Sidebar -->
    <div class="hidden h-full lg:block">
      <ConversationSidebar
        :conversations="chatStore.conversations"
        :active-id="chatStore.activeConversationId"
        :total-conversations="chatStore.totalConversations"
        :has-more="chatStore.hasMoreConversations"
        :is-loading-more="chatStore.isLoadingMore"
        :theme="uiStore.theme"
        :customer="authStore.customer"
        @select="(id) => chatStore.selectConversation(id)"
        @new-chat="chatStore.startNewChat()"
        @load-more="chatStore.loadMoreConversations()"
        @toggle-theme="uiStore.toggleTheme()"
        @logout="handleLogout"
      />
    </div>

    <!-- Mobile Sidebar Drawer -->
    <div
      v-if="uiStore.isSidebarOpen"
      class="fixed inset-0 z-40 flex bg-black/60 backdrop-blur-sm lg:hidden"
      @click.self="uiStore.isSidebarOpen = false"
    >
      <div class="h-full p-2">
        <ConversationSidebar
          :conversations="chatStore.conversations"
          :active-id="chatStore.activeConversationId"
          :total-conversations="chatStore.totalConversations"
          :has-more="chatStore.hasMoreConversations"
          :is-loading-more="chatStore.isLoadingMore"
          :theme="uiStore.theme"
          :customer="authStore.customer"
          mobile
          @select="
            (id) => {
              chatStore.selectConversation(id);
              uiStore.isSidebarOpen = false;
            }
          "
          @new-chat="
            () => {
              chatStore.startNewChat();
              uiStore.isSidebarOpen = false;
            }
          "
          @load-more="chatStore.loadMoreConversations()"
          @toggle-theme="uiStore.toggleTheme()"
          @logout="handleLogout"
          @close="uiStore.isSidebarOpen = false"
        />
      </div>
    </div>

    <!-- Central Chat -->
    <main class="glass-panel flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden rounded-2xl">
      <ChatHeader
        :is-streaming="isStreaming"
        @toggle-sidebar="uiStore.isSidebarOpen = true"
        @toggle-context="handleToggleContext"
        @talk-to-human="handleTalkToHuman"
      />

      <div
        v-if="chatStore.error || streamError"
        class="mx-4 mt-3 flex shrink-0 items-center justify-between gap-3 rounded-xl border px-3.5 py-2.5 text-xs"
        style="
          border-color: var(--chip-rose-border);
          background-color: var(--chip-rose-bg);
          color: var(--chip-rose-text);
        "
        role="alert"
      >
        <div class="flex items-center gap-2">
          <AlertCircle class="h-4 w-4 shrink-0" />
          <span>{{ streamError || chatStore.error }}</span>
        </div>
        <button
          v-if="streamError"
          type="button"
          class="inline-flex min-h-[36px] items-center gap-1 rounded-lg border border-current px-2.5 py-1 font-medium"
          @click="retryLast"
        >
          <RotateCcw class="h-3.5 w-3.5" />
          <span>Retry</span>
        </button>
      </div>

      <WelcomeState
        v-if="!chatStore.isLoadingHistory && chatStore.messages.length === 0 && !activeMessage"
        @select-topic="handleSelectTopic"
      />

      <MessageList
        v-else
        :messages="chatStore.messages"
        :active-message="activeMessage"
        :is-loading="chatStore.isLoadingHistory"
        @trigger-action="handleTriggerAction"
        @resolve-confirmation="(mId, cId, ok) => chatStore.resolveConfirmation(mId, cId, ok)"
        @feedback="(mId, r) => chatStore.setFeedback(mId, r)"
      />

      <ChatComposer
        v-model="draftInput"
        :is-streaming="isStreaming"
        @send="handleSend"
        @stop="stopStream"
      />
    </main>

    <!-- Desktop Context Panel -->
    <div v-if="uiStore.isContextOpen" class="hidden h-full xl:block">
      <ContextPanel
        :card="liveContextCard"
        :steps="liveAgentSteps"
        :status-text="liveStatusText"
      />
    </div>

    <!-- Tablet / Mobile Context Drawer -->
    <div
      v-if="uiStore.isMobileContextOpen"
      class="fixed inset-0 z-40 flex justify-end bg-black/60 backdrop-blur-sm xl:hidden"
      @click.self="uiStore.isMobileContextOpen = false"
    >
      <div class="h-full p-2">
        <ContextPanel
          :card="liveContextCard"
          :steps="liveAgentSteps"
          :status-text="liveStatusText"
          mobile
          @close="uiStore.isMobileContextOpen = false"
        />
      </div>
    </div>
  </div>
</template>
