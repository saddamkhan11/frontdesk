"""Supabase client for the backend.

WHY the service-role key: the backend must do things a normal user can't
(e.g. create a building AND its admin membership in one go, write agent_logs).
The service-role key bypasses RLS, so EVERY backend function must check the
user's building and role itself. RLS still protects direct access from browsers.
"""
from functools import lru_cache

from supabase import Client, create_client

from .config import get_settings


@lru_cache  # one shared client for the whole app
def get_supabase() -> Client:
    s = get_settings()
    if not s.supabase_url or not s.supabase_service_role_key:
        raise RuntimeError(
            "SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be set in backend/.env"
        )
    return create_client(s.supabase_url, s.supabase_service_role_key)
