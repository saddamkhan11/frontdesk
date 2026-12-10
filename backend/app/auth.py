"""Authentication + "who is this user in which building?"

Flow for EVERY protected request:
1. Frontend sends  Authorization: Bearer <Supabase access token (JWT)>.
2. We ask Supabase Auth to verify the token -> we get the real user id.
   (Supabase checks the signature and expiry, so a forged/expired token fails.)
3. We look up the user's row in `memberships` -> building_id, role, flat.
We NEVER trust a building_id / role / flat sent by the frontend: a user could
edit those in DevTools. They always come from the database.
"""
from dataclasses import dataclass

from fastapi import Depends, Header, HTTPException

from .db import get_supabase


@dataclass
class AuthUser:
    id: str
    email: str | None


@dataclass
class Member:
    """The logged-in user's identity inside ONE building. Passed to every service."""
    user_id: str
    building_id: str
    role: str  # 'admin' | 'resident'
    flat_number: str | None
    full_name: str | None = None
    email: str | None = None

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"


def get_current_user(authorization: str | None = Header(default=None)) -> AuthUser:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Missing login token")
    token = authorization.split(" ", 1)[1]
    try:
        # Supabase Auth verifies the JWT (signature + expiry) and returns the user.
        res = get_supabase().auth.get_user(token)
    except Exception:
        raise HTTPException(401, "Invalid or expired login token")
    if not res or not res.user:
        raise HTTPException(401, "Invalid or expired login token")
    return AuthUser(id=res.user.id, email=res.user.email)


def load_member(user_id: str) -> Member | None:
    """Version 1 rule: one user belongs to one building."""
    rows = (
        get_supabase().table("memberships").select("*")
        .eq("user_id", user_id).limit(1).execute().data
    )
    if not rows:
        return None
    m = rows[0]
    return Member(
        user_id=m["user_id"], building_id=m["building_id"], role=m["role"],
        flat_number=m.get("flat_number"), full_name=m.get("full_name"), email=m.get("email"),
    )


def get_member(user: AuthUser = Depends(get_current_user)) -> Member:
    member = load_member(user.id)
    if member is None:
        # 409 tells the frontend "logged in, but hasn't joined a building yet".
        raise HTTPException(409, "You have not joined a building yet")
    return member


def require_admin(member: Member = Depends(get_member)) -> Member:
    if not member.is_admin:
        raise HTTPException(403, "Only committee admins can do this")
    return member
