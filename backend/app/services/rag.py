"""RAG = Retrieval-Augmented Generation.

Upload:  PDF -> text per page -> chunks (~700 chars, 100 overlap) -> embeddings -> pgvector
Query:   question -> embedding -> similarity search FILTERED BY building_id -> top 5 chunks
The LLM then answers ONLY from those chunks and cites "[Title, page N]".
"""
import io
from datetime import date
from functools import lru_cache

from ..auth import Member
from ..config import get_settings
from ..errors import BadRequest
from .common import DOC_TYPES, check_choice, require_admin

CHUNK_SIZE = 700
CHUNK_OVERLAP = 100


# ------------------------------------------------------------------ PDF -> text
def extract_pages(pdf_bytes: bytes) -> list[tuple[int, str]]:
    """Return [(page_number, text)], page numbers starting at 1 (as humans count)."""
    from pypdf import PdfReader  # imported here so tests that don't need it stay fast

    reader = PdfReader(io.BytesIO(pdf_bytes))
    pages = []
    for i, page in enumerate(reader.pages, start=1):
        text = " ".join((page.extract_text() or "").split())  # collapse whitespace/newlines
        if text:
            pages.append((i, text))
    return pages


# ------------------------------------------------------------------ chunking
def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """Split into ~size-char pieces that overlap by `overlap` chars.

    WHY overlap: if a rule is cut in half at a chunk border, the overlap means
    the full sentence still appears in at least one chunk.
    WHY break at a space: so we don't cut words in half.
    """
    chunks, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            space = text.rfind(" ", start + size // 2, end)
            if space != -1:
                end = space
        chunks.append(text[start:end].strip())
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return [c for c in chunks if c]


def chunk_pages(pages: list[tuple[int, str]]) -> list[dict]:
    """Chunk each page separately so every chunk has ONE exact page number to cite."""
    out = []
    for page_number, text in pages:
        for piece in chunk_text(text):
            out.append({"chunk_index": len(out), "page_number": page_number, "content": piece})
    return out


# ------------------------------------------------------------------ embeddings
@lru_cache  # loading the model takes seconds and ~500 MB RAM: do it once
def _embedder():
    from fastembed import TextEmbedding
    from fastembed.common.model_description import ModelSource, PoolingType

    name = get_settings().embedding_model
    if name == "intfloat/multilingual-e5-small":
        # Not in fastembed's built-in list, so we register its ONNX file from Hugging Face.
        try:
            TextEmbedding.add_custom_model(
                model=name, pooling=PoolingType.MEAN, normalization=True,
                sources=ModelSource(hf=name), dim=384, model_file="onnx/model.onnx",
            )
        except ValueError:
            pass  # already registered
    return TextEmbedding(name, cache_dir=get_settings().model_cache_dir)


def embed_passages(texts: list[str]) -> list[list[float]]:
    # e5 models were trained with these prefixes; using them improves matching.
    return [v.tolist() for v in _embedder().embed([f"passage: {t}" for t in texts])]


def embed_query(text: str) -> list[float]:
    return next(iter(_embedder().embed([f"query: {text}"]))).tolist()


def to_pgvector(vec: list[float]) -> str:
    """pgvector's text format: '[0.1,0.2,...]'."""
    return "[" + ",".join(f"{x:.6f}" for x in vec) + "]"


# ------------------------------------------------------------------ documents
def create_document(db, member: Member, title: str, doc_type: str, meeting_date: str | None) -> dict:
    require_admin(member)
    if not title.strip():
        raise BadRequest("Title is required")
    if meeting_date:
        date.fromisoformat(meeting_date)  # raises if not YYYY-MM-DD
    return db.table("documents").insert({
        "building_id": member.building_id, "title": title.strip(),
        "doc_type": check_choice(doc_type, DOC_TYPES, "doc_type"),
        "meeting_date": meeting_date or None, "uploaded_by": member.user_id,
        "status": "processing",
    }).execute().data[0]


def process_document(db, document: dict, pdf_bytes: bytes) -> None:
    """Runs in the background after upload. Marks the document ready/failed."""
    try:
        chunks = chunk_pages(extract_pages(pdf_bytes))
        if not chunks:
            raise BadRequest("No text found in PDF (is it a scanned image?)")
        vectors = embed_passages([c["content"] for c in chunks])
        rows = [{
            "document_id": document["id"],
            "building_id": document["building_id"],  # copied so search can filter without a join
            **c, "embedding": to_pgvector(v),
        } for c, v in zip(chunks, vectors)]
        for i in range(0, len(rows), 50):  # insert in batches to keep requests small
            db.table("document_chunks").insert(rows[i:i + 50]).execute()
        db.table("documents").update({"status": "ready", "chunk_count": len(rows), "error": None}) \
            .eq("id", document["id"]).execute()
    except Exception as exc:
        db.table("documents").update({"status": "failed", "error": str(exc)[:500]}) \
            .eq("id", document["id"]).execute()


def list_documents(db, member: Member, doc_type: str | None = None) -> list[dict]:
    q = db.table("documents").select("*").eq("building_id", member.building_id)
    if doc_type:
        q = q.eq("doc_type", check_choice(doc_type, DOC_TYPES, "doc_type"))
    return q.order("created_at", desc=True).execute().data


def delete_document(db, member: Member, document_id: str) -> None:
    require_admin(member)
    # chunks are deleted automatically (ON DELETE CASCADE)
    db.table("documents").delete().eq("id", document_id).eq("building_id", member.building_id).execute()


# ------------------------------------------------------------------ search
def citation_label(row: dict) -> str:
    """'Minutes 12 Aug 2026, page 2' for minutes, otherwise 'Bylaws 2023, page 4'."""
    if row.get("doc_type") == "minutes" and row.get("meeting_date"):
        d = date.fromisoformat(str(row["meeting_date"])[:10])
        return f"Minutes {d.day} {d.strftime('%b %Y')}, page {row['page_number']}"
    return f"{row['title']}, page {row['page_number']}"


def search_documents(db, member: Member, query: str, doc_type: str | None = None, k: int = 5) -> list[dict]:
    if not query.strip():
        raise BadRequest("Empty search query")
    params = {
        "query_embedding": to_pgvector(embed_query(query)),
        # SECURITY: the building comes from the logged-in member, NEVER from the LLM/user.
        "p_building_id": member.building_id,
        "match_count": k,
    }
    if doc_type:
        params["p_doc_type"] = check_choice(doc_type, DOC_TYPES, "doc_type")
    rows = db.rpc("match_document_chunks", params).execute().data or []
    return [{
        "citation": citation_label(r),
        "title": r["title"], "doc_type": r["doc_type"], "page_number": r["page_number"],
        "content": r["content"], "similarity": round(float(r["similarity"]), 3),
        "document_id": r["document_id"],
    } for r in rows]
