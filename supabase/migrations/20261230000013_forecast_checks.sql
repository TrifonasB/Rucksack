-- The daily evaluation log of the test forecast (docs/forecast-job.md, section 3): for each model
-- range, day and band, the model's estimate beside what came in for it. Written by the scheduled job
-- (gr_forecast.py check) with the service key; read by signed-in users only, as the forecasts.
--
-- One row per range, day (the forecast's 06:00–06:00 Greek day), band and lead (0 = issued that
-- morning, 1 = the day before, up to 3). The job rewrites the last 7 days each night, as late reports
-- come in. Reports are put in a band by their elevation; a report without elevation counts in both.
--
-- bulletin_level is filled in by hand (Table Editor) from the Avalanche Safety in Greece bulletin for
-- that range, band and day. The job never sends it, so its nightly upsert keeps what was typed.
-- Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.

create table public.forecast_checks (
  range_id text not null check (char_length(range_id) between 1 and 40),
  day date not null,
  band text not null check (band in ('low', 'high')),
  lead_days smallint not null check (lead_days between 0 and 7),
  model_level smallint check (model_level between 1 and 5),
  model_problems text[] not null default '{}',   -- problem types the model gave for the band
  model text,                                    -- the forecast row's model (rules, table, setups)
  reports smallint not null default 0,           -- published reports in the range that day
  opinion_levels smallint[] not null default '{}', -- the danger levels in their expert opinions
  opinion_problems text[] not null default '{}', -- problem types in the expert opinions (distinct)
  seen_signs smallint not null default 0,        -- reports with whumpfs, shooting cracks, recent avalanches or remote triggers
  avalanche_reports smallint not null default 0, -- reports with avalanches seen
  pits smallint not null default 0,
  bulletin_level smallint check (bulletin_level between 1 and 5), -- by hand, never by the job
  updated_at timestamptz not null default now(),
  primary key (range_id, day, band, lead_days)
);

alter table public.forecast_checks enable row level security;
revoke all on public.forecast_checks from anon, authenticated;
grant select on public.forecast_checks to authenticated;
create policy forecast_checks_read on public.forecast_checks for select to authenticated using (true);
