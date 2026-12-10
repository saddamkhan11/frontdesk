"""REST endpoints for complaints, dues, technicians, reminders, dashboard, settings.

Each endpoint is thin: it gets the logged-in Member (from the JWT + DB) and calls
a service function. All permission rules are inside the services.
"""
from fastapi import APIRouter, Depends, File, UploadFile
from pydantic import BaseModel

from ..auth import Member, get_member
from ..db import get_supabase
from ..errors import BadRequest
from ..services import complaints, dashboard, dues, reminders, technicians

router = APIRouter()


# ------------------------------------------------------------------ complaints
class ComplaintIn(BaseModel):
    category: str
    description: str
    location_type: str = "inside_flat"
    priority: str = "medium"
    flat_number: str | None = None


class ComplaintUpdateIn(BaseModel):
    status: str | None = None
    note: str | None = None
    priority: str | None = None


class AssignIn(BaseModel):
    technician_id: str


@router.get("/complaints", tags=["complaints"])
def list_complaints(status: str | None = None, priority: str | None = None,
                    flat_number: str | None = None, m: Member = Depends(get_member)):
    return complaints.list_complaints(get_supabase(), m, status, priority, flat_number)


@router.post("/complaints", tags=["complaints"])
def create_complaint(body: ComplaintIn, m: Member = Depends(get_member)):
    return complaints.create_complaint(get_supabase(), m, **body.model_dump())


@router.get("/complaints/{complaint_id}", tags=["complaints"])
def get_complaint(complaint_id: int, m: Member = Depends(get_member)):
    return complaints.get_complaint_status(get_supabase(), m, complaint_id=complaint_id)[0]


@router.patch("/complaints/{complaint_id}", tags=["complaints"])
def update_complaint(complaint_id: int, body: ComplaintUpdateIn, m: Member = Depends(get_member)):
    return complaints.update_complaint(get_supabase(), m, complaint_id, **body.model_dump())


@router.post("/complaints/{complaint_id}/assign", tags=["complaints"])
def assign(complaint_id: int, body: AssignIn, m: Member = Depends(get_member)):
    return complaints.assign_technician(get_supabase(), m, complaint_id, body.technician_id)


# ------------------------------------------------------------------ dues
class DueIn(BaseModel):
    flat_number: str
    month: str
    amount: float
    paid_amount: float = 0


class PaymentIn(BaseModel):
    flat_number: str
    month: str
    amount: float


@router.get("/dues", tags=["dues"])
def list_dues(month: str | None = None, flat_number: str | None = None, status: str | None = None,
              m: Member = Depends(get_member)):
    return dues.get_dues(get_supabase(), m, flat_number, month, status)


@router.get("/dues/summary", tags=["dues"])
def dues_summary(month: str, m: Member = Depends(get_member)):
    return dues.get_dues_summary(get_supabase(), m, month)


@router.post("/dues", tags=["dues"])
def add_dues(body: list[DueIn], m: Member = Depends(get_member)):
    return {"saved": dues.upsert_dues(get_supabase(), m, [d.model_dump() for d in body])}


@router.post("/dues/upload-csv", tags=["dues"])
async def upload_dues_csv(file: UploadFile = File(...), m: Member = Depends(get_member)):
    try:
        text = (await file.read()).decode("utf-8-sig")  # utf-8-sig strips Excel's BOM
    except UnicodeDecodeError:
        raise BadRequest("CSV must be UTF-8 text")
    return {"saved": dues.upsert_dues(get_supabase(), m, dues.parse_dues_csv(text))}


@router.post("/dues/payment", tags=["dues"])
def record_payment(body: PaymentIn, m: Member = Depends(get_member)):
    return dues.mark_payment(get_supabase(), m, body.flat_number, body.month, body.amount)


# ------------------------------------------------------------------ technicians
class TechnicianIn(BaseModel):
    name: str
    trade: str
    phone: str = ""


class TechnicianPatch(BaseModel):
    name: str | None = None
    trade: str | None = None
    phone: str | None = None
    active: bool | None = None


@router.get("/technicians", tags=["technicians"])
def list_techs(m: Member = Depends(get_member)):
    return technicians.list_technicians(get_supabase(), m)


@router.post("/technicians", tags=["technicians"])
def add_tech(body: TechnicianIn, m: Member = Depends(get_member)):
    return technicians.create_technician(get_supabase(), m, **body.model_dump())


@router.patch("/technicians/{technician_id}", tags=["technicians"])
def edit_tech(technician_id: str, body: TechnicianPatch, m: Member = Depends(get_member)):
    return technicians.update_technician(get_supabase(), m, technician_id, body.model_dump())


# ------------------------------------------------------------------ reminders (human-in-the-loop)
class IdsIn(BaseModel):
    ids: list[str]


@router.get("/reminders", tags=["reminders"])
def list_reminders(m: Member = Depends(get_member)):
    return reminders.list_reminders(get_supabase(), m)


@router.post("/reminders/send", tags=["reminders"])
def approve_and_send(body: IdsIn, m: Member = Depends(get_member)):
    """The 'Approve & Send' button. Only place where messages actually go out."""
    return reminders.send_reminders(get_supabase(), m, body.ids)


@router.post("/reminders/cancel", tags=["reminders"])
def cancel(body: IdsIn, m: Member = Depends(get_member)):
    return {"cancelled": reminders.cancel_reminders(get_supabase(), m, body.ids)}


# ------------------------------------------------------------------ dashboard + settings
class BuildingPatch(BaseModel):
    name: str | None = None
    address: str | None = None


@router.get("/dashboard", tags=["dashboard"])
def get_dashboard(m: Member = Depends(get_member)):
    return dashboard.get_dashboard(get_supabase(), m)


@router.get("/building", tags=["settings"])
def get_building(m: Member = Depends(get_member)):
    return dashboard.get_building(get_supabase(), m)


@router.patch("/building", tags=["settings"])
def update_building(body: BuildingPatch, m: Member = Depends(get_member)):
    return dashboard.update_building(get_supabase(), m, body.name, body.address)


@router.get("/members", tags=["settings"])
def list_members(m: Member = Depends(get_member)):
    return dashboard.list_members(get_supabase(), m)
