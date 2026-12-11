"""Add a third, fuller demo building: "Rahat Residency" (Federal B Area, Karachi).

All names, phone numbers and decisions are FICTIONAL, but shaped like a real Karachi
building: K-Electric load shedding, KWSC water tankers, generator fuel charges, tenant
police verification, seepage disputes, CCTV after thefts, and so on.

Run from the backend/ folder (after migrations 0001-0003):
    .\\.venv\\Scripts\\python.exe -m scripts.seed_rahat

Why a separate script (not part of seed.py)? seed.py deletes and recreates Gulshan Heights
and Clifton Towers. This script touches ONLY Rahat Residency, so it can be run on the live
database without wiping the other demo buildings or their chat history.
Safe to re-run: it deletes Rahat Residency first (cascade) and recreates it.
"""
import random
from datetime import datetime, timedelta, timezone

from scripts import demo_docs
from scripts.seed import DEMO_PASSWORD, add_document, db, ensure_user

CODE = "RR-5170"
USERS = {
    "admin": "rahat.admin@example.com",     # Treasurer
    "president": "rahat.president@example.com",
    "bilal": "bilal.c203@example.com",      # resident with pending dues
    "ayesha": "ayesha.a201@example.com",    # resident, always pays on time
}

rng = random.Random(7)  # own generator, so the data is the same on every run
now = datetime.now(timezone.utc)


def days_ago(n: float) -> str:
    return (now - timedelta(days=n)).isoformat()


def flats() -> list[str]:
    """Blocks A, B, C; floors 1-4; 4 flats per floor = 48 flats (A-101 ... C-404)."""
    return [f"{blk}-{floor}0{n}" for blk in "ABC" for floor in range(1, 5) for n in range(1, 5)]


# Monthly bill, following the documents: Rs 4,500 fee; + Rs 800 generator charge from
# October (Sep minutes); + one-time Rs 2,100 tanker charge in December (Nov minutes).
MONTHS = [("2026-09", 4500, 0.04), ("2026-10", 5300, 0.10), ("2026-11", 5300, 0.22), ("2026-12", 7400, 0.58)]

# Flats that are always behind (the "defaulters" the minutes talk about).
CHRONIC = {"B-304", "C-102", "A-402", "C-203"}


def main():
    print("1) Users")
    ids = {k: ensure_user(e) for k, e in USERS.items()}

    print("2) Removing old Rahat Residency (cascade deletes its data)")
    db.table("buildings").delete().eq("join_code", CODE).execute()

    print("3) Building + members")
    b = db.table("buildings").insert({
        "name": "Rahat Residency", "address": "Plot 22, Block 7, Federal B Area, Karachi", "join_code": CODE,
    }).execute().data[0]["id"]

    db.table("memberships").insert([
        {"user_id": ids["admin"], "building_id": b, "role": "admin", "flat_number": "B-202",
         "full_name": "Usman Ghani (Treasurer)", "phone": "0321-5550101", "email": USERS["admin"]},
        {"user_id": ids["president"], "building_id": b, "role": "admin", "flat_number": "C-401",
         "full_name": "Tariq Mehmood (President)", "phone": "0321-5550102", "email": USERS["president"]},
        {"user_id": ids["bilal"], "building_id": b, "role": "resident", "flat_number": "C-203",
         "full_name": "Bilal Hussain", "phone": "0321-5550103", "email": USERS["bilal"]},
        {"user_id": ids["ayesha"], "building_id": b, "role": "resident", "flat_number": "A-201",
         "full_name": "Ayesha Siddiqui", "phone": "0321-5550104", "email": USERS["ayesha"]},
    ]).execute()

    print("4) Technicians")
    techs = db.table("technicians").insert([
        {"building_id": b, "name": "Javed (plumber)", "trade": "plumber", "phone": "0333-6660001"},
        {"building_id": b, "name": "Rafiq Plumbing Works", "trade": "plumber", "phone": "0333-6660002"},
        {"building_id": b, "name": "Saleem (electrician)", "trade": "electrician", "phone": "0333-6660003"},
        {"building_id": b, "name": "Noman Electric & UPS", "trade": "electrician", "phone": "0333-6660004"},
        {"building_id": b, "name": "Akbar (carpenter)", "trade": "carpenter", "phone": "0333-6660005"},
        {"building_id": b, "name": "Al-Madina Lift Services", "trade": "lift", "phone": "021-36620000"},
        {"building_id": b, "name": "Shabbir (sweeper)", "trade": "cleaning", "phone": "0333-6660007"},
        {"building_id": b, "name": "Ghulam Rasool (generator)", "trade": "other", "phone": "0333-6660008"},
    ]).execute().data
    t = {x["name"]: x["id"] for x in techs}

    print("5) Complaints with history")
    # (flat, category, description, location, priority, status, technician, days ago, [extra notes])
    complaints = [
        ("C-203", "plumbing", "Seepage in bathroom ceiling, water coming from flat C-303 above",
         "inside_flat", "high", "in_progress", "Javed (plumber)", 9,
         ["Owner of C-303 informed under Bylaws 3.3 (7 days to repair)", "Plumber found leaking pipe joint under C-303 bathroom floor"]),
        ("COMMON", "lift", "Block C lift stopping between floors, alarm not working",
         "common_area", "urgent", "resolved", "Al-Madina Lift Services", 70,
         ["Motor rewinding approved in 14 Sep meeting (Rs 185,000)", "Repair completed on 12 Oct, lift tested"]),
        ("COMMON", "other", "Generator not starting during load shedding, lifts and pump off",
         "common_area", "urgent", "resolved", "Ghulam Rasool (generator)", 15,
         ["Battery found dead, replaced", "Generator tested for 30 minutes, working"]),
        ("COMMON", "plumbing", "Water pump running dry, underground tank empty since morning",
         "common_area", "urgent", "assigned", "Rafiq Plumbing Works", 3,
         ["Two tankers ordered by Treasurer"]),
        ("COMMON", "electrical", "Block A stair lights off on 2nd and 3rd floor",
         "common_area", "medium", "open", None, 2, []),
        ("A-201", "electrical", "UPS wiring sparking at switch board in lounge",
         "inside_flat", "high", "assigned", "Noman Electric & UPS", 1, []),
        ("B-304", "plumbing", "Geyser pipe leaking in kitchen", "inside_flat", "medium", "open", None, 4, []),
        ("COMMON", "other", "Car parked in front of the gate ramp every night (white Corolla)",
         "common_area", "medium", "in_progress", None, 6,
         ["Guard told to note the number plate. Owner identified as visitor of B-103"]),
        ("COMMON", "cleaning", "Garbage left on 4th floor landing of Block B for 2 days",
         "common_area", "low", "resolved", "Shabbir (sweeper)", 12, ["Cleaned. Notice put on Block B board"]),
        ("C-102", "carpentry", "Main door lock jammed, door not locking",
         "inside_flat", "high", "resolved", "Akbar (carpenter)", 20, ["Lock replaced"]),
        ("COMMON", "other", "Stray dogs entering parking at night", "common_area", "medium", "open", None, 5, []),
        ("COMMON", "plumbing", "Overhead tank of Block C overflowing every morning, float valve broken",
         "common_area", "high", "assigned", "Javed (plumber)", 2, []),
        ("A-402", "electrical", "Flat meter box cover broken, wires exposed in corridor",
         "common_area", "urgent", "assigned", "Saleem (electrician)", 1.5, []),
        ("COMMON", "other", "CCTV: request camera at Block B entrance after motorbike theft",
         "common_area", "medium", "in_progress", None, 40,
         ["Approved in 14 Sep meeting", "Quotation of SecureVision accepted on 8 Nov, install in December"]),
        ("B-101", "cleaning", "Cockroaches in kitchen duct", "common_area", "low", "open", None, 7,
         []),
        ("COMMON", "lift", "Block A lift door closes too fast, hit a child",
         "common_area", "high", "open", None, 0.5, []),
        ("C-401", "other", "Rooftop solar panel installation request (6 panels)",
         "common_area", "low", "resolved", None, 35, ["Permission granted in 8 Nov meeting under Bylaws 7.3"]),
        ("B-202", "plumbing", "Low water pressure in top floor flats of Block B",
         "common_area", "medium", "open", None, 1, []),
    ]
    rows = [{
        "building_id": b, "flat_number": f, "raised_by": ids["admin"], "category": cat,
        "description": desc, "location_type": loc, "priority": pri, "status": st,
        "assigned_technician_id": t.get(tech) if tech else None,
        "created_at": days_ago(d), "updated_at": days_ago(max(d - 1, 0)),
    } for f, cat, desc, loc, pri, st, tech, d, _ in complaints]
    inserted = db.table("complaints").insert(rows).execute().data

    # A short, believable history per complaint: logged -> extra notes -> resolved.
    updates = []
    for c, (*_, d, notes) in zip(inserted, complaints):
        updates.append({"complaint_id": c["id"], "note": "Complaint logged", "created_by": ids["admin"], "created_at": days_ago(d)})
        for i, note in enumerate(notes, start=1):
            updates.append({"complaint_id": c["id"], "note": note, "created_by": ids["admin"],
                            "created_at": days_ago(max(d - i * d / (len(notes) + 1), 0))})
        if c["status"] == "resolved":
            updates.append({"complaint_id": c["id"], "note": "Marked resolved", "created_by": ids["admin"],
                            "created_at": days_ago(max(d - 1, 0))})
    db.table("complaint_updates").insert(updates).execute()

    print("6) Dues Sep-Dec 2026")
    dues = []
    for f in flats():
        for month, amount, unpaid_chance in MONTHS:
            if f in CHRONIC and month != "2026-09":
                paid = 0
            elif f == "A-201":                      # Ayesha: always paid
                paid = amount
            elif f == "C-203":                      # Bilal: paid Sep + Oct, half of Nov, nothing in Dec
                paid = {"2026-09": amount, "2026-10": amount, "2026-11": 2500}.get(month, 0)
            else:
                r = rng.random()
                paid = 0 if r < unpaid_chance else (2500 if r < unpaid_chance + 0.06 else amount)
            dues.append({"building_id": b, "flat_number": f, "month": month, "amount": amount,
                         "paid_amount": paid,
                         "status": "unpaid" if paid == 0 else "partial" if paid < amount else "paid",
                         "paid_at": days_ago(rng.randint(2, 20)) if paid == amount else None})
    db.table("dues").insert(dues).execute()

    print("7) Documents (embedding may take a minute)")
    admin = ids["admin"]
    add_document(b, admin, "Bylaws 2022", "bylaws", None, demo_docs.RAHAT_BYLAWS, "rahat_bylaws_2022.pdf")
    add_document(b, admin, "Minutes 14 Sep 2026", "minutes", "2026-09-14",
                 demo_docs.RAHAT_MINUTES_SEP, "rahat_minutes_2026-09-14.pdf")
    add_document(b, admin, "Minutes 8 Nov 2026", "minutes", "2026-11-08",
                 demo_docs.RAHAT_MINUTES_NOV, "rahat_minutes_2026-11-08.pdf")
    add_document(b, admin, "Notice 1 Dec 2026", "notice", "2026-12-01",
                 demo_docs.RAHAT_NOTICE_DEC, "rahat_notice_2026-12-01.pdf")

    print(f"\nDone! Rahat Residency (join code {CODE}), password for all: {DEMO_PASSWORD}")
    for k, e in USERS.items():
        print(f"  {k:10} {e}")


if __name__ == "__main__":
    main()
