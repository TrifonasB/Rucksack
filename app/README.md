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
- **Review screen** (reviewers only, "Έλεγχος" in the header): waiting / published / rejected; every detail of an observation, a map link, warning flags for implausible values (future time, older than 30 days, GPS worse than 100 m, below 800 m, slope above 60°, new snow above 150 cm, corrected values far from the automatic ones, outside Greece, no content); publish or reject with a note; send back to waiting; mark an observer as verified (O-08). Needs `supabase/migrations/20261201000002_review.sql`.

- **Public map** (no sign-in needed): published observations of the last 7 days, 30 days or year; red where signs of instability were reported; blurred positions drawn as a circle of about 1 km (O-06). No download button: the data stay CC BY 4.0, and researchers or partners get them on request.

## Not yet

- Uploading photos, video and voice (needs Cloudflare R2, setup step 3); they stay on the phone until then.
- Snow-pit form (CAAML v6, O-18); for now a narrated video of the pit.
- Points and badges (O-11); consent at sign-up and the CC BY terms (O-09; the privacy page is up).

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
