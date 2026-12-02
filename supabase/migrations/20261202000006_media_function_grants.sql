-- Rucksack — rights for the media server function (O-12).
-- Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
--
-- "Expose new tables" is off in this project, so not even the server role (used by the media
-- function with the secret key) can read our tables until granted here. Only what the function needs:
-- read a report's owner, status and position rounding; check reviewers; read and record media rows.

grant usage on schema public to service_role;
grant select on public.observations to service_role;
grant select on public.reviewers to service_role;
grant select, insert, update on public.media to service_role;
