"use client";
// After sign-up: either create a building (you become ADMIN)
// or join one with a code like GH-4821 (you become RESIDENT).
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { createClient } from "@/lib/supabase/client";
import type { Me } from "@/lib/types";

export default function Onboarding() {
  const router = useRouter();
  const [tab, setTab] = useState<"create" | "join">("join");
  const [form, setForm] = useState({ name: "", address: "", join_code: "", flat_number: "", full_name: "", phone: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  // Not logged in -> login. Already in a building -> straight to the app.
  useEffect(() => {
    api<Me>("/me")
      .then((me) => me.membership && router.replace("/dashboard"))
      .catch((e) => e instanceof ApiError && e.status === 401 && router.replace("/login"));
  }, [router]);

  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm({ ...form, [k]: e.target.value });

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      if (tab === "create") {
        await api("/onboarding/create-building", {
          method: "POST",
          body: JSON.stringify({ name: form.name, address: form.address, full_name: form.full_name,
            phone: form.phone, flat_number: form.flat_number || null }),
        });
      } else {
        await api("/onboarding/join", {
          method: "POST",
          body: JSON.stringify({ join_code: form.join_code, flat_number: form.flat_number,
            full_name: form.full_name, phone: form.phone }),
        });
      }
      router.replace("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
      setBusy(false);
    }
  }

  return (
    <main className="flex flex-1 items-center justify-center p-6">
      <form onSubmit={submit} className="card w-full max-w-md space-y-4">
        <h1 className="text-2xl font-semibold">Set up your building</h1>
        <div className="grid grid-cols-2 gap-2 rounded-lg bg-slate-100 p-1 text-sm">
          {(["join", "create"] as const).map((t) => (
            <button type="button" key={t} onClick={() => setTab(t)}
              className={`rounded-md py-2 ${tab === t ? "bg-white font-medium shadow-sm" : "text-slate-500"}`}>
              {t === "join" ? "Join with code (resident)" : "Create building (committee)"}
            </button>
          ))}
        </div>

        {tab === "create" ? (
          <>
            <Field label="Building name" value={form.name} onChange={set("name")} placeholder="Gulshan Heights" required />
            <Field label="Address" value={form.address} onChange={set("address")} placeholder="Block 13-D, Gulshan-e-Iqbal, Karachi" />
            <Field label="Your flat (optional)" value={form.flat_number} onChange={set("flat_number")} placeholder="A-101" />
          </>
        ) : (
          <>
            <Field label="Join code" value={form.join_code} onChange={set("join_code")} placeholder="GH-4821" required />
            <Field label="Flat number" value={form.flat_number} onChange={set("flat_number")} placeholder="B-304" required />
          </>
        )}
        <Field label="Your full name" value={form.full_name} onChange={set("full_name")} required />
        <Field label="Phone (for WhatsApp reminders)" value={form.phone} onChange={set("phone")} placeholder="0300-1234567" />

        {error && <p className="text-sm text-red-600">{error}</p>}
        <button className="btn w-full" disabled={busy}>
          {busy ? "Saving…" : tab === "create" ? "Create building" : "Join building"}
        </button>
        <button type="button" className="w-full text-sm text-slate-500 underline"
          onClick={async () => { await createClient().auth.signOut(); router.replace("/login"); }}>
          Log out
        </button>
      </form>
    </main>
  );
}

function Field(props: { label: string } & React.InputHTMLAttributes<HTMLInputElement>) {
  const { label, ...rest } = props;
  return (
    <div>
      <label className="label">{label}</label>
      <input className="input" {...rest} />
    </div>
  );
}
