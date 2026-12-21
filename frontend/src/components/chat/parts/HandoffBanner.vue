<script setup lang="ts">
import { Headphones } from "lucide-vue-next";
import type { HandoffPart } from "@/types/chat";

const props = defineProps<{ part: HandoffPart }>();

const steps: Array<{ key: HandoffPart["status"]; label: string }> = [
  { key: "open", label: "Open" },
  { key: "in_progress", label: "In progress" },
  { key: "resolved", label: "Resolved" },
];

function isStepActive(stepKey: HandoffPart["status"]): boolean {
  const order: Record<HandoffPart["status"], number> = {
    open: 0,
    in_progress: 1,
    resolved: 2,
  };
  return order[stepKey] <= order[props.part.status];
}
</script>

<template>
  <div class="rounded-2xl border border-fuchsia-400/35 bg-fuchsia-500/10 p-4">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <div class="flex items-center gap-2">
        <Headphones class="h-4 w-4 text-fuchsia-300" />
        <span class="text-sm font-semibold text-[var(--text-primary)]">
          Escalated to Human Support
        </span>
      </div>
      <span class="rounded-lg bg-black/30 px-2.5 py-1 font-mono text-xs text-fuchsia-200">
        {{ part.ticketNumber }}
      </span>
    </div>

    <p class="mt-1.5 text-xs text-[var(--text-secondary)]">{{ part.reason }}</p>

    <div class="mt-3 flex items-center gap-2" aria-label="Ticket status progress">
      <template v-for="(s, idx) in steps" :key="s.key">
        <div class="flex items-center gap-1.5">
          <span
            class="h-2 w-2 rounded-full"
            :class="isStepActive(s.key) ? 'bg-fuchsia-400' : 'bg-white/20'"
          />
          <span
            class="font-mono text-[11px]"
            :class="
              isStepActive(s.key)
                ? 'font-semibold text-[var(--text-primary)]'
                : 'text-[var(--text-muted)]'
            "
          >
            {{ s.label }}
          </span>
        </div>
        <span v-if="idx < steps.length - 1" class="h-px flex-1 bg-white/15" />
      </template>
    </div>
  </div>
</template>
