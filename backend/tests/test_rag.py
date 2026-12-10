import pytest

from app.errors import PermissionDenied
from app.services import rag


def test_chunks_respect_size_and_overlap():
    text = " ".join(f"word{i}" for i in range(400))  # ~3000 chars
    chunks = rag.chunk_text(text, size=700, overlap=100)
    assert len(chunks) > 3
    assert all(len(c) <= 700 for c in chunks)
    # overlap: the end of one chunk appears at the start of the next
    assert chunks[0].split()[-1] in chunks[1]


def test_chunk_pages_keep_page_numbers():
    chunks = rag.chunk_pages([(1, "Rule one. " * 100), (2, "Rule two.")])
    assert chunks[0]["page_number"] == 1
    assert chunks[-1]["page_number"] == 2 and chunks[-1]["content"] == "Rule two."
    assert [c["chunk_index"] for c in chunks] == list(range(len(chunks)))


def test_citation_labels():
    assert rag.citation_label({"doc_type": "bylaws", "title": "Bylaws 2023", "page_number": 4}) \
        == "Bylaws 2023, page 4"
    assert rag.citation_label({"doc_type": "minutes", "title": "x", "meeting_date": "2026-08-12",
                               "page_number": 2}) == "Minutes 12 Aug 2026, page 2"


def _fake_match(db, params):
    """Imitates match_document_chunks: returns only chunks of p_building_id."""
    return [dict(c, similarity=0.9) for c in db.rows("chunks") if c["building_id"] == params["p_building_id"]]


@pytest.fixture
def docs_db(db, monkeypatch):
    monkeypatch.setattr(rag, "embed_query", lambda q: [0.0] * 384)  # no model needed in unit tests
    db.rpc_handlers["match_document_chunks"] = _fake_match
    for b, text in [("bA", "Gulshan water tanker Rs 1500"), ("bB", "Clifton secret rule")]:
        db.rows("chunks").append({"building_id": b, "document_id": "d", "title": f"Bylaws {b}",
                                  "doc_type": "bylaws", "meeting_date": None, "page_number": 1,
                                  "chunk_index": 0, "content": text})
    return db


def test_search_always_uses_members_building(docs_db, resident, other_admin):
    """Building isolation: search is filtered by the logged-in member's building_id."""
    a = rag.search_documents(docs_db, resident, "water tanker")
    assert [r["content"] for r in a] == ["Gulshan water tanker Rs 1500"]
    assert docs_db.rpc_calls[-1][1]["p_building_id"] == "bA"

    b = rag.search_documents(docs_db, other_admin, "water tanker")
    assert all("Gulshan" not in r["content"] for r in b)
    assert docs_db.rpc_calls[-1][1]["p_building_id"] == "bB"


def test_only_admin_creates_documents(db, resident, admin):
    with pytest.raises(PermissionDenied):
        rag.create_document(db, resident, "Bylaws", "bylaws", None)
    doc = rag.create_document(db, admin, "Bylaws 2023", "bylaws", None)
    assert doc["building_id"] == "bA" and doc["status"] == "processing"
