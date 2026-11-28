-- 0001_init.sql : JCET FAQ chatbot schema (Supabase Free). All tables: RLS ON, no anon/authenticated access.
create extension if not exists vector with schema extensions;

create type public.faq_status as enum ('draft', 'needs_review', 'approved', 'archived');
create type public.faq_source_type as enum ('official_website', 'college_office', 'vtu', 'government', 'third_party', 'none');

create table public.faqs (
  id uuid primary key default gen_random_uuid(),
  slug text not null unique check (slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
  category text not null check (category in ('about','admission','academics','departments','library','transport','placement','scholarship','contact','facilities','exams','policy')),
  question text not null check (char_length(question) between 5 and 300),
  aliases text[] not null default '{}',
  keywords text[] not null default '{}',
  answer text not null check (char_length(answer) between 10 and 1200),
  facts text[] not null default '{}',
  source_type public.faq_source_type not null default 'none',
  source_url text check (source_url is null or source_url ~ '^https://'),
  status public.faq_status not null default 'draft',
  last_verified date,
  embedding extensions.vector(768),
  embedding_model text,
  embedding_updated_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  updated_by text,
  constraint approved_requires_provenance check (
    status <> 'approved'
    or (last_verified is not null and (source_type = 'college_office' or source_url is not null))
  )
);

create or replace function public.set_updated_at()
returns trigger language plpgsql set search_path = public as $$
begin
  new.updated_at = now();
  return new;
end $$;

create trigger faqs_set_updated_at before update on public.faqs
for each row execute function public.set_updated_at();

create table public.chat_logs (
  id uuid primary key,
  created_at timestamptz not null default now(),
  session_id text not null check (char_length(session_id) <= 64),
  ip_hash text not null check (char_length(ip_hash) = 64),
  question_redacted text not null check (char_length(question_redacted) <= 300),
  route text not null check (route in ('lexical','semantic','llm','suggest','fallback','blocked','error')),
  faq_slug text,
  score real,
  latency_ms integer,
  llm_used boolean not null default false,
  degraded boolean not null default false
);
create index chat_logs_created_at_idx on public.chat_logs (created_at);
create index chat_logs_route_idx on public.chat_logs (route, created_at desc);

create table public.feedback (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  chat_log_id uuid references public.chat_logs(id) on delete set null,
  rating smallint not null check (rating in (-1, 1)),
  comment_redacted text check (comment_redacted is null or char_length(comment_redacted) <= 300)
);

create table public.usage_counters (
  key text not null,
  window_start date not null,
  count integer not null default 0,
  primary key (key, window_start)
);

create table public.admin_audit (
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  actor text not null,
  action text not null,
  target text,
  detail jsonb not null default '{}'::jsonb
);

-- Atomic, limit-aware counter: returns true if the increment was allowed.
create or replace function public.incr_counter(p_key text, p_window date, p_limit integer)
returns boolean language plpgsql set search_path = public as $$
declare v_count integer;
begin
  insert into public.usage_counters as u (key, window_start, count)
  values (p_key, p_window, 1)
  on conflict (key, window_start) do update set count = u.count + 1 where u.count < p_limit
  returning u.count into v_count;
  return v_count is not null;
end $$;

-- Semantic search over approved FAQs (cosine distance).
create or replace function public.match_faqs(query_embedding extensions.vector(768), match_count integer default 5)
returns table (id uuid, slug text, similarity double precision)
language sql stable set search_path = public, extensions as $$
  select f.id, f.slug, 1 - (f.embedding <=> query_embedding) as similarity
  from public.faqs f
  where f.status = 'approved' and f.embedding is not null
  order by f.embedding <=> query_embedding
  limit least(match_count, 20);
$$;

create or replace view public.unanswered_queries with (security_invoker = true) as
select question_redacted, count(*) as times_asked, max(created_at) as last_asked
from public.chat_logs
where route in ('fallback', 'suggest')
group by question_redacted
order by times_asked desc;

-- Security: RLS on, no policies; revoke everything from API roles. service_role (secret key) bypasses RLS.
alter table public.faqs enable row level security;
alter table public.chat_logs enable row level security;
alter table public.feedback enable row level security;
alter table public.usage_counters enable row level security;
alter table public.admin_audit enable row level security;

revoke all on public.faqs, public.chat_logs, public.feedback, public.usage_counters, public.admin_audit from anon, authenticated;
revoke all on public.unanswered_queries from anon, authenticated;
revoke execute on function public.incr_counter(text, date, integer) from public, anon, authenticated;
revoke execute on function public.match_faqs(extensions.vector, integer) from public, anon, authenticated;
revoke execute on function public.set_updated_at() from public, anon, authenticated;
