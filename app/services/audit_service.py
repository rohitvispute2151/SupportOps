import uuid
from typing import Any, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import AuditLog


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
    entry = AuditLog(
        id=uuid.uuid4(),
        actor_type=actor_type,
        actor_id=actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        payload=payload or {},
    )
    db.add(entry)
    await db.flush()
