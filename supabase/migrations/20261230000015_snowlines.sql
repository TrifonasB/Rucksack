-- The snowline map (the dark Relief map's snow, author 2026-12-30): one row per day, written by the
-- forecast job (trial/gr_forecast.py snow, trial/gr_snow.py) with the service key. The satellite's
-- snowline everywhere (NASA GIBS, VIIRS NOAA-20 snow cover), and inside each range the line corrected
-- by the model (forecasts.bands.snowline), weighted by how clear the satellite's view was.
-- Read by everyone, signed in or not: it is a map layer from public data, not a forecast.
--
-- grid:   { "west": 19.0, "north": 42.0, "step": 0.05, "nx": 200, "ny": 150, "no_snow": 4000,
--           "data": base64 of nx*ny little-endian int16 metres, row 0 north, no_snow where none }
-- ranges: { "<range id>": { "model": m|null, "sat": m|null, "conf": 0..1|null, "m": m|null }, ... }
-- sources: { "satellite": "<GIBS layer>", "days": ["YYYY-MM-DD", ...], "ndsi_min": 15 }
-- Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.

create table public.snowlines (
  day date primary key, -- the forecast day (06:00 to 06:00 Greek time) the map is for
  issued_at timestamptz not null default now(),
  grid jsonb not null check (jsonb_typeof(grid) = 'object'),
  ranges jsonb not null default '{}'::jsonb,
  sources jsonb
);

alter table public.snowlines enable row level security;
revoke all on public.snowlines from anon, authenticated;
grant select on public.snowlines to anon, authenticated;
create policy snowlines_read on public.snowlines for select to anon, authenticated using (true);
grant select, insert, update on public.snowlines to service_role;
