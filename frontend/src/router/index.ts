import { createRouter, createWebHistory } from "vue-router";
import { useAuthStore } from "@/stores/authStore";
import ChatView from "@/views/ChatView.vue";

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: "/login",
      name: "login",
      component: () => import("@/views/LoginView.vue"),
    },
    {
      path: "/signup",
      name: "signup",
      component: () => import("@/views/SignupView.vue"),
    },
    {
      path: "/",
      name: "chat",
      component: ChatView,
      meta: { requiresAuth: true },
    },
    {
      path: "/tickets",
      name: "tickets",
      component: () => import("@/views/MyTicketsView.vue"),
      meta: { requiresAuth: true },
    },
    {
      path: "/console",
      name: "console",
      component: () => import("@/views/ConsoleView.vue"),
    },
    {
      path: "/:pathMatch(.*)*",
      name: "not-found",
      component: () => import("@/views/NotFoundView.vue"),
    },
  ],
});

router.beforeEach((to) => {
  const authStore = useAuthStore();
  if (to.meta.requiresAuth && !authStore.isAuthenticated) {
    return { name: "login" };
  }
  if ((to.name === "login" || to.name === "signup") && authStore.isAuthenticated) {
    return { name: "chat" };
  }
  return true;
});
