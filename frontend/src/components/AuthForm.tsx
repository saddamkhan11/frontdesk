"use client";
// One form used by both /login and /signup (only the Supabase call differs).
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { createClient } from "@/lib/supabase/client";

export default function AuthForm({ mode }: { mode: "login" | "signup" }) {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    setInfo("");
    const supabase = createClient();
    const { data, error } =
      mode === "login"
        ? await supabase.auth.signInWithPassword({ email, password })
        : await supabase.auth.signUp({ email, password });
    setBusy(false);
    if (error) return setError(error.message);
    // If "Confirm email" is ON in Supabase, sign-up returns no session yet.
    if (mode === "signup" && !data.session) {
      return setInfo("Check your inbox to confirm your email, then log in.");
    }
    router.push("/dashboard"); // the app layout sends new users to onboarding
  }

  return (
    <main className="flex flex-1 items-center justify-center p-6">
      <form onSubmit={submit} className="card w-full max-w-sm space-y-4">
        <Link href="/" className="text-sm font-bold text-emerald-700">SocietyDesk</Link>
        <h1 className="text-2xl font-semibold">{mode === "login" ? "Log in" : "Create account"}</h1>
        <div>
          <label className="label">Email</label>
          <input className="input" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        </div>
        <div>
          <label className="label">Password</label>
          <input className="input" type="password" required minLength={6} value={password}
            onChange={(e) => setPassword(e.target.value)} />
        </div>
        {error && <p className="text-sm text-red-600">{error}</p>}
        {info && <p className="text-sm text-emerald-700">{info}</p>}
        <button className="btn w-full" disabled={busy}>
          {busy ? "Please wait…" : mode === "login" ? "Log in" : "Sign up"}
        </button>
        <p className="text-center text-sm text-slate-500">
          {mode === "login" ? (
            <>No account? <Link className="text-emerald-700 underline" href="/signup">Sign up</Link></>
          ) : (
            <>Have an account? <Link className="text-emerald-700 underline" href="/login">Log in</Link></>
          )}
        </p>
      </form>
    </main>
  );
}
