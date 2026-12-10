"""Create a building (you become admin) or join one with a code (you become resident)."""
import random

from ..errors import BadRequest, NotFound
from .common import normalize_flat


def _make_join_code(name: str) -> str:
    # 'Gulshan Heights' -> 'GH-4821'. Initials make the code easy to recognise.
    initials = "".join(w[0] for w in name.split() if w[:1].isalpha())[:3].upper() or "SD"
    return f"{initials}-{random.randint(1000, 9999)}"


def _ensure_no_membership(db, user_id: str) -> None:
    if db.table("memberships").select("id").eq("user_id", user_id).limit(1).execute().data:
        raise BadRequest("You already belong to a building (one building per account in v1).")


def create_building(db, user_id: str, email: str | None, name: str, address: str,
                    full_name: str, phone: str, flat_number: str | None = None) -> dict:
    if not name.strip():
        raise BadRequest("Building name is required")
    _ensure_no_membership(db, user_id)

    # Retry a few times in the rare case the random code already exists.
    for _ in range(10):
        code = _make_join_code(name)
        if not db.table("buildings").select("id").eq("join_code", code).execute().data:
            break
    building = db.table("buildings").insert(
        {"name": name.strip(), "address": address, "join_code": code}
    ).execute().data[0]

    db.table("memberships").insert({
        "user_id": user_id, "building_id": building["id"], "role": "admin",
        "flat_number": normalize_flat(flat_number), "full_name": full_name,
        "phone": phone, "email": email,
    }).execute()
    return building


def join_building(db, user_id: str, email: str | None, join_code: str,
                  flat_number: str, full_name: str, phone: str) -> dict:
    flat = normalize_flat(flat_number)
    if not flat:
        raise BadRequest("Flat number is required to join")
    _ensure_no_membership(db, user_id)

    rows = db.table("buildings").select("*").eq("join_code", join_code.strip().upper()).execute().data
    if not rows:
        raise NotFound("No building found with that join code")
    building = rows[0]

    db.table("memberships").insert({
        "user_id": user_id, "building_id": building["id"], "role": "resident",
        "flat_number": flat, "full_name": full_name, "phone": phone, "email": email,
    }).execute()
    return building
