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
