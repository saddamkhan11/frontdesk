"use client";
// Building info, join code (admin only) and the members list (admin only).
import { useEffect, useState } from "react";
import { useIsAdmin, useMe } from "@/components/MemberContext";
import { ErrorText } from "@/components/ui";
import { api } from "@/lib/api";
import type { Membership } from "@/lib/types";

interface Building { id: string; name: string; address: string | null; join_code?: string }
type Member = Membership & { phone: string | null };

export default function SettingsPage() {
  const me = useMe();
  const isAdmin = useIsAdmin();
  const [b, setB] = useState<Building | null>(null);
  const [members, setMembers] = useState<Member[]>([]);
  const [error, setError] = useState("");
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    api<Building>("/building").then(setB).catch((e) => setError(e.message));
    if (isAdmin) api<Member[]>("/members").then(setMembers).catch((e) => setError(e.message));
  }, [isAdmin]);

  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (!b) return;
    try {
      await api("/building", { method: "PATCH", body: JSON.stringify({ name: b.name, address: b.address }) });
      setSaved(true);
    } catch (err) { setError(err instanceof Error ? err.message : "Failed"); }
  }

  if (!b) return error ? <ErrorText error={error} /> : <p className="text-slate-500">Loading…</p>;

  return (
    <div className="max-w-3xl space-y-6">
      <h1 className="text-2xl font-semibold">Settings</h1>

      <form onSubmit={save} className="card space-y-3">
        <h2 className="font-semibold">Building</h2>
        <div><label className="label">Name</label>
          <input className="input" disabled={!isAdmin} value={b.name} onChange={(e) => setB({ ...b, name: e.target.value })} /></div>
        <div><label className="label">Address</label>
          <input className="input" disabled={!isAdmin} value={b.address ?? ""} onChange={(e) => setB({ ...b, address: e.target.value })} /></div>
        {isAdmin && <button className="btn">Save</button>}
        {saved && <span className="ml-2 text-sm text-emerald-700">Saved</span>}
      </form>

      {isAdmin && b.join_code && (
        <div className="card">
          <h2 className="font-semibold">Join code</h2>
          <p className="text-sm text-slate-600">Share this with residents. They enter it after signing up.</p>
          <div className="mt-2 inline-block rounded-lg bg-emerald-50 px-4 py-2 font-mono text-2xl tracking-widest text-emerald-800">{b.join_code}</div>
        </div>
      )}

      <div className="card">
        <h2 className="font-semibold">My account</h2>
        <p className="text-sm text-slate-600">{me.user.email} · {me.membership?.role} {me.membership?.flat_number && `· ${me.membership.flat_number}`}</p>
      </div>

      {isAdmin && (
        <div className="card overflow-x-auto p-0">
          <h2 className="p-4 pb-0 font-semibold">Members ({members.length})</h2>
          <table className="table">
            <thead><tr><th>Name</th><th>Flat</th><th>Role</th><th>Email</th><th>Phone</th></tr></thead>
            <tbody>
              {members.map((m) => (
                <tr key={m.user_id}><td>{m.full_name}</td><td>{m.flat_number ?? "—"}</td><td>{m.role}</td><td>{m.email}</td><td>{m.phone}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <ErrorText error={error} />
    </div>
  );
}
