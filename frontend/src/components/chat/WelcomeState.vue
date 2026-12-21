<script setup lang="ts">
import { CreditCard, KeyRound, Layers, Tv } from "lucide-vue-next";

const emit = defineEmits<{
  selectTopic: [prompt: string];
}>();

const topics = [
  {
    title: "Billing & payments",
    description: "Investigate failed renewals, duplicate charges, or refund requests.",
    prompt: "Why did my Premium 4K renewal payment fail?",
    icon: CreditCard,
    bg: "var(--chip-cyan-bg)",
    color: "var(--chip-cyan-text)",
  },
  {
    title: "Plans & upgrades",
    description: "Compare 4K Ultra HD, Standard with Ads, or Extra Member slots.",
    prompt: "How do I upgrade or downgrade my streaming plan?",
    icon: Layers,
    bg: "var(--chip-violet-bg)",
    color: "var(--chip-violet-text)",
  },
  {
    title: "Playback problems",
    description: "Diagnose buffering, 1080p quality caps, or Smart TV Error UI-800-3.",
    prompt: "My Smart TV keeps buffering with Error UI-800-3.",
    icon: Tv,
    bg: "var(--chip-fuchsia-bg)",
    color: "var(--chip-fuchsia-text)",
  },
  {
    title: "Account access",
    description: "Fix Household verification prompts, travel codes, and sign-in issues.",
    prompt: "My TV says it is not part of my Household.",
    icon: KeyRound,
    bg: "var(--chip-emerald-bg)",
    color: "var(--chip-emerald-text)",
  },
];
</script>

<template>
  <div class="flex min-h-0 flex-1 flex-col items-center justify-center overflow-y-auto px-4 py-6 sm:px-8">
    <div class="max-w-2xl text-center">
      <p
        class="font-mono text-xs font-semibold uppercase tracking-[0.22em]"
        style="color: var(--chip-cyan-text)"
      >
        SupportOps Telemetry Console
      </p>
      <h1 class="mt-2 text-2xl font-bold tracking-tight text-[var(--text-primary)] sm:text-3xl">
        How can I help with your streaming account?
      </h1>
      <p class="mt-2 text-sm text-[var(--text-secondary)]">
        I investigate live subscriptions, orders, and payment failures, search our knowledge base,
        and escalate complex issues with full diagnostics.
      </p>
    </div>

    <div class="mt-6 grid w-full max-w-2xl grid-cols-1 gap-3 sm:grid-cols-2">
      <button
        v-for="topic in topics"
        :key="topic.title"
        type="button"
        class="glass-panel group flex min-h-[84px] items-start gap-3.5 rounded-2xl p-4 text-left transition duration-200 hover:-translate-y-0.5 hover:border-[var(--border-glow)]"
        @click="emit('selectTopic', topic.prompt)"
      >
        <div
          class="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl"
          :style="{ backgroundColor: topic.bg, color: topic.color }"
        >
          <component :is="topic.icon" class="h-5 w-5" />
        </div>
        <div>
          <p class="text-sm font-semibold text-[var(--text-primary)]">
            {{ topic.title }}
          </p>
          <p class="mt-1 text-xs leading-relaxed text-[var(--text-muted)]">
            {{ topic.description }}
          </p>
        </div>
      </button>
    </div>
  </div>
</template>
