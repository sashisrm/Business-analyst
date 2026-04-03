"""
Integrations API — configure JIRA / Azure DevOps, push stories, pull backlog.
"""

import base64
import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from db.database import get_db
from db.models import Project, JiraConfig, Message, MessageRole
from api.auth import get_current_user, User
from tools.jira_tools import JiraClient
from agents.jira_agent import (
    stream_jira_agent,
    extract_jira_push_payload,
    format_issues_as_markdown,
    format_push_result,
)

router = APIRouter()


# ── Schemas ──────────────────────────────────────────────────────────────────

class JiraConfigCreate(BaseModel):
    jira_url: str
    jira_email: str
    api_token: str
    project_key: str
    alm_type: str = "jira"


class JiraPushRequest(BaseModel):
    project_id: int
    items: list[dict]


class JiraQueryRequest(BaseModel):
    project_id: int
    query: str


# ── Helpers ───────────────────────────────────────────────────────────────────

def _encode_token(token: str) -> str:
    return base64.b64encode(token.encode()).decode()


def _decode_token(encoded: str) -> str:
    return base64.b64decode(encoded.encode()).decode()


async def _get_jira_client(project_id: int, db: AsyncSession) -> JiraClient:
    result = await db.execute(
        select(JiraConfig).where(JiraConfig.project_id == project_id, JiraConfig.is_active == True)
    )
    config = result.scalar_one_or_none()
    if not config:
        raise HTTPException(status_code=404, detail="JIRA not configured for this project")
    return JiraClient(
        base_url=config.jira_url,
        email=config.jira_email,
        api_token=_decode_token(config.api_token_encrypted),
        project_key=config.project_key,
    )


# ── Routes ────────────────────────────────────────────────────────────────────

@router.post("/{project_id}/jira")
async def configure_jira(
    project_id: int,
    payload: JiraConfigCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Save or update JIRA credentials for a project and verify the connection."""
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == current_user.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Project not found")

    # Test connection before saving
    jira = JiraClient(
        base_url=payload.jira_url,
        email=payload.jira_email,
        api_token=payload.api_token,
        project_key=payload.project_key,
    )
    test = jira.test_connection()
    if not test["connected"]:
        raise HTTPException(status_code=400, detail=f"JIRA connection failed: {test.get('error')}")

    # Upsert config
    existing_result = await db.execute(
        select(JiraConfig).where(JiraConfig.project_id == project_id)
    )
    existing = existing_result.scalar_one_or_none()

    if existing:
        existing.jira_url = payload.jira_url
        existing.jira_email = payload.jira_email
        existing.api_token_encrypted = _encode_token(payload.api_token)
        existing.project_key = payload.project_key
        existing.alm_type = payload.alm_type
        existing.is_active = True
    else:
        config = JiraConfig(
            project_id=project_id,
            jira_url=payload.jira_url,
            jira_email=payload.jira_email,
            api_token_encrypted=_encode_token(payload.api_token),
            project_key=payload.project_key,
            alm_type=payload.alm_type,
        )
        db.add(config)

    await db.commit()
    return {
        "connected": True,
        "project_name": test.get("project_name"),
        "project_key": payload.project_key,
        "alm_type": payload.alm_type,
    }


@router.get("/{project_id}/jira")
async def get_jira_config(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == current_user.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Project not found")

    config_result = await db.execute(
        select(JiraConfig).where(JiraConfig.project_id == project_id)
    )
    config = config_result.scalar_one_or_none()
    if not config:
        return {"configured": False}

    return {
        "configured": True,
        "jira_url": config.jira_url,
        "jira_email": config.jira_email,
        "project_key": config.project_key,
        "alm_type": config.alm_type,
        "is_active": config.is_active,
    }


@router.delete("/{project_id}/jira", status_code=204)
async def disconnect_jira(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == current_user.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Project not found")

    config_result = await db.execute(
        select(JiraConfig).where(JiraConfig.project_id == project_id)
    )
    config = config_result.scalar_one_or_none()
    if config:
        await db.delete(config)
        await db.commit()


@router.post("/{project_id}/jira/push")
async def push_to_jira(
    project_id: int,
    payload: JiraPushRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Push a list of backlog items to JIRA."""
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == current_user.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Project not found")

    jira = await _get_jira_client(project_id, db)
    created = jira.push_backlog(payload.items)
    return {
        "pushed": len(created),
        "items": created,
        "summary": format_push_result(created),
    }


@router.get("/{project_id}/jira/backlog")
async def get_backlog(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Pull the current backlog from JIRA."""
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == current_user.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Project not found")

    jira = await _get_jira_client(project_id, db)
    issues = jira.get_backlog()
    return {
        "count": len(issues),
        "issues": [
            {
                "key": i.get("key"),
                "summary": i.get("fields", {}).get("summary"),
                "status": i.get("fields", {}).get("status", {}).get("name"),
                "type": i.get("fields", {}).get("issuetype", {}).get("name"),
                "points": i.get("fields", {}).get("customfield_10016"),
                "assignee": (i.get("fields", {}).get("assignee") or {}).get("displayName"),
            }
            for i in issues
        ],
        "markdown": format_issues_as_markdown(issues),
    }


@router.get("/{project_id}/jira/sprint")
async def get_sprint(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Pull the active sprint issues from JIRA."""
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == current_user.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Project not found")

    jira = await _get_jira_client(project_id, db)
    issues = jira.get_active_sprint_issues()
    return {
        "count": len(issues),
        "markdown": format_issues_as_markdown(issues),
        "issues": [
            {
                "key": i.get("key"),
                "summary": i.get("fields", {}).get("summary"),
                "status": i.get("fields", {}).get("status", {}).get("name"),
                "type": i.get("fields", {}).get("issuetype", {}).get("name"),
                "points": i.get("fields", {}).get("customfield_10016"),
                "assignee": (i.get("fields", {}).get("assignee") or {}).get("displayName"),
            }
            for i in issues
        ],
    }


@router.post("/{project_id}/jira/chat")
async def jira_chat(
    project_id: int,
    payload: JiraQueryRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    SSE streaming endpoint for JIRA-related chat.
    Agent can produce jira-push blocks which are automatically executed.
    """
    proj_result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == current_user.id)
    )
    project = proj_result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Load JIRA config for context
    config_result = await db.execute(
        select(JiraConfig).where(JiraConfig.project_id == project_id)
    )
    config = config_result.scalar_one_or_none()
    jira_context = ""
    jira_client = None
    if config:
        jira_context = (
            f"JIRA URL: {config.jira_url}\n"
            f"Project Key: {config.project_key}\n"
            f"ALM Type: {config.alm_type}"
        )
        jira_client = JiraClient(
            base_url=config.jira_url,
            email=config.jira_email,
            api_token=_decode_token(config.api_token_encrypted),
            project_key=config.project_key,
        )

    project_context = f"Project: {project.name}\nDomain: {project.domain or 'General'}"
    messages = [{"role": "user", "content": payload.query}]

    async def event_generator():
        full_response = []
        try:
            async for chunk in stream_jira_agent(messages, project_context, jira_context):
                full_response.append(chunk)
                yield f"data: {json.dumps({'type': 'chunk', 'content': chunk})}\n\n"

            response_text = "".join(full_response)

            # Auto-execute jira-push if present and client is configured
            if jira_client:
                items = extract_jira_push_payload(response_text)
                if items:
                    try:
                        created = jira_client.push_backlog(items)
                        push_summary = format_push_result(created)
                        yield f"data: {json.dumps({'type': 'jira_pushed', 'content': push_summary, 'count': len(created)})}\n\n"
                    except Exception as e:
                        yield f"data: {json.dumps({'type': 'jira_error', 'content': str(e)})}\n\n"

            # Save to message history
            msg = Message(
                project_id=project_id,
                role=MessageRole.assistant,
                content=response_text,
                agent_used="jira_agent",
            )
            db.add(msg)
            await db.commit()

            yield f"data: {json.dumps({'type': 'done'})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'content': str(e)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
