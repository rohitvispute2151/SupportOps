<script setup lang="ts">
import { AlertTriangle, ArrowLeft } from "lucide-vue-next";
import { RouterLink } from "vue-router";
</script>

<template>
  <main class="relative z-10 flex h-full items-center justify-center p-6">
    <div class="glass-panel max-w-md rounded-2xl p-8 text-center">
      <div class="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-rose-500/15 text-rose-300">
        <AlertTriangle class="h-6 w-6" />
      </div>
      <p class="mt-4 font-mono text-xs uppercase tracking-[0.2em] text-cyan-300">404 · Route Not Found</p>
      <h1 class="mt-2 text-2xl font-bold text-[var(--text-primary)]">Signal Lost</h1>
      <p class="mt-2 text-sm text-[var(--text-secondary)]">
        The console route you requested does not exist or has been moved.
      </p>
      <RouterLink
        to="/"
        class="mt-6 inline-flex min-h-[44px] items-center gap-2 rounded-xl bg-gradient-to-r from-cyan-400 to-violet-500 px-5 py-2.5 text-xs font-semibold text-slate-950"
      >
        <ArrowLeft class="h-4 w-4" />
        <span>Return to SupportOps Chat</span>
      </RouterLink>
    </div>
  </main>
</template>
