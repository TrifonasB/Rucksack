-- O-43: a place name for every report, Observations and Snow profile alike (the observer's own words,
-- e.g. "north ridge of Profitis Ilias"). Optional; at most 80 characters, as the form allows.
-- Snow profiles also keep it in their CAAML (locRef.name).
-- Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.

alter table public.observations add column site_name text
  check (site_name is null or char_length(site_name) between 1 and 80);

grant insert (site_name) on public.observations to authenticated;

-- Existing snow profiles: the name from their CAAML
update public.observations o
   set site_name = left(nullif(trim(pit.caaml #>> '{locRef,name}'), ''), 80)
  from public.pits pit
 where pit.observation_id = o.id and o.site_name is null
   and nullif(trim(pit.caaml #>> '{locRef,name}'), '') is not null;

-- The views as in 0007 / 0008, with site_name added at the end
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
            when o.location_source = 'gps' then o.gps_accuracy_m end as location_uncertainty_m,
       o.site_name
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
       o.assessment,
       o.check_score,
       o.check_level,
       o.site_name
  from public.observations o
  join public.profiles p on p.id = o.observer_id
  left join public.pits pit on pit.observation_id = o.id;
