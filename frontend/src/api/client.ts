import type { AuthCustomer, AuthTokenResponse, SigninPayload, SignupPayload } from "@/types/auth";
import type {
  ChatMessage,
  ChatRequestPayload,
  ConfirmRequestPayload,
  ConfirmResponsePayload,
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

export interface StreamHandlers {
  onEvent: (event: SSEEvent) => void;
  signal?: AbortSignal;
}

export interface SupportApiClient {
  signup(payload: SignupPayload): Promise<AuthTokenResponse>;
  signin(payload: SigninPayload): Promise<AuthTokenResponse>;
  getMe(): Promise<AuthCustomer>;
  streamChat(payload: ChatRequestPayload, handlers: StreamHandlers): Promise<void>;
  confirmAction(payload: ConfirmRequestPayload): Promise<ConfirmResponsePayload>;
  listConversations(limit?: number, offset?: number): Promise<PaginatedConversations>;
  getConversationMessages(conversationId: string): Promise<ChatMessage[]>;
  submitFeedback(payload: FeedbackRequestPayload): Promise<void>;
  listMyTickets(
    status?: TicketStatus | "all",
    limit?: number,
    offset?: number,
  ): Promise<PaginatedCustomerTickets>;
  getMyTicket(ticketId: string): Promise<CustomerTicketDetail>;
  listTickets(filters?: TicketFilters): Promise<TicketQueueItem[]>;
  getTicket(ticketId: string): Promise<TicketDetail>;
  postTicketMessage(
    ticketId: string,
    body: string,
    isInternal?: boolean,
  ): Promise<TicketThreadMessage>;
}
