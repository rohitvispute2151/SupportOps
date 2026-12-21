import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { MockSupportApiClient } from "@/api/mockClient";
import { useChatStore } from "@/stores/chatStore";

vi.mock("@/api", () => ({
  apiClient: new MockSupportApiClient(),
}));

describe("confirmation flow", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  it("approves a pending confirmation and appends the updated card", async () => {
    const store = useChatStore();
    store.appendMessage({
      id: "msg-conf-1",
      role: "assistant",
      createdAt: "2026-12-20T00:00:00Z",
      parts: [
        {
          type: "confirmation",
          confirmationId: "conf-123",
          prompt: "Refund $19.99 to card ending 4417?",
          actionLabel: "Approve $19.99 refund",
          status: "pending",
        },
      ],
    });

    await store.resolveConfirmation("msg-conf-1", "conf-123", true);

    const msg = store.messages.find((m) => m.id === "msg-conf-1");
    expect(msg).toBeDefined();
    expect(msg?.parts[0]).toMatchObject({
      type: "confirmation",
      status: "approved",
    });
    expect(msg?.parts.some((p) => p.type === "card" && p.card.kind === "payment")).toBe(true);
  });
});
