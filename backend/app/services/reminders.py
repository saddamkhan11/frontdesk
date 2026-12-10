"""Reminders & notices with HUMAN-IN-THE-LOOP.

The agent may only DRAFT reminders (status='draft'). Nothing is sent until an
admin clicks "Approve & Send" in the UI, which calls send_reminders(). The
LLM is never given a send tool, so it cannot message people on its own.
"""
from urllib.parse import quote

import httpx

from ..auth import Member
from ..config import get_settings
from ..errors import BadRequest
from .common import normalize_flat, require_admin
from .dues import get_dues


def whatsapp_link(phone: str | None, message: str) -> str | None:
    """Click-to-chat link: opens WhatsApp with the message pre-typed. Free, no API.

    wa.me needs the international number without '+' or leading 0:
    0300-1234567 -> 923001234567 (Pakistan country code 92).
    """
    if not phone:
        return None
    digits = "".join(ch for ch in phone if ch.isdigit())
    if digits.startswith("00"):
        digits = digits[2:]
    elif digits.startswith("0"):
        digits = "92" + digits[1:]
    return f"https://wa.me/{digits}?text={quote(message)}"


def _insert_drafts(db, member: Member, drafts: list[dict]) -> list[dict]:
    if not drafts:
        return []
    for d in drafts:
        d["building_id"] = member.building_id
        d["status"] = "draft"
    return db.table("reminders").insert(drafts).execute().data


def draft_dues_reminders(db, member: Member, flat_numbers: list[str], month: str) -> list[dict]:
    """Agent tool (admin): one draft per flat that still owes money for `month`."""
    require_admin(member)
    building = db.table("buildings").select("name").eq("id", member.building_id).execute().data[0]
    drafts = []
    for flat in {normalize_flat(f) for f in flat_numbers if f}:
        owed = [d for d in get_dues(db, member, flat_number=flat, month=month) if d["balance"] > 0]
        if not owed:
            continue  # already paid: don't nag
        bal = owed[0]["balance"]
        # Bilingual message so every resident can read it.
        msg = (f"Dear resident of {flat}, your maintenance dues of Rs {bal:,.0f} for {month} "
               f"are pending at {building['name']}. Please pay at the earliest. "
               f"| Mohtaram {flat} resident, {month} ki maintenance Rs {bal:,.0f} abhi baqi hai. "
               f"Meharbani kar ke jald ada karein. - Committee")
        drafts.append({"flat_number": flat, "type": "dues", "channel": "email", "message": msg})
    return _insert_drafts(db, member, drafts)


def draft_technician_reminders(db, member: Member, complaint_ids: list[int]) -> list[dict]:
    """Agent tool (admin): remind the ASSIGNED technician of each complaint."""
    require_admin(member)
    if not complaint_ids:
        return []
    complaints = (db.table("complaints").select("*").eq("building_id", member.building_id)
                  .in_("id", [int(i) for i in complaint_ids]).execute().data)
    drafts = []
    for c in complaints:
        if not c.get("assigned_technician_id"):
            continue
        msg = (f"Reminder: complaint #{c['id']} ({c['category']}, {c['priority']}) at flat "
               f"{c['flat_number']} is still {c['status']}. Please visit and update the committee. "
               f"| Yaad dihani: complaint #{c['id']} abhi tak hal nahi hui, meharbani kar ke jald visit karein.")
        drafts.append({"flat_number": c["flat_number"], "type": "complaint",
                       "channel": "whatsapp_link", "message": msg})
    return _insert_drafts(db, member, drafts)


def draft_notice(db, member: Member, title: str, message: str) -> list[dict]:
    """Agent tool (admin): one building-wide notice (flat_number = NULL = everyone)."""
    require_admin(member)
    if not message.strip():
        raise BadRequest("Notice text is empty")
    return _insert_drafts(db, member, [{
        "flat_number": None, "type": "notice", "channel": "in_app",
        "message": f"{title.strip()}\n\n{message.strip()}",
    }])


def _send_email(to: list[str], subject: str, text: str) -> bool:
    s = get_settings()
    if not s.resend_api_key or not to:
        return False  # email not configured: the reminder still shows in-app + WhatsApp link
    try:
        r = httpx.post("https://api.resend.com/emails", timeout=15,
                       headers={"Authorization": f"Bearer {s.resend_api_key}"},
                       json={"from": s.email_from, "to": to, "subject": subject, "text": text})
        return r.status_code < 300
    except httpx.HTTPError:
        return False


def send_reminders(db, member: Member, reminder_ids: list[str]) -> dict:
    """Called ONLY by the admin's "Approve & Send" button (not by the LLM)."""
    require_admin(member)
    drafts = (db.table("reminders").select("*").eq("building_id", member.building_id)
              .eq("status", "draft").in_("id", list(reminder_ids)).execute().data)
    members = db.table("memberships").select("*").eq("building_id", member.building_id).execute().data
    techs = {t["id"]: t for t in db.table("technicians").select("*")
             .eq("building_id", member.building_id).execute().data}

    emails_sent, links = 0, []
    for r in drafts:
        if r["type"] == "complaint":
            # Recipient = technician assigned to the open complaint(s) at this flat.
            comps = (db.table("complaints").select("*").eq("building_id", member.building_id)
                     .eq("flat_number", r["flat_number"]).execute().data)
            for c in comps:
                t = techs.get(c.get("assigned_technician_id"))
                if t and f"#{c['id']}" in r["message"]:
                    links.append({"name": t["name"], "phone": t["phone"],
                                  "url": whatsapp_link(t["phone"], r["message"])})
        else:
            # Notice -> everyone; dues -> members of that flat.
            people = [m for m in members if r["flat_number"] is None or m["flat_number"] == r["flat_number"]]
            subject = "Maintenance dues reminder" if r["type"] == "dues" else "Building notice"
            if _send_email([m["email"] for m in people if m.get("email")], subject, r["message"]):
                emails_sent += 1
            for m in people:
                link = whatsapp_link(m.get("phone"), r["message"])
                if link:
                    links.append({"name": m.get("full_name") or m["flat_number"],
                                  "phone": m["phone"], "url": link})
        db.table("reminders").update({"status": "sent"}).eq("id", r["id"]) \
            .eq("building_id", member.building_id).execute()

    return {"sent": len(drafts), "emails_sent": emails_sent, "whatsapp_links": links}


def cancel_reminders(db, member: Member, reminder_ids: list[str]) -> int:
    require_admin(member)
    rows = (db.table("reminders").delete().eq("building_id", member.building_id)
            .eq("status", "draft").in_("id", list(reminder_ids)).execute().data)
    return len(rows)


def list_reminders(db, member: Member) -> list[dict]:
    q = db.table("reminders").select("*").eq("building_id", member.building_id)
    if not member.is_admin:
        q = q.eq("status", "sent")  # residents never see drafts
    rows = q.order("created_at", desc=True).limit(50).execute().data
    if not member.is_admin:
        own = normalize_flat(member.flat_number)
        rows = [r for r in rows if r["flat_number"] in (None, own)]
    return rows
