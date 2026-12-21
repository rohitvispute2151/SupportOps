<script setup lang="ts">
import { Send, Square } from "lucide-vue-next";
import { nextTick, ref, watch } from "vue";

const props = defineProps<{
  modelValue: string;
  isStreaming: boolean;
}>();

const emit = defineEmits<{
  "update:modelValue": [value: string];
  send: [];
  stop: [];
}>();

const textareaRef = ref<HTMLTextAreaElement | null>(null);

function autoResize() {
  const el = textareaRef.value;
  if (!el) return;
  el.style.height = "auto";
  el.style.height = `${Math.min(el.scrollHeight, 168)}px`;
}

watch(
  () => props.modelValue,
  async () => {
    await nextTick();
    autoResize();
  },
);

function handleKeydown(e: KeyboardEvent) {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    if (!props.isStreaming && props.modelValue.trim()) {
      emit("send");
    }
  }
}
</script>

<template>
  <form
    class="shrink-0 border-t border-[var(--border-subtle)] p-3 sm:p-4"
    @submit.prevent="isStreaming ? emit('stop') : emit('send')"
  >
    <div class="glass-elevated neon-border flex items-end gap-2 rounded-2xl p-2 pl-4">
      <label for="chat-composer" class="sr-only">Message SupportOps Agent</label>
      <textarea
        id="chat-composer"
        ref="textareaRef"
        :value="modelValue"
        rows="1"
        placeholder="Describe your issue (e.g. renewal payment failed, Error UI-800-3)..."
        class="max-h-[168px] min-h-[44px] flex-1 resize-none bg-transparent py-2.5 text-sm text-[var(--text-primary)] placeholder:text-[var(--text-muted)] focus:outline-none"
        @input="emit('update:modelValue', ($event.target as HTMLTextAreaElement).value)"
        @keydown="handleKeydown"
      />

      <button
        v-if="isStreaming"
        type="submit"
        class="inline-flex min-h-[44px] min-w-[44px] items-center justify-center gap-1.5 rounded-xl border px-3.5 text-xs font-semibold transition"
        style="
          border-color: var(--chip-rose-border);
          background-color: var(--chip-rose-bg);
          color: var(--chip-rose-text);
        "
        aria-label="Stop streaming"
      >
        <Square class="h-3.5 w-3.5 fill-current" />
        <span class="hidden sm:inline">Stop</span>
      </button>

      <button
        v-else
        type="submit"
        :disabled="!modelValue.trim()"
        class="inline-flex min-h-[44px] min-w-[44px] items-center justify-center gap-1.5 rounded-xl bg-gradient-to-r from-cyan-500 to-violet-600 px-4 text-xs font-semibold text-white shadow-[var(--shadow-cyan)] transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-40"
        aria-label="Send message"
      >
        <Send class="h-4 w-4" />
        <span class="hidden sm:inline">Send</span>
      </button>
    </div>
    <p class="mt-2.5 px-2 text-[11px] text-[var(--text-muted)]">
      Press <kbd class="font-mono">Enter</kbd> to send, <kbd class="font-mono">Shift + Enter</kbd> for new line.
    </p>
  </form>
</template>
