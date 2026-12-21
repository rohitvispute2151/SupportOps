import type { ChatMessage, MessagePart, SSEEvent } from "@/types/chat";

function withoutEphemeralStatus(parts: MessagePart[]): MessagePart[] {
  return parts.filter((part) => part.type !== "status");
}

export function applySSEEvent(message: ChatMessage, event: SSEEvent): ChatMessage {
  const parts = [...message.parts];

  switch (event.event) {
    case "status": {
      const cleaned = withoutEphemeralStatus(parts);
      cleaned.push({ type: "status", text: event.data.text });
      return { ...message, parts: cleaned };
    }

    case "token": {
      const cleaned = withoutEphemeralStatus(parts);
      const last = cleaned[cleaned.length - 1];
      if (last && last.type === "text") {
        cleaned[cleaned.length - 1] = {
          type: "text",
          content: last.content + event.data.delta,
        };
      } else {
        cleaned.push({ type: "text", content: event.data.delta });
      }
      return { ...message, parts: cleaned };
    }

    case "tool_call": {
      const toolIdx = parts.findIndex((p) => p.type === "tool_call");
      if (toolIdx !== -1) {
        const existing = parts[toolIdx];
        if (existing && existing.type === "tool_call") {
          parts[toolIdx] = {
            type: "tool_call",
            steps: [...existing.steps, event.data.step],
          };
          return { ...message, parts };
        }
      }
      // Insert tool_call timeline before any text/status if possible, else append
      const firstNonStatus = parts.findIndex((p) => p.type !== "status");
      const newPart: MessagePart = { type: "tool_call", steps: [event.data.step] };
      if (firstNonStatus === -1) {
        parts.unshift(newPart);
      } else {
        parts.splice(firstNonStatus, 0, newPart);
      }
      return { ...message, parts };
    }

    case "sources": {
      const cleaned = withoutEphemeralStatus(parts);
      cleaned.push({ type: "sources", items: event.data.items });
      return { ...message, parts: cleaned };
    }

    case "card": {
      const cleaned = withoutEphemeralStatus(parts);
      cleaned.push({ type: "card", card: event.data.card });
      return { ...message, parts: cleaned };
    }

    case "actions": {
      const cleaned = withoutEphemeralStatus(parts);
      cleaned.push({ type: "actions", items: event.data.items });
      return { ...message, parts: cleaned };
    }

    case "confirmation": {
      const cleaned = withoutEphemeralStatus(parts);
      cleaned.push({
        type: "confirmation",
        confirmationId: event.data.confirmationId,
        prompt: event.data.prompt,
        actionLabel: event.data.actionLabel,
        status: "pending",
      });
      return { ...message, parts: cleaned };
    }

    case "handoff": {
      const cleaned = withoutEphemeralStatus(parts);
      cleaned.push({
        type: "handoff",
        ticketNumber: event.data.ticketNumber,
        status: event.data.status,
        reason: event.data.reason,
      });
      return { ...message, parts: cleaned };
    }

    case "done": {
      return {
        ...message,
        id: event.data.messageId || message.id,
        parts: withoutEphemeralStatus(parts),
        isStreaming: false,
      };
    }

    case "error": {
      const cleaned = withoutEphemeralStatus(parts);
      cleaned.push({
        type: "text",
        content: `\n\n> **Error:** ${event.data.message}`,
      });
      return { ...message, parts: cleaned, isStreaming: false };
    }
  }
}
