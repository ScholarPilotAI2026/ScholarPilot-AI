-- ScholarPilot AI: complete, additive Supabase setup
-- Run in Supabase Dashboard -> SQL Editor. Safe to re-run.
-- Table and bucket names match app.py.

create extension if not exists pgcrypto;

-- One student profile per authenticated user.
create table if not exists public.profiles (
  user_id uuid primary key references auth.users(id) on delete cascade,
  full_name text, email text, country text, education_level text,
  field_of_study text, degree text, gpa text, graduation_year text,
  preferred_countries text, updated_at timestamptz not null default now()
);
alter table public.profiles
  add column if not exists full_name text,
  add column if not exists email text,
  add column if not exists country text,
  add column if not exists education_level text,
  add column if not exists field_of_study text,
  add column if not exists degree text,
  add column if not exists gpa text,
  add column if not exists graduation_year text,
  add column if not exists preferred_countries text,
  add column if not exists study_level text,
  add column if not exists destinations text,
  add column if not exists residence text,
  add column if not exists current_education text,
  add column if not exists grades text,
  add column if not exists budget text,
  add column if not exists language_scores text,
  add column if not exists experience text,
  add column if not exists goals text,
  add column if not exists constraints text,
  add column if not exists contact_email text,
  add column if not exists grades_type text,
  add column if not exists language_test text,
  add column if not exists updated_at timestamptz not null default now();

-- Saved research results.
create table if not exists public.opportunities (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  title text not null, details text,
  status text not null default 'Shortlisted',
  source_url text, saved_at timestamptz not null default now()
);

-- Application tracker and user-reviewed drafts.
create table if not exists public.applications (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  application_name text not null, country text, deadline date,
  status text not null default 'Researching', notes text,
  material_type text, draft_text text,
  updated_at timestamptz not null default now()
);

-- Document metadata. Actual files live in private Storage.
create table if not exists public.documents (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  file_name text not null, filename text not null, display_name text, category text,
  storage_path text not null, mime_type text,
  created_at timestamptz not null default now()
);
-- Keep the legacy `filename` field used by the current app upload path.
-- Existing installations retain their rows; this adds only a nullable column if absent.
alter table public.documents add column if not exists filename text;

-- Preserve the earlier tables for compatibility with existing data.
create table if not exists public.saved_scholarships (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  scholarship_name text not null, provider text, country text,
  deadline text, scholarship_url text, notes text,
  created_at timestamptz not null default now()
);
create table if not exists public.user_documents (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  file_name text not null, document_type text, storage_path text not null,
  mime_type text, file_size bigint,
  uploaded_at timestamptz not null default now()
);

alter table public.profiles enable row level security;
alter table public.opportunities enable row level security;
alter table public.applications enable row level security;
alter table public.documents enable row level security;
alter table public.saved_scholarships enable row level security;
alter table public.user_documents enable row level security;

drop policy if exists "Users can view own profile" on public.profiles;
create policy "Users can view own profile" on public.profiles
 for select to authenticated using ((select auth.uid()) = user_id);
drop policy if exists "Users can insert own profile" on public.profiles;
create policy "Users can insert own profile" on public.profiles
 for insert to authenticated with check ((select auth.uid()) = user_id);
drop policy if exists "Users can update own profile" on public.profiles;
create policy "Users can update own profile" on public.profiles
 for update to authenticated using ((select auth.uid()) = user_id)
 with check ((select auth.uid()) = user_id);

-- Remove older policy names used by previous releases before creating the canonical policies.
-- The replacement policies retain the same owner-only access rules.
drop policy if exists "Users manage own saved scholarships" on public.saved_scholarships;
drop policy if exists "Users manage own documents" on public.user_documents;

do $
declare t text;
begin
  foreach t in array array['opportunities','applications','documents','saved_scholarships','user_documents']
  loop
    execute format('drop policy if exists %I on public.%I', 'Users manage own ' || t, t);
    execute format(
      'create policy %I on public.%I for all to authenticated using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id)',
      'Users manage own ' || t, t
    );
  end loop;
end $$;

-- Private bucket: each user can access only their UUID-named folder.
insert into storage.buckets (id, name, public, file_size_limit)
values ('user-documents', 'user-documents', false, 20971520)
on conflict (id) do update
set public = false, file_size_limit = excluded.file_size_limit;

drop policy if exists "ScholarPilot users read own files" on storage.objects;
create policy "ScholarPilot users read own files" on storage.objects
 for select to authenticated using (
  bucket_id = 'user-documents'
  and (storage.foldername(name))[1] = (select auth.uid())::text
 );
drop policy if exists "ScholarPilot users upload own files" on storage.objects;
create policy "ScholarPilot users upload own files" on storage.objects
 for insert to authenticated with check (
  bucket_id = 'user-documents'
  and (storage.foldername(name))[1] = (select auth.uid())::text
 );
drop policy if exists "ScholarPilot users update own files" on storage.objects;
create policy "ScholarPilot users update own files" on storage.objects
 for update to authenticated using (
  bucket_id = 'user-documents'
  and (storage.foldername(name))[1] = (select auth.uid())::text
 ) with check (
  bucket_id = 'user-documents'
  and (storage.foldername(name))[1] = (select auth.uid())::text
 );
drop policy if exists "ScholarPilot users delete own files" on storage.objects;
create policy "ScholarPilot users delete own files" on storage.objects
 for delete to authenticated using (
  bucket_id = 'user-documents'
  and (storage.foldername(name))[1] = (select auth.uid())::text
 );

-- Row-level security keeps every account's records private.


-- Persistent in-app message center: private notifications per user.
create table if not exists public.notifications (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  title text not null,
  message text not null,
  kind text not null default 'info',
  is_read boolean not null default false,
  action_url text,
  created_at timestamptz not null default now()
);
alter table public.notifications enable row level security;
drop policy if exists "Users manage own notifications" on public.notifications;
create policy "Users manage own notifications" on public.notifications
 for all to authenticated
 using ((select auth.uid()) = user_id)
 with check ((select auth.uid()) = user_id);

-- API role grants: RLS policies above still restrict authenticated users to their own rows.
-- Explicit grants are required for tables created outside Supabase's default migration flow.
grant usage on schema public to authenticated, service_role;
grant select, insert, update, delete on table
  public.profiles,
  public.opportunities,
  public.applications,
  public.documents,
  public.saved_scholarships,
  public.user_documents,
  public.notifications
  to authenticated;
grant select, insert, update, delete on all tables in schema public to service_role;


-- Private developer work queue. Only the authenticated owner can read or create their own tasks.
create table if not exists public.developer_tasks (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  title text not null,
  task_type text not null default 'Other',
  priority text not null default 'Normal',
  description text not null,
  status text not null default 'Queued',
  result text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
alter table public.developer_tasks enable row level security;
drop policy if exists "Users manage own developer tasks" on public.developer_tasks;
create policy "Users manage own developer tasks" on public.developer_tasks
 for all to authenticated
 using ((select auth.uid()) = user_id)
 with check ((select auth.uid()) = user_id);
grant select, insert, update, delete on table public.developer_tasks to authenticated;
grant select, insert, update, delete on table public.developer_tasks to service_role;

