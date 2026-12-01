-- Rucksack observations: consent at sign-up and account deletion (O-09).
-- Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
-- Run once in the Supabase SQL Editor, after 0001–0003.

alter table public.profiles
  add column consent_version text,          -- version of the privacy policy + terms accepted
  add column consented_at    timestamptz;   -- set by give_consent(), never by the client directly

-- Record consent with the server's clock. Requires a nickname, because reports are published with it.
create function public.give_consent(version text, nick text)
returns void language plpgsql security definer set search_path = '' as $$
begin
  if auth.uid() is null then raise exception 'not signed in'; end if;
  if char_length(coalesce(nick, '')) not between 2 and 32 then raise exception 'nickname must be 2–32 characters'; end if;
  update public.profiles
     set nickname = nick, consent_version = version, consented_at = now()
   where id = auth.uid();
end $$;
revoke execute on function public.give_consent(text, text) from public, anon;
grant execute on function public.give_consent(text, text) to authenticated;

-- Reports only from observers who have consented.
create or replace function public.has_consented() returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (select 1 from public.profiles where id = auth.uid() and consented_at is not null);
$$;
revoke execute on function public.has_consented() from public, anon;
grant execute on function public.has_consented() to authenticated;

drop policy "observers add their own, as submitted" on public.observations;
create policy "observers add their own, as submitted, after consent"
  on public.observations for insert to authenticated
  with check (observer_id = (select auth.uid()) and status = 'submitted' and (select public.has_consented()));

-- Withdrawing consent = deleting the account. Deleting the auth user cascades to the profile,
-- observations, pits and media rows (foreign keys in 0001). Media files on R2, once they exist,
-- are removed by the upload service.
create function public.delete_my_account()
returns void language plpgsql security definer set search_path = '' as $$
begin
  if auth.uid() is null then raise exception 'not signed in'; end if;
  delete from auth.users where id = auth.uid();
end $$;
revoke execute on function public.delete_my_account() from public, anon;
grant execute on function public.delete_my_account() to authenticated;
