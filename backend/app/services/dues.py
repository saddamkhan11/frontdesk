"""Monthly maintenance dues: view, summarise, record payments, import."""
import csv
import io
import re

from ..auth import Member
from ..errors import BadRequest, NotFound
from .common import normalize_flat, now_iso, require_admin, resolve_flat

MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def _check_month(month: str) -> str:
    if not month or not MONTH_RE.match(month.strip()):
        raise BadRequest(f"month must look like YYYY-MM, got '{month}'")
    return month.strip()


def status_for(amount: float, paid: float) -> str:
    """One place decides unpaid/partial/paid so the rule is consistent everywhere."""
    if paid <= 0:
        return "unpaid"
    if paid < amount:
        return "partial"
    return "paid"


def get_dues(db, member: Member, flat_number: str | None = None, month: str | None = None,
             status: str | None = None) -> list[dict]:
    q = db.table("dues").select("*").eq("building_id", member.building_id)
    flat = resolve_flat(member, flat_number)  # residents: forced to their own flat
    if flat:
        q = q.eq("flat_number", flat)
    if month:
        q = q.eq("month", _check_month(month))
    if status:
        q = q.eq("status", status)
    rows = q.order("month", desc=True).execute().data
    for r in rows:
        r["balance"] = float(r["amount"]) - float(r["paid_amount"])
    return rows


def get_dues_summary(db, member: Member, month: str) -> dict:
    """Agent tool (admin): totals + defaulters for one month."""
    require_admin(member)
    rows = get_dues(db, member, month=month)
    total_due = sum(float(r["amount"]) for r in rows)
    collected = sum(float(r["paid_amount"]) for r in rows)
    defaulters = [
        {"flat_number": r["flat_number"], "amount": float(r["amount"]),
         "paid_amount": float(r["paid_amount"]), "balance": r["balance"], "status": r["status"]}
        for r in sorted(rows, key=lambda r: r["flat_number"]) if r["balance"] > 0
    ]
    return {
        "month": month,
        "flats_billed": len(rows),
        "total_due": total_due,
        "total_collected": collected,
        "total_pending": total_due - collected,
        "collection_percent": round(100 * collected / total_due, 1) if total_due else 0.0,
        "defaulters": defaulters,
    }


def mark_payment(db, member: Member, flat_number: str, month: str, amount: float) -> dict:
    """Agent tool (admin): ADD a payment to a flat's bill for a month."""
    require_admin(member)
    flat = normalize_flat(flat_number)
    month = _check_month(month)
    if float(amount) <= 0:
        raise BadRequest("Payment amount must be positive")
    rows = (db.table("dues").select("*").eq("building_id", member.building_id)
            .eq("flat_number", flat).eq("month", month).execute().data)
    if not rows:
        raise NotFound(f"No dues record for {flat} in {month}")
    d = rows[0]
    paid = min(float(d["paid_amount"]) + float(amount), float(d["amount"]))  # never overpay
    status = status_for(float(d["amount"]), paid)
    row = (db.table("dues").update({
        "paid_amount": paid, "status": status,
        "paid_at": now_iso() if status == "paid" else d.get("paid_at"),
    }).eq("id", d["id"]).eq("building_id", member.building_id).execute().data[0])
    row["balance"] = float(row["amount"]) - float(row["paid_amount"])
    return row


def upsert_dues(db, member: Member, rows: list[dict]) -> int:
    """Admin: add or overwrite bills. Unique (building, flat, month) prevents duplicates."""
    require_admin(member)
    clean = []
    for r in rows:
        amount = float(r["amount"])
        paid = float(r.get("paid_amount") or 0)
        clean.append({
            "building_id": member.building_id,  # always from the server, never the file
            "flat_number": normalize_flat(r["flat_number"]),
            "month": _check_month(r["month"]),
            "amount": amount, "paid_amount": paid,
            "status": status_for(amount, paid),
        })
    if clean:
        db.table("dues").upsert(clean, on_conflict="building_id,flat_number,month").execute()
    return len(clean)


def parse_dues_csv(text: str) -> list[dict]:
    """CSV columns: flat_number,month,amount[,paid_amount]"""
    reader = csv.DictReader(io.StringIO(text))
    needed = {"flat_number", "month", "amount"}
    if not reader.fieldnames or not needed.issubset({f.strip() for f in reader.fieldnames}):
        raise BadRequest("CSV must have columns: flat_number, month, amount (optional: paid_amount)")
    rows = []
    for i, raw in enumerate(reader, start=2):  # line 1 is the header
        r = {k.strip(): (v or "").strip() for k, v in raw.items() if k}
        try:
            float(r["amount"])
        except ValueError:
            raise BadRequest(f"Line {i}: amount '{r['amount']}' is not a number")
        rows.append(r)
    return rows
