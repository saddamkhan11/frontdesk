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
