"""Technicians are plain records (no login). Everyone in the building can see
them; only admins can add/edit them."""
from ..auth import Member
from ..errors import NotFound
from .common import TRADES, check_choice, require_admin


def list_technicians(db, member: Member, trade: str | None = None, active_only: bool = False) -> list[dict]:
    q = db.table("technicians").select("*").eq("building_id", member.building_id)
    if trade:
        q = q.eq("trade", check_choice(trade, TRADES, "trade"))
    if active_only:
        q = q.eq("active", True)
    return q.order("name").execute().data


def find_technician(db, member: Member, trade: str) -> list[dict]:
    """Agent tool: active technicians of one trade in the user's building."""
    return list_technicians(db, member, trade=trade, active_only=True)


def create_technician(db, member: Member, name: str, trade: str, phone: str) -> dict:
    require_admin(member)
    return db.table("technicians").insert({
        "building_id": member.building_id, "name": name.strip(),
        "trade": check_choice(trade, TRADES, "trade"), "phone": phone, "active": True,
    }).execute().data[0]


def update_technician(db, member: Member, technician_id: str, changes: dict) -> dict:
    require_admin(member)
    allowed = {k: v for k, v in changes.items() if k in {"name", "trade", "phone", "active"} and v is not None}
    if "trade" in allowed:
        allowed["trade"] = check_choice(allowed["trade"], TRADES, "trade")
    # The building_id filter means an admin can't edit another building's technician.
    rows = (db.table("technicians").update(allowed)
            .eq("id", technician_id).eq("building_id", member.building_id).execute().data)
    if not rows:
        raise NotFound("Technician not found")
    return rows[0]
