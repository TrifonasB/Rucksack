-- Rucksack: usage figures for the free-tier watch (O-30).
-- Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
-- Run once in the Supabase SQL Editor, after 0001–0004.
--
-- The weekly GitHub Actions job `usage-watch` calls this with the project's secret key and compares
-- the figures with the free plan's limits. Only the secret key (service_role) may call it.
-- Not covered here (Supabase measures them itself, not visible in SQL): egress (5 GB/month on the
-- free plan) and Edge Function calls; Supabase emails the owner when a quota is exceeded.

create function public.usage_report()
returns jsonb language sql stable security definer set search_path = '' as $$
  select jsonb_build_object(
    'db_bytes',      pg_catalog.pg_database_size(pg_catalog.current_database()),
    'storage_bytes', coalesce((select sum((o.metadata ->> 'size')::bigint) from storage.objects o), 0),
    'users',         (select count(*) from auth.users),
    'active_30d',    (select count(*) from auth.users u where u.last_sign_in_at > now() - interval '30 days'),
    'measured_at',   now()
  )
$$;
revoke execute on function public.usage_report() from public, anon, authenticated;
grant execute on function public.usage_report() to service_role;
