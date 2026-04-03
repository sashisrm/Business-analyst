import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from db.database import get_db
from db.models import Message, MessageRole, Project, Document, DocumentType, UploadedFile, JiraConfig
from agents.orchestrator import stream_orchestrator
from agents.intent_classifier import DocType
from agents.document_agent import get_doc_label
from api.auth import get_current_user, User
from db.audit import log_action
from fastapi import Request
import base64

router = APIRouter()

_DOC_TYPE_MAP: dict[DocType, DocumentType] = {
    DocType.BRD: DocumentType.brd,
    DocType.FRD: DocumentType.frd,
    DocType.PRD: DocumentType.prd,
    DocType.USER_STORY: DocumentType.user_story,
    DocType.USER_GUIDE: DocumentType.user_guide,
}


class ChatRequest(BaseModel):
    project_id: int
    message: str


@router.post("")
@limiter.limit("20/minute")
async def chat(
    payload: ChatRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Project).where(Project.id == payload.project_id, Project.owner_id == current_user.id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Load last 20 messages for context
    history_result = await db.execute(
        select(Message)
        .where(Message.project_id == payload.project_id)
        .order_by(Message.created_at.asc())
        .limit(20)
    )
    history = history_result.scalars().all()
    messages = [{"role": m.role.value, "content": m.content} for m in history]
    messages.append({"role": "user", "content": payload.message})

    # Save user message
    user_msg = Message(
        project_id=payload.project_id,
        role=MessageRole.user,
        content=payload.message,
    )
    db.add(user_msg)
    await db.flush()

    project_context = (
        f"Project: {project.name}\n"
        f"Domain: {project.domain or 'General'}\n"
        f"Description: {project.description or ''}"
    )

    # Latest data upload context
    data_context = ""
    uploads_result = await db.execute(
        select(UploadedFile)
        .where(UploadedFile.project_id == payload.project_id, UploadedFile.file_type == "data")
        .order_by(UploadedFile.created_at.desc())
        .limit(1)
    )
    latest_upload = uploads_result.scalar_one_or_none()
    if latest_upload and latest_upload.summary:
        data_context = latest_upload.summary

    # JIRA context
    jira_context = ""
    jira_result = await db.execute(
        select(JiraConfig).where(JiraConfig.project_id == payload.project_id, JiraConfig.is_active == True)
    )
    jira_config = jira_result.scalar_one_or_none()
    if jira_config:
        jira_context = (
            f"JIRA URL: {jira_config.jira_url}\n"
            f"Project Key: {jira_config.project_key}\n"
            f"ALM Type: {jira_config.alm_type}"
        )

    async def event_generator():
        full_response: list[str] = []
        final_agent = "orchestrator"
        final_doc_type = DocType.NONE

        try:
            async for chunk, agent_name, doc_type in stream_orchestrator(
                messages, project_context, data_context, jira_context, payload.project_id
            ):
                full_response.append(chunk)
                final_agent = agent_name
                final_doc_type = doc_type
                yield f"data: {json.dumps({'type': 'chunk', 'content': chunk})}\n\n"

            assistant_content = "".join(full_response)

            # Save assistant message
            assistant_msg = Message(
                project_id=payload.project_id,
                role=MessageRole.assistant,
                content=assistant_content,
                agent_used=final_agent,
            )
            db.add(assistant_msg)

            # Auto-save generated documents to DB
            doc_id = None
            if final_doc_type != DocType.NONE and final_doc_type in _DOC_TYPE_MAP:
                doc_title = f"{get_doc_label(final_doc_type)} — {project.name}"
                doc = Document(
                    project_id=payload.project_id,
                    type=_DOC_TYPE_MAP[final_doc_type],
                    title=doc_title,
                    content=assistant_content,
                )
                db.add(doc)
                await db.flush()
                await db.refresh(doc)
                doc_id = doc.id

            await db.commit()

            if doc_id:
                yield f"data: {json.dumps({'type': 'document_saved', 'doc_id': doc_id, 'doc_type': final_doc_type.value, 'title': doc_title})}\n\n"

            # Audit log
            await log_action(
                db,
                action="chat",
                user_id=current_user.id,
                project_id=payload.project_id,
                resource_type="message",
                detail={"agent": final_agent, "doc_type": final_doc_type.value},
                ip_address=request.client.host if request.client else None,
                status_code=200,
            )
            await db.commit()

            yield f"data: {json.dumps({'type': 'done', 'agent': final_agent})}\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'content': str(e)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/{project_id}/history")
async def get_history(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == current_user.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Project not found")

    msgs_result = await db.execute(
        select(Message)
        .where(Message.project_id == project_id)
        .order_by(Message.created_at.asc())
    )
    msgs = msgs_result.scalars().all()
    return [
        {
            "id": m.id,
            "role": m.role.value,
            "content": m.content,
            "agent_used": m.agent_used,
            "created_at": m.created_at.isoformat() if m.created_at else None,
        }
        for m in msgs
    ]
