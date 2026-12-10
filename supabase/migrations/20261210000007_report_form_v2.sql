-- Rucksack observations: report form v2 (O-33 to O-38, docs/sources/report-form-benchmark.md).
-- Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
-- Run once in the Supabase SQL Editor, after 0001 to 0006.

-- Signs: 'none' (alone) = looked and saw none (O-33); new signs: glide cracks, rain on snow / rapid warming.
alter table public.observations drop constraint observations_signs_check;
alter table public.observations add constraint observations_signs_check
  check (signs <@ array['whumpf', 'cracks', 'recent_avalanches', 'glide_cracks', 'rain_on_snow', 'none']
         and (not ('none' = any (signs)) or cardinality(signs) = 1));

-- Surface: surface hoar, near-surface facets, graupel added. 'sastrugi' stays valid for old rows only.
alter table public.observations drop constraint observations_surface_check;
alter table public.observations add constraint observations_surface_check
  check (surface <@ array['powder', 'wind_affected', 'crust', 'surface_hoar', 'near_surface_facets', 'graupel',
                          'wet', 'ice', 'sastrugi', 'other']);

alter table public.observations
  -- true = looked and saw no avalanches; null = not reported (O-33)
  add column no_avalanches boolean check (no_avalanches is null or no_avalanches),
  -- Expert opinion {danger 1-5, problems [EAWS], stability good|fair|poor|very_poor}; verified observers only (O-34)
  add column assessment jsonb check (assessment is null or jsonb_typeof(assessment) = 'object');

grant insert (no_avalanches, assessment) on public.observations to authenticated;

-- Only verified observers may send an opinion: the insert policy (0004, with consent) now checks it.
drop policy "observers add their own, as submitted, after consent" on public.observations;
create policy "observers add their own, as submitted, after consent"
  on public.observations for insert to authenticated
  with check (observer_id = (select auth.uid()) and status = 'submitted' and (select public.has_consented())
              and (assessment is null
                   or exists (select 1 from public.profiles p
                               where p.id = (select auth.uid()) and p.verified_observer)));

-- Public view: new columns appended. location_uncertainty_m: rounding to 0.01° moves a point by
-- up to about 710 m in Greece; otherwise the GPS accuracy (null for a point picked on the map).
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
       pit.total_depth_cm,
       o.no_avalanches,
       o.assessment,
       case when o.blur_location then 710::real
            when o.location_source = 'gps' then o.gps_accuracy_m end as location_uncertainty_m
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
       pit.total_depth_cm,
       o.no_avalanches,
       o.assessment
  from public.observations o
  join public.profiles p on p.id = o.observer_id
  left join public.pits pit on pit.observation_id = o.id;
