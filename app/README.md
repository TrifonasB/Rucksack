# Rucksack observations app (first draft)

Field observations of snow and avalanches in the Greek mountains. Design: [docs/observations.md](../docs/observations.md) (O-01 to O-18). Accounts: [docs/setup/observations-accounts.md](../docs/setup/observations-accounts.md).

Published at https://trifonasb.github.io/Rucksack/ by `.github/workflows/observations-app.yml`.

## What works in this version

- Google sign-in (Supabase); the public nickname is set on the account screen.
- **On site:** one tap starts a draft, takes the GPS position and time, and lets you shoot photos and video and record a voice note (up to 3 minutes). Everything is saved on the phone (IndexedDB) and works without signal.
- **After the fact:** pick the place on a map.
- Review screen: signs of instability, new snow, surface, wind transport, notes. Elevation, slope and aspect are computed from the Copernicus 90 m elevation model and can be corrected under "details"; the public position can be rounded to about 1 km.
- Send: the observation goes to the database as `submitted`; it becomes public after review (O-08).
- Greek and English.

## Not yet

- Uploading photos, video and voice (needs Cloudflare R2, setup step 3); they stay on the phone until then.
- Snow-pit form (CAAML v6, O-18); for now a narrated video of the pit.
- Public map of published observations; review screen for the author; points and badges (O-11); legal texts (O-09).

## Develop

```
cd app
npm install
npm run dev        # http://localhost:5173/Rucksack/
npm run build
```

`app/.env` holds only public values (Supabase URL and publishable key). Secrets never go in this folder.

## Database

`supabase/migrations/20261201000001_observations.sql`: run it once in the Supabase SQL Editor. To make yourself a reviewer afterwards:

```sql
insert into public.reviewers (user_id)
select id from auth.users where email = '<your sign-in email>';
```
