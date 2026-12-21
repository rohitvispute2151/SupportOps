import type { StreamHandlers, SupportApiClient } from "@/api/client";
import { SSEStreamParser } from "@/api/sseParser";
import type {
  AuthCustomer,
  AuthTokenResponse,
  CustomerMeResponse,
  SigninPayload,
  SignupPayload,
} from "@/types/auth";
import type {
  ChatMessage,
  ChatRequestPayload,
  ConfirmRequestPayload,
  ConfirmResponsePayload,
  FeedbackRequestPayload,
  PaginatedConversations,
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

interface BackendPaginatedConversations {
  items: {
    id: string;
    title: string;
    preview: string;
    status: "active" | "closed";
    updated_at: string;
  }[];
  total: number;
  limit: number;
  offset: number;
  has_more: boolean;
}

interface BackendConversationMessage {
  id: string;
  role: "user" | "assistant" | "tool" | "system";
  content: string;
  created_at: string;
}

interface BackendTicketSummary {
  id: string;
  ticket_number: string;
  subject: string;
  category?: string | null;
  priority: "low" | "medium" | "high" | "urgent";
  status: TicketStatus;
  channel: string;
  ai_summary?: string | null;
  resolution_summary?: string | null;
  created_at: string;
  updated_at: string;
  resolved_at?: string | null;
}

interface BackendPaginatedTickets {
  items: BackendTicketSummary[];
  total: number;
  limit: number;
  offset: number;
  has_more: boolean;
}

interface BackendTicketDetail extends BackendTicketSummary {
  description: string;
  messages: {
    id: string;
    author_type: string;
    body: string;
    created_at: string;
  }[];
}

export class HttpSupportApiClient implements SupportApiClient {
  constructor(private readonly baseUrl: string) {}

  private getAuthHeader(): Record<string, string> {
    if (typeof localStorage === "undefined") return {};
    const token = localStorage.getItem("supportops-jwt");
    if (!token || token === "null") return {};
    return { Authorization: `Bearer ${token}` };
  }

  private async requestJson<T>(path: string, init?: RequestInit): Promise<T> {
    const res = await fetch(`${this.baseUrl}${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...this.getAuthHeader(),
        ...(init?.headers ?? {}),
      },
    });
    if (res.status === 401 && typeof window !== "undefined") {
      localStorage.removeItem("supportops-jwt");
      localStorage.removeItem("supportops-customer");
      if (!window.location.pathname.startsWith("/login")) {
        window.location.assign("/login");
      }
    }
    if (!res.ok) {
      let detail = res.statusText;
      try {
        const body = (await res.json()) as { detail?: string };
        if (body.detail) detail = body.detail;
      } catch {
        // fallback to statusText
      }
      throw new Error(detail || `API error ${res.status}`);
    }
    if (res.status === 204) {
      return undefined as T;
    }
    return (await res.json()) as T;
  }

  signup(payload: SignupPayload): Promise<AuthTokenResponse> {
    return this.requestJson<AuthTokenResponse>("/api/v1/auth/signup", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  signin(payload: SigninPayload): Promise<AuthTokenResponse> {
    return this.requestJson<AuthTokenResponse>("/api/v1/auth/signin", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  async getMe(): Promise<AuthCustomer> {
    const res = await this.requestJson<CustomerMeResponse>("/api/v1/auth/me");
    return {
      customerId: res.customer_id,
      email: res.email,
      fullName: res.full_name,
    };
  }

  async streamChat(payload: ChatRequestPayload, handlers: StreamHandlers): Promise<void> {
    const res = await fetch(`${this.baseUrl}/api/v1/chat`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "text/event-stream",
        ...this.getAuthHeader(),
      },
      body: JSON.stringify({
        conversation_id: payload.conversation_id,
        input_text: payload.message,
      }),
      signal: handlers.signal,
    });

    if (!res.ok) {
      throw new Error(`Chat request failed (${res.status})`);
    }

    const contentType = res.headers.get("content-type") ?? "";
    if (contentType.includes("application/json")) {
      const data = (await res.json()) as {
        conversation_id: string;
        message_id: string;
        reply: string;
        ticket_id?: string | null;
        escalated?: boolean;
        sources?: { document_id: string; title: string; score?: number }[];
      };
      handlers.onEvent({ event: "token", data: { delta: data.reply } });
      if (data.sources && data.sources.length > 0) {
        handlers.onEvent({
          event: "sources",
          data: {
            items: data.sources.map((s) => ({
              id: s.document_id,
              title: s.title,
              category: "kb",
              score: s.score,
            })),
          },
        });
      }
      if (data.escalated && data.ticket_id) {
        handlers.onEvent({
          event: "handoff",
          data: {
            ticketNumber: data.ticket_id.slice(0, 8).toUpperCase(),
            status: "open",
            reason: "Escalated to human support.",
          },
        });
      }
      handlers.onEvent({
        event: "done",
        data: { conversationId: data.conversation_id, messageId: data.message_id },
      });
      return;
    }

    if (!res.body) {
      throw new Error("Empty response stream from server.");
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    const parser = new SSEStreamParser();

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      const chunk = decoder.decode(value, { stream: true });
      for (const evt of parser.push(chunk)) {
        handlers.onEvent(evt);
      }
    }
  }

  confirmAction(payload: ConfirmRequestPayload): Promise<ConfirmResponsePayload> {
    return this.requestJson<ConfirmResponsePayload>("/api/v1/chat/confirm", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  async listConversations(limit = 15, offset = 0): Promise<PaginatedConversations> {
    const res = await this.requestJson<BackendPaginatedConversations>(
      `/api/v1/conversations?limit=${limit}&offset=${offset}`,
    );
    return {
      items: res.items.map((c) => ({
        id: c.id,
        title: c.title,
        preview: c.preview,
        status: c.status,
        updatedAt: c.updated_at,
      })),
      total: res.total,
      limit: res.limit,
      offset: res.offset,
      hasMore: res.has_more,
    };
  }

  async getConversationMessages(conversationId: string): Promise<ChatMessage[]> {
    const rows = await this.requestJson<BackendConversationMessage[]>(
      `/api/v1/conversations/${conversationId}/messages`,
    );
    return rows.map((m) => ({
      id: m.id,
      role: m.role,
      createdAt: m.created_at,
      parts: [{ type: "text", content: m.content }],
    }));
  }

  async submitFeedback(payload: FeedbackRequestPayload): Promise<void> {
    await this.requestJson<unknown>("/api/v1/feedback", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  async listMyTickets(
    status?: TicketStatus | "all",
    limit = 20,
    offset = 0,
  ): Promise<PaginatedCustomerTickets> {
    const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
    if (status && status !== "all") params.set("status", status);
    const res = await this.requestJson<BackendPaginatedTickets>(
      `/api/v1/tickets?${params.toString()}`,
    );
    return {
      items: res.items.map((t) => ({
        id: t.id,
        ticketNumber: t.ticket_number,
        subject: t.subject,
        category: t.category,
        priority: t.priority,
        status: t.status,
        channel: t.channel,
        aiSummary: t.ai_summary,
        resolutionSummary: t.resolution_summary,
        createdAt: t.created_at,
        updatedAt: t.updated_at,
        resolvedAt: t.resolved_at,
      })),
      total: res.total,
      limit: res.limit,
      offset: res.offset,
      hasMore: res.has_more,
    };
  }

  async getMyTicket(ticketId: string): Promise<CustomerTicketDetail> {
    const t = await this.requestJson<BackendTicketDetail>(`/api/v1/tickets/${ticketId}`);
    return {
      id: t.id,
      ticketNumber: t.ticket_number,
      subject: t.subject,
      category: t.category,
      priority: t.priority,
      status: t.status,
      channel: t.channel,
      aiSummary: t.ai_summary,
      resolutionSummary: t.resolution_summary,
      createdAt: t.created_at,
      updatedAt: t.updated_at,
      resolvedAt: t.resolved_at,
      description: t.description,
      messages: t.messages.map((m) => ({
        id: m.id,
        authorType: m.author_type,
        body: m.body,
        createdAt: m.created_at,
      })),
    };
  }

  listTickets(filters?: TicketFilters): Promise<TicketQueueItem[]> {
    const params = new URLSearchParams();
    if (filters?.status && filters.status !== "all") params.set("status", filters.status);
    if (filters?.priority && filters.priority !== "all") params.set("priority", filters.priority);
    if (filters?.category && filters.category !== "all") params.set("category", filters.category);
    const qs = params.toString();
    return this.requestJson<TicketQueueItem[]>(`/api/v1/console/tickets${qs ? `?${qs}` : ""}`);
  }

  getTicket(ticketId: string): Promise<TicketDetail> {
    return this.requestJson<TicketDetail>(`/api/v1/console/tickets/${ticketId}`);
  }

  postTicketMessage(
    ticketId: string,
    body: string,
    isInternal = false,
  ): Promise<TicketThreadMessage> {
    return this.requestJson<TicketThreadMessage>(`/api/v1/console/tickets/${ticketId}/messages`, {
      method: "POST",
      body: JSON.stringify({ body, is_internal: isInternal }),
    });
  }
}
