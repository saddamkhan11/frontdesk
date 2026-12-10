"use client";
// Complaints table with filters. Residents see only their flat (the backend enforces it).
// Admins can assign technicians and change status inline.
import { useCallback, useEffect, useState } from "react";
import { useIsAdmin } from "@/components/MemberContext";
import { Badge, ErrorText } from "@/components/ui";
import { api, shortDate } from "@/lib/api";
import type { Complaint, Technician } from "@/lib/types";

const STATUSES = ["open", "assigned", "in_progress", "resolved"];
const PRIORITIES = ["low", "medium", "high", "urgent"];

export default function ComplaintsPage() {
  const isAdmin = useIsAdmin();
  const [rows, setRows] = useState<Complaint[] | null>(null); // null = still loading
  const [techs, setTechs] = useState<Technician[]>([]);
  const [filter, setFilter] = useState({ status: "", priority: "" });
  const [error, setError] = useState("");
  const [showForm, setShowForm] = useState(false);

  const load = useCallback(() => {
    const qs = new URLSearchParams(Object.entries(filter).filter(([, v]) => v));
    api<Complaint[]>(`/complaints?${qs}`).then(setRows).catch((e) => setError(e.message));
  }, [filter]);

  useEffect(load, [load]);
  useEffect(() => {
    if (isAdmin) api<Technician[]>("/technicians").then((t) => setTechs(t.filter((x) => x.active)));
  }, [isAdmin]);

  async function act(path: string, body: object) {
    setError("");
    try {
      await api(path, { method: path.endsWith("/assign") ? "POST" : "PATCH", body: JSON.stringify(body) });
      load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed");
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-2xl font-semibold">Complaints</h1>
        <button className="btn" onClick={() => setShowForm(!showForm)}>{showForm ? "Close" : "+ New complaint"}</button>
      </div>

      {showForm && <NewComplaint isAdmin={isAdmin} onDone={() => { setShowForm(false); load(); }} />}

      <div className="flex flex-wrap gap-2">
        <select className="input w-auto" value={filter.status} onChange={(e) => setFilter({ ...filter, status: e.target.value })}>
          <option value="">All statuses</option>
          {STATUSES.map((s) => <option key={s}>{s}</option>)}
        </select>
        <select className="input w-auto" value={filter.priority} onChange={(e) => setFilter({ ...filter, priority: e.target.value })}>
          <option value="">All priorities</option>
          {PRIORITIES.map((p) => <option key={p}>{p}</option>)}
        </select>
      </div>
      <ErrorText error={error} />

      <div className="card overflow-x-auto p-0">
        <table className="table">
          <thead>
            <tr><th>#</th><th>Flat</th><th>Issue</th><th>Priority</th><th>Status</th><th>Technician</th><th>Date</th></tr>
          </thead>
          <tbody>
            {(rows ?? []).map((c) => (
              <tr key={c.id}>
                <td className="font-medium">{c.id}</td>
                <td>{c.flat_number}</td>
                <td className="min-w-48 whitespace-normal">
                  <div>{c.description}</div>
                  <div className="text-xs text-slate-500">{c.category} · {c.location_type.replace("_", " ")}</div>
                </td>
                <td><Badge value={c.priority} /></td>
                <td>
                  {isAdmin ? (
                    <select className="input py-1" value={c.status}
                      onChange={(e) => act(`/complaints/${c.id}`, { status: e.target.value })}>
                      {STATUSES.map((s) => <option key={s}>{s}</option>)}
                    </select>
                  ) : <Badge value={c.status} />}
                </td>
                <td>
                  {isAdmin ? (
                    <select className="input py-1" value={c.assigned_technician_id ?? ""}
                      onChange={(e) => e.target.value && act(`/complaints/${c.id}/assign`, { technician_id: e.target.value })}>
                      <option value="">— assign —</option>
                      {techs.map((t) => <option key={t.id} value={t.id}>{t.name} ({t.trade})</option>)}
                    </select>
                  ) : (c.technician_name ?? "—")}
                </td>
                <td className="whitespace-nowrap text-xs text-slate-500">{shortDate(c.created_at)}</td>
              </tr>
            ))}
            {rows?.length === 0 && <tr><td colSpan={7} className="text-center text-slate-500">No complaints.</td></tr>}
            {rows === null && <tr><td colSpan={7} className="text-center text-slate-500">Loading…</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function NewComplaint({ isAdmin, onDone }: { isAdmin: boolean; onDone: () => void }) {
  const [f, setF] = useState({ flat_number: "", category: "plumbing", description: "", location_type: "inside_flat", priority: "medium" });
  const [error, setError] = useState("");

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    try {
      await api("/complaints", { method: "POST", body: JSON.stringify({ ...f, flat_number: f.flat_number || null }) });
      onDone();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed");
    }
  }

  return (
    <form onSubmit={submit} className="card grid grid-cols-1 gap-3 sm:grid-cols-2">
      {isAdmin && (
        <div><label className="label">Flat</label>
          <input className="input" value={f.flat_number} onChange={(e) => setF({ ...f, flat_number: e.target.value })} placeholder="B-304" /></div>
      )}
      <div><label className="label">Category</label>
        <select className="input" value={f.category} onChange={(e) => setF({ ...f, category: e.target.value })}>
          {["plumbing", "electrical", "carpentry", "lift", "cleaning", "security", "other"].map((c) => <option key={c}>{c}</option>)}
        </select></div>
      <div><label className="label">Where</label>
        <select className="input" value={f.location_type} onChange={(e) => setF({ ...f, location_type: e.target.value })}>
          <option value="inside_flat">Inside my flat</option><option value="common_area">Common area</option>
        </select></div>
      <div><label className="label">Priority</label>
        <select className="input" value={f.priority} onChange={(e) => setF({ ...f, priority: e.target.value })}>
          {PRIORITIES.map((p) => <option key={p}>{p}</option>)}
        </select></div>
      <div className="sm:col-span-2"><label className="label">Description</label>
        <textarea className="input" required rows={2} value={f.description} onChange={(e) => setF({ ...f, description: e.target.value })} /></div>
      <ErrorText error={error} />
      <div className="sm:col-span-2"><button className="btn">Submit complaint</button></div>
    </form>
  );
}
