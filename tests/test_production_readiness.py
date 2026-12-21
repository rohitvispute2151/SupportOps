import asyncio
import json
import logging
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from pydantic import ValidationError

from app.agents.support_agent import SupportOpsPipeline
from app.agents.tools import SearchKBInput
from app.api.routes.health import liveness, readiness
from app.core.logging import StructuredJsonFormatter, request_id_ctx
from app.core.rate_limit import SlidingWindowRateLimiter
from app.core.retry import retry_with_backoff
from app.schemas.chat import ChatRequestModel
from app.services.ticket_service import create_support_ticket


class TestProductionReadiness(unittest.IsolatedAsyncioTestCase):
    async def test_rate_limiter_blocks_after_limit(self):
        limiter = SlidingWindowRateLimiter(max_requests=2, window_seconds=60)
        allowed1, _ = await limiter.check("customer:1")
        allowed2, _ = await limiter.check("customer:1")
        allowed3, retry_after = await limiter.check("customer:1")
        self.assertTrue(allowed1)
        self.assertTrue(allowed2)
        self.assertFalse(allowed3)
        self.assertGreaterEqual(retry_after, 1)

    async def test_retry_with_backoff_recovers_from_transient_error(self):
        attempts = 0

        async def flaky_call():
            nonlocal attempts
            attempts += 1
            if attempts < 3:
                raise TimeoutError("429 rate limit")
            return "ok"

        result = await retry_with_backoff(
            flaky_call, max_attempts=3, base_delay=0.01, max_delay=0.02
        )
        self.assertEqual(result, "ok")
        self.assertEqual(attempts, 3)

    async def test_tool_timeout_returns_structured_error(self):
        async def slow_tool(_args):
            await asyncio.sleep(0.5)
            return {"ok": True}

        fake_tool = MagicMock()
        fake_tool.name = "search_knowledge_base"
        fake_tool.ainvoke = slow_tool

        with (
            patch(
                "app.agents.support_agent.build_support_tools",
                return_value=[fake_tool],
            ),
            patch("app.agents.support_agent.settings.TOOL_TIMEOUT_SECONDS", 0.05),
        ):
            pipeline = SupportOpsPipeline(db=MagicMock(), customer_id=uuid4())
            res = await pipeline._execute_tool_with_timeout(
                "search_knowledge_base", {"query": "help"}
            )

        self.assertIn("error", res)
        self.assertIn("timed out", res["error"])

    def test_input_validation_rejects_blank_or_oversized_queries(self):
        with self.assertRaises(ValidationError):
            ChatRequestModel(input_text="   ")

        with self.assertRaises(ValidationError):
            ChatRequestModel(input_text="x" * 2001)

        with self.assertRaises(ValidationError):
            SearchKBInput(query="   ")

        valid = ChatRequestModel(input_text="  Billing question  ", idempotency_key="k-1")
        self.assertEqual(valid.input_text, "Billing question")
        self.assertEqual(valid.idempotency_key, "k-1")

    async def test_ticket_creation_idempotency_returns_existing_ticket(self):
        existing_id = uuid4()
        existing_ticket = SimpleNamespace(
            id=existing_id,
            ticket_number="TKT-12345678",
            status="open",
            priority="medium",
            subject="Billing issue",
            created_at=MagicMock(isoformat=lambda: "2026-12-21T00:00:00+00:00"),
        )
        execute_result = MagicMock()
        execute_result.scalar_one_or_none.return_value = existing_ticket

        db = MagicMock()
        db.execute = AsyncMock(return_value=execute_result)
        db.add = MagicMock()

        result = await create_support_ticket(
            db=db,
            customer_id=uuid4(),
            subject="Billing issue",
            description="Charged twice",
            category="billing",
            priority="medium",
            channel="chat",
            ai_summary="Duplicate charge",
            ai_findings={},
            idempotency_key="idem-abc",
        )
        self.assertEqual(result["id"], str(existing_id))
        self.assertTrue(result["deduplicated"])
        db.add.assert_not_called()

    def test_structured_json_logger_includes_request_id(self):
        formatter = StructuredJsonFormatter()
        token = request_id_ctx.set("req-abc123")
        try:
            record = logging.LogRecord(
                name="SupportOps",
                level=logging.INFO,
                pathname=__file__,
                lineno=1,
                msg="hello",
                args=(),
                exc_info=None,
            )
            payload = json.loads(formatter.format(record))
        finally:
            request_id_ctx.reset(token)
        self.assertEqual(payload["request_id"], "req-abc123")
        self.assertEqual(payload["message"], "hello")

    async def test_health_liveness_and_readiness(self):
        live = await liveness()
        self.assertEqual(live, {"status": "alive"})

        ok_db = MagicMock()
        ok_db.execute = AsyncMock(return_value=1)
        ready_ok = await readiness(db=ok_db)
        self.assertEqual(ready_ok.status_code, 200)

        bad_db = MagicMock()
        bad_db.execute = AsyncMock(side_effect=RuntimeError("db down"))
        ready_bad = await readiness(db=bad_db)
        self.assertEqual(ready_bad.status_code, 503)


if __name__ == "__main__":
    unittest.main()
