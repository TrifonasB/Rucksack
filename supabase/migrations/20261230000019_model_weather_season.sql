-- The mountain weather's season (author, 2026-12-30: "are 10 days enough?" ... "yes add them"): the
-- season day by day at each model height, from 1 October to the end of the forecast (new snow, rain, low
-- and high, the free wind's mean, strongest and direction, cloud), for the season events in the app.
-- wind_src names the wind kept in heights: the free wind at the height (author: "why is it always so
-- understated?"), or the 10 m wind where the free wind was missing. Written by trial/gr_forecast.py.
-- Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.

alter table public.model_weather add column if not exists season jsonb;
alter table public.model_weather add column if not exists wind_src text;
