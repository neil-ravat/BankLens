"""Customer cases and bank-statement uploads."""

import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    Request,
    UploadFile,
    status,
)
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.case import Case
from app.models.document import Document
from app.services.parser import parse_document
from app.services.storage import StorageError, get_statement_storage

router = APIRouter(prefix="/cases", tags=["Cases & Documents"])
logger = logging.getLogger("banklens.cases")


# ─── Auth Dependencies ───


async def get_current_user_id(request: Request) -> str:
    """Extract authenticated user ID from request state."""
    user = getattr(request.state, "user", None)
    if not user or "sub" not in user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials not found or invalid",
        )
    return user["sub"]


# ─── Pydantic Schemas ───


class CaseCreate(BaseModel):
    """Schema for creating a customer review case."""

    name: str
    description: str = ""


class DocumentResponse(BaseModel):
    """Schema for Document list/detail response."""

    id: str
    case_id: str
    filename: str
    file_type: str
    status: str
    error_message: str | None
    doc_metadata: Dict[str, Any]
    created_at: datetime


class CaseResponse(BaseModel):
    """Schema for Case detail response."""

    id: str
    name: str
    description: str
    status: str
    classification: str | None
    confidence_score: float
    created_by: str
    created_at: datetime
    updated_at: datetime
    documents: List[DocumentResponse] = []


# ─── Background Parser Task ───


async def parse_and_update_document(doc_id: str, file_path: str, file_type: str, db_session_factory):
    """Parse document contents in a background thread and update DB record."""
    try:
        # Run the parser service
        parsed_metadata = parse_document(file_path, file_type)

        # Update Document record in a separate transaction block
        async with db_session_factory() as db:
            result = await db.execute(select(Document).where(Document.id == doc_id))
            doc = result.scalar_one_or_none()
            if doc:
                doc.status = "parsed"
                doc.doc_metadata = {
                    **(doc.doc_metadata or {}),
                    "parsed": parsed_metadata,
                }
                doc.error_message = None
                await db.commit()
    except Exception as e:
        async with db_session_factory() as db:
            result = await db.execute(select(Document).where(Document.id == doc_id))
            doc = result.scalar_one_or_none()
            if doc:
                doc.status = "failed"
                doc.error_message = str(e)
                await db.commit()


# ─── Routes ───


@router.post("", response_model=CaseResponse, status_code=201)
async def create_case(
    request: CaseCreate,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> CaseResponse:
    """Create a customer review case."""
    case = Case(
        name=request.name,
        description=request.description,
        created_by=user_id,
        status="open",
        classification=None,
        confidence_score=0.0,
    )
    db.add(case)
    await db.flush()

    return CaseResponse(
        id=case.id,
        name=case.name,
        description=case.description,
        status=case.status,
        classification=case.classification,
        confidence_score=case.confidence_score,
        created_by=case.created_by,
        created_at=case.created_at,
        updated_at=case.updated_at,
        documents=[],
    )


@router.get("", response_model=List[CaseResponse])
async def list_cases(
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> List[CaseResponse]:
    """List all cases created by the user or overall."""
    result = await db.execute(
        select(Case).order_by(Case.created_at.desc())
    )
    cases = result.scalars().all()
    
    response = []
    for case in cases:
        # Load documents
        doc_result = await db.execute(
            select(Document).where(Document.case_id == case.id)
        )
        docs = doc_result.scalars().all()
        doc_responses = [
            DocumentResponse(
                id=d.id,
                case_id=d.case_id,
                filename=d.filename,
                file_type=d.file_type,
                status=d.status,
                error_message=d.error_message,
                doc_metadata=d.doc_metadata,
                created_at=d.created_at,
            )
            for d in docs
        ]
        response.append(
            CaseResponse(
                id=case.id,
                name=case.name,
                description=case.description,
                status=case.status,
                classification=case.classification,
                confidence_score=case.confidence_score,
                created_by=case.created_by,
                created_at=case.created_at,
                updated_at=case.updated_at,
                documents=doc_responses,
            )
        )
    return response


@router.get("/{case_id}", response_model=CaseResponse)
async def get_case(
    case_id: str,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> CaseResponse:
    """Get detailed information about a specific case."""
    result = await db.execute(select(Case).where(Case.id == case_id))
    case = result.scalar_one_or_none()
    if not case:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Case not found",
        )

    doc_result = await db.execute(
        select(Document).where(Document.case_id == case_id)
    )
    docs = doc_result.scalars().all()
    doc_responses = [
        DocumentResponse(
            id=d.id,
            case_id=d.case_id,
            filename=d.filename,
            file_type=d.file_type,
            status=d.status,
            error_message=d.error_message,
            doc_metadata=d.doc_metadata,
            created_at=d.created_at,
        )
        for d in docs
    ]

    return CaseResponse(
        id=case.id,
        name=case.name,
        description=case.description,
        status=case.status,
        classification=case.classification,
        confidence_score=case.confidence_score,
        created_by=case.created_by,
        created_at=case.created_at,
        updated_at=case.updated_at,
        documents=doc_responses,
    )


@router.post("/{case_id}/documents", response_model=DocumentResponse, status_code=201)
async def upload_document(
    case_id: str,
    file: UploadFile,
    background_tasks: BackgroundTasks,
    file_type: str = "bank_statement",
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> DocumentResponse:
    """Upload a financial document to a case and run ingestion validation."""
    # 1. Verify Case exists
    case_result = await db.execute(select(Case).where(Case.id == case_id))
    if not case_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Parent case not found",
        )

    if file_type != "bank_statement":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file type. BankLens accepts bank_statement uploads only.",
        )

    safe_filename = Path(file.filename or "statement.csv").name
    if not safe_filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bank statements must be uploaded as CSV files.",
        )

    # 2. Store raw upload through the storage adapter.
    try:
        content = await file.read()
        stored = await get_statement_storage().put_bytes(content, case_id, safe_filename)
    except StorageError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        ) from e

    # 3. Create Document DB entry
    document = Document(
        case_id=case_id,
        filename=safe_filename,
        file_type=file_type,
        file_path=stored.local_path,
        status="processing",
        doc_metadata={
            "storage": {
                "backend": stored.backend,
                "key": stored.key,
                "uri": stored.uri,
                "size_bytes": stored.size_bytes,
            }
        },
    )
    db.add(document)
    await db.flush()

    # Get DB session maker factory for background execution
    from sqlalchemy.ext.asyncio import async_sessionmaker
    session_factory = async_sessionmaker(
        db.bind,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    # 4. Trigger parsing in a background task
    background_tasks.add_task(
        parse_and_update_document,
        document.id,
        stored.local_path,
        file_type,
        session_factory,
    )

    logger.info(
        "document uploaded",
        extra={
            "case_id": case_id,
            "document_id": document.id,
            "uploaded_filename": safe_filename,
            "storage_backend": stored.backend,
        },
    )

    return DocumentResponse(
        id=document.id,
        case_id=document.case_id,
        filename=document.filename,
        file_type=document.file_type,
        status=document.status,
        error_message=document.error_message,
        doc_metadata=document.doc_metadata,
        created_at=document.created_at,
    )


@router.get("/{case_id}/documents", response_model=List[DocumentResponse])
async def list_documents(
    case_id: str,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> List[DocumentResponse]:
    """List all documents uploaded to a case."""
    result = await db.execute(
        select(Document).where(Document.case_id == case_id)
    )
    docs = result.scalars().all()
    return [
        DocumentResponse(
            id=d.id,
            case_id=d.case_id,
            filename=d.filename,
            file_type=d.file_type,
            status=d.status,
            error_message=d.error_message,
            doc_metadata=d.doc_metadata,
            created_at=d.created_at,
        )
        for d in docs
    ]


@router.get("/{case_id}/documents/{doc_id}/download")
async def download_document(
    case_id: str,
    doc_id: str,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Download the raw file of an uploaded document."""
    result = await db.execute(
        select(Document).where(Document.id == doc_id, Document.case_id == case_id)
    )
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found in this case",
        )

    local_path = get_statement_storage().local_path_for(doc.file_path)
    if not Path(local_path).exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Raw file not found on disk storage",
        )

    return FileResponse(
        path=local_path,
        filename=doc.filename,
        media_type="application/octet-stream",
    )
