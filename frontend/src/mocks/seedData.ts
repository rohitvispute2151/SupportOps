import type {
  CardPayload,
  ChatMessage,
  ConversationSummary,
  PaymentCardData,
  SubscriptionCardData,
} from "@/types/chat";
import type { TicketDetail } from "@/types/ticket";

export const MOCK_SUBSCRIPTION_CARD: SubscriptionCardData = {
  kind: "subscription",
  id: "sub-prem-4k-01",
  planName: "Premium 4K Ultra HD + Spatial Audio",
  status: "past_due",
  billingInterval: "month",
  priceAmount: "19.99",
  currency: "USD",
  currentPeriodEnd: "2026-12-18T00:00:00Z",
  cancelAtPeriodEnd: false,
};

export const MOCK_FAILED_PAYMENT_CARD: PaymentCardData = {
  kind: "payment",
  id: "pay-88412",
  amount: "19.99",
  currency: "USD",
  status: "failed",
  maskedMethod: "Card ending 4417",
  provider: "Stripe",
  failureCode: "insufficient_funds",
  failureMessage: "Your card has insufficient funds to complete this renewal.",
  attemptedAt: "2026-12-18T08:14:22Z",
};

export const MOCK_REFUNDED_PAYMENT_CARD: PaymentCardData = {
  kind: "payment",
  id: "pay-88301",
  amount: "19.99",
  currency: "USD",
  status: "refunded",
  maskedMethod: "Card ending 4417",
  provider: "Stripe",
  attemptedAt: "2026-11-18T08:12:00Z",
};

export const MOCK_ORDER_CARD: CardPayload = {
  kind: "order",
  id: "ord-1290",
  orderNumber: "ORD-1290",
  status: "paid",
  total: "19.99",
  currency: "USD",
  placedAt: "2026-12-18T08:10:00Z",
  itemsSummary: "Premium 4K Ultra HD + Spatial Audio (Monthly)",
};

export const MOCK_CONVERSATIONS: ConversationSummary[] = [
  {
    id: "conv-renewal-4k",
    title: "Premium 4K renewal failed",
    updatedAt: "2026-12-20T17:45:00Z",
    status: "active",
    preview: "My renewal payment failed and 4K streaming is paused.",
  },
  {
    id: "conv-household-tv",
    title: "Living room TV household prompt",
    updatedAt: "2026-12-16T14:20:00Z",
    status: "closed",
    preview: "Confirmed primary Household Wi-Fi location.",
  },
];

export const MOCK_MESSAGES_BY_CONVERSATION: Record<string, ChatMessage[]> = {
  "conv-renewal-4k": [
    {
      id: "msg-init-1",
      role: "user",
      createdAt: "2026-12-20T17:44:00Z",
      parts: [
        {
          type: "text",
          content: "Why did my Premium 4K renewal payment fail? My streams are paused.",
        },
      ],
    },
    {
      id: "msg-init-2",
      role: "assistant",
      createdAt: "2026-12-20T17:44:05Z",
      parts: [
        {
          type: "tool_call",
          steps: [
            {
              id: "step-1",
              toolName: "lookup_subscriptions",
              summary: "Checked Premium 4K Ultra HD subscription (status: past_due)",
              durationMs: 142,
              success: true,
            },
            {
              id: "step-2",
              toolName: "lookup_payments_and_invoices",
              summary: "Inspected latest Stripe charge ($19.99 on Card ending 4417)",
              durationMs: 189,
              success: true,
            },
            {
              id: "step-3",
              toolName: "search_knowledge_base",
              summary: "Retrieved KB guide: Fixing Failed Membership Payments",
              durationMs: 96,
              success: true,
            },
          ],
        },
        {
          type: "text",
          content:
            "Your **Premium 4K Ultra HD + Spatial Audio** renewal (`$19.99/mo`) is currently **past due** because the charge on **Card ending 4417** was declined with code `insufficient_funds`.\n\nHere is what you can do right away:\n- Ensure funds are available on card `4417` and retry the payment.\n- Or add a backup payment method in **Account > Billing**.",
        },
        {
          type: "card",
          card: MOCK_FAILED_PAYMENT_CARD,
        },
        {
          type: "sources",
          items: [
            {
              id: "kb-1",
              title: "Fixing Failed Membership Payments & Account Holds",
              category: "billing",
              score: 0.94,
            },
          ],
        },
        {
          type: "actions",
          items: [
            {
              id: "act-retry",
              label: "Retry payment",
              kind: "action",
              prompt: "Please retry my failed $19.99 payment on card ending 4417.",
            },
            {
              id: "act-refund",
              label: "Request refund",
              kind: "action",
              prompt: "I was charged twice last month. Please refund $19.99 to card ending 4417.",
            },
            {
              id: "act-update",
              label: "Update payment method",
              kind: "quick_reply",
              prompt: "How do I update my payment method to a different card?",
            },
          ],
        },
      ],
    },
  ],
  "conv-household-tv": [
    {
      id: "msg-hh-1",
      role: "user",
      createdAt: "2026-12-16T14:18:00Z",
      parts: [
        {
          type: "text",
          content: "My Smart TV keeps asking for a Household verification code.",
        },
      ],
    },
    {
      id: "msg-hh-2",
      role: "assistant",
      createdAt: "2026-12-16T14:18:04Z",
      parts: [
        {
          type: "text",
          content:
            "Open the app on your primary living room TV while connected to your home Wi-Fi and choose **Get Help > Manage Household > Confirm Household**.",
        },
        {
          type: "sources",
          items: [
            {
              id: "kb-3",
              title: "Managing Your Household & Traveling With Your Account",
              category: "account_access",
              score: 0.91,
            },
          ],
        },
      ],
    },
  ],
};

export const MOCK_TICKETS: TicketDetail[] = [
  {
    id: "tkt-1001",
    ticketNumber: "TKT-1001",
    subject: "Premium 4K renewal declined (insufficient_funds)",
    category: "billing",
    priority: "high",
    status: "open",
    customerName: "Elena Vance",
    customerEmail: "elena.vance@example.com",
    createdAt: "2026-12-20T16:10:00Z",
    updatedAt: "2026-12-20T17:40:00Z",
    description:
      "Customer reports 4K streaming is paused after monthly renewal attempt on card ending 4417 failed with insufficient_funds.",
    planName: "Premium 4K Ultra HD + Spatial Audio",
    subscriptionStatus: "past_due",
    aiFindings: {
      intent: "billing_failure",
      confidence: 0.95,
      suggestedAction: "Advise customer to retry payment or update card ending 4417.",
      summary:
        "Stripe payment pay-88412 ($19.99) failed with `insufficient_funds`. No duplicate charges detected.",
    },
    sourcesUsed: [
      {
        id: "kb-1",
        title: "Fixing Failed Membership Payments & Account Holds",
        category: "billing",
      },
    ],
    suggestedReply:
      "Hi Elena, I checked your Premium 4K Ultra HD subscription and confirmed the $19.99 renewal on your card ending in 4417 was declined due to insufficient funds. Once you add funds or update your card under Account > Membership & Billing, your 4K access will resume immediately.",
    messages: [
      {
        id: "tm-1",
        authorType: "customer",
        authorName: "Elena Vance",
        body: "My 4K streams stopped working today and I got a billing hold banner.",
        isInternal: false,
        createdAt: "2026-12-20T16:10:00Z",
      },
      {
        id: "tm-2",
        authorType: "ai",
        authorName: "SupportOps AI",
        body: "Checked Stripe txn pay-88412: $19.99 failed with `insufficient_funds` on card ending 4417. Subscription is `past_due`.",
        isInternal: true,
        createdAt: "2026-12-20T16:10:05Z",
      },
      {
        id: "tm-3",
        authorType: "human",
        authorName: "Marcus Chen",
        body: "Reviewing your billing hold now—looks like a simple card retry will clear it.",
        isInternal: false,
        createdAt: "2026-12-20T16:25:00Z",
      },
    ],
  },
  {
    id: "tkt-1002",
    ticketNumber: "TKT-1002",
    subject: "Error UI-800-3 buffering on Samsung Smart TV",
    category: "playback",
    priority: "urgent",
    status: "in_progress",
    customerName: "Devon Brooks",
    customerEmail: "devon.brooks@example.com",
    createdAt: "2026-12-20T14:05:00Z",
    updatedAt: "2026-12-20T15:30:00Z",
    description:
      "Playback stalls at 25% and throws Error UI-800-3 on Samsung Tizen TV despite 250 Mbps fiber.",
    planName: "Standard Ad-Free Streaming Plan",
    subscriptionStatus: "active",
    aiFindings: {
      intent: "playback_error",
      confidence: 0.89,
      suggestedAction: "Walk through TV cold-reboot and sign-out/sign-in token refresh.",
      summary: "Account is active and in good standing; issue is local TV app cache / DRM token.",
    },
    sourcesUsed: [
      {
        id: "kb-5",
        title: "Resolving Buffering, Low Quality, and Error UI-800-3",
        category: "playback",
      },
    ],
    suggestedReply:
      "Hi Devon, Error UI-800-3 usually indicates cached device data on your Smart TV. Please unplug your TV for 30 seconds, plug it back in, and sign out/back into the app under Get Help > Reload.",
    messages: [
      {
        id: "tm-4",
        authorType: "customer",
        authorName: "Devon Brooks",
        body: "Every movie freezes at 25% with UI-800-3 on my Samsung TV.",
        isInternal: false,
        createdAt: "2026-12-20T14:05:00Z",
      },
      {
        id: "tm-5",
        authorType: "ai",
        authorName: "SupportOps AI",
        body: "Verified Standard Ad-Free subscription is active. Matched KB article for UI-800-3.",
        isInternal: true,
        createdAt: "2026-12-20T14:05:03Z",
      },
    ],
  },
  {
    id: "tkt-1003",
    ticketNumber: "TKT-1003",
    subject: "Duplicate $19.99 charge refund request",
    category: "refund",
    priority: "medium",
    status: "resolved",
    customerName: "Priya Nair",
    customerEmail: "priya.nair@example.com",
    createdAt: "2026-12-19T11:20:00Z",
    updatedAt: "2026-12-19T12:00:00Z",
    description: "Requested refund for duplicate charge on card ending 4417.",
    planName: "Premium 4K Ultra HD + Spatial Audio",
    subscriptionStatus: "active",
    aiFindings: {
      intent: "refund_request",
      confidence: 0.97,
      suggestedAction: "Issue full $19.99 refund to card ending 4417.",
      summary: "Duplicate capture confirmed; refund processed.",
    },
    sourcesUsed: [
      {
        id: "kb-2",
        title: "How Membership Refunds and Duplicate Charges Work",
        category: "refund",
      },
    ],
    suggestedReply:
      "Hi Priya, your $19.99 refund has been processed and will appear on your card ending 4417 within 5-10 business days.",
    messages: [
      {
        id: "tm-6",
        authorType: "customer",
        authorName: "Priya Nair",
        body: "I see two $19.99 charges on my statement.",
        isInternal: false,
        createdAt: "2026-12-19T11:20:00Z",
      },
      {
        id: "tm-7",
        authorType: "human",
        authorName: "Aria Patel",
        body: "Refund of $19.99 has been issued to your card ending 4417.",
        isInternal: false,
        createdAt: "2026-12-19T12:00:00Z",
      },
    ],
  },
];
