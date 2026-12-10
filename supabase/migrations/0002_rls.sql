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
