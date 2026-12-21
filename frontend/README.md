# SupportOps Agent — Frontend

Futuristic Vue 3 + TypeScript + Tailwind CSS v4 frontend for **SupportOps Agent**.

## Setup & Scripts

```bash
bun install
bun run dev      # starts Vite dev server via Bun (bunx --bun vite)
bun run build    # type-checks with vue-tsc and builds production bundle
bun run test     # runs Vitest unit tests
bun run lint     # runs ESLint
```

## Switching from Mocks to FastAPI Backend

Copy `.env.example` to `.env` (already configured with mocks enabled by default):

```env
VITE_API_BASE_URL=http://localhost:8000
VITE_USE_MOCKS=true
```

To connect to the FastAPI backend, set `VITE_USE_MOCKS=false` and `VITE_API_BASE_URL` to your FastAPI server URL, then restart `bun run dev`.

## SSE Event Contract (`POST /api/chat`)

Request body:
```json
{ "conversation_id": "optional-uuid", "message": "Why did my payment fail?" }
```

Streamed SSE `event:` frames (`data:` is JSON):
- `status`: `{ "text": "Checking your subscription..." }`
- `token`: `{ "delta": "..." }`
- `tool_call`: `{ "step": { "id": "...", "toolName": "...", "summary": "...", "durationMs": 140, "success": true } }`
- `sources`: `{ "items": [{ "id": "...", "title": "...", "category": "billing", "score": 0.94 }] }`
- `card`: `{ "card": { "kind": "payment | subscription | order | invoice | ticket", ... } }`
- `actions`: `{ "items": [{ "id": "...", "label": "...", "kind": "action | quick_reply", "prompt": "..." }] }`
- `confirmation`: `{ "confirmationId": "...", "prompt": "...", "actionLabel": "..." }`
- `handoff`: `{ "ticketNumber": "TKT-1042", "status": "open | in_progress | resolved", "reason": "..." }`
- `done`: `{ "conversationId": "...", "messageId": "..." }`
- `error`: `{ "message": "..." }`
