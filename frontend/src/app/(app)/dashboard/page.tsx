"use client";
// Admin: building-wide numbers + recent agent activity.
// Resident: their own open complaints and pending dues.
import Link from "next/link";
import { useEffect, useState } from "react";
import { useIsAdmin } from "@/components/MemberContext";
import { Badge, ErrorText, Stat } from "@/components/ui";
import { api, rs, shortDate } from "@/lib/api";
import type { Complaint, Step } from "@/lib/types";

interface Dashboard {
  month: string;
  open_complaints: number;
  urgent_open: number;
  pending_dues_total: number;
  collection_percent: number;
  recent_complaints: Complaint[];
  recent_activity?: { id: string; user_message: string; tool_calls: Step[]; created_at: string }[];
}

export default function DashboardPage() {
  const isAdmin = useIsAdmin();
  const [d, setD] = useState<Dashboard | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api<Dashboard>("/dashboard").then(setD).catch((e) => setError(e.message));
  }, []);

  if (error) return <ErrorText error={error} />;
  if (!d) return <p className="text-slate-500">Loading…</p>;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-2xl font-semibold">Dashboard</h1>
        <Link href="/chat" className="btn">💬 Ask the assistant</Link>
      </div>

      {/* 2 small stat cards per row on phones, 4 on wide screens */}
      <div className="grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
        <Stat label={isAdmin ? "Open complaints" : "My open complaints"} value={d.open_complaints} />
        <Stat label="Urgent open" value={d.urgent_open} />
        <Stat label={isAdmin ? "Pending dues (all months)" : "My pending dues"} value={rs(d.pending_dues_total)} />
        <Stat label={`Collection ${d.month}`} value={`${d.collection_percent}%`} />
      </div>

      {/* grid-cols-1 = minmax(0,1fr): long text wraps instead of widening the column */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="card">
          <h2 className="mb-2 font-semibold">Recent complaints</h2>
          {d.recent_complaints.length === 0 && <p className="text-sm text-slate-500">No complaints yet.</p>}
          <ul className="divide-y divide-slate-100">
            {d.recent_complaints.map((c) => (
              <li key={c.id} className="flex items-start justify-between gap-2 py-2 text-sm">
                <span className="min-w-0 break-words">
                  <span className="font-medium">#{c.id}</span> {c.flat_number} · {c.description}
                </span>
                <span className="flex shrink-0 gap-1"><Badge value={c.priority} /><Badge value={c.status} /></span>
              </li>
            ))}
          </ul>
        </section>

        {isAdmin && (
          <section className="card">
            <h2 className="mb-2 font-semibold">Recent assistant activity</h2>
            {(d.recent_activity ?? []).length === 0 && <p className="text-sm text-slate-500">No chats yet.</p>}
            <ul className="divide-y divide-slate-100">
              {(d.recent_activity ?? []).map((a) => (
                <li key={a.id} className="py-2 text-sm">
                  <div className="truncate">“{a.user_message}”</div>
                  <div className="break-words text-xs text-slate-500">
                    {shortDate(a.created_at)} · {a.tool_calls.map((s) => `${s.icon} ${s.label}`).join(" → ")}
                  </div>
                </li>
              ))}
            </ul>
          </section>
        )}
      </div>
    </div>
  );
}
