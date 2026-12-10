"use client";
// Admin page: add technicians and switch them active/inactive.
import { useCallback, useEffect, useState } from "react";
import { useIsAdmin } from "@/components/MemberContext";
import { ErrorText } from "@/components/ui";
import { api } from "@/lib/api";
import type { Technician } from "@/lib/types";

const TRADES = ["plumber", "electrician", "carpenter", "lift", "cleaning", "other"];

export default function TechniciansPage() {
  const isAdmin = useIsAdmin();
  const [rows, setRows] = useState<Technician[]>([]);
  const [f, setF] = useState({ name: "", trade: "plumber", phone: "" });
  const [error, setError] = useState("");

  const load = useCallback(() => api<Technician[]>("/technicians").then(setRows).catch((e) => setError(e.message)), []);
  useEffect(() => { load(); }, [load]);

  async function save(path: string, method: string, body: object) {
    setError("");
    try { await api(path, { method, body: JSON.stringify(body) }); load(); }
    catch (e) { setError(e instanceof Error ? e.message : "Failed"); }
  }

  if (!isAdmin) return <p className="text-slate-500">Only committee admins can manage technicians.</p>;

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Technicians</h1>
      <form className="card grid grid-cols-1 gap-3 sm:grid-cols-4" onSubmit={(e) => { e.preventDefault();
        save("/technicians", "POST", f); setF({ name: "", trade: "plumber", phone: "" }); }}>
        <input className="input" placeholder="Name" required value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} />
        <select className="input" value={f.trade} onChange={(e) => setF({ ...f, trade: e.target.value })}>
          {TRADES.map((t) => <option key={t}>{t}</option>)}
        </select>
        <input className="input" placeholder="Phone 0300-1234567" value={f.phone} onChange={(e) => setF({ ...f, phone: e.target.value })} />
        <button className="btn">+ Add technician</button>
      </form>
      <ErrorText error={error} />
      <div className="card overflow-x-auto p-0">
        <table className="table">
          <thead><tr><th>Name</th><th>Trade</th><th>Phone</th><th>Active</th></tr></thead>
          <tbody>
            {rows.map((t) => (
              <tr key={t.id} className={t.active ? "" : "opacity-50"}>
                <td className="font-medium">{t.name}</td><td>{t.trade}</td><td>{t.phone}</td>
                <td><input type="checkbox" checked={t.active}
                  onChange={(e) => save(`/technicians/${t.id}`, "PATCH", { active: e.target.checked })} /></td>
              </tr>
            ))}
            {rows.length === 0 && <tr><td colSpan={4} className="text-center text-slate-500">No technicians yet.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
