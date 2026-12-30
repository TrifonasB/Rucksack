-- A middle model point at 1,800 m (author, 2026-12-30: "another elevation at 1800m ... finer
-- predictions"): forecasts and model profiles get a 'mid' band between 'low' and 'high' (both are
-- jsonb, nothing to change there), and the daily check keeps a row for it too.
-- Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.

alter table forecast_checks drop constraint if exists forecast_checks_band_check;
alter table forecast_checks add constraint forecast_checks_band_check check (band in ('low', 'mid', 'high'));
