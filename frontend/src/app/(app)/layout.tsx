"use client";
// Wraps every logged-in page. Its job:
//  1. no session        -> /login
//  2. no building yet   -> /onboarding
//  3. otherwise show the nav and share "me" with the pages via MemberContext.
// (This is UX only. The real security is the backend + RLS.)
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { MemberContext } from "@/components/MemberContext";
import { api, ApiError } from "@/lib/api";
import { createClient } from "@/lib/supabase/client";
import type { Me } from "@/lib/types";

const LINKS = [
  { href: "/dashboard", label: "Dashboard", icon: "📊", adminOnly: false },
  { href: "/chat", label: "Assistant", icon: "💬", adminOnly: false },
  { href: "/complaints", label: "Complaints", icon: "🔧", adminOnly: false },
  { href: "/dues", label: "Dues", icon: "💰", adminOnly: false },
  { href: "/documents", label: "Documents", icon: "📖", adminOnly: false },
  { href: "/technicians", label: "Technicians", icon: "👷", adminOnly: true },
  { href: "/settings", label: "Settings", icon: "⚙️", adminOnly: false },
];

export default function AppLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const [me, setMe] = useState<Me | null>(null);
  const [error, setError] = useState("");
  // Mobile only: is the ☰ menu open? Desktop always shows the sidebar (md: classes below).
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    api<Me>("/me")
      .then((data) => (data.membership ? setMe(data) : router.replace("/onboarding")))
      .catch((e) => {
        if (e instanceof ApiError && e.status === 401) router.replace("/login");
        else setError("Cannot reach the backend. Is it running?");
      });
  }, [router]);

  if (error) return <p className="p-8 text-red-600">{error}</p>;
  if (!me) return <p className="p-8 text-slate-500">Loading…</p>;

  const isAdmin = me.membership?.role === "admin";
  const links = LINKS.filter((l) => isAdmin || !l.adminOnly);

  async function logout() {
    await createClient().auth.signOut();
    router.replace("/login");
  }

  return (
    <MemberContext.Provider value={me}>
      <div className="flex min-h-screen flex-col md:flex-row">
        {/* Desktop: fixed sidebar. Mobile: sticky top bar + ☰ button that drops the menu down. */}
        <aside className="sticky top-0 z-20 border-b border-slate-200 bg-white md:static md:w-56 md:shrink-0 md:border-b-0 md:border-r">
          <div className="flex items-center justify-between gap-2 p-3 md:block md:p-4">
            <div className="min-w-0">
              <div className="font-bold text-emerald-700">SocietyDesk</div>
              <div className="truncate text-xs text-slate-500">
                {me.building?.name} · {isAdmin ? "Committee admin" : `Resident ${me.membership?.flat_number}`}
              </div>
            </div>
            <button onClick={() => setMenuOpen((o) => !o)} aria-label="Menu" aria-expanded={menuOpen}
              className="rounded-lg border border-slate-200 px-3 py-1.5 text-lg md:hidden">
              {menuOpen ? "✕" : "☰"}
            </button>
          </div>
          {/* hidden on mobile until ☰ is tapped; always visible on desktop */}
          <nav className={`${menuOpen ? "flex" : "hidden"} flex-col gap-1 px-2 pb-3 md:flex`}>
            {links.map((l) => (
              <Link key={l.href} href={l.href} onClick={() => setMenuOpen(false)}
                className={`rounded-lg px-3 py-2.5 text-sm md:py-2 ${
                  pathname.startsWith(l.href) ? "bg-emerald-50 font-medium text-emerald-700" : "text-slate-600 hover:bg-slate-50"
                }`}>
                {l.icon} {l.label}
              </Link>
            ))}
            <button onClick={logout} className="rounded-lg px-3 py-2.5 text-left text-sm text-slate-500 hover:bg-slate-50 md:py-2">
              ↩ Log out
            </button>
          </nav>
        </aside>
        {/* min-w-0: without it a long line or wide table stretches the page sideways on phones */}
        <main className="min-w-0 flex-1 p-4 md:p-8">{children}</main>
      </div>
    </MemberContext.Provider>
  );
}
