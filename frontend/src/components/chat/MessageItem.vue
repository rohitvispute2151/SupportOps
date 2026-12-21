<script setup lang="ts">
import { Bot, ThumbsDown, ThumbsUp, User } from "lucide-vue-next";
import EntityCardRenderer from "@/components/cards/EntityCardRenderer.vue";
import ActionButtons from "@/components/chat/parts/ActionButtons.vue";
import ConfirmationPrompt from "@/components/chat/parts/ConfirmationPrompt.vue";
import HandoffBanner from "@/components/chat/parts/HandoffBanner.vue";
import MarkdownContent from "@/components/chat/parts/MarkdownContent.vue";
import SourcesChips from "@/components/chat/parts/SourcesChips.vue";
import StatusIndicator from "@/components/chat/parts/StatusIndicator.vue";
import ToolCallTimeline from "@/components/chat/parts/ToolCallTimeline.vue";
import type { ChatMessage, FeedbackRating } from "@/types/chat";

defineProps<{
  message: ChatMessage;
  isBusy?: boolean;
}>();

const emit = defineEmits<{
  triggerAction: [prompt: string];
  resolveConfirmation: [messageId: string, confirmationId: string, approved: boolean];
  feedback: [messageId: string, rating: FeedbackRating];
}>();
</script>

<template>
  <article
    class="animate-msg-enter flex gap-3"
    :class="message.role === 'user' ? 'justify-end' : 'justify-start'"
  >
    <div
      v-if="message.role !== 'user'"
      class="mt-1 flex h-8 w-8 shrink-0 items-center justify-center rounded-xl border border-cyan-400/30 bg-cyan-500/15 text-cyan-300"
      aria-hidden="true"
    >
      <Bot v-if="message.role === 'assistant'" class="h-4 w-4" />
      <User v-else class="h-4 w-4" />
    </div>

    <div
      class="max-w-[88%] space-y-3 rounded-2xl px-4 py-3.5 sm:max-w-[82%]"
      :class="
        message.role === 'user'
          ? 'border border-cyan-400/30 bg-gradient-to-br from-cyan-500/20 to-violet-500/20 text-[var(--text-primary)]'
          : 'glass-panel'
      "
    >
      <header v-if="message.role !== 'user'" class="flex items-center justify-between gap-2">
        <div class="flex items-center gap-2">
          <span class="text-xs font-semibold text-[var(--text-primary)]">
            {{ message.authorName || "SupportOps Agent" }}
          </span>
          <span
            v-if="message.role === 'assistant'"
            class="rounded-md border border-violet-400/30 bg-violet-500/15 px-1.5 py-0.5 font-mono text-[10px] uppercase tracking-wider text-violet-200"
          >
            AI assistant
          </span>
        </div>
        <span class="font-mono text-[10px] text-[var(--text-muted)]">
          {{ new Date(message.createdAt).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) }}
        </span>
      </header>

      <div class="space-y-3">
        <template v-for="(part, idx) in message.parts" :key="`${message.id}-p-${idx}`">
          <StatusIndicator v-if="part.type === 'status'" :text="part.text" />

          <ToolCallTimeline v-else-if="part.type === 'tool_call'" :steps="part.steps" />

          <MarkdownContent
            v-else-if="part.type === 'text'"
            :content="part.content"
            :is-streaming="message.isStreaming && idx === message.parts.length - 1"
          />

          <EntityCardRenderer v-else-if="part.type === 'card'" :card="part.card" />

          <SourcesChips v-else-if="part.type === 'sources'" :items="part.items" />

          <ConfirmationPrompt
            v-else-if="part.type === 'confirmation'"
            :part="part"
            @resolve="(cId, approved) => emit('resolveConfirmation', message.id, cId, approved)"
          />

          <HandoffBanner v-else-if="part.type === 'handoff'" :part="part" />

          <ActionButtons
            v-else-if="part.type === 'actions'"
            :items="part.items"
            :disabled="isBusy"
            @trigger="(prompt) => emit('triggerAction', prompt)"
          />
        </template>
      </div>

      <footer
        v-if="message.role === 'assistant' && !message.isStreaming"
        class="flex items-center justify-end gap-1 border-t border-white/10 pt-2"
      >
        <button
          type="button"
          class="inline-flex min-h-[36px] min-w-[36px] items-center justify-center rounded-lg transition hover:bg-white/10"
          :class="message.feedback === 'up' ? 'text-emerald-400' : 'text-[var(--text-muted)]'"
          aria-label="Thumbs up"
          :aria-pressed="message.feedback === 'up'"
          @click="emit('feedback', message.id, 'up')"
        >
          <ThumbsUp class="h-3.5 w-3.5" />
        </button>
        <button
          type="button"
          class="inline-flex min-h-[36px] min-w-[36px] items-center justify-center rounded-lg transition hover:bg-white/10"
          :class="message.feedback === 'down' ? 'text-rose-400' : 'text-[var(--text-muted)]'"
          aria-label="Thumbs down"
          :aria-pressed="message.feedback === 'down'"
          @click="emit('feedback', message.id, 'down')"
        >
          <ThumbsDown class="h-3.5 w-3.5" />
        </button>
      </footer>
    </div>
  </article>
</template>
