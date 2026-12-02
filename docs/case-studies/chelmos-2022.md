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

## Rucksack analysis — SNOWPACK, 5 Feb 2022 09:00 UTC (run 2026-12-02)

Season 2021-22 from 1 October, at the Chelmos summit point, N slopes at 2,000 and 2,300 m (`trial/asg_mechanisms.py --season 2021 --mountain chelmos`, `--detail`). **ICON-EU has no data for this season** on Open-Meteo (its archive starts later), so only ECMWF (longwave from shortwave, +1.2 °C) and the Tirol setup ran.

| | ECMWF 2,000 N | ECMWF 2,300 N | Tirol 2,000 N | Tirol 2,300 N |
|---|---|---|---|---|
| Snow depth | 112 cm | 150 cm | 120 cm | 157 cm |
| Slab (new and settling snow, 2–15 days old) | ~30 cm | ~37 cm | ~31 cm | ~40 cm |
| Under it | faceted grains, 14–26 days old, many melt-freeze crusts deeper | same | same | same |
| Persistent weak layer (persistent grain, punstable ≥ 0.77) | depth hoar at 63–73 cm (0.92–0.93) | facets at 37 cm (0.86), depth hoar at 58 cm (0.90) | facets at 40 cm (0.85) and 65 cm (0.81) | facets at 40–42 cm (0.83–0.86) |
| Liquid water in the top 50 cm, 09:00–15:00 | 0 | 0 | 0 | 0 |
| New snow in the last 72 h | 8 cm | 6 cm | 9 cm | 8 cm |
| Wind able to move snow (72 h) | no | no | no | no |

**What it shows:**
- **All four profiles have a persistent weak layer** (A-22 fires): a slab of about 30–40 cm of settling snow on facets, with the most unstable facets at about 37–42 cm. The same structure as Vardousia 2025, on north slopes at the same elevation.
- **No wet snow** on these north slopes through the day, despite the +7 °C in the chronicle: the model doesn't support a wet-snow release here (M3). A warm air mass doesn't wet a shaded north slope much in early February.
- **Not new snow on a fresh crust (M1):** the snow on top is days to weeks old, and no fresh crust sits under it.
- **The chronicle's "icy, frozen" slopes** (seen by the rescuers on 6 Feb) don't match the model's soft surface of settling snow. Either the surface was wind-scoured or refrozen locally, or the model misses it. A point for the model's weak spots.

**So the model's answer is a human-triggered slab on a persistent weak layer of facets, on north slopes at 2,000–2,300 m.** Plausible, but unverified: no pit. One case: it supports A-22, A-23, and doesn't accept them (D-36).

## What we don't know yet

- Exact release elevation and slope angle; avalanche type (slab, wet, loose) and size.
- Time of release.
- Whether the slopes were really icy at the release (the chronicle) or soft over facets (the model).

## How it can be used

- **Warm day (+7 °C) on an icy, frozen snowpack, human-triggered:** a test of the wet-snow signal (M3) and of new snow or a weak layer on an ice crust (M1 / A-26, A-22). The model run will show which, if any, fits.
- **Inside the weather archive** (season 2021-22), so the whole season can be modelled from 1 October.
- **Rescue lessons** (helicopter capability, coordination) are relevant to the app's SOS and safety pillar (trips.md), not to the snow model.
- One case: support, never acceptance (D-36).

## To do

- ~~Run SNOWPACK for Chelmos 2021-22~~ done 2026-12-02 (above).
- Ask the guides who did the recovery what the snow looked like at the crown (slab thickness, sugary grains under it): that would confirm or reject the model's answer.
