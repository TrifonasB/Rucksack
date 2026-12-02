# Case study — Chelmos avalanche, 5 February 2022

Greek test case (D-27). **Fatal avalanche, confirmed** by a mountain guides' accident chronicle; no snow-pit data.

**Source:** Χ. Μπελογιάννης (ed.), «Χρονικό ατυχήματος στο Χελμό, 5–6/2/2022», Σύνδεσμος Ελλήνων Ορειβατών Οδηγών (ΣΕΟΒ / HMGA), [hmga.gr](https://hmga.gr/chroniko-atychimatos-sto-chelmo-5-6-2-2022/). Supplied by the author on 2026-12-02. The chronicle rests on participants' oral accounts, cross-checked; its conclusions are the editor's. Publication date not stated on the page. Facts below are paraphrased; the people involved are not named here.

## What we know

| | | Note |
|---|---|---|
| Date | **5 February 2022**; the party set out from the Kalavryta ski centre at 07:30 and was reported missing around 17:00 | Time of the avalanche not stated |
| Place | Chelmos, from the top of the Styga lift towards the Mavrolimni area, on a direct line near the frozen falls of the **Styx waters** (Ύδατα Στυγός); the avalanche ran into the gorge below | No elevation, aspect or coordinates given |
| What happened | An avalanche that, by on-site findings and guides' later assessment, the **three climbers triggered themselves** on their descent; carried over a drop of more than 100 m into the gorge. **All three died** (forensic reports: fall injuries) | Experienced ice and rock climbers, out to check ice-climbing conditions |
| Avalanche | "Large"; deposit at the bottom of the gorge; an earlier avalanche site also mentioned on the approach from below | Type, size class, crown depth and width, aspect, slope angle not stated |
| Conditions | "Generally warm (+7 °C)", poor visibility; slopes icy, a "very frozen" steep section that needed crampons and an ice axe | No new snow, wind or temperature history given; no pits, tests or bulletin |
| Recovery | 6 Feb: guides found the debris from above around 10:00; a guides' team reached it from below and recovered all three by 15:00 | The chronicle's lessons are mostly about mountain rescue (helicopters, coordination) |

## Location (added 2026-12-02)

The author placed the accident at **37.97881 N, 22.20196 E, about 2,069 m** (approximate). The terrain model there (Copernicus GLO-30, `tools/terrain_at.py`):

| Around the point | Slope | Aspect | Elevation |
|---|---|---|---|
| The point itself | 3° (a bench or edge) | – | 2,084 m |
| Within 100 m | mean 23°, max 51° | **N** (5°) | 2,025–2,106 m |
| Within 200 m | mean 29°, max 59° | **N–NNE** (13°) | 1,996–2,234 m |

So the release was most likely on **north-facing slopes of about 30–50°, at roughly 2,050–2,200 m**, above the cliffs into the Styx gorge. Model slopes from a 30 m grid smooth the steepest parts.

## What we don't know yet

- Exact release elevation and slope angle; avalanche type (slab, wet, loose) and size.
- Weather before the day: new snow, wind, warming. The model can supply this.
- Time of release.

## How it can be used

- **Warm day (+7 °C) on an icy, frozen snowpack, human-triggered:** a test of the wet-snow signal (M3) and of new snow or a weak layer on an ice crust (M1 / A-26, A-22). The model run will show which, if any, fits.
- **Inside the weather archive** (season 2021-22), so the whole season can be modelled from 1 October.
- **Rescue lessons** (helicopter capability, coordination) are relevant to the app's SOS and safety pillar (trips.md), not to the snow model.
- One case: support, never acceptance (D-36).

## To do

- Run SNOWPACK for Chelmos, season 2021-22, with the shortlist setups; read the N slopes at 2,000 and 2,300 m on 5 Feb 2022 (started 2026-12-02 via `trial/asg_mechanisms.py --season 2021 --mountain chelmos`).
