"""Numbers for the dashboard + building settings/members."""
from datetime import date

from ..auth import Member
from ..errors import BadRequest
from .common import require_admin
from .complaints import OPEN_STATUSES, list_complaints
from .dues import get_dues


def current_month() -> str:
    return date.today().strftime("%Y-%m")


def get_dashboard(db, member: Member) -> dict:
    complaints = list_complaints(db, member)  # already limited to own flat for residents
    open_c = [c for c in complaints if c["status"] in OPEN_STATUSES]
    dues = get_dues(db, member)               # same: residents get only their flat

    # Latest month that has bills -> collection % for "this month".
    months = sorted({d["month"] for d in dues}, reverse=True)
    month = months[0] if months else current_month()
    this_month = [d for d in dues if d["month"] == month]
    billed = sum(float(d["amount"]) for d in this_month)
    paid = sum(float(d["paid_amount"]) for d in this_month)

    data = {
        "role": member.role,
        "month": month,
        "open_complaints": len(open_c),
        "urgent_open": sum(1 for c in open_c if c["priority"] == "urgent"),
        "pending_dues_total": sum(d["balance"] for d in dues),
        "collection_percent": round(100 * paid / billed, 1) if billed else 0.0,
        "recent_complaints": complaints[:6],
    }
    if member.is_admin:
        data["recent_activity"] = (
            db.table("agent_logs").select("id,user_message,final_answer,tool_calls,created_at")
            .eq("building_id", member.building_id).order("created_at", desc=True).limit(8).execute().data
        )
    return data


def get_building(db, member: Member) -> dict:
    b = db.table("buildings").select("*").eq("id", member.building_id).execute().data[0]
    if not member.is_admin:
        b.pop("join_code", None)  # only admins hand out the join code
    return b


def update_building(db, member: Member, name: str | None, address: str | None) -> dict:
    require_admin(member)
    changes = {k: v for k, v in {"name": name, "address": address}.items() if v}
    if not changes:
        raise BadRequest("Nothing to update")
    return db.table("buildings").update(changes).eq("id", member.building_id).execute().data[0]


def list_members(db, member: Member) -> list[dict]:
    require_admin(member)
    return (db.table("memberships").select("*").eq("building_id", member.building_id)
            .order("flat_number").execute().data)
