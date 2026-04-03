"""
Requirements CRUD API.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from db.database import get_db
from db.models import Project, Requirement, RequirementType
from api.auth import get_current_user, User

router = APIRouter()


class RequirementCreate(BaseModel):
    type: RequirementType
    title: str
    description: Optional[str] = None
    status: str = "draft"


class RequirementUpdate(BaseModel):
    type: Optional[RequirementType] = None
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None


async def _get_project(project_id: int, user: User, db: AsyncSession) -> Project:
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == user.id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("/{project_id}")
async def list_requirements(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _get_project(project_id, current_user, db)
    result = await db.execute(
        select(Requirement)
        .where(Requirement.project_id == project_id)
        .order_by(Requirement.created_at.asc())
    )
    reqs = result.scalars().all()
    return [
        {
            "id": r.id,
            "type": r.type.value,
            "title": r.title,
            "description": r.description,
            "status": r.status,
            "version": r.version,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in reqs
    ]


@router.post("/{project_id}", status_code=201)
async def create_requirement(
    project_id: int,
    body: RequirementCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _get_project(project_id, current_user, db)
    req = Requirement(
        project_id=project_id,
        type=body.type,
        title=body.title,
        description=body.description,
        status=body.status,
    )
    db.add(req)
    await db.commit()
    await db.refresh(req)
    return {
        "id": req.id,
        "type": req.type.value,
        "title": req.title,
        "description": req.description,
        "status": req.status,
        "version": req.version,
        "created_at": req.created_at.isoformat() if req.created_at else None,
    }


@router.put("/{project_id}/{req_id}")
async def update_requirement(
    project_id: int,
    req_id: int,
    body: RequirementUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _get_project(project_id, current_user, db)
    result = await db.execute(
        select(Requirement).where(Requirement.id == req_id, Requirement.project_id == project_id)
    )
    req = result.scalar_one_or_none()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found")

    if body.type is not None:
        req.type = body.type
    if body.title is not None:
        req.title = body.title
    if body.description is not None:
        req.description = body.description
    if body.status is not None:
        req.status = body.status
    req.version += 1

    await db.commit()
    await db.refresh(req)
    return {
        "id": req.id,
        "type": req.type.value,
        "title": req.title,
        "description": req.description,
        "status": req.status,
        "version": req.version,
    }


@router.delete("/{project_id}/{req_id}", status_code=204)
async def delete_requirement(
    project_id: int,
    req_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _get_project(project_id, current_user, db)
    result = await db.execute(
        select(Requirement).where(Requirement.id == req_id, Requirement.project_id == project_id)
    )
    req = result.scalar_one_or_none()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found")
    await db.delete(req)
    await db.commit()
