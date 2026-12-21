<script setup lang="ts">
import { AlertCircle, UserPlus } from "lucide-vue-next";
import { ref } from "vue";
import { RouterLink, useRouter } from "vue-router";
import { useAuthStore } from "@/stores/authStore";

const router = useRouter();
const authStore = useAuthStore();

const fullName = ref("");
const email = ref("");
const password = ref("");

async function handleSubmit() {
  if (!fullName.value.trim() || !email.value.trim() || password.value.length < 8) return;
  try {
    await authStore.signup({
      full_name: fullName.value.trim(),
      email: email.value.trim(),
      password: password.value,
    });
    await router.push("/");
  } catch {
    // Error is stored on authStore.error
  }
}
</script>

<template>
  <main class="relative z-10 flex h-full items-center justify-center p-4">
    <div class="glass-panel neon-border w-full max-w-md rounded-2xl p-6 sm:p-8">
      <div class="flex items-center gap-3">
        <div
          class="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-cyan-500 to-violet-600 text-sm font-bold text-white"
        >
          SO
        </div>
        <div>
          <p class="font-mono text-[11px] uppercase tracking-[0.2em]" style="color: var(--chip-cyan-text)">
            SupportOps Registration
          </p>
          <h1 class="text-xl font-bold text-[var(--text-primary)]">Create your account</h1>
        </div>
      </div>

      <div
        v-if="authStore.error"
        class="mt-4 flex items-center gap-2 rounded-xl border px-3.5 py-2.5 text-xs"
        style="
          border-color: var(--chip-rose-border);
          background-color: var(--chip-rose-bg);
          color: var(--chip-rose-text);
        "
        role="alert"
      >
        <AlertCircle class="h-4 w-4 shrink-0" />
        <span>{{ authStore.error }}</span>
      </div>

      <form class="mt-6 space-y-4" @submit.prevent="handleSubmit">
        <div>
          <label for="signup-name" class="block text-xs font-medium text-[var(--text-secondary)]">
            Full name
          </label>
          <input
            id="signup-name"
            v-model="fullName"
            type="text"
            required
            autocomplete="name"
            placeholder="Elena Vance"
            class="mt-1.5 min-h-[44px] w-full rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-subtle)] px-3.5 text-sm text-[var(--text-primary)] placeholder:text-[var(--text-muted)]"
          />
        </div>

        <div>
          <label for="signup-email" class="block text-xs font-medium text-[var(--text-secondary)]">
            Email address
          </label>
          <input
            id="signup-email"
            v-model="email"
            type="email"
            required
            autocomplete="email"
            placeholder="you@example.com"
            class="mt-1.5 min-h-[44px] w-full rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-subtle)] px-3.5 text-sm text-[var(--text-primary)] placeholder:text-[var(--text-muted)]"
          />
        </div>

        <div>
          <label for="signup-password" class="block text-xs font-medium text-[var(--text-secondary)]">
            Password (min 8 characters)
          </label>
          <input
            id="signup-password"
            v-model="password"
            type="password"
            required
            minlength="8"
            autocomplete="new-password"
            placeholder="••••••••"
            class="mt-1.5 min-h-[44px] w-full rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-subtle)] px-3.5 text-sm text-[var(--text-primary)] placeholder:text-[var(--text-muted)]"
          />
        </div>

        <button
          type="submit"
          :disabled="authStore.isSubmitting"
          class="flex min-h-[44px] w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-cyan-500 to-violet-600 px-4 text-sm font-semibold text-white shadow-[var(--shadow-cyan)] transition hover:brightness-110 disabled:opacity-50"
        >
          <UserPlus class="h-4 w-4" />
          <span>{{ authStore.isSubmitting ? "Creating account..." : "Sign up" }}</span>
        </button>
      </form>

      <p class="mt-5 text-center text-xs text-[var(--text-muted)]">
        Already have an account?
        <RouterLink
          to="/login"
          class="font-semibold underline underline-offset-4"
          style="color: var(--chip-cyan-text)"
        >
          Sign in
        </RouterLink>
      </p>
    </div>
  </main>
</template>
