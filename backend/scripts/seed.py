"""Seed the database with FICTIONAL demo data.

Run from the backend/ folder (after migrations 0001-0003):
    .\\.venv\\Scripts\\python.exe -m scripts.seed

Creates:
  * Building 1 "Gulshan Heights" (40 flats, Block A + B): bylaws + 2 minutes PDFs,
    6 technicians, 15 complaints, 3 months of dues with defaulters, 1 admin + 2 residents.
  * Building 2 "Clifton Towers" with DIFFERENT rules, to prove data isolation in the demo.
Safe to re-run: it deletes the two demo buildings first (cascade) and recreates them.
"""
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fpdf import FPDF

from app.db import get_supabase
from app.services import rag
from scripts import demo_docs

# Demo-only credentials for fictional accounts (example.com is a reserved test domain).
DEMO_PASSWORD = "Demo@12345"
USERS = {
    "gh_admin": "gulshan.admin@example.com",
    "gh_sara": "sara.b304@example.com",
    "gh_ali": "ali.a101@example.com",
    "ct_admin": "clifton.admin@example.com",
}
GH_CODE, CT_CODE = "GH-4821", "CT-7350"
OUT_DIR = Path(__file__).resolve().parent.parent / "seed_data"

random.seed(42)  # same "random" data on every run -> repeatable demo
db = get_supabase()
now = datetime.now(timezone.utc)


def days_ago(n: float) -> str:
    return (now - timedelta(days=n)).isoformat()


# ------------------------------------------------------------------ helpers
def make_pdf(pages: list[str], filename: str) -> bytes:
    """Write one PDF page per text block (so page numbers are predictable)."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    for text in pages:
        pdf.add_page()
        pdf.set_font("Helvetica", size=11)
        pdf.multi_cell(0, 6, text)
    OUT_DIR.mkdir(exist_ok=True)
    path = OUT_DIR / filename
    pdf.output(str(path))
    return path.read_bytes()


def ensure_user(email: str) -> str:
    """Create the auth user (email already confirmed) or reuse it if it exists."""
    existing = {u.email: u.id for u in db.auth.admin.list_users(page=1, per_page=1000)}
    if email in existing:
        db.auth.admin.update_user_by_id(existing[email], {"password": DEMO_PASSWORD})
        return existing[email]
    res = db.auth.admin.create_user({"email": email, "password": DEMO_PASSWORD, "email_confirm": True})
    return res.user.id


def add_document(building_id: str, admin_id: str, title: str, doc_type: str,
                 meeting_date: str | None, pages: list[str], filename: str) -> None:
    pdf_bytes = make_pdf(pages, filename)
    doc = db.table("documents").insert({
        "building_id": building_id, "title": title, "doc_type": doc_type,
        "meeting_date": meeting_date, "uploaded_by": admin_id, "status": "processing",
    }).execute().data[0]
    rag.process_document(db, doc, pdf_bytes)  # same pipeline as a real upload
    status = db.table("documents").select("status,chunk_count,error").eq("id", doc["id"]).execute().data[0]
    print(f"   {title}: {status}")


def flats() -> list[str]:
    """Block A and B, floors 1-5, 4 flats per floor = 40 flats (A-101 ... B-504)."""
    return [f"{blk}-{floor}0{n}" for blk in "AB" for floor in range(1, 6) for n in range(1, 5)]


# ------------------------------------------------------------------ main
def main():
    print("1) Users")
    ids = {k: ensure_user(e) for k, e in USERS.items()}

    print("2) Removing old demo buildings (cascade deletes their data)")
    db.table("buildings").delete().in_("join_code", [GH_CODE, CT_CODE]).execute()

    # ============================ Building 1: Gulshan Heights
    print("3) Gulshan Heights")
    gh = db.table("buildings").insert({
        "name": "Gulshan Heights", "address": "Block 13-D, Gulshan-e-Iqbal, Karachi", "join_code": GH_CODE,
    }).execute().data[0]["id"]

    db.table("memberships").insert([
        {"user_id": ids["gh_admin"], "building_id": gh, "role": "admin", "flat_number": "A-302",
         "full_name": "Kamran Siddiqui (Treasurer)", "phone": "0300-1110001", "email": USERS["gh_admin"]},
        {"user_id": ids["gh_sara"], "building_id": gh, "role": "resident", "flat_number": "B-304",
         "full_name": "Sara Ahmed", "phone": "0300-1110002", "email": USERS["gh_sara"]},
        {"user_id": ids["gh_ali"], "building_id": gh, "role": "resident", "flat_number": "A-101",
         "full_name": "Ali Raza", "phone": "0300-1110003", "email": USERS["gh_ali"]},
    ]).execute()

    techs = db.table("technicians").insert([
        {"building_id": gh, "name": "Aslam", "trade": "plumber", "phone": "0301-2220001"},
        {"building_id": gh, "name": "Bashir", "trade": "plumber", "phone": "0301-2220002"},
        {"building_id": gh, "name": "Imran", "trade": "electrician", "phone": "0301-2220003"},
        {"building_id": gh, "name": "Shahid", "trade": "carpenter", "phone": "0301-2220004"},
        {"building_id": gh, "name": "Karachi Lift Services", "trade": "lift", "phone": "021-34560000"},
        {"building_id": gh, "name": "Nasreen", "trade": "cleaning", "phone": "0301-2220006"},
    ]).execute().data
    t = {x["name"]: x["id"] for x in techs}

    # (flat, category, description, location, priority, status, technician, days ago)
    complaints = [
        ("B-304", "plumbing", "Bathroom shower leaking", "inside_flat", "medium", "resolved", "Aslam", 40),
        ("A-101", "electrical", "Corridor light on 1st floor not working", "common_area", "low", "resolved", "Imran", 30),
        ("COMMON", "lift", "Block B lift stuck between 3rd and 4th floor", "common_area", "urgent", "assigned", "Karachi Lift Services", 6),
        ("COMMON", "plumbing", "Main riser leaking near B-2nd floor stairs", "common_area", "urgent", "in_progress", "Bashir", 5),
        ("A-204", "electrical", "Sparking from main DB in Block A stairwell", "common_area", "urgent", "assigned", "Imran", 4),
        ("COMMON", "cleaning", "Garbage not collected from basement for 3 days", "common_area", "high", "open", None, 3.5),
        ("A-402", "carpentry", "Main door of flat not closing", "inside_flat", "low", "open", None, 2),
        ("B-101", "plumbing", "Kitchen sink blocked", "inside_flat", "medium", "assigned", "Aslam", 2),
        ("COMMON", "other", "Main gate motor making noise", "common_area", "medium", "open", None, 8),
        ("B-503", "plumbing", "Overhead tank overflowing onto roof", "common_area", "high", "assigned", "Bashir", 1),
        ("A-303", "electrical", "Flat wiring trips the breaker", "inside_flat", "medium", "open", None, 1),
        ("COMMON", "lift", "Block A lift door slow to close", "common_area", "medium", "resolved", "Karachi Lift Services", 20),
        ("B-202", "cleaning", "Stairs between floor 2 and 3 not cleaned", "common_area", "low", "in_progress", "Nasreen", 2.5),
        ("A-101", "plumbing", "Low water pressure in morning", "common_area", "medium", "open", None, 0.5),
        ("COMMON", "other", "Boundary wall cracked near parking", "common_area", "high", "open", None, 10),
    ]
    rows = [{
        "building_id": gh, "flat_number": f, "raised_by": ids["gh_admin"], "category": cat,
        "description": desc, "location_type": loc, "priority": pri, "status": st,
        "assigned_technician_id": t.get(tech) if tech else None,
        "created_at": days_ago(d), "updated_at": days_ago(max(d - 1, 0)),
    } for f, cat, desc, loc, pri, st, tech, d in complaints]
    inserted = db.table("complaints").insert(rows).execute().data
    db.table("complaint_updates").insert(
        [{"complaint_id": c["id"], "note": "Complaint logged", "created_by": ids["gh_admin"],
          "created_at": c["created_at"]} for c in inserted]).execute()

    # Dues: Rs 5,000 fee + Rs 1,200 tanker charge (Aug minutes) = Rs 6,200 for Oct-Dec 2026.
    dues = []
    for f in flats():
        for month, unpaid_chance in [("2026-10", 0.08), ("2026-11", 0.2), ("2026-12", 0.55)]:
            r = random.random()
            paid = 0 if r < unpaid_chance else (3000 if r < unpaid_chance + 0.05 else 6200)
            dues.append({"building_id": gh, "flat_number": f, "month": month, "amount": 6200,
                         "paid_amount": paid, "status": "unpaid" if paid == 0 else "partial" if paid < 6200 else "paid",
                         "paid_at": days_ago(5) if paid == 6200 else None})
    # Make the demo flats predictable: Sara (B-304) paid Oct only; Ali (A-101) paid everything.
    for d in dues:
        if d["flat_number"] == "B-304":
            d.update(paid_amount=6200 if d["month"] == "2026-10" else 0,
                     status="paid" if d["month"] == "2026-10" else "unpaid")
        if d["flat_number"] == "A-101":
            d.update(paid_amount=6200, status="paid", paid_at=days_ago(3))
    db.table("dues").insert(dues).execute()

    print("   documents (embedding may take a minute the first time)...")
    add_document(gh, ids["gh_admin"], "Bylaws 2023", "bylaws", None, demo_docs.GULSHAN_BYLAWS, "gulshan_bylaws_2023.pdf")
    add_document(gh, ids["gh_admin"], "Minutes 12 Aug 2026", "minutes", "2026-08-12",
                 demo_docs.GULSHAN_MINUTES_AUG, "gulshan_minutes_2026-08-12.pdf")
    add_document(gh, ids["gh_admin"], "Minutes 10 Oct 2026", "minutes", "2026-10-10",
                 demo_docs.GULSHAN_MINUTES_OCT, "gulshan_minutes_2026-10-10.pdf")

    # ============================ Building 2: Clifton Towers (isolation proof)
    print("4) Clifton Towers")
    ct = db.table("buildings").insert({
        "name": "Clifton Towers", "address": "Block 5, Clifton, Karachi", "join_code": CT_CODE,
    }).execute().data[0]["id"]
    db.table("memberships").insert({
        "user_id": ids["ct_admin"], "building_id": ct, "role": "admin", "flat_number": "T-1201",
        "full_name": "Hina Qureshi", "phone": "0300-3330001", "email": USERS["ct_admin"]}).execute()
    db.table("technicians").insert([
        {"building_id": ct, "name": "Clifton Plumbing Co", "trade": "plumber", "phone": "0302-4440001"},
        {"building_id": ct, "name": "Zubair", "trade": "electrician", "phone": "0302-4440002"},
    ]).execute()
    db.table("complaints").insert([
        {"building_id": ct, "flat_number": "T-0904", "raised_by": ids["ct_admin"], "category": "plumbing",
         "description": "Clifton: geyser leaking", "location_type": "inside_flat", "priority": "medium", "status": "open"},
        {"building_id": ct, "flat_number": "COMMON", "raised_by": ids["ct_admin"], "category": "lift",
         "description": "Clifton: service lift noisy", "location_type": "common_area", "priority": "high", "status": "open"},
    ]).execute()
    db.table("dues").insert([
        {"building_id": ct, "flat_number": f"T-{fl:02d}01", "month": "2026-11", "amount": 12000,
         "paid_amount": 12000 if fl % 3 else 0, "status": "paid" if fl % 3 else "unpaid"}
        for fl in range(1, 13)]).execute()
    add_document(ct, ids["ct_admin"], "Clifton Towers Rules 2024", "bylaws", None,
                 demo_docs.CLIFTON_BYLAWS, "clifton_rules_2024.pdf")

    print("\nDone! Demo accounts (password for all: %s)" % DEMO_PASSWORD)
    print(f"  Gulshan Heights admin    : {USERS['gh_admin']}   (join code {GH_CODE})")
    print(f"  Gulshan resident B-304   : {USERS['gh_sara']}")
    print(f"  Gulshan resident A-101   : {USERS['gh_ali']}")
    print(f"  Clifton Towers admin     : {USERS['ct_admin']}   (join code {CT_CODE})")


if __name__ == "__main__":
    main()
