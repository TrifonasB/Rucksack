# The forecast job: from the trial model to the app's forecast layer (plan)

Written 2026-12-30, for D-29. Two decisions are the author's (section 1); the rest follows from them.

**Built (2026-12-30):**
- `trial/gr_forecast.py`: season run, forecast run (today and 3 days ahead), signals, problems, v0 level, writer, log;
- `trial/gr_level.py` with `gr_level_v0.json`: the level table;
- `trial/gr_daily.ps1`: the daily task on the author's PC (option B2, once a day at 04:00). The task
  ("Rucksack daily forecast") stops after 8 h; it was 3 h until 2026-12-31, when a slow season run
  (Windows Defender scanning every SNOWPACK write; `runs` is now excluded) outlived it: Windows ended
  the script, the season runs finished on their own, and the forecast, check and snow steps never ran;
- the expected snowpack per range (`model_profiles`, migration 0012; the app's "Expected snowpack" screen);
- a published pit beside the model point of its band, nearest aspect and day (mock-up 3.4);
- the season chart, "how it was built" (`model_seasons`, migration 0017; mock-up 3.3): the season run
  keeps each slope's 09:00 UTC column (grains from the ground up, weak layers) in `season.json` before
  its profiles are trimmed; the forecast run adds its own days up to today and each height's daily
  snow and rain from the model weather, one row a range. The app names today's weak layers with the
  day each was buried (followed back to when it lay at the surface);
- the mountain weather (`model_weather`, migration 0018; the app's "Mountain weather" screen, read by
  everyone): each model height's hourly weather from 14 days before the run to the end of the forecast,
  the profile setup's weather model. New snow in cm is the snow water (at 1 °C or colder) over the
  fresh-snow density of Hedstrom & Pomeroy (1998). The app (`lib/mountainWeather.js`) lists the
  snowfalls (start, end, hours, cm, the most in 12 h, the wind during them), charts the last 10 days and
  the next, and applies the field rules (`lib/fieldRules.js`) with the model's own numbers: new snow
  30 cm or 50 cm in 12 h; wind from 28 km/h (7.7 m/s) for 3 h after 10 cm or more; a rise of 5 °C to
  above 0 °C, or rain, after a snowfall (the rule names no number); a thaw and frost just before a
  snowfall; a thaw and frost with no snow since; days since the last snowfall. Its write has its own
  error handling, so the job runs on before the migration;
- the free wind (2026-12-30): the models' 10 m wind blows over their smoothed ground and its friction,
  and read about a fifth of the wind in the air at the same height (Vardousia 2,200 m, 21 Dec: 14
  km/h at 10 m, 50 km/h free at ~2,000 m, 90 at ~3,000 m, where mountain forecasts gave Beaufort 8).
  The mountain weather now keeps the free wind at each model height, interpolated in height between
  850 and 700 hPa of `ecmwf_ifs025` (the 9 km IFS has no pressure levels on Open-Meteo), one fetch a
  range (`wind_src` names it; the 10 m wind if the fetch fails). SNOWPACK and the forecast's
  wind-loading signal (M4) still read the 10 m wind: changing them is a rule change, to test on the EU
  set first;
- rules gr-v1.1 (author, 2026-12-31, after the EU wind-slab check in docs/model-testing.md, "Wind-slab
  threshold for the free-air wind"): M4 reads the free wind at the slope's height. No threshold
  separates wind-slab days from other days on it, but it places the loaded aspects well (6-12x on the
  bulletin's aspects), so M4 only names the wind-loaded slopes: `loaded` in each band (aspects where
  two setups or more agree), shown in the range sheet and on the "why" page. It is not a problem, not
  in the level table cell and not in the level. SNOWPACK's input and the weak layers' "loaded by
  wind" (`weather_loaded`) keep the 10 m wind, as in gr-v1;
- rules gr-v1.2 (author, 2026-12-31: "in EAWS 1 is still danger ... I would expect danger free days or
  aspects and also danger 1"): a band where no problem fired in any setup (M4 included) took the table's
  "none" level, always 2. Now, over every slope and setup of such a band: under 30 cm of snow everywhere
  is no rating (`danger` null, `rating` "no_snow"); under 10 cm of new snow in 72 h, no buried
  persistent weak layer (A22, M6) and under 1 m of snow is level 1 (`rating` "low"); otherwise the table
  (`rating` "table"). EU check on stored signals (2021-24, per region-day): the level-1 rule fits 16 % of
  the silent days, the bulletin said 1 on 72 % of them and 3+ on 2.2 % (2025-26 second look: 61 %,
  3.6 %); under 30 cm the bulletins said 1 on 117 of 136 days, 2 on 19, never 3. The app shows "–" / "No
  rating" and adds a "low is not safe: check the snow" note to every 1 and every no rating;
- the season (`season`, migration 0019): each height day by day from 1 October to the end of the
  forecast (new snow, rain, low, high, the free wind's mean, strongest and direction, cloud; about 15
  KB a range). The app lists the season events (`seasonEvents`): snowfalls of 10 cm or more; wind of
  50 km/h or more with 10 cm of fresh snow; crusts (rain of 2 mm or a high of 2 °C or more, then a
  low of -2 °C or less, between two snowfalls); cold clear days (3 or more without snow, cloud up to
  40 %, a low of -5 °C or less; surface hoar where the wind stays under 15 km/h), each with the
  snowfall that buried it. The thresholds are picks, shown on the screen;
- why this level (2026-12-31; the app's "Why this level" page, a tap on a band in the range sheet):
  each band keeps `cell` and `why` (`band_why`): the level table entry used (`level`: part, key, n,
  levels), the runs per aspect for every problem before the agreement rule (`runs`), and per aspect
  and setup the values the rules read and the signals that fired (`slopes`: hs, hn24, hn72, hn12max,
  lwc, load7, the shallowest weak layer's depth and grain, the day's high against the 3 days before,
  and the 72 h weather the wind and rain rules read). Each row keeps the rule numbers of its run
  (`bands.rules`, `rules_used`) and the setups' run status (`bands.setups`). The page only shows them:
  it applies no rule, so it follows the model whenever its rules change;
- the run summary: the forecast run ends with a `SUMMARY` line in the nightly log naming every
  range-setup that did not run cleanly and the bands that rest on fewer setups; the range sheet shows
  "2 of 3 models ran" on such a band (`setups_total` in each band);
- the snowline per range and day (`bands.snowline` in each `forecasts` row: `m`, and `aspects` N, E, S,
  W): where the modelled snow depth reaches 5 cm between the points, carried down at most 600 m
  below the low point; `m` is the aspects' median, or null when most aspects are bare;
- the snowline map (`snowlines`, migration 0015; `gr_forecast.py snow`, `trial/gr_snow.py`), last step
  of the daily task: NASA GIBS snow cover (VIIRS NOAA-20, about 375 m) of the last 3 days combined, on
  the elevation tiles. Clouds are transparent in those tiles like bare ground, so the line is the
  lowest height from which the share of snow stays at least half of the best share higher up (cloud
  lowers every height alike); the best share is the confidence. Outside the ranges the satellite's
  line alone, per 0.25° cell, on a 0.05° grid; inside each range the model's line and the satellite's,
  the satellite weighted by its confidence (at most 0.9). Read by everyone; the app's dark Relief map
  paints the ground white above the line, in the browser, from the elevation tiles;
- the daily evaluation log (`forecast_checks`, migration 0013; `gr_forecast.py check`): each night the
  last 7 days' forecasts, leads 0–3, beside the reports in each range and band: expert-opinion levels
  and problems, reports with signs of instability or avalanches, pits. The log prints the model's
  level against the median expert opinion per lead.
  - **The testers' reports are the benchmark** (author, 2026-12-30). The Avalanche Safety in Greece
    bulletins are general notes on the whole country: few, with no per-range detail. So they are a
    rough check only. `bulletin_level` is optional, for the odd day a bulletin is specific to a range;
    the job never overwrites it.
  - **Model vs field** (app `#/scorecard`, reviewers' menu; `app/src/lib/scorecard.js`, 2026-12-31):
    these rows over 7 days, 30 days or since the live start (2 Jan 2027), per lead: the level against
    the experts' median, the quiet days (1 or no rating) with signs of instability or avalanches, the
    problems on both sides; and every published pit beside its model point: snow depth (model minus
    pit), key layers, a persistent weak layer at 18–94 cm on both sides, the pit's test signs against
    the model's weak layer. Counts only; rule changes stay the author's, through a test.

Not yet done: the restart test of section 4.

## Before closing: rules aligned (mandatory)

The author, 2026-12-30: "Keep this alignment as a mandatory step before this session closes. We will
have to make sure that everything is aligned." The author tunes the model rules; once they are final,
nothing in the app may keep rules of its own. Done when every box is ticked:

- [ ] one rule file per version (e.g. `trial/rules/gr-v2.json`) holding every threshold; the model
      (`asg_mechanisms.py`, `gr_forecast.py`) reads its numbers from it;
- [ ] the mountain weather's field rules and season events computed by the job, with the model's own
      weather input (the wind the model uses) and the rule file's numbers, and stored in
      `model_weather`; `app/src/lib/mountainWeather.js` keeps no thresholds (today it keeps
      `SNOW_CM`, `SNOW12_CM`, `DRIFT_KMH`, `DRIFT_HOURS`, `WARM_RISE`, the crust, ice and season-event
      numbers, and its own warming rule, which differs from the model's M3c);
- [ ] new snow in cm from SNOWPACK's own new snow, not the page's Hedstrom & Pomeroy estimate, so the
      snowfalls, the season and the expected snowpack agree;
- [ ] every page names the rule version it shows (the "why" page already does, from `bands.rules`);
- [ ] rules the model does not use yet (crust, ice, facets) kept in the same file under the field
      rules, marked as not in the model;
- [ ] one wind everywhere: gr-v1.1 has M4 on the free wind but the weak layers' "loaded by wind"
      (`weather_loaded`) and SNOWPACK on the 10 m wind; the author decides which each should read;
- [ ] the "why" page checked against a night run after the change (it reads `bands.rules`, so it
      should need nothing).

## Wind slab: what is known and the test plan (2026-12-31)

Known (EU bulletins that name wind slab: ES, SI, IT; docs/model-testing.md, "10 m against free-air
wind by country", "Wind slab in the level table"): the weather alone cannot detect wind-slab days. M4
on the 10 m wind almost never fires (3-4 % of wind-slab days); on the free-air wind it fires on 48-57 %
of wind-slab days and on 72-77 % of other snow days. Its direction holds: on wind-slab days it fires on
the named aspects 21-28 % against 4-11 %. In the level it misses 1-2 points fewer level-3+ days and
over-warns 3-8 points more. So gr-v1.1 marks the wind-loaded slopes and leaves them out of the level.

Test plan (the author decides each step; nothing changes in the forecast before):
1. weather + weak layer (Snow model session, running): V1-lite now (PWL-lite with free-air wind
   loading), exact V1 (wind loading counts as a load on a skier-reachable weak layer) and V2 (wind
   slab only where a loaded slope's fresh snow lies on a weak base) after the 2021-24 rerun archives
   the 2024-25 profiles, about 2-3 Jan. Measures: wind-slab days fired against other snow days, named
   aspects against others, level missed / over-warned / exact, by country.
2. SNOWPACK moving the snow (proposed, not started): its drift mode with a flat field and 4 slopes in
   one run, the free-air wind as the drift wind (VW_DRIFT). The lee slopes gain drifted snow in their
   own profiles; a wind-slab day is then drift deposited on a lee slope on a weak or poorly bonded
   base (as in Reuter et al., 2022). Small run first: Vardousia, this season, one model, check the
   lee and windward profiles after the windy snowfalls of 21 and 26 Dec; then a few ES and SI regions
   on 2024-25 and 2025-26 (the free-air wind exists only from 2023-24), scored as in step 1; only if
   it beats the other options, the Greek night run.

## What exists

- **The chain runs, in `trial/`:**
  1. Open-Meteo (ECMWF IFS and ICON-EU, historical forecasts);
  2. SMET input per virtual slope;
  3. SNOWPACK 3.7.0 from bare ground on 1 October;
  4. signals read from the profiles at 09:00 UTC.

  Tested on 44 European regions over five seasons (`trial/eu_round.py`, `eu_score.py`; [model-testing.md](model-testing.md)).
- **What it gives:** signals per slope-day, not danger levels. Each signal is a candidate rule:
  - M5 / M5r: new-snow amount and rate;
  - M3c: wet snow;
  - A-22 / M6 / M1d: persistent weak layers;
  - M4: wind transport;
  - also AVAPRO's problems.

  The "headline" (any of M2, M5, M5r, M6, A-22, M3c on any slope in any setup) means **"danger can't be ruled out"**. On the unseen 2025-26 season it caught 88 % of level-3+ days (needed 90 %) and fired on 59 % of level-1 days: a narrow fail. The verdict in model-testing.md: in Greece it can be used **only as a prompt to look, not as a danger rating**.
- **Missing:**
  - **The step from problems to a danger level.** It would use the EAWS Matrix: stability, frequency and size. It is ours to write (D-35, D-37). By D-19 / D-39 it needs rule sessions with the author and an expert OK.
  - **Weather for the days ahead.** The trial reads only past model runs. Tomorrow needs Open-Meteo's Forecast API appended to the record.
  - **A runner for Greece:** the 14 ranges of D-9, their band heights, 4 aspects, slope by slope (as model-testing.md decided for the Greek application).
  - **A writer into `forecasts`** (Supabase, migration 0011).

## Decided (author, 2026-12-30)

- **A1 for now, plus an estimated EAWS level.** The layer shows the problems and their aspects. It also shows **an estimated level 1–5**, always drawn as low confidence (hatched) and named an estimate. The testers are there to evaluate the model and the app. So the estimate is shown from the start and improved as the model improves, run by run, with each version logged (section 3).
- **Store the season and add the forecast every few hours** (section 4). This replaces re-simulating from 1 October on every run.

## 1. Decisions for the author (as first proposed)

**A. What the layer shows while there is no danger level.**
- *Option A1, problems only (recommended):* for each range and band, the avalanche problems the signals point to, with their aspects, and "danger can't be ruled out" when the headline fires. No 1–5 number. The map marks ranges where danger can't be ruled out (a neutral hatched tint, not an EAWS colour); the sheet lists the problems.
  - Honest to what was tested.
  - The table already holds problems. The app needs a small change: a band without `danger`.
- *Option A2, a provisional level:* write a first EAWS-matrix step now (problem → stability, frequency, size → level), marked "unvalidated".
  - This is the largest missing piece of the model, and the riskiest.
  - It needs its own rule sessions and tests before it means anything.
  - It is weeks of work, not days.
- Either way the layer stays "under test", for signed-in testers (O-19).

**B. Where the job runs.**
- *Option B1, GitHub Actions (D-29 as written):*
  - SNOWPACK's Linux `.deb` on an Ubuntu runner, the weather cache kept between runs.
  - **Cost of one run** (*estimate*): the gold run took 21 h 49 min for roughly 1,600 slope-seasons. If it ran on 6 workers (the script's usual setting; not logged), that is about 5 minutes per slope-season per worker. Greece at 14 ranges × 2 bands × 4 aspects × 3 setups is 336 slope-seasons (492 with the middle point, 2026-12-30). Re-simulated from 1 October each time, that is **about 4–6 hours on a 4-core runner late in the season**. That is near the 6-hour job limit, so once a day at most, not every 3 hours.
  - Restarting from yesterday's state would cut this to minutes. But test 8 found restarts don't reproduce the continuous run (A-30), so that is untested for this use.
  - Free for a public repository. The Supabase service key goes in a repository secret.
- *Option B2, the author's PC (recommended to start):*
  - SNOWPACK and the whole `trial/` setup already work there.
  - A scheduled task runs once a day (early morning) and writes to Supabase with the service key, kept on the PC only.
  - Nothing new to install or port.
  - Downside: no forecast on days the PC is off.
  - Move to Actions (B1) once the job is stable and the run time is known.

## 2. Steps, once A and B are decided

1. **Greek points** (author, 2026-12-30):
   - **Upper point 2,200 m**, between the European test heights of 2,000 and 2,300 m. Where a summit is under 2,350 m, the point goes 150 m below it, rounded down to 50 m: Vermio 1,850, Falakro 2,050, Vasilitsa 2,050, Chelmos 2,150.
   - **Lower point 1,600 m.** No European point was below 2,000 m, so the lower band is always low confidence.
   - **Middle point 1,800 m, at the treeline** (author, 2026-12-30: "finer predictions"), where the upper point is at least 150 m above it: every model range but Vermio. About 50 % more season-run time (12 slopes a range instead of 8). The first season run after the change simulates the new slopes from 1 October; until it has, the forecast run stops for want of their state.
   - **One band per point** (low, mid, high), each from halfway between its point and the one below, rounded down to 50 m (`from_m` on each band; `split_m` keeps the low band's top for older readers). The app names each band by its point's height. Rows written before the change have two bands split at 1,800 m and are still read.
   - Olympus's forest reaches higher (about 2,400–2,500 m, unverified). One treeline for all in v0; per range later if testers find it misleading.
   - **All 43 ranges since 2026-12-30** (the 14 of D-9 plus the 29 drawn on the map; `model` in `ranges.geojson`, set by `tools/ranges/build_ranges.py`). The points are worked out from the summit down (`range_points`):
     - the upper point as above;
     - the low point at 1,600 m where the upper one is at least 250 m above it, otherwise 600 m under the upper one. That gives Kerkini 1,100/1,400/1,700, Menoikio, Ossa and Mainalo 1,200/1,500/1,800, Vrontous 1,050/1,350/1,650, Pangaio, Panachaiko and Parnonas 1,150/1,450/1,750, Mitsikeli 1,000/1,300/1,600, Elikonas and Dirfys 950/1,250/1,550, Pelion 850/1,150/1,450;
     - a middle point at 1,800 m, or else halfway, where it is at least 150 m clear of both (Askio, Koziakas, Kaliakouda 1,750; Agrafa none, like Vermio).
     - These low points sit below the European test heights, more so than 1,600 m, so their bands are low confidence too. The 14 first ranges keep their points.
   - **Station prefix:** the id's first 3 letters, or the range's `prefix` where two would clash (Varnountas VNT, Panachaiko PCH, Parnonas PRN). `points()` stops on a clash.
   - **Run time with 43 ranges** (*estimate*, from the 2026-12-30 log): a range-setup takes about 5–6 min of one worker (up to 11 when it falls back to slope by slope), so 129 range-setups are about 12 worker-hours. On 8 workers that is about 1.5 h, up to about 3 h while the EU queue shares the cores at night, plus about 20 min of forecast run.
   - 4 aspects, 30°. ECMWF, Tirol and ICON-EU, as frozen.
2. **Weather ahead.** Append Open-Meteo Forecast API hours up to tomorrow 15:00 local to each SMET. Mark them as forecast so the signals of tomorrow are known to rest on a forecast.
3. **Runner.** `eu_round.py`'s slope-by-slope runner, with a Greek points file and a "today + tomorrow" end date. Watched for hangs (`run_watched`, as now).
4. **Signals → problems** (A1). This mapping is fixed before the first run and written into the job:
   - M5 or M5r → new snow;
   - M4 → wind slab;
   - A-22, M6 or M1d → persistent weak layers (rules gr-v0; changed in gr-v1, below);
   - M3c → wet snow;
   - gliding snow: none yet.

   A problem's aspects are the slopes it fired on, in any setup. Confidence is "low" when only one setup fires.

   **Rules gr-v1 (author, 2026-12-30: "when does a weak layer stop being a danger?").** Under gr-v0 a weak layer (persistent grain, punstable ≥ 0.77, A-22) counted at any depth, loaded or not, and one setup was enough, so the shallow, faceted early-season snowpack flagged every range. In gr-v1 it counts (signal PWL) only when all hold:
   - its top is 20–94 cm below the surface: a slab on it, within a skier's reach (the app's pit rule, profile.js: 18–94 cm). Down to 150 cm after 50 cm or more of new snow;
   - it was loaded in the last 7 days: 20 cm or more of new snow on the slope, wind loading on the slope (M4's rule) or 3 hours of rain;
   - two setups or more find it on that aspect (the problem keeps only those aspects).

   A weak layer that is there but fails these is **dormant** (PWLd): named in the expected snowpack (yellow mark) and on the range sheet ("dormant weak layer", per band, `dormant` aspects), not raising the level. PWL replaces A-22 and M6 in the headline too; M1d is unchanged. The level table (`gr_level_v0.json`) was built from the European signals under gr-v0 and is kept: its persistent cells now fire less often. `gr_level.py` cannot rebuild it under gr-v1 until the European runs compute PWL. The thresholds are a start, to be judged against the testers' reports (`forecast_checks`).
5. **Writer.** One `forecasts` row per range: `bands` as in migration 0011, `model` naming the frozen setup and the run date. Valid from 06:00 local to the next day's 06:00.
6. **Log.** Every run's signals kept on disk, as D-14 requires ("what Rucksack said each day, with the rules version"). Profiles xz-compressed, as now.
7. **App change** (A1 only): a band may have problems and no level; the map's neutral "can't be ruled out" tint; wording from model-testing.md ("its silence is the informative part").
8. **First week:** run daily, compare with the testers' reports (`forecast_checks`), with the resort reports (D-15) and, roughly, the national Avalanche Safety in Greece notes. Nothing changes in the rules from it (D-26: changes go through a test).

## 3. The level estimate (v0), improved as we go

- **Built from data we already have.** Five European seasons (2021-26) hold, for every region-day:
  - the signals of all three setups (`runs/eu/`);
  - the bulletin's EAWS level.
- **v0 is a lookup table, not a learned model:** for each combination of problems (as mapped in section 2, step 4) and how many setups agree, the level the bulletins gave on those days.
  - **Conservative, as the author asked** (model-testing.md, "false alarms are preferred over misses"): take the upper quartile of the bulletin levels, not the most common one.
  - Silent days get the level the bulletins gave on silent days, by the same rule.
  - The table is readable in code (D-18). Its quantile and its cells sit in the settings file (D-20).
- **Honesty about the score.** All five seasons have been opened, so v0 is built on 2021-25 and only *reported* on 2025-26. That is seen data, not a test. Its real test is the 2026-27 season: EAWS bulletins, the testers' observations and the expert opinions in their reports.
- **Every forecast row names its version** (`model`: setup, rule version). Each later version is fitted, frozen and then scored on new days before it replaces the previous one (D-26). Expected accuracy is low at first. The 55–65 % exact level of D-28 is a target for the rule system, not for v0.
- **Later versions:** the EAWS matrix step (stability, frequency, size) from the rule sessions (D-19), then the expert OK (D-39).

## 4. Running every few hours: store the season, add the forecast

- **Why it works:**
  - SNOWPACK is deterministic: the same input gives identical output, hour by hour (test 8b).
  - Past weather settles: the Historical Forecast API joins the first hours of each model run.
  - So the past part of the season never needs recomputing.
- **The catch:**
  - Resuming a run from its saved state loses snowfall SNOWPACK holds in memory before it forms a new layer (test 8b: a few cm by season's end, 1.4–4 cm in that case).
  - The 3.7.0 state file doesn't store it.
  - Chained restarts add these losses up (test 8: about 30 restarts, differences up to 45 cm).
- **So, two kinds of run:**
  1. **Nightly, the season run:** one continuous run from 1 October to yesterday, minus 24 hours (the newest hours of the Historical Forecast API may still be replaced by later model runs). It writes its state at the end. This run is exact, and it doesn't build on any restart.
     - Its cost is the full season (section 1B). Overnight on the PC that is fine.
  2. **Every 3 hours, the forecast run:** from last night's saved state, the settled hours since then plus the Forecast API's next 36 hours. Only minutes per run.
     - Its restart error affects the forecast hours only. It is thrown away the next night, when the season run renews the state, so it never accumulates.
- **A test to drop the nightly full run** (method fixed before it runs, as test 8b):
  - restart only at an hour with no pending snowfall (after 24 dry hours, or below the rain line);
  - check that the restarted run is *identical* to the continuous one.
  - If it is, each night's run can continue from the previous night's checkpoint instead of starting at 1 October. That makes the whole job a few minutes, and GitHub Actions (B1) becomes practical.

## 5. Before the first run

- **The AWSOME team** ([contacts.md](contacts.md), "To do"): introduce Rucksack before it runs their code every day, and report the two issues found.
- **Open-Meteo:** free for non-commercial use with a credit. A daily run of 14 ranges is a few hundred requests (43 since 2026-12-30: about three times that), far below its limits. The credit is already on the Credits page.
- **The service key** never goes into the repository.
