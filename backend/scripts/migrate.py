"""Apply the SQL files in supabase/migrations/ to the database, in order.

Run from backend/:   .\\.venv\\Scripts\\python.exe -m scripts.migrate

Needs DATABASE_URL in backend/.env. Use Supabase's "Session pooler" string
(Connect button -> Session pooler): it works over IPv4, unlike the direct
db.<ref>.supabase.co address which is IPv6-only.

It records each applied file in a small `_migrations` table, so running it
again only applies NEW files (safe to re-run).
"""
from pathlib import Path

import psycopg

from app.config import BASE_DIR, get_settings

MIGRATIONS_DIR = BASE_DIR.parent / "supabase" / "migrations"


def main():
    url = get_settings().database_url
    if not url or "[YOUR" in url:
        raise SystemExit("Set DATABASE_URL in backend/.env (Supabase -> Connect -> Session pooler).")

    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute("create table if not exists public._migrations "
                     "(name text primary key, applied_at timestamptz default now())")
        # The bookkeeping table must not be readable through the public API.
        conn.execute("alter table public._migrations enable row level security")
        done = {r[0] for r in conn.execute("select name from public._migrations")}

        for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
            if path.name in done:
                print(f"  skip   {path.name} (already applied)")
                continue
            print(f"  apply  {path.name} ...", end=" ", flush=True)
            # One transaction per file: if any statement fails, the whole file is rolled back.
            with conn.transaction():
                conn.execute(path.read_text(encoding="utf-8"))
                conn.execute("insert into public._migrations (name) values (%s)", (path.name,))
            print("ok")
        # Tell the Supabase REST API to reload its cache so new tables are visible immediately.
        conn.execute("notify pgrst, 'reload schema'")
    print("Migrations up to date.")


if __name__ == "__main__":
    main()
