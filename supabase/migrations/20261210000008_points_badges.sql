-- Rucksack observations: points and public badges (O-40), built on the report check (O-39).
-- Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
-- Run once in the Supabase SQL Editor, after 0001 to 0007.
--
-- Points count from the moment a report is sent and drop out if a reviewer rejects it: they are
-- summed over reports that are not rejected, so nothing is stored or has to be taken back.
-- The level comes from the phone's check (lib/checks.js). A client could send a better level than
-- its report earns; the review card recomputes the check and flags a mismatch, and a rejection
-- removes the points.

alter table public.observations
  add column check_score smallint check (check_score between 0 and 100),
  add column check_level text check (check_level in ('brief', 'good', 'pro'));

grant insert (check_score, check_level) on public.observations to authenticated;

-- Points for one report: brief 2, good 5, full 10; a pit, which takes far longer, half as much again.
create function public.report_points(kind text, level text) returns integer
language sql immutable set search_path = '' as $$
  select (case level when 'pro' then 10 when 'good' then 5 else 2 end)
         * (case when kind = 'pit' then 3 else 2 end) / 2;
$$;

-- One row per observer with a nickname (every observer who has consented has one): points, counts and
-- badges, public. Reports that are only submitted count too, rejected ones do not. Nothing else about
-- the reports (places, times) is exposed here.
create view public.observer_profiles as
with r as (
  select o.observer_id,
         o.kind,
         coalesce(o.check_level, 'brief') as level,
         o.signs = array['none'] or coalesce(o.no_avalanches, false) as saw_none,
         o.media_count > 0 as has_media,
         date_trunc('week', o.observed_at) as week
    from public.observations o
   where o.status <> 'rejected'
)
select p.nickname,
       p.verified_observer,
       date_trunc('month', p.consented_at)::date as member_since,
       coalesce(sum(public.report_points(r.kind, r.level)) filter (where r.observer_id is not null), 0)::integer as points,
       count(r.observer_id)::integer as reports,
       count(r.observer_id) filter (where r.kind = 'pit')::integer as pits,
       count(r.observer_id) filter (where r.level = 'pro')::integer as full_reports,
       array_remove(array[
         case when count(r.observer_id) >= 1 then 'first_report' end,
         case when count(r.observer_id) >= 10 then 'reports_10' end,
         case when count(r.observer_id) >= 50 then 'reports_50' end,
         case when count(r.observer_id) >= 100 then 'reports_100' end,
         case when count(r.observer_id) filter (where r.kind = 'pit') >= 1 then 'first_pit' end,
         case when count(r.observer_id) filter (where r.kind = 'pit' and r.level = 'pro') >= 1 then 'full_profile' end,
         case when count(r.observer_id) filter (where r.level = 'pro') >= 10 then 'full_10' end,
         case when count(r.observer_id) filter (where r.saw_none) >= 10 then 'saw_none_10' end,
         case when count(r.observer_id) filter (where r.has_media) >= 10 then 'media_10' end,
         case when count(distinct r.week) >= 5 then 'weeks_5' end,
         case when p.verified_observer then 'verified' end
       ]::text[], null) as badges
  from public.profiles p
  left join r on r.observer_id = p.id
 where p.nickname is not null and p.consented_at is not null
 group by p.id;

grant select on public.observer_profiles to anon, authenticated;

-- The review list also shows the level the phone sent, to compare with the recomputed one.
create or replace view public.observations_review with (security_invoker = true) as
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
       o.status, o.reviewed_at, o.reviewer_note,
       o.detail_level, o.weather, o.avalanches, o.penetration, o.danger_layer_visible,
       pit.caaml as pit,
       pit.total_depth_cm,
       o.no_avalanches,
       o.assessment,
       o.check_score,
       o.check_level
  from public.observations o
  join public.profiles p on p.id = o.observer_id
  left join public.pits pit on pit.observation_id = o.id;
