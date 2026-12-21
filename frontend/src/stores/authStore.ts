import { StorageSerializers, useLocalStorage } from "@vueuse/core";
import { defineStore } from "pinia";
import { computed, ref } from "vue";
import { apiClient } from "@/api";
import type { AuthCustomer, SigninPayload, SignupPayload } from "@/types/auth";

export const useAuthStore = defineStore("auth", () => {
  const accessToken = useLocalStorage<string | null>("supportops-jwt", null);
  const customer = useLocalStorage<AuthCustomer | null>("supportops-customer", null, {
    serializer: StorageSerializers.object,
  });
  const isSubmitting = ref(false);
  const error = ref<string | null>(null);

  const isAuthenticated = computed(() => Boolean(accessToken.value && accessToken.value !== "null"));

  async function fetchCurrentCustomer() {
    if (!isAuthenticated.value) return;
    try {
      customer.value = await apiClient.getMe();
    } catch {
      // 401 is handled in HttpSupportApiClient; keep existing state otherwise
    }
  }

  async function signin(payload: SigninPayload) {
    isSubmitting.value = true;
    error.value = null;
    try {
      const res = await apiClient.signin(payload);
      accessToken.value = res.access_token;
      customer.value = {
        customerId: res.customer_id,
        email: res.email,
        fullName: res.full_name,
      };
    } catch (err) {
      error.value = err instanceof Error ? err.message : "Sign in failed.";
      throw err;
    } finally {
      isSubmitting.value = false;
    }
  }

  async function signup(payload: SignupPayload) {
    isSubmitting.value = true;
    error.value = null;
    try {
      const res = await apiClient.signup(payload);
      accessToken.value = res.access_token;
      customer.value = {
        customerId: res.customer_id,
        email: res.email,
        fullName: res.full_name,
      };
    } catch (err) {
      error.value = err instanceof Error ? err.message : "Sign up failed.";
      throw err;
    } finally {
      isSubmitting.value = false;
    }
  }

  function logout() {
    accessToken.value = null;
    customer.value = null;
  }

  return {
    accessToken,
    customer,
    isAuthenticated,
    isSubmitting,
    error,
    fetchCurrentCustomer,
    signin,
    signup,
    logout,
  };
});
