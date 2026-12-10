"""Complaints: create, view, assign, update. Role rules live HERE (not in the LLM)."""
from datetime import datetime, timedelta, timezone

from ..auth import Member
from ..errors import BadRequest, NotFound, PermissionDenied
from .common import (COMPLAINT_STATUSES, LOCATION_TYPES, PRIORITIES, check_choice,
                     now_iso, require_admin, resolve_flat)

OPEN_STATUSES = ["open", "assigned", "in_progress"]


def _add_note(db, complaint_id: int, note: str, user_id: str | None) -> None:
    db.table("complaint_updates").insert(
        {"complaint_id": complaint_id, "note": note, "created_by": user_id}
    ).execute()


def create_complaint(db, member: Member, category: str, description: str,
                     location_type: str = "inside_flat", priority: str = "medium",
                     flat_number: str | None = None) -> dict:
    if not description or not description.strip():
        raise BadRequest("Please describe the problem")
    location_type = check_choice(location_type, LOCATION_TYPES, "location_type")
    flat = resolve_flat(member, flat_number)  # residents are locked to their own flat
    if not flat:
        if location_type == "common_area":
            flat = "COMMON"  # admin logging a building-wide issue
        else:
            raise BadRequest("flat_number is required")

    row = db.table("complaints").insert({
        "building_id": member.building_id,
        "flat_number": flat,
        "raised_by": member.user_id,
        "category": (category or "other").strip().lower(),
        "description": description.strip(),
        "location_type": location_type,
        "priority": check_choice(priority, PRIORITIES, "priority"),
        "status": "open",
    }).execute().data[0]
    _add_note(db, row["id"], "Complaint logged", member.user_id)
    return row


def _get_visible(db, member: Member, complaint_id: int) -> dict:
    """Fetch one complaint, but only if this member is allowed to see it."""
    rows = (db.table("complaints").select("*")
            .eq("id", int(complaint_id)).eq("building_id", member.building_id).execute().data)
    if not rows:
        raise NotFound(f"Complaint #{complaint_id} not found")
    c = rows[0]
    if not member.is_admin and c["flat_number"] != resolve_flat(member, None) \
            and c.get("raised_by") != member.user_id:
        # Same message as "not found" would leak less, but a clear message helps residents.
        raise PermissionDenied("You can only view complaints for your own flat.")
    return c


def _attach_technician_names(db, member: Member, complaints: list[dict]) -> list[dict]:
    techs = {t["id"]: t for t in db.table("technicians").select("*")
             .eq("building_id", member.building_id).execute().data}
    for c in complaints:
        t = techs.get(c.get("assigned_technician_id"))
        c["technician_name"] = t["name"] if t else None
        c["technician_phone"] = t["phone"] if t else None
    return complaints


def list_complaints(db, member: Member, status: str | None = None, priority: str | None = None,
                    flat_number: str | None = None) -> list[dict]:
    q = db.table("complaints").select("*").eq("building_id", member.building_id)
    flat = resolve_flat(member, flat_number)
    if flat:
        q = q.eq("flat_number", flat)
    if status:
        q = q.eq("status", check_choice(status, COMPLAINT_STATUSES, "status"))
    if priority:
        q = q.eq("priority", check_choice(priority, PRIORITIES, "priority"))
    rows = q.order("created_at", desc=True).execute().data
    return _attach_technician_names(db, member, rows)


def get_complaint_status(db, member: Member, complaint_id: int | None = None,
                         flat_number: str | None = None) -> list[dict]:
    """Agent tool: one complaint (with its history) or all complaints of a flat."""
    if complaint_id:
        c = _get_visible(db, member, complaint_id)
        c["updates"] = (db.table("complaint_updates").select("*")
                        .eq("complaint_id", c["id"]).order("created_at").execute().data)
        return _attach_technician_names(db, member, [c])
    return list_complaints(db, member, flat_number=flat_number)


def assign_technician(db, member: Member, complaint_id: int, technician_id: str) -> dict:
    complaint = _get_visible(db, member, complaint_id)
    # Rule from the spec: admins can assign anything; the system may auto-assign
    # COMMON-AREA issues (the society pays for those), even when a resident reports them.
    if not member.is_admin and complaint["location_type"] != "common_area":
        raise PermissionDenied("Only admins can assign technicians to inside-flat complaints.")

    techs = (db.table("technicians").select("*").eq("id", technician_id)
             .eq("building_id", member.building_id).execute().data)
    if not techs or not techs[0]["active"]:
        raise NotFound("Active technician not found in this building")
    tech = techs[0]

    row = (db.table("complaints")
           .update({"assigned_technician_id": tech["id"], "status": "assigned", "updated_at": now_iso()})
           .eq("id", complaint["id"]).eq("building_id", member.building_id).execute().data[0])
    _add_note(db, complaint["id"], f"Assigned to {tech['name']} ({tech['trade']})", member.user_id)
    row["technician_name"] = tech["name"]
    row["technician_phone"] = tech["phone"]
    return row


def update_complaint(db, member: Member, complaint_id: int, status: str | None = None,
                     note: str | None = None, priority: str | None = None) -> dict:
    require_admin(member)
    complaint = _get_visible(db, member, complaint_id)
    changes: dict = {"updated_at": now_iso()}
    if status:
        changes["status"] = check_choice(status, COMPLAINT_STATUSES, "status")
    if priority:
        changes["priority"] = check_choice(priority, PRIORITIES, "priority")
    row = (db.table("complaints").update(changes)
           .eq("id", complaint["id"]).eq("building_id", member.building_id).execute().data[0])
    text = note or (f"Status changed to {status}" if status else "Updated")
    _add_note(db, complaint["id"], text, member.user_id)
    return row


def get_overdue_complaints(db, member: Member, older_than_days: int = 3,
                           priority: str | None = None) -> list[dict]:
    """Agent tool (admin): unresolved complaints older than N days."""
    require_admin(member)
    cutoff = (datetime.now(timezone.utc) - timedelta(days=int(older_than_days))).isoformat()
    q = (db.table("complaints").select("*").eq("building_id", member.building_id)
         .in_("status", OPEN_STATUSES).lt("created_at", cutoff))
    if priority:
        q = q.eq("priority", check_choice(priority, PRIORITIES, "priority"))
    return _attach_technician_names(db, member, q.order("created_at").execute().data)
