"""Integration test against the REAL Supabase database (after running the seed).

Skipped by default. Run with:
    $env:RUN_INTEGRATION="1"; .\\.venv\\Scripts\\python.exe -m pytest tests/test_integration_isolation.py -v

Proves two layers of isolation:
 1. Backend: vector search for a Clifton Towers user returns ZERO Gulshan Heights chunks.
 2. Database RLS: logging in as the Clifton admin with the PUBLIC anon key and
    reading document_chunks directly returns only Clifton rows.
"""
import os

import pytest

from app.auth import Member
from app.config import get_settings

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_INTEGRATION") != "1" or not get_settings().supabase_url,
    reason="set RUN_INTEGRATION=1 and fill backend/.env (and run the seed) to run",
)


@pytest.fixture(scope="module")
def buildings():
    from app.db import get_supabase

    db = get_supabase()
    rows = db.table("buildings").select("id,join_code").in_("join_code", ["GH-4821", "CT-7350"]).execute().data
    ids = {r["join_code"]: r["id"] for r in rows}
    assert len(ids) == 2, "run `python -m scripts.seed` first"
    return db, ids["GH-4821"], ids["CT-7350"]


def test_building_b_gets_zero_results_from_building_a_documents(buildings):
    from app.services import rag

    db, gulshan, clifton = buildings
    clifton_member = Member(user_id="x", building_id=clifton, role="admin", flat_number=None)
    gulshan_docs = {d["id"] for d in db.table("documents").select("id").eq("building_id", gulshan).execute().data}

    # A question whose answer exists ONLY in Gulshan's minutes:
    results = rag.search_documents(db, clifton_member, "water tanker charges decided in the August meeting", k=20)
    assert results, "Clifton should still get its own chunks"
    assert not any(r["document_id"] in gulshan_docs for r in results)
    assert not any("Gulshan" in r["content"] for r in results)


def test_rls_blocks_direct_reads_with_public_key(buildings):
    anon_key = os.getenv("SUPABASE_ANON_KEY")
    if not anon_key:
        pytest.skip("set SUPABASE_ANON_KEY to test RLS directly")
    from supabase import create_client

    _, gulshan, clifton = buildings
    user_client = create_client(get_settings().supabase_url, anon_key)
    user_client.auth.sign_in_with_password({"email": "clifton.admin@example.com", "password": "Demo@12345"})

    chunks = user_client.table("document_chunks").select("building_id").execute().data
    assert chunks and {c["building_id"] for c in chunks} == {clifton}
    # Even asking for Gulshan's rows explicitly returns nothing:
    assert user_client.table("complaints").select("id").eq("building_id", gulshan).execute().data == []
    assert user_client.table("dues").select("id").eq("building_id", gulshan).execute().data == []
