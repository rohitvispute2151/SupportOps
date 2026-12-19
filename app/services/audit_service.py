from typing import Any, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession


async def log_agent_action(
    db: AsyncSession,
    actor_type: str,
    action: str,
    entity_type: str,
    entity_id: Optional[UUID] = None,
    actor_id: Optional[UUID] = None,
    payload: Optional[dict[str, Any]] = None,
) -> None:
    """Record an agent or system action in audit_logs."""
    ...
