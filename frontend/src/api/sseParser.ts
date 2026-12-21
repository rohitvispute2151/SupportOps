import type { CardPayload, SSEEvent, SSEEventType, ToolCallStep } from "@/types/chat";

const KNOWN_EVENTS = new Set<SSEEventType>([
  "status",
  "token",
  "tool_call",
  "sources",
  "card",
  "actions",
  "confirmation",
  "handoff",
  "done",
  "error",
]);

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isToolCallStep(value: unknown): value is ToolCallStep {
  return (
    isRecord(value) &&
    typeof value.id === "string" &&
    typeof value.toolName === "string" &&
    typeof value.summary === "string" &&
    typeof value.durationMs === "number" &&
    typeof value.success === "boolean"
  );
}

const CARD_KINDS = new Set(["order", "invoice", "subscription", "payment", "ticket"]);

function isCardPayload(value: unknown): value is CardPayload {
  return (
    isRecord(value) &&
    typeof value.kind === "string" &&
    CARD_KINDS.has(value.kind) &&
    typeof value.id === "string"
  );
}

export function validateSSEEvent(eventType: string, rawData: string): SSEEvent | null {
  if (!KNOWN_EVENTS.has(eventType as SSEEventType)) {
    return null;
  }

  let parsed: unknown;
  try {
    parsed = JSON.parse(rawData);
  } catch {
    return null;
  }

  if (!isRecord(parsed)) {
    return null;
  }

  const type = eventType as SSEEventType;
  switch (type) {
    case "status":
      return typeof parsed.text === "string" ? { event: "status", data: { text: parsed.text } } : null;
    case "token":
      return typeof parsed.delta === "string" ? { event: "token", data: { delta: parsed.delta } } : null;
    case "tool_call":
      return isToolCallStep(parsed.step)
        ? { event: "tool_call", data: { step: parsed.step } }
        : null;
    case "sources":
      return Array.isArray(parsed.items)
        ? ({ event: "sources", data: { items: parsed.items } } as SSEEvent)
        : null;
    case "card":
      return isCardPayload(parsed.card)
        ? { event: "card", data: { card: parsed.card } }
        : null;
    case "actions":
      return Array.isArray(parsed.items)
        ? ({ event: "actions", data: { items: parsed.items } } as SSEEvent)
        : null;
    case "confirmation":
      return typeof parsed.confirmationId === "string" && typeof parsed.prompt === "string"
        ? ({
            event: "confirmation",
            data: {
              confirmationId: parsed.confirmationId,
              prompt: parsed.prompt,
              actionLabel: typeof parsed.actionLabel === "string" ? parsed.actionLabel : "Confirm",
            },
          } as SSEEvent)
        : null;
    case "handoff":
      return typeof parsed.ticketNumber === "string"
        ? ({
            event: "handoff",
            data: {
              ticketNumber: parsed.ticketNumber,
              status:
                parsed.status === "in_progress" || parsed.status === "resolved"
                  ? parsed.status
                  : "open",
              reason: typeof parsed.reason === "string" ? parsed.reason : "Escalated to specialist",
            },
          } as SSEEvent)
        : null;
    case "done":
      return typeof parsed.conversationId === "string"
        ? ({
            event: "done",
            data: {
              conversationId: parsed.conversationId,
              messageId: typeof parsed.messageId === "string" ? parsed.messageId : "",
            },
          } as SSEEvent)
        : null;
    case "error":
      return typeof parsed.message === "string"
        ? { event: "error", data: { message: parsed.message } }
        : null;
  }
}

/**
 * Incremental SSE frame parser for fetch ReadableStream chunks.
 */
export class SSEStreamParser {
  private buffer = "";

  push(chunk: string): SSEEvent[] {
    this.buffer += chunk.replace(/\r\n/g, "\n");
    const events: SSEEvent[] = [];

    let boundary = this.buffer.indexOf("\n\n");
    while (boundary !== -1) {
      const frame = this.buffer.slice(0, boundary);
      this.buffer = this.buffer.slice(boundary + 2);
      const evt = this.parseFrame(frame);
      if (evt) {
        events.push(evt);
      }
      boundary = this.buffer.indexOf("\n\n");
    }

    return events;
  }

  private parseFrame(frame: string): SSEEvent | null {
    let eventType = "message";
    const dataLines: string[] = [];

    for (const line of frame.split("\n")) {
      if (!line || line.startsWith(":")) continue;
      if (line.startsWith("event:")) {
        eventType = line.slice(6).trim();
      } else if (line.startsWith("data:")) {
        dataLines.push(line.slice(5).trimStart());
      }
    }

    if (dataLines.length === 0) return null;
    return validateSSEEvent(eventType, dataLines.join("\n"));
  }
}
