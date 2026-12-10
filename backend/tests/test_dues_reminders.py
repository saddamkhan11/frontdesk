import pytest

from app.errors import BadRequest, PermissionDenied
from app.services import dues, reminders


@pytest.fixture
def billed(db, admin):
    dues.upsert_dues(db, admin, [
        {"flat_number": "B-304", "month": "2026-11", "amount": 5000, "paid_amount": 0},
        {"flat_number": "A-101", "month": "2026-11", "amount": 5000, "paid_amount": 5000},
        {"flat_number": "A-102", "month": "2026-11", "amount": 5000, "paid_amount": 2000},
        {"flat_number": "B-304", "month": "2026-10", "amount": 5000, "paid_amount": 5000},
    ])
    return db


def test_summary_math(billed, admin):
    s = dues.get_dues_summary(billed, admin, "2026-11")
    assert s["total_due"] == 15000
    assert s["total_collected"] == 7000
    assert s["total_pending"] == 8000
    assert [d["flat_number"] for d in s["defaulters"]] == ["A-102", "B-304"]


def test_resident_sees_only_own_dues(billed, resident):
    rows = dues.get_dues(billed, resident)
    assert {r["flat_number"] for r in rows} == {"B-304"}
    with pytest.raises(PermissionDenied):
        dues.get_dues(billed, resident, flat_number="A-101")


def test_resident_cannot_get_summary_or_mark_payment(billed, resident):
    with pytest.raises(PermissionDenied):
        dues.get_dues_summary(billed, resident, "2026-11")
    with pytest.raises(PermissionDenied):
        dues.mark_payment(billed, resident, "B-304", "2026-11", 5000)


def test_mark_payment_partial_then_paid(billed, admin):
    assert dues.mark_payment(billed, admin, "b-304", "2026-11", 2000)["status"] == "partial"
    row = dues.mark_payment(billed, admin, "B-304", "2026-11", 3000)
    assert row["status"] == "paid" and row["balance"] == 0


def test_bad_month_rejected(billed, admin):
    with pytest.raises(BadRequest):
        dues.get_dues_summary(billed, admin, "November")


def test_csv_parse():
    rows = dues.parse_dues_csv("flat_number,month,amount\nA-101,2026-12,5000\n")
    assert rows == [{"flat_number": "A-101", "month": "2026-12", "amount": "5000"}]
    with pytest.raises(BadRequest):
        dues.parse_dues_csv("flat,amount\nA-101,5000\n")


def test_draft_reminders_only_for_defaulters_and_stay_draft(billed, admin):
    drafts = reminders.draft_dues_reminders(billed, admin, ["B-304", "A-101"], "2026-11")
    assert [d["flat_number"] for d in drafts] == ["B-304"]  # A-101 already paid
    assert drafts[0]["status"] == "draft"
    assert "Rs 5,000" in drafts[0]["message"]


def test_resident_cannot_draft_or_send(billed, admin, resident):
    with pytest.raises(PermissionDenied):
        reminders.draft_dues_reminders(billed, resident, ["B-304"], "2026-11")
    drafts = reminders.draft_dues_reminders(billed, admin, ["B-304"], "2026-11")
    with pytest.raises(PermissionDenied):
        reminders.send_reminders(billed, resident, [drafts[0]["id"]])


def test_send_after_approval_marks_sent_and_builds_whatsapp_link(billed, admin):
    drafts = reminders.draft_dues_reminders(billed, admin, ["B-304"], "2026-11")
    result = reminders.send_reminders(billed, admin, [d["id"] for d in drafts])
    assert result["sent"] == 1
    assert result["whatsapp_links"][0]["url"].startswith("https://wa.me/923111111111?text=")
    assert billed.rows("reminders")[0]["status"] == "sent"


def test_admin_cannot_send_other_buildings_drafts(billed, admin, other_admin):
    drafts = reminders.draft_dues_reminders(billed, admin, ["B-304"], "2026-11")
    assert reminders.send_reminders(billed, other_admin, [drafts[0]["id"]])["sent"] == 0


def test_whatsapp_number_format():
    assert reminders.whatsapp_link("0300-1234567", "hi") == "https://wa.me/923001234567?text=hi"
    assert reminders.whatsapp_link("+92 300 1234567", "a b") == "https://wa.me/923001234567?text=a%20b"
    assert reminders.whatsapp_link(None, "x") is None
