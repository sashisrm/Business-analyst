"""
Code Repository API — connect/disconnect git repos, trigger clone/pull,
view repo stats for Code Impact Analysis.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from db.database import get_db
from db.models import Project, CodeRepo
from api.auth import get_current_user
from tools.code_tools import clone_or_pull_repo, get_repo_stats, delete_repo
from datetime import datetime, timezone

router = APIRouter()


class RepoConnect(BaseModel):
    repo_url: str
    branch: str = "main"


# ── helpers ─────────────────────────────────────────────────────────────────

async def _get_project(project_id: int, user, db: AsyncSession) -> Project:
    result = await db.execute(select(Project).where(
        Project.id == project_id, Project.owner_id == user.id
    ))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


# ── endpoints ────────────────────────────────────────────────────────────────

@router.post("/{project_id}/repo")
async def connect_repo(
    project_id: int,
    body: RepoConnect,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Connect and clone a git repository for a project."""
    await _get_project(project_id, current_user, db)

    # Clone the repo
    result = clone_or_pull_repo(project_id, body.repo_url)
    if result.get("status") == "error":
        raise HTTPException(status_code=400, detail=f"Git error: {result.get('reason', 'unknown')}")

    # Upsert CodeRepo record
    existing = await db.execute(select(CodeRepo).where(CodeRepo.project_id == project_id))
    code_repo = existing.scalar_one_or_none()

    if code_repo:
        code_repo.repo_url = body.repo_url
        code_repo.branch = body.branch
        code_repo.last_synced_at = datetime.now(timezone.utc)
    else:
        code_repo = CodeRepo(
            project_id=project_id,
            repo_url=body.repo_url,
            branch=body.branch,
            last_synced_at=datetime.now(timezone.utc),
        )
        db.add(code_repo)

    await db.commit()
    await db.refresh(code_repo)

    stats = get_repo_stats(project_id)
    return {
        "status": result["status"],
        "repo_url": body.repo_url,
        "branch": body.branch,
        "code_file_count": stats.get("code_file_count", 0),
        "last_synced_at": code_repo.last_synced_at.isoformat(),
    }


@router.post("/{project_id}/repo/sync")
async def sync_repo(
    project_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Pull latest changes for the connected repo."""
    await _get_project(project_id, current_user, db)

    existing = await db.execute(select(CodeRepo).where(CodeRepo.project_id == project_id))
    code_repo = existing.scalar_one_or_none()
    if not code_repo:
        raise HTTPException(status_code=404, detail="No repository connected")

    result = clone_or_pull_repo(project_id, code_repo.repo_url)
    if result.get("status") == "error":
        raise HTTPException(status_code=400, detail=f"Git error: {result.get('reason', 'unknown')}")

    code_repo.last_synced_at = datetime.now(timezone.utc)
    await db.commit()

    stats = get_repo_stats(project_id)
    return {
        "status": "synced",
        "code_file_count": stats.get("code_file_count", 0),
        "last_synced_at": code_repo.last_synced_at.isoformat(),
    }


@router.get("/{project_id}/repo")
async def get_repo(
    project_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Get connected repo info and stats."""
    await _get_project(project_id, current_user, db)

    existing = await db.execute(select(CodeRepo).where(CodeRepo.project_id == project_id))
    code_repo = existing.scalar_one_or_none()

    if not code_repo:
        return {"configured": False}

    stats = get_repo_stats(project_id)
    return {
        "configured": True,
        "repo_url": code_repo.repo_url,
        "branch": code_repo.branch,
        "code_file_count": stats.get("code_file_count", 0),
        "cloned": stats.get("cloned", False),
        "last_synced_at": code_repo.last_synced_at.isoformat() if code_repo.last_synced_at else None,
    }


@router.delete("/{project_id}/repo")
async def disconnect_repo(
    project_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Remove the connected repo (deletes cloned files)."""
    await _get_project(project_id, current_user, db)

    existing = await db.execute(select(CodeRepo).where(CodeRepo.project_id == project_id))
    code_repo = existing.scalar_one_or_none()
    if not code_repo:
        raise HTTPException(status_code=404, detail="No repository connected")

    delete_repo(project_id)
    await db.delete(code_repo)
    await db.commit()
    return {"status": "disconnected"}


@router.get("/{project_id}/knowledge/stats")
async def get_knowledge_stats_endpoint(
    project_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Get knowledge base stats (chunk count) for a project."""
    from tools.knowledge_tools import get_knowledge_stats
    from db.models import KnowledgeDoc

    await _get_project(project_id, current_user, db)

    stats = get_knowledge_stats(project_id)

    # List embedded documents
    result = await db.execute(
        select(KnowledgeDoc).where(KnowledgeDoc.project_id == project_id)
        .order_by(KnowledgeDoc.embedded_at.desc())
    )
    docs = result.scalars().all()

    return {
        **stats,
        "documents": [
            {
                "id": d.id,
                "filename": d.filename,
                "chunk_count": d.chunk_count,
                "embedded_at": d.embedded_at.isoformat(),
            }
            for d in docs
        ],
    }


@router.delete("/{project_id}/knowledge")
async def delete_knowledge(
    project_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Remove all knowledge embeddings for a project."""
    from tools.knowledge_tools import delete_project_knowledge
    from db.models import KnowledgeDoc
    from sqlalchemy import delete as sql_delete

    await _get_project(project_id, current_user, db)

    delete_project_knowledge(project_id)
    await db.execute(sql_delete(KnowledgeDoc).where(KnowledgeDoc.project_id == project_id))
    await db.commit()
    return {"status": "deleted"}
