-- ScholarPilot AI autonomous agent setup (additive, safe to rerun)
create table if not exists public.agent_runs (
  id uuid primary key default gen_random_uuid(),
  started_at timestamptz not null default now(),
  completed_at timestamptz,
  status text not null default 'running',
  users_processed integer not null default 0,
  new_opportunities integer not null default 0,
  alerts_sent integer not null default 0,
  error text
);
alter table public.agent_runs enable row level security;
drop policy if exists "Users can view own agent runs" on public.agent_runs;
-- Runs are service-only; no authenticated user policies are granted.

create index if not exists opportunities_user_source_idx on public.opportunities(user_id, source_url);
create index if not exists notifications_user_created_idx on public.notifications(user_id, created_at desc);
