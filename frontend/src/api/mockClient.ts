import type { StreamHandlers, SupportApiClient } from "@/api/client";
import {
  MOCK_CONVERSATIONS,
  MOCK_FAILED_PAYMENT_CARD,
  MOCK_MESSAGES_BY_CONVERSATION,
  MOCK_ORDER_CARD,
  MOCK_REFUNDED_PAYMENT_CARD,
  MOCK_SUBSCRIPTION_CARD,
  MOCK_TICKETS,
} from "@/mocks/seedData";
import type { AuthCustomer, AuthTokenResponse, SigninPayload, SignupPayload } from "@/types/auth";
import type {
  ChatMessage,
  ChatRequestPayload,
  ConfirmRequestPayload,
  ConfirmResponsePayload,
  ConversationSummary,
  FeedbackRequestPayload,
  PaginatedConversations,
  SSEEvent,
} from "@/types/chat";
import type {
  CustomerTicketDetail,
  PaginatedCustomerTickets,
  TicketDetail,
  TicketFilters,
  TicketQueueItem,
  TicketStatus,
  TicketThreadMessage,
} from "@/types/ticket";

function sleep(ms: number, signal?: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    if (signal?.aborted) {
      reject(new DOMException("Aborted", "AbortError"));
      return;
    }
    const timer = setTimeout(() => {
      signal?.removeEventListener("abort", onAbort);
      resolve();
    }, ms);
    const onAbort = () => {
      clearTimeout(timer);
      reject(new DOMException("Aborted", "AbortError"));
    };
    signal?.addEventListener("abort", onAbort, { once: true });
  });
}

function tokenizeText(text: string): string[] {
  return text.match(/\S+\s*/g) ?? [text];
}

export class MockSupportApiClient implements SupportApiClient {
  private conversations: ConversationSummary[] = structuredClone(MOCK_CONVERSATIONS);
  private messagesByConv: Record<string, ChatMessage[]> = structuredClone(
    MOCK_MESSAGES_BY_CONVERSATION,
  );
  private tickets: TicketDetail[] = structuredClone(MOCK_TICKETS);

  async signup(payload: SignupPayload): Promise<AuthTokenResponse> {
    await sleep(220);
    return {
      access_token: `mock-jwt-${crypto.randomUUID().slice(0, 8)}`,
      token_type: "bearer",
      customer_id: "cust-mock-001",
      email: payload.email.trim().toLowerCase(),
      full_name: payload.full_name.trim(),
    };
  }

  async signin(payload: SigninPayload): Promise<AuthTokenResponse> {
    await sleep(220);
    return {
      access_token: `mock-jwt-${crypto.randomUUID().slice(0, 8)}`,
      token_type: "bearer",
      customer_id: "cust-mock-001",
      email: payload.email.trim().toLowerCase(),
      full_name: payload.email.split("@")[0] || "Elena Vance",
    };
  }

  async getMe(): Promise<AuthCustomer> {
    await sleep(80);
    return {
      customerId: "cust-mock-001",
      email: "elena.vance@example.com",
      fullName: "Elena Vance",
    };
  }

  async streamChat(payload: ChatRequestPayload, handlers: StreamHandlers): Promise<void> {
    const convId = payload.conversation_id ?? `conv-${crypto.randomUUID().slice(0, 8)}`;
    const msgId = `msg-${crypto.randomUUID().slice(0, 8)}`;
    const lower = payload.message.toLowerCase();

    if (!this.messagesByConv[convId]) {
      this.messagesByConv[convId] = [];
      this.conversations.unshift({
        id: convId,
        title: payload.message.slice(0, 42) + (payload.message.length > 42 ? "..." : ""),
        updatedAt: new Date().toISOString(),
        status: "active",
        preview: payload.message,
      });
    }

    const emit = (event: SSEEvent) => {
      if (!handlers.signal?.aborted) {
        handlers.onEvent(event);
      }
    };

    const streamTokens = async (fullText: string) => {
      for (const token of tokenizeText(fullText)) {
        await sleep(24, handlers.signal);
        emit({ event: "token", data: { delta: token } });
      }
    };

    if (lower.includes("human") || lower.includes("escalate") || lower.includes("agent")) {
      emit({ event: "status", data: { text: "Packaging investigation findings for a specialist..." } });
      await sleep(380, handlers.signal);
      emit({
        event: "tool_call",
        data: {
          step: {
            id: "s-esc-1",
            toolName: "escalate_to_support_ticket",
            summary: "Created high-priority billing ticket with payment diagnostics",
            durationMs: 210,
            success: true,
          },
        },
      });
      await sleep(250, handlers.signal);
      await streamTokens(
        "I have escalated your case to a billing specialist along with your **Premium 4K** subscription status and Stripe failure details (`insufficient_funds`).",
      );
      emit({
        event: "handoff",
        data: {
          ticketNumber: "TKT-1042",
          status: "open",
          reason: "Customer requested human specialist for renewal billing hold.",
        },
      });
      emit({
        event: "card",
        data: {
          card: {
            kind: "ticket",
            id: "tkt-1042",
            ticketNumber: "TKT-1042",
            subject: "Premium 4K renewal hold — specialist review",
            priority: "high",
            status: "open",
            summary: "Escalated with Stripe pay-88412 diagnostics (insufficient_funds).",
          },
        },
      });
      emit({ event: "done", data: { conversationId: convId, messageId: msgId } });
      return;
    }

    if (lower.includes("refund")) {
      emit({ event: "status", data: { text: "Checking payment history and refund eligibility..." } });
      await sleep(420, handlers.signal);
      emit({
        event: "tool_call",
        data: {
          step: {
            id: "s-ref-1",
            toolName: "lookup_payments_and_invoices",
            summary: "Verified settled payment $19.99 on Card ending 4417",
            durationMs: 165,
            success: true,
          },
        },
      });
      await sleep(280, handlers.signal);
      emit({
        event: "tool_call",
        data: {
          step: {
            id: "s-ref-2",
            toolName: "search_knowledge_base",
            summary: "Checked refund eligibility policy (5-10 business days)",
            durationMs: 88,
            success: true,
          },
        },
      });
      emit({ event: "status", data: { text: "Preparing refund confirmation..." } });
      await sleep(300, handlers.signal);
      await streamTokens(
        "I found a eligible charge of **$19.99** on **Card ending 4417** (`pay-88301`). Before I submit the refund to Stripe, please confirm below.",
      );
      emit({ event: "card", data: { card: MOCK_ORDER_CARD } });
      emit({
        event: "sources",
        data: {
          items: [
            {
              id: "kb-2",
              title: "How Membership Refunds and Duplicate Charges Work",
              category: "refund",
              score: 0.96,
            },
          ],
        },
      });
      emit({
        event: "confirmation",
        data: {
          confirmationId: `conf-${crypto.randomUUID().slice(0, 8)}`,
          prompt: "Refund $19.99 to card ending 4417?",
          actionLabel: "Approve $19.99 refund",
        },
      });
      emit({ event: "done", data: { conversationId: convId, messageId: msgId } });
      return;
    }

    if (
      lower.includes("payment") ||
      lower.includes("billing") ||
      lower.includes("fail") ||
      lower.includes("card") ||
      lower.includes("retry")
    ) {
      emit({ event: "status", data: { text: "Checking your subscription..." } });
      await sleep(360, handlers.signal);
      emit({
        event: "tool_call",
        data: {
          step: {
            id: "s-bill-1",
            toolName: "lookup_subscriptions",
            summary: "Loaded Premium 4K Ultra HD + Spatial Audio (status: past_due)",
            durationMs: 134,
            success: true,
          },
        },
      });
      emit({ event: "status", data: { text: "Inspecting recent Stripe payment attempts..." } });
      await sleep(420, handlers.signal);
      emit({
        event: "tool_call",
        data: {
          step: {
            id: "s-bill-2",
            toolName: "lookup_payments_and_invoices",
            summary: "Found failed payment pay-88412 ($19.99, code: insufficient_funds)",
            durationMs: 192,
            success: true,
          },
        },
      });
      emit({ event: "status", data: { text: "Searching billing troubleshooting guides..." } });
      await sleep(300, handlers.signal);
      emit({
        event: "tool_call",
        data: {
          step: {
            id: "s-bill-3",
            toolName: "search_knowledge_base",
            summary: "Matched KB: Fixing Failed Membership Payments & Account Holds",
            durationMs: 91,
            success: true,
          },
        },
      });
      await streamTokens(
        "Your **Premium 4K Ultra HD + Spatial Audio** renewal (`$19.99/mo`) failed on **Card ending 4417** with gateway code `insufficient_funds`.\n\n- **Status:** `past_due` (4K streaming is temporarily paused)\n- **Next step:** Top up card `4417` or switch to a backup payment method to resume immediately.",
      );
      emit({ event: "card", data: { card: MOCK_SUBSCRIPTION_CARD } });
      emit({ event: "card", data: { card: MOCK_FAILED_PAYMENT_CARD } });
      emit({
        event: "sources",
        data: {
          items: [
            {
              id: "kb-1",
              title: "Fixing Failed Membership Payments & Account Holds",
              category: "billing",
              score: 0.95,
            },
          ],
        },
      });
      emit({
        event: "actions",
        data: {
          items: [
            {
              id: "act-req-refund",
              label: "Request refund",
              kind: "action",
              prompt: "Please refund $19.99 to card ending 4417.",
            },
            {
              id: "act-update-card",
              label: "Update payment method",
              kind: "quick_reply",
              prompt: "How do I update my payment method?",
            },
            {
              id: "act-talk-human",
              label: "Talk to a human",
              kind: "action",
              prompt: "Please escalate this to a human support agent.",
            },
          ],
        },
      });
      emit({ event: "done", data: { conversationId: convId, messageId: msgId } });
      return;
    }

    // Default / Playback / Plan / Account access response
    emit({ event: "status", data: { text: "Searching knowledge base and account records..." } });
    await sleep(380, handlers.signal);
    emit({
      event: "tool_call",
      data: {
        step: {
          id: "s-kb-1",
          toolName: "search_knowledge_base",
          summary: "Retrieved top streaming troubleshooting & plan articles",
          durationMs: 112,
          success: true,
        },
      },
    });
    await sleep(220, handlers.signal);
    await streamTokens(
      "I checked our **SupportOps Knowledge Base** for your request:\n\n- For **4K HDR & buffering (`UI-800-3`)**, verify at least **15 Mbps** bandwidth and HDCP 2.2 HDMI support.\n- For **Household & travel codes**, confirm your home Wi-Fi TV under **Get Help > Manage Household**.\n- For **Plan changes**, upgrades apply immediately while downgrades apply at the next billing cycle.",
    );
    emit({
      event: "sources",
      data: {
        items: [
          {
            id: "kb-5",
            title: "Resolving Buffering, Low Quality, and Error UI-800-3",
            category: "playback",
            score: 0.91,
          },
          {
            id: "kb-4",
            title: "Upgrading, Downgrading, or Pausing Your Streaming Plan",
            category: "subscription",
            score: 0.87,
          },
        ],
      },
    });
    emit({
      event: "actions",
      data: {
        items: [
          {
            id: "act-check-bill",
            label: "Check my billing status",
            kind: "quick_reply",
            prompt: "Why did my renewal payment fail?",
          },
          {
            id: "act-human",
            label: "Talk to a human",
            kind: "action",
            prompt: "Escalate to a human specialist.",
          },
        ],
      },
    });
    emit({ event: "done", data: { conversationId: convId, messageId: msgId } });
  }

  async confirmAction(payload: ConfirmRequestPayload): Promise<ConfirmResponsePayload> {
    await sleep(350);
    if (!payload.approved) {
      return {
        confirmation_id: payload.confirmation_id,
        approved: false,
        message: "Refund cancelled. No changes were made to your payment.",
      };
    }
    return {
      confirmation_id: payload.confirmation_id,
      approved: true,
      message: "Refund of $19.99 to card ending 4417 has been submitted (5-10 business days).",
      card: MOCK_REFUNDED_PAYMENT_CARD,
    };
  }

  async listConversations(limit = 15, offset = 0): Promise<PaginatedConversations> {
    await sleep(140);
    const slice = this.conversations.slice(offset, offset + limit);
    return {
      items: structuredClone(slice),
      total: this.conversations.length,
      limit,
      offset,
      hasMore: offset + slice.length < this.conversations.length,
    };
  }

  async getConversationMessages(conversationId: string): Promise<ChatMessage[]> {
    await sleep(140);
    return structuredClone(this.messagesByConv[conversationId] ?? []);
  }

  async submitFeedback(_payload: FeedbackRequestPayload): Promise<void> {
    await sleep(100);
  }

  async listMyTickets(
    status?: TicketStatus | "all",
    limit = 20,
    offset = 0,
  ): Promise<PaginatedCustomerTickets> {
    await sleep(150);
    const filtered = this.tickets.filter(
      (t) => !status || status === "all" || t.status === status,
    );
    const slice = filtered.slice(offset, offset + limit);
    return {
      items: slice.map((t) => ({
        id: t.id,
        ticketNumber: t.ticketNumber,
        subject: t.subject,
        category: t.category,
        priority: t.priority,
        status: t.status,
        channel: "chat",
        aiSummary: t.aiFindings.summary,
        resolutionSummary: null,
        createdAt: t.createdAt,
        updatedAt: t.updatedAt,
        resolvedAt: null,
      })),
      total: filtered.length,
      limit,
      offset,
      hasMore: offset + slice.length < filtered.length,
    };
  }

  async getMyTicket(ticketId: string): Promise<CustomerTicketDetail> {
    await sleep(140);
    const t = this.tickets.find((item) => item.id === ticketId);
    if (!t) {
      throw new Error(`Ticket ${ticketId} not found`);
    }
    return {
      id: t.id,
      ticketNumber: t.ticketNumber,
      subject: t.subject,
      category: t.category,
      priority: t.priority,
      status: t.status,
      channel: "chat",
      aiSummary: t.aiFindings.summary,
      resolutionSummary: null,
      createdAt: t.createdAt,
      updatedAt: t.updatedAt,
      resolvedAt: null,
      description: t.description,
      messages: t.messages
        .filter((m) => !m.isInternal)
        .map((m) => ({
          id: m.id,
          authorType: m.authorType,
          body: m.body,
          createdAt: m.createdAt,
        })),
    };
  }

  async listTickets(filters?: TicketFilters): Promise<TicketQueueItem[]> {
    await sleep(160);
    return this.tickets
      .filter((t) => {
        if (filters?.status && filters.status !== "all" && t.status !== filters.status) {
          return false;
        }
        if (filters?.priority && filters.priority !== "all" && t.priority !== filters.priority) {
          return false;
        }
        if (filters?.category && filters.category !== "all" && t.category !== filters.category) {
          return false;
        }
        return true;
      })
      .map(({ description: _d, aiFindings: _a, sourcesUsed: _s, suggestedReply: _r, messages: _m, planName: _p, subscriptionStatus: _ss, ...item }) => item);
  }

  async getTicket(ticketId: string): Promise<TicketDetail> {
    await sleep(140);
    const found = this.tickets.find((t) => t.id === ticketId);
    if (!found) {
      throw new Error(`Ticket ${ticketId} not found`);
    }
    return structuredClone(found);
  }

  async postTicketMessage(
    ticketId: string,
    body: string,
    isInternal = false,
  ): Promise<TicketThreadMessage> {
    await sleep(180);
    const found = this.tickets.find((t) => t.id === ticketId);
    if (!found) {
      throw new Error(`Ticket ${ticketId} not found`);
    }
    const msg: TicketThreadMessage = {
      id: `tm-${crypto.randomUUID().slice(0, 8)}`,
      authorType: "human",
      authorName: "Marcus Chen",
      body,
      isInternal,
      createdAt: new Date().toISOString(),
    };
    found.messages.push(msg);
    found.updatedAt = msg.createdAt;
    if (!isInternal && found.status === "open") {
      found.status = "in_progress";
    }
    return structuredClone(msg);
  }
}
