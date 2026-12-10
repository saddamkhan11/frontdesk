"""/me, create building, join building. These need a login but NOT a membership."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from ..auth import AuthUser, get_current_user, load_member
from ..db import get_supabase
from ..services import onboarding

router = APIRouter(tags=["onboarding"])


class CreateBuildingIn(BaseModel):
    name: str
    address: str = ""
    full_name: str
    phone: str = ""
    flat_number: str | None = None


class JoinBuildingIn(BaseModel):
    join_code: str
    flat_number: str
    full_name: str
    phone: str = ""


@router.get("/me")
def me(user: AuthUser = Depends(get_current_user)):
    """The frontend calls this after login to decide: onboarding or app?"""
    member = load_member(user.id)
    building = None
    if member:
        building = get_supabase().table("buildings").select("id,name,address") \
            .eq("id", member.building_id).execute().data[0]
    return {"user": {"id": user.id, "email": user.email},
            "membership": member.__dict__ if member else None, "building": building}


@router.post("/onboarding/create-building")
def create_building(body: CreateBuildingIn, user: AuthUser = Depends(get_current_user)):
    return onboarding.create_building(get_supabase(), user.id, user.email, **body.model_dump())


@router.post("/onboarding/join")
def join_building(body: JoinBuildingIn, user: AuthUser = Depends(get_current_user)):
    return onboarding.join_building(get_supabase(), user.id, user.email, **body.model_dump())
