<script setup lang="ts">
import { computed } from "vue";
import { renderSanitizedMarkdown } from "@/utils/markdown";

const props = defineProps<{
  content: string;
  isStreaming?: boolean;
}>();

const sanitizedHtml = computed(() => renderSanitizedMarkdown(props.content));
</script>

<template>
  <div class="prose-support">
    <!-- eslint-disable-next-line vue/no-v-html -->
    <div v-html="sanitizedHtml" />
    <span v-if="isStreaming" class="streaming-caret" aria-hidden="true" />
  </div>
</template>
