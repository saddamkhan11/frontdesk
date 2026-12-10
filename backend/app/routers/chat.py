"""POST /chat — runs the multi-agent graph and logs every run to agent_logs."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from ..agents.graph import run_agent
from ..agents.llm import LLMBusyError
from ..agents.tools import AgentContext
from ..auth import Member, get_member
from ..db import get_supabase

router = APIRouter(tags=["chat"])


class HistoryItem(BaseModel):
    role: str
    content: str


class ChatIn(BaseModel):
    message: str
    history: list[HistoryItem] = []


@router.post("/chat")
def chat(body: ChatIn, m: Member = Depends(get_member)):
    db = get_supabase()
    building = db.table("buildings").select("name").eq("id", m.building_id).execute().data[0]
    ctx = AgentContext(db=db, member=m, building_name=building["name"])

    try:
        result = run_agent(ctx, body.message.strip()[:2000], [h.model_dump() for h in body.history])
    except LLMBusyError as e:
        # Friendly message instead of a crash when Groq rate-limits us.
        result = {"agent": None, "answer": str(e), "steps": ctx.steps,
                  "sources": ctx.sources, "approvals": ctx.approvals}

    # Transparency: store what the user asked, which tools ran, and the answer.
    db.table("agent_logs").insert({
        "building_id": m.building_id, "user_id": m.user_id, "user_message": body.message,
        "tool_calls": result["steps"], "final_answer": result["answer"],
    }).execute()
    return result
