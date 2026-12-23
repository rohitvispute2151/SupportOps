# SupportOps

**AI-powered customer support backend and streaming web client built with FastAPI, LangChain, PostgreSQL (`pgvector`), and Vue 3.**

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.168+-009688?logo=fastapi&logoColor=white)](main.py)
[![LangChain](https://img.shields.io/badge/LangChain-LCEL-1C3C3C)](app/agents/support_agent.py)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16%20%2B%20pgvector-336791?logo=postgresql&logoColor=white)](app/core/db.py)
[![Vue 3](https://img.shields.io/badge/Vue-3.5%20%2B%20TypeScript-4FC08D?logo=vuedotjs&logoColor=white)](frontend/package.json)

SupportOps investigates customer support requests against a hybrid knowledge base and live relational business records (orders, subscriptions, invoices, payments, refunds, and tickets), verifies every draft reply against retrieved evidence before returning it, and streams investigation progress and responses over Server-Sent Events (SSE).

---

## Overview

SupportOps is designed for SaaS and subscription-based customer support workflows where generic LLM chatbots fail because they lack account context or hallucinate order IDs, prices, and policy rules.

### Core Capabilities
- **Hybrid Knowledge Base Retrieval**: Combines `pgvector` HNSW cosine similarity search with PostgreSQL `tsvector` full-text search fused via Reciprocal Rank Fusion (RRF), preceded by optional Gemini query rewriting.
- **Customer-Scoped Tool Calling**: A LangChain LCEL tool-calling loop (`SupportOpsPipeline`) queries only the authenticated customer's records (`Customer`, `Subscription`, `Order`, `Invoice`, `Payment`, `Refund`, `Ticket`).
- **Two-Stage Response Verification**: Runs deterministic identifier/currency grounding checks followed by a structured LLM semantic verifier (`verify_and_finalize_response`) before finalizing or streaming tokens to the user.
- **Automatic & Idempotent Escalation**: Creates support tickets with AI investigation summaries (`ai_summary`, `ai_findings`) when the agent or verifier determines human review is needed, with idempotency deduplication.
- **Real-Time SSE Streaming**: Streams sanitized progress statuses, general step summaries, KB sources, escalation handoff banners, and token deltas to the Vue 3 chat interface.

---

## Key Features

### AI & Retrieval Pipeline
- **Query Rewriting** ([`app/services/kb_service.py`](app/services/kb_service.py)): Rewrites conversational queries into search-oriented queries using `ChatGoogleGenerativeAI` when `QUERY_REWRITE=True`.
- **Hybrid RRF Search** ([`app/services/kb_service.py`](app/services/kb_service.py)): Executes `KBChunk.embedding.cosine_distance` and `KBChunk.search_vector` (`websearch_to_tsquery` + `ts_rank_cd`) concurrently via `asyncio.gather`, merging results with `1 / (60 + rank)`.
- **LCEL Agent Loop** ([`app/agents/support_agent.py`](app/agents/support_agent.py)): Uses `ChatPromptTemplate | llm.bind_tools(tools)` (up to `max_iterations=8`, without LangGraph) with bounded tool timeouts (`TOOL_TIMEOUT_SECONDS`) and exponential-backoff retries (`retry_with_backoff`).
- **Evidence Grounding & Verification** ([`app/agents/verifier.py`](app/agents/verifier.py)):
  - *Deterministic checks*: Verifies evidence exists and checks regex-extracted identifiers (`ORD-`, `INV-`, `TKT-`, `SKU-`, `UI-`, `$...`) against the retrieved evidence corpus and user prompt.
  - *Semantic check*: Evaluates claim alignment with `ChatGoogleGenerativeAI(..., temperature=0.0).with_structured_output(SemanticVerificationOutput)` (`confidence >= 0.6`).
  - *Actions*: Accepts the reply, requests clarification, or auto-escalates to a support ticket.

### Backend & Production Readiness
- **Authentication** ([`app/core/security.py`](app/core/security.py)): Scrypt password hashing (`hashlib.scrypt` + `hmac.compare_digest`) and JWT bearer tokens (`PyJWT`).
- **Rate Limiting** ([`app/core/rate_limit.py`](app/core/rate_limit.py)): Async in-memory sliding-window rate limiter keyed by `customer_id` on `/api/v1/chat` and client IP on `/api/v1/auth/*`.
- **Structured Logging & Request IDs** ([`app/core/logging.py`](app/core/logging.py), [`main.py`](main.py)): Single-line JSON logs with `ContextVar`-propagated `request_id` (`X-Request-ID` header).
- **Database Pooling & Health Probes** ([`app/core/db.py`](app/core/db.py), [`app/api/routes/health.py`](app/api/routes/health.py)): Configurable `asyncpg` pool (`DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_POOL_TIMEOUT`, `DB_POOL_RECYCLE`, `DB_POOL_PRE_PING`), `/health/live`, and `/health/ready`.
- **Audit Logging** ([`app/services/audit_service.py`](app/services/audit_service.py)): Persists AI actions, escalations, and customer message feedback (`up`/`down`) in `audit_logs`.

### Frontend (`frontend/`)
- **Vue 3 + TypeScript + Pinia + Tailwind CSS v4**:
  - Streaming chat view ([`ChatView.vue`](frontend/src/views/ChatView.vue), [`ChatComposer.vue`](frontend/src/components/chat/ChatComposer.vue), [`useChatStream.ts`](frontend/src/composables/useChatStream.ts), [`sseParser.ts`](frontend/src/api/sseParser.ts)) with abort/stop support.
  - Live Context side panel ([`ContextPanel.vue`](frontend/src/components/layout/ContextPanel.vue)) displaying live status updates, general progress steps, and entity cards.
  - Customer ticket history ([`MyTicketsView.vue`](frontend/src/views/MyTicketsView.vue)) and mock-mode support (`MockSupportApiClient` when `VITE_USE_MOCKS !== "false"`).

---

## System Architecture

```mermaid
flowchart LR
    UI["Vue 3 Frontend<br/>(ChatView / ContextPanel)"] -->|"POST /api/v1/chat<br/>(Accept: text/event-stream or JSON)"| API["FastAPI App<br/>(main.py + Request-ID + Rate Limit)"]
    API --> Auth["Auth Routes<br/>(/api/v1/auth/*)"]
    API --> Conv["Conversations & Tickets<br/>(/api/v1/conversations, /tickets)"]
    API --> Health["Health Probes<br/>(/health/live, /health/ready)"]
    API --> Agent["SupportOpsPipeline<br/>(LangChain LCEL Loop)"]

    Agent -->|"rewrite_query / chat / verifier"| Gemini["Google Gemini API<br/>(ChatGoogleGenerativeAI &<br/>GoogleGenerativeAIEmbeddings)"]
    Agent --> Tools["Customer-Scoped Tools<br/>(tools.py)"]
    Agent --> Verifier["Two-Stage Verifier<br/>(verifier.py)"]

    Tools -->|"Hybrid RRF Search"| KB["kb_service.py"]
    Tools -->|"Account Lookups"| Cust["customer_service.py"]
    Tools -->|"Idempotent Escalation"| Tkt["ticket_service.py"]

    KB --> PG[("PostgreSQL 16 + pgvector<br/>(HNSW + GIN tsvector + Relational Tables)")]
    Cust --> PG
    Tkt --> PG
    Verifier --> Tkt
    Agent --> Audit["audit_service.py / conversation_service.py"] --> PG
```

---

## Core Workflows

### Streaming Chat & Verification Flow (`POST /api/v1/chat`)

```mermaid
sequenceDiagram
    autonumber
    participant C as ChatComposer / useChatStream
    participant R as FastAPI (/api/v1/chat)
    participant P as SupportOpsPipeline
    participant T as LangChain Tools
    participant V as Verifier (verifier.py)
    participant DB as PostgreSQL + pgvector

    C->>R: POST /api/v1/chat (Accept: text/event-stream)
    R->>P: run_support_agent_stream()
    P-->>C: event: status ("Understanding your request...")
    P->>DB: rewrite_query(), load history, save user message
    P-->>C: event: status ("Investigating your issue...")

    loop Up to max_iterations (8)
        P->>P: chain.astream(input, history, scratchpad)
        alt Model requests tool_calls
            P-->>C: event: status (friendly step label)
            P->>T: _execute_tool_with_timeout(name, args)
            T->>DB: Query KB (pgvector + FTS) or customer records
            T-->>P: Tool result
            P-->>C: event: tool_call (sanitized display name, summary, durationMs)
            P->>P: Record evidence_items & sources_by_doc
        else Model returns draft_reply
            P->>P: Capture draft_reply and exit loop
        end
    end

    P-->>C: event: status ("Verifying response against evidence...")
    P->>V: verify_and_finalize_response(draft_reply, evidence_items)
    V->>V: run_deterministic_checks() + run_semantic_verification()
    opt Auto-escalated
        V->>DB: create_support_ticket() (idempotent)
        P-->>C: event: handoff (ticketNumber, status, reason)
    end
    opt KB sources present
        P-->>C: event: sources
    end
    P-->>C: event: token (verified reply deltas)
    P->>DB: Save assistant message, audit log, commit
    P-->>C: event: done (conversationId, messageId)
```

---

## Technology Stack

| Technology | Purpose | Where Used |
| :--- | :--- | :--- |
| **FastAPI** (`fastapi[standard]`) | Async HTTP API, dependency injection, SSE `StreamingResponse` | [`main.py`](main.py), [`app/api/`](app/api/) |
| **SQLAlchemy 2 (Async)** + **asyncpg** | Async ORM, connection pooling, PostgreSQL driver | [`app/core/db.py`](app/core/db.py), [`app/models/`](app/models/) |
| **PostgreSQL 16 + pgvector** | Relational storage, `Vector(1536)` HNSW index, `TSVECTOR` GIN index | [`app/models/knowledge.py`](app/models/knowledge.py), [`docker-compose.yml`](docker-compose.yml) |
| **Alembic** | Database schema migrations | [`migrations/`](migrations/), [`alembic.ini`](alembic.ini) |
| **LangChain Core & Text Splitters** | LCEL runnable composition, tool schemas, `RecursiveCharacterTextSplitter` | [`app/agents/`](app/agents/), [`app/services/ingest_service.py`](app/services/ingest_service.py) |
| **langchain-google-genai** | Gemini chat, structured verification, and `models/gemini-embedding-001` | [`support_agent.py`](app/agents/support_agent.py), [`kb_service.py`](app/services/kb_service.py), [`verifier.py`](app/agents/verifier.py) |
| **PyJWT** + **hashlib.scrypt** | JWT access tokens and password hashing | [`app/core/security.py`](app/core/security.py) |
| **Pydantic v2** | Request/response validation and tool `args_schema` validation | [`app/schemas/`](app/schemas/), [`app/agents/tools.py`](app/agents/tools.py) |
| **Vue 3, Vite, Pinia, Tailwind CSS v4** | Customer support SPA, SSE parser, markdown rendering | [`frontend/`](frontend/) |
| **Vitest** + **unittest** | Frontend unit tests and backend SSE/resilience unit tests | [`frontend/src/utils/__tests__/`](frontend/src/utils/__tests__/), [`tests/`](tests/) |

---


## Getting Started

### Option A: Docker Compose (API + PostgreSQL)

1. **Prerequisites**: Docker and Docker Compose, plus a valid `GOOGLE_API_KEY`.
2. **Create `.env`** in `SupportOps/` (see [Environment Configuration](#environment-configuration)).
3. **Start PostgreSQL and the API**:
   ```bash
   docker compose up --build -d
   ```
4. **Run migrations and seed sample data**:
   ```bash
   docker compose exec api .venv/bin/alembic upgrade head
   docker compose exec api .venv/bin/python scripts/seed_data.py
   ```
5. **Verify health**:
   - Liveness: `http://localhost:8000/health/live`
   - Readiness: `http://localhost:8000/health/ready`
   - Swagger UI: `http://localhost:8000/docs`

### Option B: Local Development (Backend + Frontend)

1. **Prerequisites**: Python 3.11+, [`uv`](https://docs.astral.sh/uv/), PostgreSQL 16 with `pgvector` extension enabled, Node.js / Bun (for frontend).
2. **Install backend dependencies**:
   ```bash
   cd SupportOps
   uv sync
   ```
3. **Configure `.env`** in `SupportOps/` with `DATABASE_URL`, `JWT_SECRET_KEY`, `JWT_ALGORITHM`, `JWT_ACCESS_TOKEN_EXPIRE_MINUTES`, and `GOOGLE_API_KEY`.
4. **Run database migrations and seed data**:
   ```bash
   uv run alembic upgrade head
   uv run python scripts/seed_data.py
   ```
5. **Start the FastAPI backend**:
   ```bash
   uv run uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```
6. **Start the Vue 3 frontend** (in a separate terminal):
   ```bash
   cd SupportOps/frontend
   npm install
   # Set VITE_USE_MOCKS=false in frontend/.env.local to connect to the live backend
   npm run dev
   ```
   Access the frontend at `http://localhost:5173` and OpenAPI docs at `http://localhost:8000/docs`.

---

## Environment Configuration

### Backend (`SupportOps/.env`)

| Variable | Purpose | Required | Example |
| :--- | :--- | :--- | :--- |
| `DATABASE_URL` | Async PostgreSQL connection string (`asyncpg`) | Yes | `postgresql+asyncpg://supportops:supportops@localhost:5432/supportops` |
| `GOOGLE_API_KEY` | Google Gemini API key used by `langchain-google-genai` | Yes | `your-google-api-key` |
| `JWT_SECRET_KEY` | Secret key for signing JWT access tokens | Yes | `change-me-in-production` |
| `JWT_ALGORITHM` | JWT signing algorithm | Yes | `HS256` |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | Access token TTL in minutes | Yes | `60` |
| `APP_NAME` | Application display name | No (default `SupportOps`) | `SupportOps` |
| `ENVIRONMENT` | Runtime environment label | No (default `development`) | `production` |
| `DEBUG` | Enable SQLAlchemy SQL echo logging | No (default `false`) | `false` |
| `LOG_LEVEL` | Root logger level | No (default `INFO`) | `INFO` |
| `DEFAULT_CHAT_MODEL` | Gemini model for agent, rewrite, and verifier | No (default `gemini-3.5-flash-lite`) | `gemini-3.5-flash-lite` |
| `EMBEDDING_MODEL` | Gemini embedding model | No (default `models/gemini-embedding-001`) | `models/gemini-embedding-001` |
| `EMBEDDING_DIMENSIONS` | Truncated embedding vector size | No (default `1536`) | `1536` |
| `QUERY_REWRITE` | Enable LLM query rewriting before KB search | No (default `true`) | `true` |
| `TOP_K` | Default KB search result count | No (default `15`) | `15` |
| `DB_POOL_SIZE` | SQLAlchemy connection pool size | No (default `10`) | `10` |
| `DB_MAX_OVERFLOW` | Max overflow connections above pool size | No (default `5`) | `5` |
| `TOOL_TIMEOUT_SECONDS` | Per-tool execution timeout | No (default `10.0`) | `10.0` |
| `RATE_LIMIT_CHAT_REQUESTS` | Max `/chat` requests per window | No (default `20`) | `20` |
| `RATE_LIMIT_AUTH_REQUESTS` | Max `/auth` requests per IP per window | No (default `15`) | `15` |

### Frontend (`SupportOps/frontend/.env.local`)

| Variable | Purpose | Required | Example |
| :--- | :--- | :--- | :--- |
| `VITE_USE_MOCKS` | Use `MockSupportApiClient` unless explicitly `"false"` | No (default `true`) | `false` |
| `VITE_API_BASE_URL` | Backend API base URL | No (default `http://localhost:8000`) | `http://localhost:8000` |

---

## API Documentation

All versioned endpoints are mounted under `/api/v1`. Health endpoints are mounted at `/health`.

| Method | Endpoint | Purpose | Auth | Rate Limit |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/health/live` | Liveness probe | None | None |
| `GET` | `/health/ready` | Readiness probe (`SELECT 1` DB check) | None | None |
| `POST` | `/api/v1/auth/signup` | Register customer & issue JWT | None | IP-based |
| `POST` | `/api/v1/auth/signin` | Authenticate customer & issue JWT | None | IP-based |
| `GET` | `/api/v1/auth/me` | Return authenticated customer profile | Bearer JWT | None |
| `POST` | `/api/v1/chat` | Run agent (JSON or SSE if `Accept: text/event-stream`) | Bearer JWT | Customer-based |
| `POST` | `/api/v1/feedback` | Record `up`/`down` feedback on a message | Bearer JWT | None |
| `GET` | `/api/v1/conversations` | List customer conversations (`limit`, `offset`) | Bearer JWT | None |
| `GET` | `/api/v1/conversations/{conversation_id}/messages` | Get messages for a customer-owned conversation | Bearer JWT | None |
| `GET` | `/api/v1/tickets` | List customer tickets (`status`, `limit`, `offset`) | Bearer JWT | None |
| `GET` | `/api/v1/tickets/{ticket_id}` | Get customer ticket & public thread messages | Bearer JWT | None |


### Example: `POST /api/v1/chat`

**Request** (`Accept: application/json` or `Accept: text/event-stream`):
```json
{
  "conversation_id": null,
  "channel": "chat",
  "input_text": "My renewal payment failed. Can you check why?",
  "idempotency_key": "req-001"
}
```

**JSON Response (`200 OK`)**: Returns `ChatResponseModel` with `conversation_id`, `message_id`, `reply`, `ticket_id`, `escalated`, `sources`, `evidence`, `verification`, `metadata`, and `created_at`.

**SSE Stream (`Accept: text/event-stream`)**: Emits `status`, `tool_call`, `handoff` (when escalated), `sources`, `token`, `done`, and `error` frames.

---


## AI Architecture and Design Decisions

- **Direct LangChain LCEL instead of LangGraph**: [`SupportOpsPipeline`](app/agents/support_agent.py) implements an explicit `for _ in range(self.max_iterations)` loop over `ChatPromptTemplate | llm.bind_tools(tools)`, keeping full control over per-tool timeouts, evidence extraction, and SSE event emission.
- **Chunking & Embeddings**: [`ingest_service.py`](app/services/ingest_service.py) splits documents using `RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)` and embeds batches of 50 with `models/gemini-embedding-001` at `1536` dimensions.
- **Sanitized Progress Streaming**: [`astream_progress`](app/agents/support_agent.py) maps internal Python tool names to general display labels (`_TOOL_DISPLAY_NAMES`, e.g., `"Knowledge Base"`, `"Orders"`, `"Billing & Payments"`) before emitting `tool_call` SSE events to [`ContextPanel.vue`](frontend/src/components/layout/ContextPanel.vue).
- **Post-Loop Verification Before Token Streaming**: Because `verify_and_finalize_response` can replace an ungrounded `draft_reply` with a clarification or escalation message, `astream_progress` buffers the draft text during `chain.astream`, runs deterministic + semantic verification once after the tool loop exits, and then streams the verified reply as `token` deltas.

---

## Testing & Evaluation

### Frontend Tests & Build
```bash
cd SupportOps/frontend
npm test        # Vitest unit tests (sseParser, messageReducer, confirmationFlow)
npm run build   # vue-tsc typecheck + Vite production build
```

### Backend Unit Tests
```bash
cd SupportOps
uv run python -m unittest discover -s tests -v
```
Includes [`tests/test_chat_sse.py`](tests/test_chat_sse.py) and [`tests/test_production_readiness.py`](tests/test_production_readiness.py) (mocked LLM/DB unit tests for SSE streaming, rate limiting, backoff retries, tool timeouts, input validation, idempotency, structured logging, and health probes).

### Agent & Semantic Search Evaluation
```bash
cd SupportOps
uv run python -m scripts.run_eval --email lmorgan@example.com --out evals/results_lmorgan.json
```
Runs 22 cases from [`evals/lmorgan_eval_dataset.json`](evals/lmorgan_eval_dataset.json) against a seeded database, evaluating tool selection, ground-truth facts, safety/prompt-injection resistance, and `Hit@1`/`Hit@3`/`Hit@5`/`MRR` for hybrid KB retrieval.

---


## Contributing and License

- **Contributing**: Fork the repository, create a feature branch, ensure backend unit tests (`tests/`) and frontend tests/build (`npm test && npm run build`) pass, and open a pull request.
- **License**: No `LICENSE` file is currently present in the repository.
