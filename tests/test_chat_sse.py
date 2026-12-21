import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import httpx
from langchain_core.messages import AIMessageChunk

import main as app_main
from app.agents.support_agent import SupportOpsPipeline, format_sse_event
from app.core.db import get_db
from app.core.security import get_current_customer
from app.schemas.chat import VerificationResult


class _FakeChain:
    def __init__(self, responses):
        self._responses = list(responses)

    async def astream(self, _inputs):
        chunks = self._responses.pop(0)
        for chunk in chunks:
            yield chunk


class TestSupportAgentSSE(unittest.IsolatedAsyncioTestCase):
    async def test_pipeline_astream_progress_emits_status_tool_sources_and_tokens(self):
        doc_id = str(uuid4())
        chunk_id = str(uuid4())
        customer_id = uuid4()
        conv_id = uuid4()

        fake_tool = MagicMock()
        fake_tool.name = "search_knowledge_base"
        fake_tool.ainvoke = AsyncMock(
            return_value=[
                {
                    "document_id": doc_id,
                    "chunk_id": chunk_id,
                    "chunk_index": 0,
                    "title": "Renewal Troubleshooting",
                    "content": "Check payment method on file.",
                    "score": 0.92,
                }
            ]
        )

        tool_call_chunk = AIMessageChunk(
            content="",
            tool_call_chunks=[
                {
                    "name": "search_knowledge_base",
                    "args": json.dumps({"query": "renewal failed"}),
                    "id": "call-1",
                    "index": 0,
                }
            ],
        )
        final_chunk_1 = AIMessageChunk(content="Please update ")
        final_chunk_2 = AIMessageChunk(content="your card.")

        fake_chain = _FakeChain([[tool_call_chunk], [final_chunk_1, final_chunk_2]])

        with (
            patch(
                "app.agents.support_agent.build_support_tools",
                return_value=[fake_tool],
            ),
            patch(
                "app.agents.support_agent.verify_and_finalize_response",
                new=AsyncMock(
                    return_value=(
                        "Please update your card.",
                        None,
                        False,
                        VerificationResult(
                            verified=True,
                            confidence=0.95,
                            deterministic_checks={"deterministic_passed": True},
                            unsupported_claims=[],
                            action_taken="accepted",
                        ),
                    )
                ),
            ),
        ):
            pipeline = SupportOpsPipeline(db=MagicMock(), customer_id=customer_id)
            pipeline.build_chain = MagicMock(return_value=fake_chain)

            events = []
            async for evt in pipeline.astream_progress(
                input_text="My renewal failed",
                history=[],
                conversation_id=conv_id,
            ):
                events.append(evt)

        event_types = [e["event"] for e in events]
        self.assertIn("status", event_types)
        self.assertIn("tool_call", event_types)
        self.assertIn("sources", event_types)
        self.assertIn("token", event_types)
        self.assertEqual(event_types[-1], "_result")

        tool_evt = next(e for e in events if e["event"] == "tool_call")
        self.assertEqual(tool_evt["data"]["step"]["toolName"], "Knowledge Base")
        self.assertTrue(tool_evt["data"]["step"]["success"])

        tokens = "".join(e["data"]["delta"] for e in events if e["event"] == "token")
        self.assertEqual(tokens, "Please update your card.")

    async def test_chat_route_returns_sse_stream_when_accept_header_set(self):
        customer_id = uuid4()
        conv_id = str(uuid4())
        msg_id = str(uuid4())

        async def _fake_stream(**_kwargs):
            yield format_sse_event("status", {"text": "Investigating your issue..."})
            yield format_sse_event("token", {"delta": "Hello!"})
            yield format_sse_event(
                "done", {"conversationId": conv_id, "messageId": msg_id}
            )

        async def _fake_customer():
            return SimpleNamespace(id=customer_id)

        async def _fake_db():
            yield MagicMock()

        app_main.app.dependency_overrides[get_current_customer] = _fake_customer
        app_main.app.dependency_overrides[get_db] = _fake_db
        try:
            with patch(
                "app.api.routes.chat.run_support_agent_stream",
                side_effect=_fake_stream,
            ):
                transport = httpx.ASGITransport(app=app_main.app)
                async with httpx.AsyncClient(
                    transport=transport, base_url="http://test"
                ) as client:
                    async with client.stream(
                        "POST",
                        "/api/v1/chat",
                        headers={"Accept": "text/event-stream"},
                        json={"input_text": "Hi"},
                    ) as res:
                        self.assertEqual(res.status_code, 200)
                        self.assertTrue(
                            res.headers["content-type"].startswith("text/event-stream")
                        )
                        body = (await res.aread()).decode("utf-8")
                        self.assertIn("event: status", body)
                        self.assertIn("event: token", body)
                        self.assertIn("event: done", body)
        finally:
            app_main.app.dependency_overrides.clear()


if __name__ == "__main__":
    unittest.main()
