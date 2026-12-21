export type MessageRole = "user" | "assistant" | "tool" | "system";
export type FeedbackRating = "up" | "down";

export interface TextPart {
  type: "text";
  content: string;
}

export interface StatusPart {
  type: "status";
  text: string;
}

export interface ToolCallStep {
  id: string;
  toolName: string;
  summary: string;
  durationMs: number;
  success: boolean;
  details?: string;
}

export interface ToolCallPart {
  type: "tool_call";
  steps: ToolCallStep[];
}

export interface SourceItem {
  id: string;
  title: string;
  category: string;
  score?: number;
  url?: string;
}

export interface SourcesPart {
  type: "sources";
  items: SourceItem[];
}

export interface OrderCardData {
  kind: "order";
  id: string;
  orderNumber: string;
  status: "pending" | "paid" | "fulfilled" | "cancelled" | "refunded";
  total: string;
  currency: string;
  placedAt: string;
  itemsSummary: string;
}

export interface InvoiceCardData {
  kind: "invoice";
  id: string;
  invoiceNumber: string;
  status: "draft" | "open" | "paid" | "void" | "uncollectible";
  amountDue: string;
  amountPaid: string;
  currency: string;
  dueDate: string;
}

export interface SubscriptionCardData {
  kind: "subscription";
  id: string;
  planName: string;
  status: "trialing" | "active" | "past_due" | "paused" | "canceled";
  billingInterval: "month" | "year";
  priceAmount: string;
  currency: string;
  currentPeriodEnd: string;
  cancelAtPeriodEnd: boolean;
}

export interface PaymentCardData {
  kind: "payment";
  id: string;
  amount: string;
  currency: string;
  status: "pending" | "succeeded" | "failed" | "refunded";
  maskedMethod: string;
  provider: string;
  failureCode?: string;
  failureMessage?: string;
  attemptedAt: string;
}

export interface TicketCardData {
  kind: "ticket";
  id: string;
  ticketNumber: string;
  subject: string;
  priority: "low" | "medium" | "high" | "urgent";
  status: "open" | "pending" | "in_progress" | "resolved" | "closed";
  summary: string;
}

export type CardPayload =
  | OrderCardData
  | InvoiceCardData
  | SubscriptionCardData
  | PaymentCardData
  | TicketCardData;

export interface CardPart {
  type: "card";
  card: CardPayload;
}

export interface ActionItem {
  id: string;
  label: string;
  kind: "action" | "quick_reply";
  prompt: string;
}

export interface ActionsPart {
  type: "actions";
  items: ActionItem[];
}

export type ConfirmationResolution = "pending" | "approved" | "cancelled" | "error";

export interface ConfirmationPart {
  type: "confirmation";
  confirmationId: string;
  prompt: string;
  actionLabel: string;
  status: ConfirmationResolution;
  resultMessage?: string;
}

export interface HandoffPart {
  type: "handoff";
  ticketNumber: string;
  status: "open" | "in_progress" | "resolved";
  reason: string;
}

export type MessagePart =
  | TextPart
  | StatusPart
  | ToolCallPart
  | SourcesPart
  | CardPart
  | ActionsPart
  | ConfirmationPart
  | HandoffPart;

export interface ChatMessage {
  id: string;
  role: MessageRole;
  createdAt: string;
  parts: MessagePart[];
  authorName?: string;
  feedback?: FeedbackRating;
  isStreaming?: boolean;
}

export interface ConversationSummary {
  id: string;
  title: string;
  updatedAt: string;
  status: "active" | "closed";
  preview: string;
}

export interface PaginatedConversations {
  items: ConversationSummary[];
  total: number;
  limit: number;
  offset: number;
  hasMore: boolean;
}

export type SSEEventType =
  | "status"
  | "token"
  | "tool_call"
  | "sources"
  | "card"
  | "actions"
  | "confirmation"
  | "handoff"
  | "done"
  | "error";

export type SSEEvent =
  | { event: "status"; data: { text: string } }
  | { event: "token"; data: { delta: string } }
  | { event: "tool_call"; data: { step: ToolCallStep } }
  | { event: "sources"; data: { items: SourceItem[] } }
  | { event: "card"; data: { card: CardPayload } }
  | { event: "actions"; data: { items: ActionItem[] } }
  | { event: "confirmation"; data: { confirmationId: string; prompt: string; actionLabel: string } }
  | { event: "handoff"; data: { ticketNumber: string; status: "open" | "in_progress" | "resolved"; reason: string } }
  | { event: "done"; data: { conversationId: string; messageId: string } }
  | { event: "error"; data: { message: string } };

export interface ChatRequestPayload {
  conversation_id?: string;
  message: string;
}

export interface ConfirmRequestPayload {
  confirmation_id: string;
  approved: boolean;
}

export interface ConfirmResponsePayload {
  confirmation_id: string;
  approved: boolean;
  message: string;
  card?: CardPayload;
}

export interface FeedbackRequestPayload {
  message_id: string;
  rating: FeedbackRating;
}
