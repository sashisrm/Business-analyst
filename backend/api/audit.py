"""
Audit log API — read-only access to the user's own audit trail.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from db.database import get_db
from db.models import AuditLog
from api.auth import get_current_user, User

router = APIRouter()


@router.get("")
async def get_audit_logs(
    project_id: int | None = Query(None),
    action: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Return audit log entries for the current user, newest first."""
    query = (
        select(AuditLog)
        .where(AuditLog.user_id == current_user.id)
        .order_by(AuditLog.created_at.desc())
    )
    if project_id is not None:
        query = query.where(AuditLog.project_id == project_id)
    if action:
        query = query.where(AuditLog.action == action)

    query = query.offset(offset).limit(limit)
    result = await db.execute(query)
    logs = result.scalars().all()

    return [
        {
            "id": log.id,
            "action": log.action,
            "project_id": log.project_id,
            "resource_type": log.resource_type,
            "resource_id": log.resource_id,
            "detail": log.detail,
            "ip_address": log.ip_address,
            "status_code": log.status_code,
            "created_at": log.created_at.isoformat() if log.created_at else None,
        }
        for log in logs
    ]
