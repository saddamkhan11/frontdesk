"use client";
// The main feature: chat with the multi-agent assistant.
// Each assistant message shows: the agent's steps, the answer, expandable sources,
// and approval cards (human-in-the-loop) for anything that messages many people.
import { useEffect, useRef, useState } from "react";
import { useIsAdmin } from "@/components/MemberContext";
import { api } from "@/lib/api";
import type { Approval, ChatResult } from "@/lib/types";

type Msg = { role: "user" | "assistant"; content: string; result?: ChatResult };

const EXAMPLES_RESIDENT = [
  "Mere kitchen ka tap 2 din se leak ho raha hai",
  "Is my maintenance paid till December?",
  "What did the committee decide about water tanker charges in the August meeting?",
];
const EXAMPLES_ADMIN = [
  "Who hasn't paid November dues? Send them reminders and tell me the total pending.",
  "Show all urgent complaints open for more than 3 days and remind the assigned technicians.",
  "Draft a notice: water will be shut off on Sunday 10am-2pm for tank cleaning.",
];

export default function ChatPage() {
  const isAdmin = useIsAdmin();
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const bottom = useRef<HTMLDivElement>(null);

  // Braces matter: an effect may only return a clean-up function. Newer browsers make
  // scrollIntoView() return a Promise, which React would wrongly treat as clean-up.
  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, busy]);

  async function send(text: string) {
    if (!text.trim() || busy) return;
    const history = messages.map((m) => ({ role: m.role, content: m.content }));
    setMessages((m) => [...m, { role: "user", content: text }]);
    setInput("");
    setBusy(true);
    try {
      const result = await api<ChatResult>("/chat", { method: "POST", body: JSON.stringify({ message: text, history }) });
      setMessages((m) => [...m, { role: "assistant", content: result.answer, result }]);
    } catch (e) {
      setMessages((m) => [...m, { role: "assistant", content: `⚠️ ${e instanceof Error ? e.message : "Error"}` }]);
    }
    setBusy(false);
  }

  return (
    // dvh = the height actually visible on phones (vh ignores the browser's address bar).
    // 6rem = mobile top bar + page padding; 4rem = desktop padding.
    <div className="mx-auto flex h-[calc(100dvh-6rem)] max-w-3xl flex-col md:h-[calc(100dvh-4rem)]">
      <h1 className="mb-3 text-2xl font-semibold">Assistant</h1>
      <div className="flex-1 space-y-4 overflow-y-auto pb-4">
        {messages.length === 0 && (
          <div className="card space-y-2">
            <p className="text-sm text-slate-600">Ask in English or Roman Urdu. Try:</p>
            {(isAdmin ? EXAMPLES_ADMIN : EXAMPLES_RESIDENT).map((ex) => (
              <button key={ex} onClick={() => send(ex)}
                className="block w-full rounded-lg border border-slate-200 px-3 py-2 text-left text-sm hover:bg-slate-50">
                {ex}
              </button>
            ))}
          </div>
        )}
        {messages.map((m, i) =>
          m.role === "user" ? (
            <div key={i} className="ml-auto max-w-[85%] break-words rounded-2xl bg-emerald-600 px-4 py-2 text-white">{m.content}</div>
          ) : (
            <AssistantMessage key={i} msg={m} />
          ),
        )}
        {busy && <p className="text-sm text-slate-500">🤖 Thinking and using tools…</p>}
        <div ref={bottom} />
      </div>
      <form onSubmit={(e) => { e.preventDefault(); send(input); }} className="flex gap-2 border-t border-slate-200 pt-3">
        <input className="input" value={input} onChange={(e) => setInput(e.target.value)}
          placeholder="Type a message… e.g. Lift kharab hai" />
        <button className="btn" disabled={busy || !input.trim()}>Send</button>
      </form>
    </div>
  );
}

function AssistantMessage({ msg }: { msg: Msg }) {
  const r = msg.result;
  return (
    <div className="max-w-[95%] space-y-2">
      {/* Agent steps: proves the agent worked through several tools */}
      {r && r.steps.length > 0 && (
        <div className="flex flex-wrap items-center gap-1 text-xs text-slate-500">
          {r.steps.map((s, i) => (
            <span key={i} className="flex items-center gap-1">
              {i > 0 && <span>→</span>}
              <span className={`rounded-full px-2 py-0.5 ${s.ok ? "bg-slate-100" : "bg-red-50 text-red-600"}`}>
                {s.icon} {s.label}
              </span>
            </span>
          ))}
        </div>
      )}
      <div className="card whitespace-pre-wrap text-sm leading-relaxed">{withBold(msg.content)}</div>
      {r && r.sources.length > 0 && (
        <details className="rounded-lg border border-slate-200 bg-white text-sm">
          <summary className="cursor-pointer px-3 py-2 text-slate-600">📎 Sources ({r.sources.length})</summary>
          <div className="space-y-2 px-3 pb-3">
            {r.sources.map((s, i) => (
              <div key={i} className="rounded-md bg-slate-50 p-2">
                <div className="text-xs font-medium text-emerald-700">[{s.citation}] · match {Math.round(s.similarity * 100)}%</div>
                <p className="mt-1 text-xs text-slate-600">{s.content}</p>
              </div>
            ))}
          </div>
        </details>
      )}
      {r?.approvals.map((a, i) => <ApprovalCard key={i} approval={a} />)}
    </div>
  );
}

// LLMs like to write **bold**. Instead of showing the asterisks, split the text on
// **...** and render those parts as <strong>. (No HTML is injected, so it stays safe.)
function withBold(text: string) {
  return text.split(/\*\*(.+?)\*\*/g).map((part, i) => (i % 2 === 1 ? <strong key={i}>{part}</strong> : part));
}

type SendResult = { sent: number; emails_sent: number; whatsapp_links: { name: string; phone: string; url: string }[] };

function ApprovalCard({ approval }: { approval: Approval }) {
  const [state, setState] = useState<"pending" | "busy" | "sent" | "cancelled">("pending");
  const [result, setResult] = useState<SendResult | null>(null);
  const [error, setError] = useState("");

  async function approve() {
    setState("busy");
    try {
      setResult(await api<SendResult>("/reminders/send", { method: "POST", body: JSON.stringify({ ids: approval.reminder_ids }) }));
      setState("sent");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed");
      setState("pending");
    }
  }
  async function cancel() {
    setState("busy");
    await api("/reminders/cancel", { method: "POST", body: JSON.stringify({ ids: approval.reminder_ids }) });
    setState("cancelled");
  }

  return (
    <div className="rounded-xl border-2 border-amber-300 bg-amber-50 p-4 text-sm">
      <div className="font-semibold">✋ Approval needed: {approval.title}</div>
      <p className="text-xs text-slate-600">{approval.items.length} message(s). Nothing is sent until you approve.</p>
      <div className="mt-2 max-h-48 space-y-2 overflow-y-auto">
        {approval.items.map((it, i) => (
          <div key={i} className="rounded-md bg-white p-2 text-xs">
            <span className="font-medium">{it.flat_number ?? "All residents"}:</span> {it.message}
          </div>
        ))}
      </div>
      {state === "pending" || state === "busy" ? (
        <div className="mt-3 flex gap-2">
          <button className="btn" onClick={approve} disabled={state === "busy"}>Approve & Send</button>
          <button className="btn-secondary" onClick={cancel} disabled={state === "busy"}>Cancel</button>
        </div>
      ) : state === "cancelled" ? (
        <p className="mt-2 text-slate-600">❌ Cancelled. Drafts deleted.</p>
      ) : (
        <div className="mt-2 space-y-1">
          <p className="text-emerald-700">✅ Sent {result?.sent} reminder(s){result?.emails_sent ? `, ${result.emails_sent} by email` : ""}.</p>
          {result && result.whatsapp_links.length > 0 && (
            <>
              <p className="text-xs text-slate-600">Send on WhatsApp with one click:</p>
              <div className="flex flex-wrap gap-1">
                {result.whatsapp_links.map((l, i) => (
                  <a key={i} href={l.url} target="_blank" rel="noreferrer"
                    className="rounded-full bg-green-600 px-2 py-0.5 text-xs text-white hover:bg-green-700">
                    WhatsApp {l.name}
                  </a>
                ))}
              </div>
            </>
          )}
        </div>
      )}
      {error && <p className="mt-1 text-red-600">{error}</p>}
    </div>
  );
}
