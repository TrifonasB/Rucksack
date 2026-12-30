-- The season chart under test (forecast mock-up 3.3, "how it was built"): each model slope's snowpack
-- from 1 October to today, one column a day at 09:00 UTC, and each model height's daily snow and rain.
-- One row per range, replaced by every forecast run (trial/gr_forecast.py season_row), read by
-- signed-in users only, as model_profiles (migration 0012).
--
-- slopes: [{ "band": "high", "height_m": 2200, "aspect": "N",
--            "days": { "2026-10-02": [hs cm, [[top cm, "FC", weak 0|1], ...]], ... } }, ...]
--   each day's column from the ground up: neighbouring layers of the same grain and weakness merged;
--   "weak" as in model_profiles (persistent grain, punstable >= 0.77).
-- precip: { "2200": { "2026-10-02": [snow mm, rain mm], ... }, ... }  (water equivalent; snow at
--   1 °C or colder in the model weather, the profiles' setup)
-- Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.

create table if not exists public.model_seasons (
  range_id text primary key check (char_length(range_id) between 1 and 40), -- ranges.geojson properties.id
  issued_at timestamptz not null default now(),
  setup text not null, -- the model setup the columns come from
  slopes jsonb not null check (jsonb_typeof(slopes) = 'array'),
  precip jsonb not null default '{}'
);

alter table public.model_seasons enable row level security;
revoke all on public.model_seasons from anon, authenticated;
grant select on public.model_seasons to authenticated;
drop policy if exists model_seasons_read on public.model_seasons;
create policy model_seasons_read on public.model_seasons for select to authenticated using (true);
-- The forecast job (service key): an upsert, one row a range
grant select, insert, update on public.model_seasons to service_role;
