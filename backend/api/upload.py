import os
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from db.database import get_db
from db.models import Project, UploadedFile, KnowledgeDoc
from api.auth import get_current_user, User
from tools.data_tools import read_file_summary, summary_to_context
from tools.knowledge_tools import embed_document
from db.audit import log_action
from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

router = APIRouter()

UPLOADS_DIR = Path(__file__).parent.parent / "uploads"
UPLOADS_DIR.mkdir(exist_ok=True)

ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls", ".pdf", ".docx", ".txt"}
MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB


@router.post("/{project_id}")
@limiter.limit("10/minute")
async def upload_file(
    project_id: int,
    request: Request,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == current_user.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Project not found")

    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"File type '{suffix}' not allowed. Supported: {', '.join(ALLOWED_EXTENSIONS)}",
        )

    contents = await file.read()
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File too large (max 20MB)")

    # Save to disk
    safe_name = f"p{project_id}_{file.filename}"
    file_path = str(UPLOADS_DIR / safe_name)
    with open(file_path, "wb") as f:
        f.write(contents)

    # Determine file type category
    embed_result = {}
    if suffix in (".csv", ".xlsx", ".xls"):
        file_type = "data"
        summary = read_file_summary(file_path)
        context = summary_to_context(summary)
    elif suffix in (".pdf", ".docx", ".txt", ".md"):
        file_type = "document" if suffix in (".pdf", ".docx") else "text"
        context = f"{suffix.upper().lstrip('.')} uploaded: {file.filename}"
        # Embed into ChromaDB for RAG
        embed_result = embed_document(project_id, file_path, file.filename or "")
    else:
        file_type = "text"
        context = contents.decode("utf-8", errors="ignore")[:5000]

    # Save record to DB
    upload = UploadedFile(
        project_id=project_id,
        filename=file.filename,
        file_type=file_type,
        file_path=file_path,
        summary=context,
    )
    db.add(upload)
    await db.flush()
    await db.refresh(upload)

    # Track knowledge embedding record
    if embed_result.get("status") == "embedded":
        kdoc = KnowledgeDoc(
            project_id=project_id,
            filename=file.filename or "",
            file_path=file_path,
            chunk_count=embed_result.get("chunks", 0),
        )
        db.add(kdoc)

    await log_action(
        db,
        action="upload",
        user_id=current_user.id,
        project_id=project_id,
        resource_type="file",
        resource_id=upload.id,
        detail={"filename": upload.filename, "file_type": file_type, "embedded": embed_result.get("status") == "embedded"},
        ip_address=request.client.host if request.client else None,
        status_code=200,
    )
    await db.commit()

    return {
        "id": upload.id,
        "filename": upload.filename,
        "file_type": upload.file_type,
        "created_at": upload.created_at.isoformat() if upload.created_at else None,
        "summary_preview": context[:300] + "..." if len(context) > 300 else context,
        "embedded": embed_result.get("status") == "embedded",
        "chunks": embed_result.get("chunks", 0),
    }


@router.get("/{project_id}")
async def list_uploads(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == current_user.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Project not found")

    uploads_result = await db.execute(
        select(UploadedFile)
        .where(UploadedFile.project_id == project_id)
        .order_by(UploadedFile.created_at.desc())
    )
    uploads = uploads_result.scalars().all()
    return [
        {
            "id": u.id,
            "filename": u.filename,
            "file_type": u.file_type,
            "created_at": u.created_at.isoformat() if u.created_at else None,
        }
        for u in uploads
    ]


@router.delete("/{project_id}/{upload_id}", status_code=204)
async def delete_upload(
    project_id: int,
    upload_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == current_user.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Project not found")

    upload_result = await db.execute(
        select(UploadedFile).where(
            UploadedFile.id == upload_id, UploadedFile.project_id == project_id
        )
    )
    upload = upload_result.scalar_one_or_none()
    if not upload:
        raise HTTPException(status_code=404, detail="Upload not found")

    # Remove file from disk
    if os.path.exists(upload.file_path):
        os.remove(upload.file_path)

    await db.delete(upload)
    await db.commit()
