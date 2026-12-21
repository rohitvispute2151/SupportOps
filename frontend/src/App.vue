<script setup lang="ts">
import { useOnline } from "@vueuse/core";
import { WifiOff } from "lucide-vue-next";
import { RouterView } from "vue-router";
import { useUiStore } from "@/stores/uiStore";

useUiStore();
const isOnline = useOnline();
</script>

<template>
  <div class="aurora-bg" aria-hidden="true" />

  <div class="relative flex h-full flex-col">
    <div
      v-if="!isOnline"
      class="relative z-50 flex items-center justify-center gap-2 bg-amber-500/20 px-4 py-2 text-xs font-medium text-amber-200 backdrop-blur"
      role="status"
    >
      <WifiOff class="h-4 w-4" />
      <span>You are offline. Reconnecting automatically when network returns...</span>
    </div>

    <div class="min-h-0 flex-1">
      <RouterView />
    </div>
  </div>
</template>
