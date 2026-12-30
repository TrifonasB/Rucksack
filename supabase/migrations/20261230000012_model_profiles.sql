-- The expected snowpack under test (forecast mock-ups 3.1 and 3.2): the modelled profile of each of a
-- range's 8 slope-points (2 bands x N, E, S, W) at 09:00 UTC, one row per range per reading day, written
-- by the forecast job (trial/gr_forecast.py) with the service key, read by signed-in users only, as
-- forecasts (migration 0011).
--
-- slopes: [{ "band": "high", "height_m": 2200, "aspect": "N", "hs": 113.7,
--            "layers": [{ "depthTop": 0, "thickness": 4.1, "hardness": "F", "grainFormPrimary": "PP",
--                         "grainFormSecondary": "DF", "grainSize": { "avg": 0.4 }, "density": 90,
--                         "wetness": "D", "weak": true }, ...],   -- surface first, CAAML names
--            "temps": [{ "depth": 0, "snowTemp": -3.2 }, ...] }, ...]
--   "weak": a persistent weak layer by the model (persistent grain, punstable >= 0.77, signal A22).
-- Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.

create table public.model_profiles (
  id bigint generated always as identity primary key,
  range_id text not null check (char_length(range_id) between 1 and 40), -- ranges.geojson properties.id
  issued_at timestamptz not null default now(),
  valid_at timestamptz not null, -- the reading time (09:00 UTC of the day)
  setup text not null, -- the model setup the profiles come from
  model text, -- which run made it, for the log
  split_m integer,
  slopes jsonb not null check (jsonb_typeof(slopes) = 'array')
);
create index model_profiles_range on public.model_profiles (range_id, valid_at desc);

alter table public.model_profiles enable row level security;
revoke all on public.model_profiles from anon, authenticated;
grant select on public.model_profiles to authenticated;
create policy model_profiles_read on public.model_profiles for select to authenticated using (true);
