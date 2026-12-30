-- The rights of the forecast job (trial/gr_forecast.py), which signs in with the service key. As in
-- migration 0006, the project gives service_role no table rights by default, so each is granted here:
-- it adds forecasts and model profiles, reads the forecasts and the published reports back for the
-- daily evaluation, and rewrites the last 7 days of forecast_checks (an upsert: select, insert, update).
-- Run after 0011, 0012 and 0013. Safe to run twice.
-- Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.

grant usage on schema public to service_role;
grant select, insert on public.forecasts to service_role;
grant select, insert on public.model_profiles to service_role;
grant select, insert, update on public.forecast_checks to service_role;
grant select on public.published_observations to service_role;
