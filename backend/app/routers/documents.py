"""Document upload (admin) + listing + direct search (for testing RAG without the agent)."""
from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, UploadFile

from ..auth import Member, get_member
from ..db import get_supabase
from ..errors import BadRequest
from ..services import rag

router = APIRouter(tags=["documents"])

MAX_PDF_BYTES = 10 * 1024 * 1024  # 10 MB


@router.get("/documents")
def list_documents(doc_type: str | None = None, m: Member = Depends(get_member)):
    return rag.list_documents(get_supabase(), m, doc_type)


@router.post("/documents")
async def upload_document(
    background: BackgroundTasks,
    file: UploadFile = File(...),
    title: str = Form(...),
    doc_type: str = Form("other"),
    meeting_date: str | None = Form(None),
    m: Member = Depends(get_member),
):
    data = await file.read()
    if not data.startswith(b"%PDF"):
        raise BadRequest("Please upload a PDF file")
    if len(data) > MAX_PDF_BYTES:
        raise BadRequest("PDF is larger than 10 MB")
    db = get_supabase()
    doc = rag.create_document(db, m, title, doc_type, meeting_date or None)
    # WHY background: embedding a long PDF takes a while; we answer immediately
    # with status 'processing' and the Documents page refreshes until 'ready'.
    background.add_task(rag.process_document, db, doc, data)
    return doc


@router.delete("/documents/{document_id}")
def delete_document(document_id: str, m: Member = Depends(get_member)):
    rag.delete_document(get_supabase(), m, document_id)
    return {"deleted": True}


@router.get("/documents/search")
def search(q: str, doc_type: str | None = None, m: Member = Depends(get_member)):
    return rag.search_documents(get_supabase(), m, q, doc_type)
