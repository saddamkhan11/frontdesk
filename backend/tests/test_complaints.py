from datetime import datetime, timedelta, timezone

import pytest

from app.errors import BadRequest, NotFound, PermissionDenied
from app.services import complaints as svc


def test_resident_creates_complaint_for_own_flat(db, resident):
    c = svc.create_complaint(db, resident, "plumbing", "Kitchen tap leaking", "inside_flat", "medium")
    assert c["flat_number"] == "B-304"
    assert c["building_id"] == "bA"
    assert c["status"] == "open"
    # a history note is written automatically
    assert db.rows("complaint_updates")[0]["note"] == "Complaint logged"


def test_resident_cannot_create_for_other_flat(db, resident):
    with pytest.raises(PermissionDenied):
        svc.create_complaint(db, resident, "plumbing", "leak", "inside_flat", "medium", flat_number="A-101")


def test_invalid_priority_rejected(db, resident):
    with pytest.raises(BadRequest):
        svc.create_complaint(db, resident, "plumbing", "leak", "inside_flat", "super-high")


def test_resident_cannot_see_other_flats_complaint(db, admin, resident):
    other = svc.create_complaint(db, admin, "electrical", "No light", "inside_flat", "low", flat_number="A-101")
    with pytest.raises(PermissionDenied):
        svc.get_complaint_status(db, resident, complaint_id=other["id"])
    # list only returns own flat
    svc.create_complaint(db, resident, "plumbing", "leak", "inside_flat", "low")
    assert {c["flat_number"] for c in svc.list_complaints(db, resident)} == {"B-304"}


def test_resident_cannot_assign_inside_flat(db, resident):
    c = svc.create_complaint(db, resident, "plumbing", "leak", "inside_flat", "medium")
    with pytest.raises(PermissionDenied):
        svc.assign_technician(db, resident, c["id"], "t-plumb")


def test_common_area_complaint_can_be_auto_assigned(db, resident):
    c = svc.create_complaint(db, resident, "plumbing", "Main tank overflowing", "common_area", "high")
    row = svc.assign_technician(db, resident, c["id"], "t-plumb")
    assert row["status"] == "assigned"
    assert row["technician_name"] == "Aslam"


def test_admin_cannot_assign_technician_from_other_building(db, admin):
    c = svc.create_complaint(db, admin, "plumbing", "leak", "inside_flat", "medium", flat_number="A-101")
    with pytest.raises(NotFound):
        svc.assign_technician(db, admin, c["id"], "t-B")


def test_update_complaint_admin_only(db, admin, resident):
    c = svc.create_complaint(db, resident, "plumbing", "leak", "inside_flat", "medium")
    with pytest.raises(PermissionDenied):
        svc.update_complaint(db, resident, c["id"], status="resolved")
    assert svc.update_complaint(db, admin, c["id"], status="resolved")["status"] == "resolved"


def test_overdue_complaints(db, admin):
    old = (datetime.now(timezone.utc) - timedelta(days=5)).isoformat()
    db.add("complaints", building_id="bA", flat_number="A-101", category="lift", description="stuck",
           location_type="common_area", priority="urgent", status="assigned",
           assigned_technician_id="t-elec", created_at=old)
    svc.create_complaint(db, admin, "lift", "new issue", "common_area", "urgent")  # too new
    rows = svc.get_overdue_complaints(db, admin, 3, "urgent")
    assert len(rows) == 1 and rows[0]["technician_name"] == "Imran"


def test_admin_of_other_building_sees_nothing(db, resident, other_admin):
    svc.create_complaint(db, resident, "plumbing", "leak", "inside_flat", "medium")
    assert svc.list_complaints(db, other_admin) == []
