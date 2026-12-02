# Observations app: account setup (for the author)

Step-by-step setup of the outside services the observations app uses ([observations.md](../observations.md), O-03 to O-17). Only the account owner can do these steps: they need sign-ups, a payment method, and secret keys.

Checked 2026-12-01. Dashboards change; if a menu name differs, look for the nearest match and note it here.

## The rule for keys

Some values are **public**, which means it's fine to paste them into the chat or the code. Others are **secret**: never paste them into the chat, an issue or a commit. Instead, put them straight into the secret store named in each step (Supabase secrets or GitHub Actions secrets). Each value below is marked 🟢 public or 🔴 secret.

## Order

| Step | Service | Time | Cost |
|---|---|---|---|
| 1 | Supabase: project, database, login | 15 min | free |
| 2 | Google sign-in | 20 min | free |
| 3 | Cloudflare R2: media storage | 20 min | free within 10 GB; **asks for a payment method** |
| 4 | Email login link: domain + Brevo | 30 min + DNS wait | domain about €10–15 a year; Brevo free |
| 5 | GitHub: Pages and secrets | 10 min | free |

Steps 1 and 2 are enough for the first build: Google sign-in and a working database. Steps 3 and 4 can follow when the build reaches photos and email login.

---

## Step 1 — Supabase

1. Go to **supabase.com** and sign up with GitHub (the TrifonasB account), so the project sits next to the repo. Turn on two-factor authentication (Account → Security).
2. **New project:**
   - Organization: your personal one (free plan).
   - Name: `rucksack`.
   - Database password: generate a strong one and keep it in your password manager. 🔴 It's needed only for direct database access; the app never uses it.
   - Region: **Europe** (or Central EU / Frankfurt where listed): close to Greece and inside the EU (GDPR).
   - Security options:
     - **Enable Data API: on.** The app reads and writes through it.
     - **Automatically expose new tables: off.** Each table is opened explicitly in the database scripts, so nothing becomes reachable by accident.
     - **Automatic RLS on new tables: on.** Every table starts locked; the scripts add the access rules.
3. Wait until the project is ready (about 2 minutes).
4. **Project Settings → API** (or "Data API" / "API Keys"), and note:
   - Project URL, `https://<ref>.supabase.co` 🟢
   - Publishable key (older name: `anon` key) 🟢. It's built into the app; row-level security protects the data.
   - Secret key (older name: `service_role`) 🔴. **Don't copy it anywhere.** The server-side functions read it from Supabase itself.
5. **Authentication → URL Configuration:**
   - Site URL: `https://trifonasb.github.io/Rucksack/`
   - Redirect URLs, add: `https://trifonasb.github.io/Rucksack/**` and `http://localhost:5173/**` (for local development).
6. **Database → Extensions:** enable `postgis` (needed for map positions).

Free plan, as of this check: 500 MB database, 1 GB file storage, 5 GB transfer a month, 50,000 monthly active users, at most 2 active projects. **The project pauses after 7 days of low activity and doesn't resume on its own** (you'll get a warning email a week before). The keep-alive job in step 5 handles this (O-17). The free plan has no backups, so the build will include a weekly export.

**Send me:** the Project URL and the publishable key (both 🟢).

---

## Step 2 — Google sign-in

1. Go to **console.cloud.google.com** with the Google account you want listed as the app's owner. Create a project named `Rucksack`.
2. **Google Auth Platform → Branding** (formerly "OAuth consent screen"):
   - App name: `Rucksack`.
   - User support email: an address you're happy to show to users at sign-in.
   - Audience: **External**.
   - Developer contact email: yours.
   - Leave the logo empty for now (adding a logo triggers Google's brand verification).
   - Authorized domains: `<ref>.supabase.co` (the full project domain) and `trifonasb.github.io`. Google rejects plain `supabase.co` and `github.io` ("must be a top private domain") because both are public suffixes.
3. **Data Access (scopes):** only `openid`, `.../auth/userinfo.email` and `.../auth/userinfo.profile`. These basic scopes need no Google review.
4. **Audience → Publish app** ("In production"). In testing mode only listed test users can sign in.
5. **Clients → Create client:**
   - Type: **Web application**, name `Rucksack web`.
   - Authorized JavaScript origins: `https://trifonasb.github.io` and `http://localhost:5173`.
   - Authorized redirect URIs: the **callback URL shown in Supabase** under Authentication → Providers (Sign In / Providers) → Google. It looks like `https://<ref>.supabase.co/auth/v1/callback`. Copy it exactly: a missing `s` or an extra `/` gives "redirect_uri_mismatch".
   - Create, then note the **Client ID** 🟢 and **Client secret** 🔴.
6. Back in **Supabase → Authentication → Providers → Google:** enable it and paste the Client ID and Client secret. The secret goes straight from Google into Supabase, nowhere else.

**Send me:** the Client ID (🟢). Set up 2026-12-01: Google project `Rucksack`, client `1040786992924-7q2urgvsetou1d73ajfmpb7h8jq5urq5.apps.googleusercontent.com`; Supabase project `ypuhrchlormymettpois` (Europe). **Check:** once the first build is up, sign in with Google on the test page.

---

## Step 3 — Cloudflare R2 (photos, video, voice notes)

1. Go to **dash.cloudflare.com**, sign up, and turn on two-factor authentication.
2. **Add a payment method** first (Manage Account → Billing). R2 asks for one before you can create a bucket, even when usage stays within the free tier. Within the free tier the charge is €0: 10 GB stored, 1 million uploads and 10 million reads a month, and no download fees. You add the card yourself; I never handle payment details.
3. **R2 Object Storage → Overview → enable R2** (a checkout page showing €0 for the free plan).
4. **Create bucket:**
   - Name: `rucksack-media`
   - Location: Automatic, or the location hint **Eastern Europe (EEUR)**.
   - Default storage class: Standard.
   - Leave **public access off**. The app uploads and shows media through short-lived signed links (O-12).
5. **Bucket → Settings → CORS policy.** Paste this, so the browser can upload directly:
   ```json
   [
     {
       "AllowedOrigins": ["https://trifonasb.github.io", "http://localhost:5173", "http://localhost:5181"],
       "AllowedMethods": ["PUT", "GET", "HEAD"],
       "AllowedHeaders": ["content-type"],
       "MaxAgeSeconds": 3600
     }
   ]
   ```
6. **API token** (menu names checked against Cloudflare's docs on 2026-12-02):
   - Go to **R2 object storage → Overview** (`dash.cloudflare.com/?to=/:account/r2/overview`). The token page only exists after R2 is enabled (item 3).
   - In the **Account Details** box on that page, click **Manage** next to **API Tokens**.
   - Click **Create Account API token** (tied to the account, so it keeps working whoever manages it; a *User* token stops if your user is removed).
   - Name `rucksack-uploads`; permission **Object Read & Write**; scope it to **specific buckets → `rucksack-media`**; TTL forever (or a year, and note the renewal date). Click **Create Account API token** again to confirm.
   - The next screen shows the **Access Key ID** 🔴 and the **Secret Access Key** 🔴. **The Secret Access Key is shown only once**: copy both straight into the Supabase secrets (item 7).
   - **Account ID** 🟢: shown in the same Account Details box, or press Ctrl + K anywhere in the dashboard and search "Copy account ID".
7. **Put the two keys into Supabase:** Edge Functions → Secrets (or Project Settings → Edge Functions), add:
   - `R2_ACCOUNT_ID` = the Account ID
   - `R2_ACCESS_KEY_ID` = the Access Key ID
   - `R2_SECRET_ACCESS_KEY` = the Secret Access Key
   - `R2_BUCKET` = `rucksack-media`
   
   The upload-link function will read them there. Delete the note where you copied them.
8. **Billing → Notifications:** set a usage alert (for example at 8 GB stored), so you hear about it before the free tier runs out.

**Send me:** only "done" and the Account ID (🟢).

Set up 2026-12-02: Cloudflare account ID `9a06b7d3199f4ecf5ab1740e94155ad7`; S3 endpoint `https://9a06b7d3199f4ecf5ab1740e94155ad7.r2.cloudflarestorage.com`; bucket `rucksack-media`.

### Step 3b — The media function (by hand, 5 min)

The app never holds the R2 keys. A small Supabase function checks the login and hands out one-time links: upload links for your own reports, viewing links for reports you may see. Code: [`supabase/functions/media/index.ts`](../../supabase/functions/media/index.ts).

1. **Supabase → Edge Functions → Deploy a new function → Via editor.**
2. Name it exactly **`media`**. Replace the sample code with the whole of `index.ts`. **Deploy**.
3. Open the function → **Details** (or Settings) → turn **"Verify JWT with legacy secret"** (or "Enforce JWT verification") **off** → Save. The app's new-style publishable key isn't a JWT, so Supabase's own check would reject every call; the function checks the login itself.
4. The four `R2_…` secrets from item 7 must exist. Supabase gives the function its own database key; if it ever answers "Invalid API key", add your **secret key** (`sb_secret_…`, Project Settings → API Keys) as a secret named **`RUCKSACK_SECRET_KEY`**.
5. **Updates:** when the code changes, open the function → Code → paste the new file → Deploy.

**Check:** send a test report with a photo; the thumbnail gets a ✓ and the photo shows on the review page.

**Clean-up:** deleted reports and accounts remove the database rows at once; their files are removed by the function's `sweep` action every Monday, by the `media-cleanup` job in `.github/workflows/usage-watch.yml` (privacy policy: within a week). It authenticates with **`CLEANUP_TOKEN`**: a random string of 40+ letters and digits, saved under that name both in Supabase (Edge Functions → Secrets) and in GitHub (Settings → Secrets and variables → Actions). Set up and tested 2026-12-02. A reviewer can also run `sweep` from the app's session at any time.

---

## Step 4 — Email login link (domain + Brevo)

**Deferred (2026-12-01):** the app launches with Google sign-in only; do this step when the domain is bought (O-14, O-10).

**Why a domain:** Supabase's built-in email reaches only the project team (2 emails an hour). A sending service is needed (O-14). Brevo replaces a Gmail sender address with its own and Gmail files such mail as spam, so **the login emails need to come from a domain we own.** That brings forward the domain O-10 had planned for later.

1. **Buy a domain** (decision: name and registrar). Options:
   - `.gr`: through a Greek registrar, about €15 a year; needs your details registered with the Greek registry.
   - `.org` / `.app` / `.eu` etc. through **Cloudflare Registrar**, sold at cost (about $10–15 a year) and managed in the same Cloudflare account as R2.
   
   Later the domain can also host the app instead of the GitHub Pages address (O-10).
2. **brevo.com**, sign up (free plan), turn on two-factor authentication.
3. **Senders, Domains & Dedicated IPs → Domains → Add a domain** (the new domain). Brevo shows DNS records: a Brevo code, DKIM and DMARC. Add them in Cloudflare DNS (Brevo can add them automatically if the domain is on Cloudflare). Wait until Brevo shows **Authenticated** (minutes to a few hours).
4. **Senders → Add sender:** name `Rucksack`, address `no-reply@<domain>`.
5. **SMTP & API → SMTP → Generate a new SMTP key**, name `supabase` 🔴. This is the SMTP key, **not** the API key; the SMTP login is shown on the same page.
6. **Supabase → Authentication → Emails → SMTP Settings → Enable custom SMTP:**
   - Sender email: `no-reply@<domain>`; Sender name: `Rucksack`
   - Host `smtp-relay.brevo.com`, port `587`
   - Username: the Brevo SMTP login; Password: the SMTP key
7. **Supabase → Authentication → Rate Limits:** custom SMTP raises the email limit to 30 an hour by default, which is plenty for season one.
8. **Check:** request a login link to your own address. It should arrive in the inbox, not in spam.

**Send me:** the domain name (🟢) once Brevo shows it authenticated.

---

## Step 5 — GitHub

1. **Repo → Settings → Pages:** Source **GitHub Actions** (the build workflow will publish the app).
2. **Repo → Settings → Secrets and variables → Actions → Variables** (not secrets, because these are public):
   - `SUPABASE_URL` = the Project URL
   - `SUPABASE_PUBLISHABLE_KEY` = the publishable key
   
   The keep-alive job (O-17) and the build read them.
3. **Settings → Notifications:** make sure failed-workflow emails reach you. The keep-alive job alerts by failing.

---

## Step 6 — Esri satellite background (optional)

Sharp aerial photos (Esri World Imagery), the app's only satellite background (Sentinel-2 was removed 2026-12-02). Checked 2026-12-02 on location.arcgis.com: free tier of **2 million basemap tiles and 1,000 basemap sessions a month**; **pay-as-you-go is off by default**, and without it the service stops at the free tier instead of billing. "Powered by Esri" must stay visible (the app adds it).

1. Go to **location.arcgis.com** → *Get started for free*: create an **ArcGIS Location Platform** account. Turn on two-factor authentication. **Don't add a payment method and don't enable pay-as-you-go.**
2. **Developer credentials → New credential → API key** (dashboard names may differ slightly):
   - Name: `rucksack-map`.
   - Privileges: **basemaps** only (`premium:user:basemaps`), nothing else.
   - **Referrer restriction**, if the form offers it: `https://trifonasb.github.io` and `http://localhost:5173`, `http://localhost:5181`. The key is visible to anyone using the app, so this keeps others from spending your free tier.
   - Expiry: the longest offered; note the renewal date.
3. Copy the key 🟢-ish: it ends up in the app, so it isn't a secret, but keep it out of the repo.
   - **GitHub → Settings → Secrets and variables → Actions → Variables → New repository variable:** name `ARCGIS_KEY`, value the key. The deploy build reads it.
   - For local testing only: a file `app/.env.local` with the line `VITE_ARCGIS_KEY=<the key>` (ignored by git).
4. Tell me "done", and I'll check the background locally. It then appears on the next deploy as **"Satellite, high resolution (Esri)"**. Without a key, the option simply doesn't show.

---

## Usage alerts: before any free tier runs out (O-30)

Checked 2026-12-02. Which service could ever charge, and what warns you first:

| Service | Can it bill? | Free limits (as checked) | Alert |
|---|---|---|---|
| **Cloudflare R2** | **Yes: your card is on file** (once step 3 is done) | 10 GB stored, 1 M uploads, 10 M reads a month | **Cloudflare billing notification (A below)**; our weekly job will add R2 once it's switched on |
| Supabase (free plan) | No: the free plan doesn't charge; over a limit, the project can be restricted. It charges only if you upgrade | 500 MB database, 1 GB files, 5 GB transfer a month, 50,000 monthly users | **Weekly `usage-watch` job (B below)** at 70%; Supabase also emails when a quota is exceeded |
| GitHub (Pages, Actions) | No: public repository, free | Pages: 1 GB site, about 100 GB transfer a month (soft limits) | Not needed; check that Actions spending stays $0 (C) |
| Esri (satellite background, step 6) | Only if you turn on pay-as-you-go with a card; **keep it off** | 2 M basemap tiles and 1,000 sessions a month | Without pay-as-you-go it stops, never bills. Check the usage page in the Location Platform dashboard now and then; the app keeps Esri's style for a week to save sessions |
| Google Cloud (sign-in only) | No: no billing account is attached | – | Only if billing is ever attached: a budget alert (D) |
| Open-Meteo, OpenFreeMap, Mapterhorn, CyclOSM | No: free services; over a limit they refuse requests, they never charge | Open-Meteo: 10,000 calls a day for non-commercial use | Not needed now; the scheduled model job (D-29) will log its call count |
| Brevo (later, step 4) | No: free plan stops sending | 300 emails a day | Add when step 4 is done |
| Domain (later) | Yearly renewal | – | Registrar's renewal email |

**A. Cloudflare (do this together with step 3, before the first upload):**
1. **Notifications → Add → "Usage Based Billing"**, product **R2**: alert on storage at 7 GB and on Class A operations at 700,000 a month (70% of the free amounts).
2. Optional: **Billing → Billing notifications** for any invoice above €0.

**B. Supabase weekly watch (do now):**
1. Run `supabase/migrations/20261202000005_usage_report.sql` in the SQL Editor.
2. **GitHub → repo → Settings → Secrets and variables → Actions → New repository secret:** name `SUPABASE_SECRET_KEY`, value: the Supabase **secret key** (Project Settings → API Keys; older name `service_role`) 🔴. It goes straight from Supabase into GitHub, nowhere else.
3. **Actions → usage-watch → Run workflow** once to check it. Every Monday after that it compares database size, file storage and monthly users with the free plan, and fails at 70%. GitHub emails you about a failed run (step 5, item 3). A missing secret also fails it, so silence means "checked and fine".

**C. GitHub:** Settings → Billing and plans → Spending limits: keep **Actions** at **$0**, the default.

**D. Google Cloud:** nothing while no billing account is attached. If one is ever added, Billing → Budgets & alerts: a €1 budget with alerts at 50% and 90%.

---

## What I build once each step is done

| After step | Build |
|---|---|
| 1 | Database tables (observations, pits as CAAML v6, media, users' public nicknames), row-level security, the keep-alive job |
| 2 | The app shell with Google sign-in, offline drafts, the quick-observation form |
| 3 | Photo, video and voice upload via signed links; phone-side compression |
| 4 | Email login link as the second sign-in option |
| 5 | Publishing to `https://trifonasb.github.io/Rucksack/` |

Legal texts (privacy notice, consent, disclaimer, CC BY 4.0 terms, O-09) come before anyone outside the trusted group signs up.
