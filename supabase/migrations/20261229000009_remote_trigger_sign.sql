-- Rucksack observations: remote triggering as a sign of instability (O-42).
-- Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
-- Run once in the Supabase SQL Editor, after 0001 to 0008.
-- 'rain_on_snow' is no longer asked (rain is in the weather) but stays valid for older rows.

alter table public.observations drop constraint observations_signs_check;
alter table public.observations add constraint observations_signs_check
  check (signs <@ array['whumpf', 'cracks', 'recent_avalanches', 'glide_cracks', 'rain_on_snow', 'remote_trigger', 'none']
         and (not ('none' = any (signs)) or cardinality(signs) = 1));
