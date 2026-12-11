"""Multi-agent system built with LangGraph.

    START -> supervisor --(route)--> complaint | dues | knowledge | notice | general -> END

* supervisor: one cheap LLM call that only decides WHICH specialist should answer.
* specialists: each runs a "tool loop": ask LLM -> it calls tools -> we run them ->
  give results back -> repeat until it answers in plain text (max N rounds).
  This loop is what lets one agent do several steps on its own
  (e.g. check bylaws -> create complaint -> find plumber -> assign).

LangGraph gives us the graph structure (nodes + conditional edges + shared state),
which makes adding a new specialist just "add a node + an edge".
"""
import json
import re
from typing import TypedDict

from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph

from ..config import get_settings
from . import llm
from .prompts import SPECIALISTS, SUPERVISOR, common_rules
from .tools import AgentContext, execute_tool, tools_for

AGENTS = ["complaint", "dues", "knowledge", "notice", "general"]


class ChatState(TypedDict, total=False):
    message: str          # the user's new message
    history: list[dict]   # earlier turns [{role, content}] for context
    route: str            # chosen specialist
    answer: str           # final reply text


def _ctx(config: RunnableConfig) -> AgentContext:
    # The context (db, logged-in member...) travels in LangGraph's config, NOT in the
    # state, so the LLM can never see or change it.
    return config["configurable"]["ctx"]


# ------------------------------------------------------------------ supervisor
KEYWORDS = {
    "dues": ["due", "dues", "paid", "pay", "payment", "maintenance fee", "defaulter", "paisa", "jama", "fees", "bill"],
    "complaint": ["leak", "broken", "complaint", "repair", "tap", "plumb", "electric", "light", "lift",
                  "kharab", "toot", "technician", "urgent", "fix"],
    "notice": ["notice", "announce", "announcement", "elaan"],
    "knowledge": ["rule", "bylaw", "minutes", "meeting", "decide", "decision", "policy", "allowed", "qanoon", "faisla"],
}
# "How much is the generator charge / since when" is a question about a RULE, even though it sounds
# like money, so these words win over the dues words above.
CHARGE_RULE_WORDS = ["charge", "kab se", "since when"]


def keyword_route(message: str) -> str:
    """Fallback router if the LLM's JSON can't be parsed."""
    text = message.lower()
    if any(w in text for w in CHARGE_RULE_WORDS):
        return "knowledge"
    for agent, words in KEYWORDS.items():
        if any(w in text for w in words):
            return agent
    return "general"


def supervisor(state: ChatState, config: RunnableConfig) -> ChatState:
    ctx = _ctx(config)
    msgs = [{"role": "system", "content": SUPERVISOR},
            {"role": "user", "content": f"User role: {ctx.member.role}\nMessage: {state['message']}"}]
    try:
        route = json.loads(llm.chat(msgs, json_mode=True).content or "{}").get("agent")
    except (json.JSONDecodeError, AttributeError):
        route = None
    if route not in AGENTS:
        route = keyword_route(state["message"])
    ctx.steps.append({"tool": "supervisor", "icon": "🧭", "label": f"Routed to {route} agent", "ok": True})
    return {"route": route}


# ------------------------------------------------------------------ specialists
def run_specialist(agent: str, state: ChatState, ctx: AgentContext) -> str:
    tools = tools_for(agent, ctx.member)
    system = SPECIALISTS[agent] + "\n\n" + common_rules(ctx.member.role, ctx.member.flat_number, ctx.building_name)
    messages = [{"role": "system", "content": system}]
    messages += [{"role": h["role"], "content": h["content"]} for h in state.get("history", [])[-6:]
                 if h.get("role") in ("user", "assistant") and h.get("content")]
    messages.append({"role": "user", "content": state["message"]})

    for _ in range(get_settings().max_agent_steps):
        if ctx.limit_hit:
            break  # a tool was over-used: stop looping and force the final answer below
        reply = llm.chat(messages, tools=[t.schema() for t in tools] or None)
        if not reply.tool_calls:
            return reply.content or ""
        # Remember what the LLM asked for, then append each tool's result.
        messages.append({"role": "assistant", "content": reply.content or "", "tool_calls": [
            {"id": tc.id, "type": "function",
             "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
            for tc in reply.tool_calls]})
        for tc in reply.tool_calls:
            result = execute_tool(tc.function.name, tc.function.arguments, ctx, tools)
            messages.append({"role": "tool", "tool_call_id": tc.id,
                             "content": json.dumps(result, default=str)[:6000]})  # cap tokens

    # Safety net: too many rounds -> force a final answer without tools.
    messages.append({"role": "user", "content": "Stop calling tools and give your final answer now."})
    return llm.chat(messages).content or ""


def make_node(agent: str):
    def node(state: ChatState, config: RunnableConfig) -> ChatState:
        return {"answer": run_specialist(agent, state, _ctx(config))}
    node.__name__ = f"{agent}_agent"
    return node


# ------------------------------------------------------------------ the graph
def build_graph():
    g = StateGraph(ChatState)
    g.add_node("supervisor", supervisor)
    for a in AGENTS:
        g.add_node(a, make_node(a))
        g.add_edge(a, END)
    g.add_edge(START, "supervisor")
    # Conditional edge: read state["route"] and jump to that specialist node.
    g.add_conditional_edges("supervisor", lambda s: s["route"], {a: a for a in AGENTS})
    return g.compile()


GRAPH = build_graph()


CITATION = re.compile(r"\s*\[([^\[\]]+?, page \d+)\]")


def remove_unbacked_citations(answer: str, sources: list[dict]) -> str:
    """Delete any [Label, page N] that no search actually returned this turn.

    The prompt forbids invented citations, but a prompt is only a hint to the LLM.
    A fake citation would look like proof from the bylaws, so the CODE enforces it:
    a citation survives only if its label is in ctx.sources (filled by the search tools).
    """
    # Some models write 【Label, page N】 instead of [Label, page N]: normalise first, so those
    # are checked too and the UI shows one consistent style.
    answer = answer.replace("\u3010", "[").replace("\u3011", "]")
    real = {s["citation"] for s in sources}
    return CITATION.sub(lambda m: m.group(0) if m.group(1) in real else "", answer).strip()


def run_agent(ctx: AgentContext, message: str, history: list[dict] | None = None) -> dict:
    final = GRAPH.invoke({"message": message, "history": history or []},
                         config={"configurable": {"ctx": ctx}})
    answer = remove_unbacked_citations(final.get("answer", ""), ctx.sources)
    return {"agent": final.get("route"), "answer": answer,
            "steps": ctx.steps, "sources": ctx.sources, "approvals": ctx.approvals}
