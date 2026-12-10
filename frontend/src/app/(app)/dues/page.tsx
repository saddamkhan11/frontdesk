"use client";
// Dues. Residents: only their own flat (backend enforces).
// Admins: month summary, CSV upload, add a bill, record a payment.
import { useCallback, useEffect, useState } from "react";
import { useIsAdmin } from "@/components/MemberContext";
import { Badge, ErrorText, Stat } from "@/components/ui";
import { api, rs } from "@/lib/api";
import type { Due } from "@/lib/types";

interface Summary { total_due: number; total_collected: number; total_pending: number; collection_percent: number; defaulters: unknown[] }

export default function DuesPage() {
  const isAdmin = useIsAdmin();
  const [rows, setRows] = useState<Due[]>([]);
  const [month, setMonth] = useState("");
  const [summary, setSummary] = useState<Summary | null>(null);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");

  // All setState calls happen inside promise callbacks (after the fetch), not synchronously.
  const load = useCallback(() => {
    api<Due[]>(`/dues${month ? `?month=${month}` : ""}`).then(setRows).catch((e) => setError(e.message));
    const summaryReq = isAdmin && month ? api<Summary>(`/dues/summary?month=${month}`) : Promise.resolve(null);
    summaryReq.then(setSummary).catch(() => setSummary(null));
  }, [month, isAdmin]);
  useEffect(load, [load]);

  async function run(fn: () => Promise<unknown>, ok: string) {
    setError(""); setMsg("");
    try { await fn(); setMsg(ok); load(); } catch (e) { setError(e instanceof Error ? e.message : "Failed"); }
  }

  const months = Array.from(new Set(rows.map((r) => r.month)));

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">{isAdmin ? "Maintenance dues" : "My dues"}</h1>

      <div className="flex flex-wrap items-center gap-2">
        <label className="text-sm text-slate-600">Month</label>
        <input type="month" className="input w-auto" value={month} onChange={(e) => setMonth(e.target.value)} />
        {month && <button className="btn-secondary" onClick={() => setMonth("")}>All months</button>}
        {!month && months.length > 0 && <span className="text-xs text-slate-500">showing {months.length} month(s)</span>}
      </div>

      {summary && (
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-4">
          <Stat label="Total due" value={rs(summary.total_due)} />
          <Stat label="Collected" value={rs(summary.total_collected)} />
          <Stat label="Pending" value={rs(summary.total_pending)} hint={`${summary.defaulters.length} flat(s)`} />
          <Stat label="Collection" value={`${summary.collection_percent}%`} />
        </div>
      )}

      {isAdmin && <AdminTools onRun={run} />}
      <ErrorText error={error} />
      {msg && <p className="text-sm text-emerald-700">{msg}</p>}

      <div className="card overflow-x-auto p-0">
        <table className="table">
          <thead><tr><th>Flat</th><th>Month</th><th>Amount</th><th>Paid</th><th>Balance</th><th>Status</th></tr></thead>
          <tbody>
            {rows.map((d) => (
              <tr key={d.id}>
                <td className="font-medium">{d.flat_number}</td><td>{d.month}</td>
                <td>{rs(d.amount)}</td><td>{rs(d.paid_amount)}</td><td>{rs(d.balance)}</td>
                <td><Badge value={d.status} /></td>
              </tr>
            ))}
            {rows.length === 0 && <tr><td colSpan={6} className="text-center text-slate-500">No dues records.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function AdminTools({ onRun }: { onRun: (fn: () => Promise<unknown>, ok: string) => void }) {
  const [pay, setPay] = useState({ flat_number: "", month: "", amount: "" });
  const [bill, setBill] = useState({ flat_number: "", month: "", amount: "" });

  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
      <form className="card space-y-2" onSubmit={(e) => { e.preventDefault();
        onRun(() => api("/dues/payment", { method: "POST", body: JSON.stringify({ ...pay, amount: Number(pay.amount) }) }), "Payment recorded"); }}>
        <h3 className="font-medium">Record payment</h3>
        <input className="input" placeholder="Flat (B-304)" required value={pay.flat_number} onChange={(e) => setPay({ ...pay, flat_number: e.target.value })} />
        <input className="input" type="month" required value={pay.month} onChange={(e) => setPay({ ...pay, month: e.target.value })} />
        <input className="input" type="number" placeholder="Amount" required value={pay.amount} onChange={(e) => setPay({ ...pay, amount: e.target.value })} />
        <button className="btn w-full">Save payment</button>
      </form>

      <form className="card space-y-2" onSubmit={(e) => { e.preventDefault();
        onRun(() => api("/dues", { method: "POST", body: JSON.stringify([{ ...bill, amount: Number(bill.amount) }]) }), "Bill added"); }}>
        <h3 className="font-medium">Add a bill</h3>
        <input className="input" placeholder="Flat (B-304)" required value={bill.flat_number} onChange={(e) => setBill({ ...bill, flat_number: e.target.value })} />
        <input className="input" type="month" required value={bill.month} onChange={(e) => setBill({ ...bill, month: e.target.value })} />
        <input className="input" type="number" placeholder="Amount" required value={bill.amount} onChange={(e) => setBill({ ...bill, amount: e.target.value })} />
        <button className="btn w-full">Add bill</button>
      </form>

      <form className="card space-y-2" onSubmit={(e) => { e.preventDefault();
        const file = (e.currentTarget.elements.namedItem("csv") as HTMLInputElement).files?.[0];
        if (!file) return;
        const fd = new FormData(); fd.append("file", file);
        onRun(() => api("/dues/upload-csv", { method: "POST", body: fd }), "CSV imported"); }}>
        <h3 className="font-medium">Upload CSV</h3>
        <p className="text-xs text-slate-500">Columns: flat_number, month (YYYY-MM), amount, paid_amount (optional)</p>
        <input name="csv" type="file" accept=".csv" required className="text-sm" />
        <button className="btn w-full">Import</button>
      </form>
    </div>
  );
}
