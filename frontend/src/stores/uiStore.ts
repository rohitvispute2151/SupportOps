import { useLocalStorage } from "@vueuse/core";
import { defineStore } from "pinia";
import { ref, watchEffect } from "vue";

export type ThemeMode = "dark" | "light";

export const useUiStore = defineStore("ui", () => {
  const theme = useLocalStorage<ThemeMode>("supportops-theme", "dark");
  const isSidebarOpen = ref(false);
  const isContextOpen = ref(true);
  const isMobileContextOpen = ref(false);

  watchEffect(() => {
    if (typeof document !== "undefined") {
      document.documentElement.setAttribute("data-theme", theme.value);
      document.documentElement.classList.toggle("dark", theme.value === "dark");
    }
  });

  function toggleTheme() {
    theme.value = theme.value === "dark" ? "light" : "dark";
  }

  return {
    theme,
    isSidebarOpen,
    isContextOpen,
    isMobileContextOpen,
    toggleTheme,
  };
});
