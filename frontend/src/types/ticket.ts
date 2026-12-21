export type TicketStatus = "open" | "pending" | "in_progress" | "resolved" | "closed";
export type TicketPriority = "low" | "medium" | "high" | "urgent";

export interface TicketQueueItem {
  id: string;
  ticketNumber: string;
  subject: string;
  category: string;
  priority: TicketPriority;
  status: TicketStatus;
  customerName: string;
  customerEmail: string;
  createdAt: string;
  updatedAt: string;
}

export interface TicketThreadMessage {
  id: string;
  authorType: "customer" | "human" | "ai" | "system";
  authorName: string;
  body: string;
  isInternal: boolean;
  createdAt: string;
}

export interface TicketDetail extends TicketQueueItem {
  description: string;
  planName: string;
  subscriptionStatus: string;
  aiFindings: {
    intent: string;
    confidence: number;
    suggestedAction: string;
    summary: string;
  };
  sourcesUsed: {
    id: string;
    title: string;
    category: string;
  }[];
  suggestedReply: string;
  messages: TicketThreadMessage[];
}

export interface TicketFilters {
  status?: TicketStatus | "all";
  priority?: TicketPriority | "all";
  category?: string;
}

export interface CustomerTicketSummary {
  id: string;
  ticketNumber: string;
  subject: string;
  category?: string | null;
  priority: TicketPriority;
  status: TicketStatus;
  channel: string;
  aiSummary?: string | null;
  resolutionSummary?: string | null;
  createdAt: string;
  updatedAt: string;
  resolvedAt?: string | null;
}

export interface PaginatedCustomerTickets {
  items: CustomerTicketSummary[];
  total: number;
  limit: number;
  offset: number;
  hasMore: boolean;
}

export interface CustomerTicketDetail extends CustomerTicketSummary {
  description: string;
  messages: {
    id: string;
    authorType: string;
    body: string;
    createdAt: string;
  }[];
}
