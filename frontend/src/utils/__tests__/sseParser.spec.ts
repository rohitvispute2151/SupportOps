import { describe, expect, it } from "vitest";
import { SSEStreamParser } from "@/api/sseParser";

describe("SSEStreamParser", () => {
  it("parses valid SSE frames across chunk boundaries", () => {
    const parser = new SSEStreamParser();

    const first = parser.push('event: status\ndata: {"text":"Checking"}\n\nevent: token\ndata: {"del');
    expect(first).toEqual([{ event: "status", data: { text: "Checking" } }]);

    const second = parser.push('ta":"Hello"}\n\n');
    expect(second).toEqual([{ event: "token", data: { delta: "Hello" } }]);
  });

  it("ignores unknown event types and malformed JSON defensively", () => {
    const parser = new SSEStreamParser();
    const events = parser.push(
      'event: unknown_evt\ndata: {"foo":"bar"}\n\n' +
        'event: token\ndata: {not-valid-json}\n\n' +
        'event: done\ndata: {"conversationId":"c-1","messageId":"m-1"}\n\n',
    );

    expect(events).toEqual([
      { event: "done", data: { conversationId: "c-1", messageId: "m-1" } },
    ]);
  });
});
