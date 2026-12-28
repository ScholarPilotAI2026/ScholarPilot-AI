-- ScholarPilot AI: Supabase database and private document storage setup
-- Run this entire script once in Supabase Dashboard -> SQL Editor -> New query.
-- It is designed to preserve an existing public.profiles table that uses user_id
-- as its primary key.

create extension if not exists pgcrypto;

-- 1) User profiles
create table if not exists public.profiles (
    user_id uuid primary key references auth.users(id) on delete cascade,
    full_name text,
    email text,
    country text,
    education_level text,
    field_of_study text,
    degree text,
    gpa text,
    graduation_year text,
    preferred_countries text,
    updated_at timestamptz not null default now()
);

-- Add profile fields safely if the table already existed.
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
    add column if not exists updated_at timestamptz not null default now();

alter table public.profiles enable row level security;

drop policy if exists "Users can view own profile" on public.profiles;
create policy "Users can view own profile"
on public.profiles for select to authenticated
using (auth.uid() = user_id);

drop policy if exists "Users can insert own profile" on public.profiles;
create policy "Users can insert own profile"
on public.profiles for insert to authenticated
with check (auth.uid() = user_id);

drop policy if exists "Users can update own profile" on public.profiles;
create policy "Users can update own profile"
on public.profiles for update to authenticated
using (auth.uid() = user_id)
with check (auth.uid() = user_id);

-- 2) Saved scholarships
create table if not exists public.saved_scholarships (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users(id) on delete cascade,
    scholarship_name text not null,
    provider text,
    country text,
    deadline text,
    scholarship_url text,
    notes text,
    created_at timestamptz not null default now()
);

alter table public.saved_scholarships enable row level security;

drop policy if exists "Users manage own saved scholarships" on public.saved_scholarships;
create policy "Users manage own saved scholarships"
on public.saved_scholarships for all to authenticated
using (auth.uid() = user_id)
with check (auth.uid() = user_id);

-- 3) Document metadata (actual files are stored in the private Storage bucket)
create table if not exists public.user_documents (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users(id) on delete cascade,
    file_name text not null,
    document_type text,
    storage_path text not null,
    mime_type text,
    file_size bigint,
    uploaded_at timestamptz not null default now()
);

alter table public.user_documents enable row level security;

drop policy if exists "Users manage own documents" on public.user_documents;
create policy "Users manage own documents"
on public.user_documents for all to authenticated
using (auth.uid() = user_id)
with check (auth.uid() = user_id);

-- 4) Private document bucket
insert into storage.buckets (id, name, public, file_size_limit)
values ('user-documents', 'user-documents', false, 20971520)
on conflict (id) do update
set public = false,
    file_size_limit = excluded.file_size_limit;

-- A user's files must be stored under a folder named with their auth user UUID:
-- user-documents/<auth-user-uuid>/<filename>
drop policy if exists "Users read own documents" on storage.objects;
create policy "Users read own documents"
on storage.objects for select to authenticated
using (
    bucket_id = 'user-documents'
    and (storage.foldername(name))[1] = auth.uid()::text
);

drop policy if exists "Users upload own documents" on storage.objects;
create policy "Users upload own documents"
on storage.objects for insert to authenticated
with check (
    bucket_id = 'user-documents'
    and (storage.foldername(name))[1] = auth.uid()::text
);

drop policy if exists "Users update own documents" on storage.objects;
create policy "Users update own documents"
on storage.objects for update to authenticated
using (
    bucket_id = 'user-documents'
    and (storage.foldername(name))[1] = auth.uid()::text
)
with check (
    bucket_id = 'user-documents'
    and (storage.foldername(name))[1] = auth.uid()::text
);

drop policy if exists "Users delete own documents" on storage.objects;
create policy "Users delete own documents"
on storage.objects for delete to authenticated
using (
    bucket_id = 'user-documents'
    and (storage.foldername(name))[1] = auth.uid()::text
);

-- End of setup.
