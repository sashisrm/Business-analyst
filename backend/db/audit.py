"""
Audit logging helpers — write immutable AuditLog records asynchronously.
"""

import json
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from db.models import AuditLog


async def log_action(
    db: AsyncSession,
    action: str,
    user_id: Optional[int] = None,
    project_id: Optional[int] = None,
    resource_type: Optional[str] = None,
    resource_id: Optional[int] = None,
    detail: Optional[dict | str] = None,
    ip_address: Optional[str] = None,
    status_code: Optional[int] = None,
) -> None:
    """Write an audit log entry. Silently swallows errors to not break request flow."""
    try:
        detail_str = json.dumps(detail) if isinstance(detail, dict) else detail
        entry = AuditLog(
            user_id=user_id,
            project_id=project_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            detail=detail_str,
            ip_address=ip_address,
            status_code=status_code,
        )
        db.add(entry)
        await db.flush()
    except Exception:
        pass  # audit failure must never break the main request
