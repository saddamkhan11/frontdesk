-- SocietyDesk: ALL migrations in one file (0001 + 0002 + 0003), for a single paste into the Supabase SQL Editor.
-- Generated from supabase/migrations/. Run it ONCE on an empty project.

-- ======================= migrations/0001_schema.sql
-- =====================================================================
-- SocietyDesk — Migration 0001: tables, enums, indexes
-- Run this FIRST in the Supabase SQL Editor (or with `supabase db push`).
--
-- Design rule (multi-tenancy): every data table carries `building_id`.
-- One building = one tenant. Every query and every RLS policy filters on it.
-- =====================================================================

-- pgvector gives us the `vector` column type + similarity operators for RAG.
-- Supabase keeps extensions in the `extensions` schema.
create extension if not exists vector with schema extensions;

-- ---------------------------------------------------------------------
-- Enums: we use Postgres enums so the DATABASE rejects bad values
-- (e.g. status = 'done'), not just the frontend.
-- ---------------------------------------------------------------------
create type member_role       as enum ('admin', 'resident');
create type technician_trade  as enum ('plumber', 'electrician', 'carpenter', 'lift', 'cleaning', 'other');
create type location_type     as enum ('inside_flat', 'common_area');
create type complaint_priority as enum ('low', 'medium', 'high', 'urgent');
create type complaint_status  as enum ('open', 'assigned', 'in_progress', 'resolved');
create type dues_status       as enum ('unpaid', 'partial', 'paid');
create type reminder_type     as enum ('dues', 'complaint', 'notice');
create type reminder_channel  as enum ('email', 'whatsapp_link', 'in_app');
create type reminder_status   as enum ('draft', 'approved', 'sent');
create type doc_type          as enum ('bylaws', 'minutes', 'notice', 'other');

-- ---------------------------------------------------------------------
-- buildings: the tenant / organization
-- ---------------------------------------------------------------------
create table buildings (
  id          uuid primary key default gen_random_uuid(),
  name        text not null,
  address     text,
  -- Residents type this code to join, e.g. 'GH-4821'. Unique across all buildings.
  join_code   text not null unique,
  created_at  timestamptz not null default now()
);

-- ---------------------------------------------------------------------
-- memberships: links a Supabase Auth user to a building with a role.
-- This table is the SOURCE OF TRUTH for "who is allowed to do what".
-- ---------------------------------------------------------------------
create table memberships (
  id           uuid primary key default gen_random_uuid(),
  user_id      uuid not null references auth.users(id) on delete cascade,
  building_id  uuid not null references buildings(id) on delete cascade,
  role         member_role not null default 'resident',
  flat_number  text,            -- e.g. 'B-304'; admins may leave it empty
  full_name    text,
  phone        text,            -- used for WhatsApp click-to-chat links
  email        text,            -- used for email reminders
  created_at   timestamptz not null default now(),
  unique (user_id, building_id) -- a user joins a building only once
);

-- ---------------------------------------------------------------------
-- technicians: just records (no login in v1)
-- ---------------------------------------------------------------------
create table technicians (
  id           uuid primary key default gen_random_uuid(),
  building_id  uuid not null references buildings(id) on delete cascade,
  name         text not null,
  trade        technician_trade not null,
  phone        text,
  active       boolean not null default true,
  created_at   timestamptz not null default now()
);

-- ---------------------------------------------------------------------
-- complaints: id is a simple increasing number so people can say
-- "complaint #42" instead of reading out a UUID.
-- ---------------------------------------------------------------------
create table complaints (
  id                      bigint generated always as identity primary key,
  building_id             uuid not null references buildings(id) on delete cascade,
  flat_number             text not null,
  raised_by               uuid references auth.users(id) on delete set null,
  category                text not null,            -- e.g. 'plumbing', 'electrical'
  description             text not null,
  location_type           location_type not null default 'inside_flat',
  priority                complaint_priority not null default 'medium',
  status                  complaint_status not null default 'open',
  assigned_technician_id  uuid references technicians(id) on delete set null,
  created_at              timestamptz not null default now(),
  updated_at              timestamptz not null default now()
);

-- History/notes on a complaint ("Plumber visited, part ordered").
create table complaint_updates (
  id            uuid primary key default gen_random_uuid(),
  complaint_id  bigint not null references complaints(id) on delete cascade,
  note          text not null,
  created_by    uuid references auth.users(id) on delete set null,
  created_at    timestamptz not null default now()
);

-- ---------------------------------------------------------------------
-- dues: one row per flat per month
-- ---------------------------------------------------------------------
create table dues (
  id           uuid primary key default gen_random_uuid(),
  building_id  uuid not null references buildings(id) on delete cascade,
  flat_number  text not null,
  month        text not null check (month ~ '^\d{4}-(0[1-9]|1[0-2])$'),  -- 'YYYY-MM'
  amount       numeric(12,2) not null check (amount >= 0),
  paid_amount  numeric(12,2) not null default 0 check (paid_amount >= 0),
  status       dues_status not null default 'unpaid',
  paid_at      timestamptz,
  created_at   timestamptz not null default now(),
  unique (building_id, flat_number, month)  -- no duplicate bill for the same month
);

-- ---------------------------------------------------------------------
-- reminders: drafted by the agent, approved by an admin, then sent
-- (human-in-the-loop: status goes draft -> approved -> sent)
-- ---------------------------------------------------------------------
create table reminders (
  id           uuid primary key default gen_random_uuid(),
  building_id  uuid not null references buildings(id) on delete cascade,
  flat_number  text,                     -- null = building-wide notice
  type         reminder_type not null,
  channel      reminder_channel not null default 'in_app',
  message      text not null,
  status       reminder_status not null default 'draft',
  created_at   timestamptz not null default now()
);

-- ---------------------------------------------------------------------
-- documents + document_chunks: the RAG knowledge base
-- ---------------------------------------------------------------------
create table documents (
  id            uuid primary key default gen_random_uuid(),
  building_id   uuid not null references buildings(id) on delete cascade,
  title         text not null,           -- e.g. 'Bylaws 2023'
  doc_type      doc_type not null default 'other',
  meeting_date  date,                    -- only for minutes
  uploaded_by   uuid references auth.users(id) on delete set null,
  created_at    timestamptz not null default now()
);

create table document_chunks (
  id           uuid primary key default gen_random_uuid(),
  document_id  uuid not null references documents(id) on delete cascade,
  -- Copied from documents on purpose: vector search can filter by building
  -- WITHOUT a join, so one building's text can never leak into another's answer.
  building_id  uuid not null references buildings(id) on delete cascade,
  chunk_index  int not null,
  page_number  int not null,
  content      text not null,
  embedding    extensions.vector(384)    -- multilingual-e5-small outputs 384 numbers
);

-- ---------------------------------------------------------------------
-- agent_logs: every agent run, for transparency and the demo
-- ---------------------------------------------------------------------
create table agent_logs (
  id             uuid primary key default gen_random_uuid(),
  building_id    uuid not null references buildings(id) on delete cascade,
  user_id        uuid references auth.users(id) on delete set null,
  user_message   text not null,
  tool_calls     jsonb not null default '[]'::jsonb,
  final_answer   text,
  created_at     timestamptz not null default now()
);

-- ---------------------------------------------------------------------
-- Indexes: almost every query filters by building_id, so index it.
-- ---------------------------------------------------------------------
create index on memberships (user_id);
create index on memberships (building_id);
create index on technicians (building_id, trade);
create index on complaints (building_id, status);
create index on complaints (building_id, flat_number);
create index on complaint_updates (complaint_id);
create index on dues (building_id, month);
create index on reminders (building_id, status);
create index on documents (building_id);
create index on document_chunks (building_id);
create index on agent_logs (building_id, created_at desc);

-- HNSW index makes cosine-similarity search fast even with many chunks.
create index on document_chunks
  using hnsw (embedding extensions.vector_cosine_ops);

-- ---------------------------------------------------------------------
-- Keep complaints.updated_at correct automatically on every UPDATE.
-- ---------------------------------------------------------------------
create or replace function set_updated_at() returns trigger
language plpgsql as $$
begin
  new.updated_at := now();
  return new;
end;
$$;

create trigger complaints_set_updated_at
  before update on complaints
  for each row execute function set_updated_at();

-- ======================= migrations/0002_rls.sql
-- =====================================================================
-- SocietyDesk — Migration 0002: Row Level Security (RLS)
-- Run AFTER 0001_schema.sql.
--
-- WHY RLS?
-- The frontend holds the public "anon" key. Anyone can open DevTools and
-- query Supabase directly with it. RLS makes Postgres itself check every
-- row against the logged-in user (auth.uid()), so even a hand-crafted
-- request can only see rows of buildings that user belongs to.
--
-- Rules in plain English:
--   * Members see their building's shared data (building info, technicians, documents).
--   * Residents see ONLY their own flat's complaints and dues.
--   * Admins see and manage everything in their building.
--   * Nobody sees anything from a building they don't belong to.
--
-- Note: the FastAPI backend uses the service-role key, which bypasses RLS.
-- That is why the backend ALSO checks role + building in code. RLS is the
-- safety net in case anything talks to the database directly.
-- =====================================================================

-- ---------------------------------------------------------------------
-- Helper functions
-- SECURITY DEFINER = run with the function owner's rights, so they can read
-- `memberships` without triggering memberships' own RLS policy again
-- (otherwise the policy would call itself forever: infinite recursion).
-- `set search_path` stops anyone hijacking the function with a fake table.
-- ---------------------------------------------------------------------
create or replace function public.is_member(b uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (
    select 1 from memberships where building_id = b and user_id = auth.uid()
  );
$$;

create or replace function public.is_admin(b uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (
    select 1 from memberships
    where building_id = b and user_id = auth.uid() and role = 'admin'
  );
$$;

-- The current user's flat number in building b (null if none).
create or replace function public.my_flat(b uuid) returns text
language sql stable security definer set search_path = public as $$
  select flat_number from memberships
  where building_id = b and user_id = auth.uid()
  limit 1;
$$;

-- ---------------------------------------------------------------------
-- Turn RLS on for EVERY table. With RLS on and no matching policy,
-- the default answer is "deny" — so we only write ALLOW rules below.
-- ---------------------------------------------------------------------
alter table buildings          enable row level security;
alter table memberships        enable row level security;
alter table technicians        enable row level security;
alter table complaints         enable row level security;
alter table complaint_updates  enable row level security;
alter table dues               enable row level security;
alter table reminders          enable row level security;
alter table documents          enable row level security;
alter table document_chunks    enable row level security;
alter table agent_logs         enable row level security;

-- ---------------- buildings ----------------
-- Creating a building / joining with a code is done by the backend
-- (it must also create the admin membership in the same step), so there
-- is no INSERT policy for normal users.
create policy "members read own building" on buildings
  for select using (is_member(id));

create policy "admins update own building" on buildings
  for update using (is_admin(id)) with check (is_admin(id));

-- ---------------- memberships ----------------
-- A user sees their own membership rows; an admin sees all members
-- of their building (for the Settings > Members page).
create policy "see own membership or admin sees all" on memberships
  for select using (user_id = auth.uid() or is_admin(building_id));

create policy "admins manage memberships" on memberships
  for update using (is_admin(building_id)) with check (is_admin(building_id));

create policy "admins remove memberships" on memberships
  for delete using (is_admin(building_id));

-- ---------------- technicians ----------------
create policy "members read technicians" on technicians
  for select using (is_member(building_id));

create policy "admins insert technicians" on technicians
  for insert with check (is_admin(building_id));

create policy "admins update technicians" on technicians
  for update using (is_admin(building_id)) with check (is_admin(building_id));

create policy "admins delete technicians" on technicians
  for delete using (is_admin(building_id));

-- ---------------- complaints ----------------
-- Residents: only complaints for their own flat (or ones they raised).
create policy "admin all, resident own flat" on complaints
  for select using (
    is_admin(building_id)
    or (is_member(building_id)
        and (raised_by = auth.uid() or flat_number = my_flat(building_id)))
  );

-- A resident can only file a complaint for THEIR flat, as themselves.
create policy "residents file for own flat, admins any" on complaints
  for insert with check (
    is_admin(building_id)
    or (is_member(building_id)
        and raised_by = auth.uid()
        and flat_number = my_flat(building_id))
  );

-- Only admins change status / assign technicians.
create policy "admins update complaints" on complaints
  for update using (is_admin(building_id)) with check (is_admin(building_id));

create policy "admins delete complaints" on complaints
  for delete using (is_admin(building_id));

-- ---------------- complaint_updates ----------------
-- complaint_updates has no building_id of its own, so we look at the parent
-- complaint. The sub-select is itself filtered by complaints' RLS, so a
-- user only sees notes on complaints they are allowed to see.
create policy "see notes on visible complaints" on complaint_updates
  for select using (
    exists (select 1 from complaints c where c.id = complaint_id)
  );

create policy "admins add notes" on complaint_updates
  for insert with check (
    exists (select 1 from complaints c
            where c.id = complaint_id and is_admin(c.building_id))
  );

-- ---------------- dues ----------------
create policy "admin all, resident own flat" on dues
  for select using (
    is_admin(building_id)
    or (is_member(building_id) and flat_number = my_flat(building_id))
  );

create policy "admins insert dues" on dues
  for insert with check (is_admin(building_id));

create policy "admins update dues" on dues
  for update using (is_admin(building_id)) with check (is_admin(building_id));

create policy "admins delete dues" on dues
  for delete using (is_admin(building_id));

-- ---------------- reminders ----------------
-- Admins manage all reminders. Residents may see reminders that were
-- actually SENT to their flat (not drafts) — e.g. in-app notifications.
create policy "admin all, resident own sent" on reminders
  for select using (
    is_admin(building_id)
    or (is_member(building_id)
        and status = 'sent'
        and (flat_number = my_flat(building_id) or flat_number is null))
  );

create policy "admins insert reminders" on reminders
  for insert with check (is_admin(building_id));

create policy "admins update reminders" on reminders
  for update using (is_admin(building_id)) with check (is_admin(building_id));

create policy "admins delete reminders" on reminders
  for delete using (is_admin(building_id));

-- ---------------- documents ----------------
create policy "members read documents" on documents
  for select using (is_member(building_id));

create policy "admins insert documents" on documents
  for insert with check (is_admin(building_id));

create policy "admins update documents" on documents
  for update using (is_admin(building_id)) with check (is_admin(building_id));

create policy "admins delete documents" on documents
  for delete using (is_admin(building_id));

-- ---------------- document_chunks ----------------
create policy "members read chunks" on document_chunks
  for select using (is_member(building_id));

create policy "admins insert chunks" on document_chunks
  for insert with check (is_admin(building_id));

create policy "admins delete chunks" on document_chunks
  for delete using (is_admin(building_id));

-- ---------------- agent_logs ----------------
-- Written only by the backend (service role). Users can read their own
-- runs; admins can read every run in their building.
create policy "own logs or admin" on agent_logs
  for select using (user_id = auth.uid() or is_admin(building_id));

-- ======================= migrations/0003_rag.sql
-- =====================================================================
-- SocietyDesk — Migration 0003: RAG search function + document status
-- Run AFTER 0002_rls.sql.
-- =====================================================================

-- Processing status so the Documents page can show "processing / ready / failed".
alter table documents
  add column if not exists status text not null default 'processing'
    check (status in ('processing', 'ready', 'failed')),
  add column if not exists chunk_count int not null default 0,
  add column if not exists error text;

-- ---------------------------------------------------------------------
-- match_document_chunks: the vector search used by the AI.
--
-- `<=>` is pgvector's cosine DISTANCE (0 = identical). similarity = 1 - distance.
-- The WHERE clause ALWAYS filters by building — p_building_id is required,
-- and the backend passes the caller's building from the database, never from
-- the user. This is what stops one building's bylaws appearing in another's answers.
--
-- The function is SECURITY INVOKER (the default), so if someone called it
-- directly with the public key, RLS on document_chunks would still hide
-- other buildings' rows even if they passed another building's id.
-- ---------------------------------------------------------------------
create or replace function public.match_document_chunks(
  query_embedding extensions.vector(384),
  p_building_id   uuid,
  match_count     int default 5,
  p_doc_type      doc_type default null
)
returns table (
  id            uuid,
  document_id   uuid,
  title         text,
  doc_type      doc_type,
  meeting_date  date,
  page_number   int,
  chunk_index   int,
  content       text,
  similarity    float
)
language sql stable
set search_path = public, extensions
as $$
  select c.id, c.document_id, d.title, d.doc_type, d.meeting_date,
         c.page_number, c.chunk_index, c.content,
         1 - (c.embedding <=> query_embedding) as similarity
  from document_chunks c
  join documents d on d.id = c.document_id
  where c.building_id = p_building_id
    and d.status = 'ready'
    and (p_doc_type is null or d.doc_type = p_doc_type)
  order by c.embedding <=> query_embedding
  limit match_count;
$$;

-- Record these as applied so backend/scripts/migrate.py won't run them again.
create table if not exists public._migrations (name text primary key, applied_at timestamptz default now());
alter table public._migrations enable row level security;
insert into public._migrations (name) values ('0001_schema.sql'), ('0002_rls.sql'), ('0003_rag.sql') on conflict do nothing;
notify pgrst, 'reload schema';
