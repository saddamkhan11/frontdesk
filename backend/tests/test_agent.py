"""Agent tests WITHOUT calling Groq: we replace llm.chat with a scripted fake.

This proves the multi-step tool loop, routing, role filtering and that the
LLM cannot bypass permissions by passing other flats/buildings in arguments.
"""
import json
from types import SimpleNamespace

from app.agents import graph, llm
from app.agents.tools import AgentContext, execute_tool, tools_for


def msg(content=None, calls=None):
    tool_calls = [SimpleNamespace(id=f"call{i}", function=SimpleNamespace(name=n, arguments=json.dumps(a)))
                  for i, (n, a) in enumerate(calls or [])]
    return SimpleNamespace(content=content, tool_calls=tool_calls or None)


def script(monkeypatch, replies):
    replies = iter(replies)
    monkeypatch.setattr(llm, "chat", lambda *a, **k: next(replies))


def test_residents_do_not_get_admin_tools(resident, admin):
    names = {t.name for t in tools_for("dues", resident)}
    assert names == {"get_dues", "search_documents"}
    assert "mark_payment" in {t.name for t in tools_for("dues", admin)}


def test_llm_cannot_bypass_flat_check(db, resident):
    ctx = AgentContext(db=db, member=resident)
    tools = tools_for("complaint", resident)
    out = execute_tool("create_complaint", {"flat_number": "A-101", "category": "plumbing",
                                            "description": "x", "location_type": "inside_flat",
                                            "priority": "low"}, ctx, tools)
    assert "error" in out and db.rows("complaints") == []
    # calling a tool the resident was not given is refused too
    out = execute_tool("mark_payment", {"flat_number": "B-304", "month": "2026-11", "amount": 1}, ctx, tools)
    assert "not available" in out["error"]


def test_multi_step_common_area_complaint(db, resident, monkeypatch):
    """Supervisor -> complaint agent: create -> find plumber -> assign -> answer."""
    script(monkeypatch, [
        msg('{"agent": "complaint"}'),  # supervisor
        msg(calls=[("create_complaint", {"category": "plumbing", "description": "Main tank leaking",
                                         "location_type": "common_area", "priority": "high"})]),
        msg(calls=[("find_technician", {"trade": "plumber"})]),
        msg(calls=[("assign_technician", {"complaint_id": 1, "technician_id": "t-plumb"})]),
        msg("Complaint #1 logged and assigned to Aslam."),
    ])
    ctx = AgentContext(db=db, member=resident, building_name="Gulshan Heights")
    result = graph.run_agent(ctx, "Main tank leak ho raha hai")
    assert result["agent"] == "complaint"
    assert [s["label"] for s in result["steps"]] == [
        "Routed to complaint agent", "Logged complaint #1", "Found 1 plumber(s)", "Assigned to Aslam"]
    assert db.rows("complaints")[0]["status"] == "assigned"


def test_bulk_reminders_need_approval(db, admin, monkeypatch):
    db.add("dues", building_id="bA", flat_number="B-304", month="2026-11", amount=5000,
           paid_amount=0, status="unpaid")
    script(monkeypatch, [
        msg('{"agent": "dues"}'),
        msg(calls=[("get_dues_summary", {"month": "2026-11"})]),
        msg(calls=[("draft_reminders", {"flat_numbers": ["B-304"], "month": "2026-11"})]),
        msg("1 defaulter, Rs 5,000 pending. Reminders are waiting for your approval."),
    ])
    result = graph.run_agent(AgentContext(db=db, member=admin), "Who hasn't paid November dues?")
    assert len(result["approvals"]) == 1
    assert result["approvals"][0]["kind"] == "dues_reminders"
    assert db.rows("reminders")[0]["status"] == "draft"  # NOT sent until admin approves


def test_supervisor_falls_back_to_keywords(db, resident, monkeypatch):
    script(monkeypatch, [msg("not json"), msg("Hello!")])
    result = graph.run_agent(AgentContext(db=db, member=resident), "Is my maintenance paid?")
    assert result["agent"] == "dues"


def test_repeated_tool_calls_are_capped(db, resident, monkeypatch):
    """The 4th call of the same tool is refused and the agent must answer right away."""
    repeat = [msg(calls=[("get_dues", {})])] * 4
    script(monkeypatch, [msg('{"agent": "dues"}'), *repeat, msg("Answer from what I have")])
    result = graph.run_agent(AgentContext(db=db, member=resident), "dues?")
    assert sum(1 for s in result["steps"] if s["tool"] == "get_dues") == 3  # only 3 really ran
    assert result["answer"] == "Answer from what I have"


def test_step_limit_forces_final_answer(db, resident, monkeypatch):
    from app.agents import tools as tools_module
    monkeypatch.setattr(tools_module, "MAX_CALLS_PER_TOOL", 100)  # test the step limit on its own
    looping = [msg(calls=[("get_dues", {})])] * 6
    script(monkeypatch, [msg('{"agent": "dues"}'), *looping, msg("Final answer")])
    result = graph.run_agent(AgentContext(db=db, member=resident), "dues?")
    assert result["answer"] == "Final answer"


def test_invented_citation_is_removed():
    """A citation the search never returned (the 'dues' bug) is deleted; a real one stays."""
    answer = "December tak paid nahi hai. [Bylaws 2023, page 3]"
    assert graph.remove_unbacked_citations(answer, []) == "December tak paid nahi hai."

    sources = [{"citation": "Minutes 12 Aug 2026, page 1", "content": "...", "similarity": 0.9}]
    answer = "Rs 1,200 per month [Minutes 12 Aug 2026, page 1] and pool 6am [Bylaws 2023, page 9]."
    assert graph.remove_unbacked_citations(answer, sources) == \
        "Rs 1,200 per month [Minutes 12 Aug 2026, page 1] and pool 6am."


def test_charge_questions_go_to_documents():
    """'How much is the X charge / since when' is a rule question, not a payment lookup.
    Keyword routing (used when the LLM router fails) must send it to the knowledge agent."""
    assert graph.keyword_route("Generator charge kitna hai aur kab se laga?") == "knowledge"
    assert graph.keyword_route("Mera bill paid hai?") == "dues"


def test_dues_agent_can_search_documents(resident, admin):
    """Without a search tool the dues agent invented a generator charge; now it can look it up."""
    for member in (resident, admin):
        assert "search_documents" in {t.name for t in tools_for("dues", member)}


def test_wide_bracket_citations_are_normalised_and_checked():
    sources = [{"citation": "Minutes 14 Sep 2026, page 1"}]
    answer = "Rs 800 \u3010Minutes 14 Sep 2026, page 1\u3011. Fake \u3010Bylaws 1999, page 9\u3011."
    assert graph.remove_unbacked_citations(answer, sources) == "Rs 800 [Minutes 14 Sep 2026, page 1]. Fake."
