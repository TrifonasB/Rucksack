-- The mountain weather (author, 2026-12-30: "the historic weather of the past 10 days at least ... did it
-- snow? how long? how much? with how much wind?"), and the field rules applied to it: each model height's
-- hourly weather from 14 days before the forecast run to the end of the forecast. One row per range,
-- replaced by every forecast run (trial/gr_forecast.py weather_row), with the service key.
-- Read by everyone, signed in or not: model weather from public data (Open-Meteo), not a forecast of danger.
--
-- start:   the first hour (UTC); the arrays below are hour by hour from it
-- heights: { "2200": { "t": [°C], "p": [mm], "s": [new snow cm], "w": [km/h], "d": [° from], "c": [%] }, ... }
--   s: snow water at 1 °C or colder over the fresh-snow density of Hedstrom & Pomeroy (1998); 0 for rain.
--   null where the weather model has no value.
-- Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.

create table if not exists public.model_weather (
  range_id text primary key check (char_length(range_id) between 1 and 40), -- ranges.geojson properties.id
  issued_at timestamptz not null default now(),
  model text not null, -- the weather model (Open-Meteo), the profiles' setup's
  start timestamptz not null,
  heights jsonb not null check (jsonb_typeof(heights) = 'object')
);

alter table public.model_weather enable row level security;
revoke all on public.model_weather from anon, authenticated;
grant select on public.model_weather to anon, authenticated;
drop policy if exists model_weather_read on public.model_weather;
create policy model_weather_read on public.model_weather for select to anon, authenticated using (true);
-- The forecast job (service key): an upsert, one row a range
grant select, insert, update on public.model_weather to service_role;
