import { describe, expect, it } from "vitest";
import type { ChatMessage } from "@/types/chat";
import { applySSEEvent } from "@/utils/messageReducer";

function baseMessage(): ChatMessage {
  return {
    id: "m-temp",
    role: "assistant",
    createdAt: "2026-12-20T00:00:00Z",
    parts: [],
    isStreaming: true,
  };
}

describe("applySSEEvent", () => {
  it("replaces ephemeral status and streams tokens into a single text part", () => {
    let msg = baseMessage();
    msg = applySSEEvent(msg, { event: "status", data: { text: "Checking subscription..." } });
    msg = applySSEEvent(msg, { event: "status", data: { text: "Checking payments..." } });
    expect(msg.parts).toEqual([{ type: "status", text: "Checking payments..." }]);

    msg = applySSEEvent(msg, { event: "token", data: { delta: "Your " } });
    msg = applySSEEvent(msg, { event: "token", data: { delta: "plan is past due." } });
    expect(msg.parts).toEqual([{ type: "text", content: "Your plan is past due." }]);

    msg = applySSEEvent(msg, {
      event: "done",
      data: { conversationId: "c-1", messageId: "m-final" },
    });
    expect(msg.id).toBe("m-final");
    expect(msg.isStreaming).toBe(false);
  });

  it("accumulates tool_call steps into one timeline part", () => {
    let msg = baseMessage();
    msg = applySSEEvent(msg, {
      event: "tool_call",
      data: {
        step: {
          id: "s1",
          toolName: "lookup_subscriptions",
          summary: "Checked plan",
          durationMs: 120,
          success: true,
        },
      },
    });
    msg = applySSEEvent(msg, {
      event: "tool_call",
      data: {
        step: {
          id: "s2",
          toolName: "lookup_payments_and_invoices",
          summary: "Checked payment",
          durationMs: 150,
          success: true,
        },
      },
    });

    expect(msg.parts[0]).toMatchObject({
      type: "tool_call",
      steps: [{ id: "s1" }, { id: "s2" }],
    });
  });
});
