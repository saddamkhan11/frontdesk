"""Small helpers shared by the services."""
from datetime import datetime, timezone

from ..auth import Member
from ..errors import BadRequest, PermissionDenied

TRADES = ["plumber", "electrician", "carpenter", "lift", "cleaning", "other"]
PRIORITIES = ["low", "medium", "high", "urgent"]
COMPLAINT_STATUSES = ["open", "assigned", "in_progress", "resolved"]
LOCATION_TYPES = ["inside_flat", "common_area"]
DOC_TYPES = ["bylaws", "minutes", "notice", "other"]


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def check_choice(value: str, allowed: list[str], field: str) -> str:
    """Reject values the database enum would reject, with a readable message."""
    v = (value or "").strip().lower()
    if v not in allowed:
        raise BadRequest(f"{field} must be one of {allowed}, got '{value}'")
    return v


def require_admin(member: Member) -> None:
    if not member.is_admin:
        raise PermissionDenied("Only committee admins can do this.")


def normalize_flat(flat: str | None) -> str | None:
    """'b 304' / 'b-304' / 'B304' -> 'B-304' so lookups match."""
    if not flat:
        return None
    f = flat.strip().upper().replace(" ", "-")
    if "-" not in f and len(f) > 1 and f[0].isalpha() and f[1:].isdigit():
        f = f"{f[0]}-{f[1:]}"
    return f


def resolve_flat(member: Member, flat: str | None) -> str | None:
    """Residents may only ever act on THEIR OWN flat.

    If a resident asks about another flat we refuse (not silently swap), so
    the agent can tell them clearly. Admins may pass any flat (or None = all).
    """
    flat = normalize_flat(flat)
    if member.is_admin:
        return flat
    own = normalize_flat(member.flat_number)
    if flat and flat != own:
        raise PermissionDenied(f"Residents can only access their own flat ({own}).")
    return own
