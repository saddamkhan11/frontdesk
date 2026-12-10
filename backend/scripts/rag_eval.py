"""Small RAG evaluation: does retrieval find the RIGHT page?

Run after seeding:   .\\.venv\\Scripts\\python.exe -m scripts.rag_eval
For each question we know which document + page holds the answer. We check:
  * hit@1 : the top result is the right page
  * hit@5 : the right page is anywhere in the top 5 (what the LLM actually sees)
Writes the results to backend/rag_eval_report.md for the README / viva.
"""
from pathlib import Path

from app.auth import Member
from app.db import get_supabase
from app.services import rag

# (question, expected citation) — mix of English and Roman Urdu on purpose.
CASES = [
    ("What is the monthly maintenance fee?", "Bylaws 2023, page 1"),
    ("What is the late fee if I pay after the 10th?", "Bylaws 2023, page 2"),
    ("Kitchen ka tap leak ho raha hai, repair kis ki zimmedari hai?", "Bylaws 2023, page 3"),
    ("Who pays for repairs of the main water riser?", "Bylaws 2023, page 3"),
    ("Can I park a second car?", "Bylaws 2023, page 4"),
    ("Can residents order their own water tanker into the underground tank?", "Bylaws 2023, page 5"),
    ("Kya pets allowed hain building mein?", "Bylaws 2023, page 6"),
    ("What did the committee decide about water tanker charges in the August meeting?", "Minutes 12 Aug 2026, page 1"),
    ("Which company got the lift maintenance contract?", "Minutes 12 Aug 2026, page 2"),
    ("Maintenance fee kab se barh rahi hai aur kitni hogi?", "Minutes 10 Oct 2026, page 1"),
]


def main():
    db = get_supabase()
    b = db.table("buildings").select("id").eq("join_code", "GH-4821").execute().data
    if not b:
        raise SystemExit("Run `python -m scripts.seed` first.")
    member = Member(user_id="eval", building_id=b[0]["id"], role="admin", flat_number=None)

    hit1 = hit5 = 0
    lines = ["# RAG retrieval evaluation", "",
             f"Embedding model: `{rag.get_settings().embedding_model}` · top-k = 5 · building: Gulshan Heights", "",
             "| # | Question | Expected | Top result | Rank |", "|---|---|---|---|---|"]
    for i, (q, expected) in enumerate(CASES, 1):
        results = rag.search_documents(db, member, q)
        cites = [r["citation"] for r in results]
        rank = cites.index(expected) + 1 if expected in cites else None
        hit1 += rank == 1
        hit5 += rank is not None
        lines.append(f"| {i} | {q} | {expected} | {cites[0] if cites else '-'} | {rank or 'miss'} |")
        print(f"{i:2}. rank={rank or 'miss':>4}  {q}")

    n = len(CASES)
    summary = f"**hit@1: {hit1}/{n} ({100 * hit1 // n}%) · hit@5: {hit5}/{n} ({100 * hit5 // n}%)**"
    lines += ["", summary]
    Path(__file__).resolve().parent.parent.joinpath("rag_eval_report.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n" + summary.replace("**", ""))


if __name__ == "__main__":
    main()
