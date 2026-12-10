// Supabase client for code that runs in the BROWSER ("use client" components).
// In SocietyDesk the frontend uses Supabase only for login/sign-up; all data
// goes through our FastAPI backend, which checks roles. We still have RLS as a
// safety net because this public key could be used directly by anyone.
import { createBrowserClient } from "@supabase/ssr";

export function createClient() {
  return createBrowserClient(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!,
  );
}
