import type { SupportApiClient } from "@/api/client";
import { HttpSupportApiClient } from "@/api/httpClient";
import { MockSupportApiClient } from "@/api/mockClient";

const useMocks = import.meta.env.VITE_USE_MOCKS !== "false";
const baseUrl = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000").replace(/\/$/, "");

export const apiClient: SupportApiClient = useMocks
  ? new MockSupportApiClient()
  : new HttpSupportApiClient(baseUrl);
