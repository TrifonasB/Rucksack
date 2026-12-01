-- Rucksack observations: review support (O-08).
-- Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
-- Run once in the Supabase SQL Editor, after 20261201000001_observations.sql.

-- Observations with coordinates and the observer's nickname, for the review screen and
-- for observers' own lists. security_invoker = true: the caller's row-level security applies,
-- so reviewers see everything and observers only their own rows.
create view public.observations_review with (security_invoker = true) as
select o.id,
       o.observer_id,
       p.nickname,
       p.verified_observer,
       o.observed_at,
       o.submitted_at,
       extensions.st_y(o.location::extensions.geometry) as lat,
       extensions.st_x(o.location::extensions.geometry) as lon,
       o.location_source, o.gps_accuracy_m, o.blur_location,
       o.elevation_m, o.slope_deg, o.aspect_deg, o.auto_values, o.overridden,
       o.kind, o.signs, o.new_snow_cm, o.surface, o.wind_transport, o.notes,
       o.media_count, o.language,
       o.status, o.reviewed_at, o.reviewer_note
  from public.observations o
  join public.profiles p on p.id = o.observer_id;

grant select on public.observations_review to authenticated;

-- Mark an observer as verified (guides, instructors, rescue teams). Reviewers only.
create function public.set_verified_observer(target uuid, verified boolean)
returns void language plpgsql security definer set search_path = '' as $$
begin
  if not public.is_reviewer() then
    raise exception 'only reviewers can verify observers';
  end if;
  update public.profiles set verified_observer = verified where id = target;
end $$;

revoke execute on function public.set_verified_observer(uuid, boolean) from public, anon;
grant execute on function public.set_verified_observer(uuid, boolean) to authenticated;
