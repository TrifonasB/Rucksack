-- Rucksack observations: schema v1 (O-01 to O-18, docs/observations.md).
-- Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
--
-- Run once in the Supabase SQL Editor (or with the Supabase CLI).
-- The project has "expose new tables" OFF and automatic RLS ON, so every table is
-- locked by default; this script enables RLS explicitly anyway and grants exactly
-- what the app needs.
--
-- Access model:
--   * anyone (anon) reads PUBLISHED observations through the view published_observations,
--     with the location blurred to about 1 km when the observer asked for it (O-06);
--   * a signed-in observer inserts their own observations (status always 'submitted')
--     and reads, blurs or deletes their own;
--   * reviewers (the author, O-08) read everything and publish or reject through
--     review_observation(); nobody sets status directly.

create extension if not exists postgis with schema extensions;

-- ---------------------------------------------------------------- profiles
create table public.profiles (
  id                uuid primary key references auth.users on delete cascade,
  nickname          text unique check (char_length(nickname) between 2 and 32),
  verified_observer boolean not null default false,  -- guides, instructors, rescue teams (O-08)
  created_at        timestamptz not null default now()
);
alter table public.profiles enable row level security;

-- A profile row for every new sign-in.
create function public.handle_new_user() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  insert into public.profiles (id) values (new.id) on conflict do nothing;
  return new;
end $$;
create trigger on_auth_user_created after insert on auth.users
  for each row execute function public.handle_new_user();

-- ---------------------------------------------------------------- reviewers
create table public.reviewers (
  user_id uuid primary key references auth.users on delete cascade
);
alter table public.reviewers enable row level security;  -- no policies: only the service and SQL editor

create function public.is_reviewer() returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (select 1 from public.reviewers where user_id = auth.uid());
$$;

-- ---------------------------------------------------------------- observations
create table public.observations (
  id              uuid primary key default gen_random_uuid(),
  observer_id     uuid not null default auth.uid() references public.profiles (id) on delete cascade,
  client_id       uuid not null unique,  -- draft id from the phone: retrying a submit can't duplicate
  observed_at     timestamptz not null,
  submitted_at    timestamptz not null default now(),
  location        extensions.geography (Point, 4326) not null,
  location_source text not null check (location_source in ('gps', 'map')),
  gps_accuracy_m  real check (gps_accuracy_m >= 0),
  blur_location   boolean not null default false,  -- public position rounded to about 1 km (O-06)
  -- Final values (automatic or corrected by the observer, O-15)
  elevation_m     real check (elevation_m between -100 and 3000),
  slope_deg       real check (slope_deg between 0 and 90),
  aspect_deg      real check (aspect_deg >= 0 and aspect_deg < 360),
  auto_values     jsonb not null default '{}'::jsonb,  -- what was computed automatically
  overridden      text[] not null default '{}',        -- which automatic values the observer changed
  -- What was observed (quick observation, O-02 / O-07)
  kind            text not null check (kind in ('quick', 'pit', 'media')),
  signs           text[] not null default '{}'
                  check (signs <@ array['whumpf', 'cracks', 'recent_avalanches', 'none']),
  new_snow_cm     smallint check (new_snow_cm between 0 and 500),
  surface         text[] not null default '{}'
                  check (surface <@ array['powder', 'wind_affected', 'crust', 'wet', 'ice', 'sastrugi', 'other']),
  wind_transport  boolean,
  notes           text check (char_length(notes) <= 5000),
  media_count     smallint not null default 0 check (media_count between 0 and 20),
  language        text check (language in ('el', 'en')),
  -- Review (O-08)
  status          text not null default 'submitted' check (status in ('submitted', 'published', 'rejected')),
  reviewed_at     timestamptz,
  reviewer_note   text
);
alter table public.observations enable row level security;
create index observations_location_idx on public.observations using gist (location);
create index observations_observed_at_idx on public.observations (observed_at);
create index observations_observer_idx on public.observations (observer_id);

create policy "observers read their own; reviewers read all"
  on public.observations for select to authenticated
  using (observer_id = (select auth.uid()) or (select public.is_reviewer()));

create policy "observers add their own, as submitted"
  on public.observations for insert to authenticated
  with check (observer_id = (select auth.uid()) and status = 'submitted');

create policy "observers change their own"
  on public.observations for update to authenticated
  using (observer_id = (select auth.uid()))
  with check (observer_id = (select auth.uid()));

create policy "observers delete their own"
  on public.observations for delete to authenticated
  using (observer_id = (select auth.uid()));

-- ---------------------------------------------------------------- snow pits (CAAML v6, O-18)
create table public.pits (
  observation_id uuid primary key references public.observations on delete cascade,
  caaml          jsonb not null,  -- CAAML v6 snow profile, JSON encoding
  total_depth_cm smallint check (total_depth_cm between 0 and 1000)
);
alter table public.pits enable row level security;

create policy "pit follows its observation (read)"
  on public.pits for select to authenticated
  using (exists (select 1 from public.observations o where o.id = observation_id
                 and (o.observer_id = (select auth.uid()) or (select public.is_reviewer()))));
create policy "pit follows its observation (write)"
  on public.pits for insert to authenticated
  with check (exists (select 1 from public.observations o where o.id = observation_id
                      and o.observer_id = (select auth.uid())));

-- ---------------------------------------------------------------- media (files live on Cloudflare R2, O-12)
create table public.media (
  id             uuid primary key default gen_random_uuid(),
  observation_id uuid not null references public.observations on delete cascade,
  kind           text not null check (kind in ('photo', 'video', 'audio')),
  object_key     text not null unique,  -- path in the R2 bucket; written by the upload function
  mime           text not null,
  bytes          integer check (bytes > 0),
  duration_s     real,
  created_at     timestamptz not null default now()
);
alter table public.media enable row level security;

create policy "media follows its observation (read)"
  on public.media for select to authenticated
  using (exists (select 1 from public.observations o where o.id = observation_id
                 and (o.observer_id = (select auth.uid()) or (select public.is_reviewer()))));
-- No insert policy: rows are written by the upload function with the service key.

-- ---------------------------------------------------------------- profile policies
create policy "users read their own profile"
  on public.profiles for select to authenticated
  using (id = (select auth.uid()) or (select public.is_reviewer()));
create policy "users change their own profile"
  on public.profiles for update to authenticated
  using (id = (select auth.uid())) with check (id = (select auth.uid()));

-- ---------------------------------------------------------------- review (O-08)
create function public.review_observation(obs_id uuid, new_status text, note text default null)
returns void language plpgsql security definer set search_path = '' as $$
begin
  if not public.is_reviewer() then
    raise exception 'only reviewers can review observations';
  end if;
  if new_status not in ('published', 'rejected', 'submitted') then
    raise exception 'unknown status %', new_status;
  end if;
  update public.observations
     set status = new_status, reviewed_at = now(), reviewer_note = note
   where id = obs_id;
end $$;

-- ---------------------------------------------------------------- public view (O-06)
-- Runs with the owner's rights (bypasses RLS) on purpose: it shows only published rows,
-- only public columns, and the blurred position where the observer asked for it.
create view public.published_observations as
select o.id,
       p.nickname,
       p.verified_observer,
       o.observed_at,
       case when o.blur_location
            then round(extensions.st_y(o.location::extensions.geometry)::numeric, 2)
            else round(extensions.st_y(o.location::extensions.geometry)::numeric, 5) end as lat,
       case when o.blur_location
            then round(extensions.st_x(o.location::extensions.geometry)::numeric, 2)
            else round(extensions.st_x(o.location::extensions.geometry)::numeric, 5) end as lon,
       o.blur_location,
       o.elevation_m, o.slope_deg, o.aspect_deg,
       o.kind, o.signs, o.new_snow_cm, o.surface, o.wind_transport, o.notes, o.media_count
  from public.observations o
  join public.profiles p on p.id = o.observer_id
 where o.status = 'published';

-- ---------------------------------------------------------------- grants
-- "Expose new tables" is off, so nothing is reachable until granted here.
revoke all on public.observations, public.pits, public.media, public.profiles, public.reviewers
  from anon, authenticated;

grant select on public.published_observations to anon, authenticated;

grant select, delete on public.observations to authenticated;
grant insert (client_id, observed_at, location, location_source, gps_accuracy_m, blur_location,
              elevation_m, slope_deg, aspect_deg, auto_values, overridden, kind, signs,
              new_snow_cm, surface, wind_transport, notes, media_count, language)
  on public.observations to authenticated;
grant update (blur_location, notes) on public.observations to authenticated;

grant select, insert on public.pits to authenticated;
grant select on public.media to authenticated;
grant select on public.profiles to authenticated;
grant update (nickname) on public.profiles to authenticated;

revoke execute on function public.review_observation(uuid, text, text) from public, anon;
grant execute on function public.review_observation(uuid, text, text) to authenticated;
revoke execute on function public.is_reviewer() from public, anon;
grant execute on function public.is_reviewer() to authenticated;
revoke execute on function public.handle_new_user() from public, anon, authenticated;
