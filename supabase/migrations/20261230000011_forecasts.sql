-- The danger forecast under test (O-19, testing phase): one row per range per issue, written by the
-- model's scheduled job (conditions.md D-29) with the service key, read by signed-in users only.
-- The app is not public: every tester who signs in sees it, marked "under test". The limit to
-- reviewers and verified observers returns with the D-38 gate at the public release.
--
-- bands (author, 2026-12-30: two bands split at one height, 4 aspects, low confidence hatched):
--   { "split_m": 1800,
--     "low":  { "danger": 2, "confidence": "normal", "problems": [{ "type": "wind_slab", "aspects": ["N","E"] }] },
--     "high": { "danger": 3, "confidence": "low",    "problems": [...] } }
--   danger 1–5 (EAWS); confidence "normal" | "low"; problem types as in the expert opinion
--   (new_snow, wind_slab, persistent_weak_layers, wet_snow, gliding_snow); aspects N, E, S, W.
-- Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.

create table public.forecasts (
  id bigint generated always as identity primary key,
  range_id text not null check (char_length(range_id) between 1 and 40), -- ranges.geojson properties.id
  issued_at timestamptz not null default now(),
  valid_from timestamptz not null,
  valid_to timestamptz not null check (valid_to > valid_from),
  bands jsonb not null check (jsonb_typeof(bands) = 'object'),
  model text, -- which model run made it, for the log
  note_el text, note_en text -- an optional short text per language
);
create index forecasts_valid on public.forecasts (valid_to desc, range_id);

alter table public.forecasts enable row level security;
revoke all on public.forecasts from anon, authenticated;
grant select on public.forecasts to authenticated;
create policy forecasts_read on public.forecasts for select to authenticated using (true);
