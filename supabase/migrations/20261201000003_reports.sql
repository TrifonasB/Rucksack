-- Rucksack observations: conditions and pit reports, quick and detailed (O-21, O-22, O-16 amended).
-- Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
-- Run once in the Supabase SQL Editor, after 0001 and 0002.

-- Report types: 'conditions' and 'pit' (the older 'quick' and 'media' stay valid for existing rows).
alter table public.observations drop constraint observations_kind_check;
alter table public.observations add constraint observations_kind_check
  check (kind in ('conditions', 'pit', 'quick', 'media'));

alter table public.observations
  add column detail_level text not null default 'quick' check (detail_level in ('quick', 'detailed')),
  -- Detailed conditions: sky, precipitation, wind, temperature (what was seen, not judgements)
  add column weather jsonb,
  -- Avalanches seen: [{count, size, type, trigger, aspect_deg, elevation_m, when}]
  add column avalanches jsonb,
  -- Foot / ski penetration in cm: {foot_cm, ski_cm}
  add column penetration jsonb,
  -- Was the danger layer visible to the observer that day? Recorded automatically (O-16 amended).
  add column danger_layer_visible boolean not null default false;

grant insert (detail_level, weather, avalanches, penetration, danger_layer_visible)
  on public.observations to authenticated;

-- Pit row is written by the observer right after the observation (policy in 0001); allow a
-- retry to replace it while the observation is still waiting for review.
create policy "pit follows its observation (update)"
  on public.pits for update to authenticated
  using (exists (select 1 from public.observations o where o.id = observation_id
                 and o.observer_id = (select auth.uid()) and o.status = 'submitted'));
-- observation_id is included because an upsert sets every column it sends.
grant update (observation_id, caaml, total_depth_cm) on public.pits to authenticated;

-- Public view: the new columns, appended (create or replace keeps existing columns in order).
create or replace view public.published_observations as
select o.id,
       p.nickname,
       p.verified_observer,
       o.observed_at,
       case when o.blur_location
            then round(extensions.st_y(o.location::extensions.geometry)::numeric, 2)
            else round(extensions.st_y(o.location::extensions.geometry)::numeric, 5) end as lat,
       case when o.blur_location
            then round(extensions.st_x(o.location::extensions.geometry)::numeric, 2)
            else round(extensions.st_x(o.location::extensions.geometry)::numeric, 5) end as lon,
       o.blur_location,
       o.elevation_m, o.slope_deg, o.aspect_deg,
       o.kind, o.signs, o.new_snow_cm, o.surface, o.wind_transport, o.notes, o.media_count,
       o.detail_level, o.weather, o.avalanches, o.penetration,
       pit.caaml as pit,
       pit.total_depth_cm
  from public.observations o
  join public.profiles p on p.id = o.observer_id
  left join public.pits pit on pit.observation_id = o.id
 where o.status = 'published';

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
       pit.total_depth_cm
  from public.observations o
  join public.profiles p on p.id = o.observer_id
  left join public.pits pit on pit.observation_id = o.id;
