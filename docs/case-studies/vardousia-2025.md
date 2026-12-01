# Case study — Vardousia avalanche, 25 Dec 2025

The reference Greek test case (D-27). Facts below are from the technical report, which the Hellenic Federation of Mountaineering and Climbing (EOOA) published and which circulated widely in the news at the time. Rucksack's own analysis is marked as such.

**Source:** *Έκθεση ατυχήματος Βαρδουσίων στις 25/12/2025.* Volunteer team of mountain guides (ΣΕΟΒ) and EOOA instructors: Γ. Κωνσταντάκης, Δ. Δασκαλάκης, Λ. Καραχάλιος, Α. Παναγάκος, Φ. Δημόπουλος, Γ. Αρμογένης, Ν. Λαζανάς, Η. Ροϊδούλιας. Cause analysis (part 2) by Αλέξανδρος Παναγάκος. Published by EOOA: [Η εκτενής αναφορά των εθελοντών της ΕΟΟΑ για το τραγικό συμβάν στα Βαρδούσια](https://www.eooa.gr/portal/?view=article&id=706:%CE%B7-%CE%B5%CE%BA%CF%84%CE%B5%CE%BD%CE%AE%CF%82-%CE%B1%CE%BD%CE%B1%CF%86%CE%BF%CF%81%CE%AC-%CF%84%CF%89%CE%BD-%CE%B5%CE%B8%CE%B5%CE%BB%CE%BF%CE%BD%CF%84%CF%8E%CE%BD-%CF%84%CE%B7%CF%82-eooa-%CE%B3%CE%B9%CE%B1-%CF%84%CE%BF-%CF%84%CF%81%CE%B1%CE%B3%CE%B9%CE%BA%CF%8C-%CF%83%CF%85%CE%BC%CE%B2%CE%AC%CE%BD-%CF%83%CF%84%CE%B1-%CE%B2%CE%B1%CF%81%CE%B4%CE%BF%CF%8D%CF%83%CE%B9%CE%B1&catid=12). The authors were the volunteer search-and-rescue team that arrived after the accident; they were not on the mountain in the days before it, so the report's weather section is their reconstruction, and the snow-pit data are their direct observations (27 Dec). Press coverage: [To Vima, 10 Jan 2026](https://www.tovima.com/society/technical-report-sheds-light-on-deadly-avalanche-in-the-vardousia-mountains). Bibliography ID `VARDOUSIA-2025`.

## The avalanche

- **Location:** the slope before Megas Kampos, on the classic winter ascent from Kopries. A bowl ("amphitheatre") with about 160 m of vertical.
- **Type:** slab avalanche, triggered by the climbing party (4 people), low on the slope.
- **Crown:** about 400 m wide; aspects **E, NE, N**; top at **2,300 m**; depth 60 cm (mainly E aspect) to 20 cm elsewhere.
- **Slope angle:** mostly **27–28°**, mean 27–29°; the upper side parts (N and E) slightly above 30°.
- **Size:** D3 (could bury a car, destroy a wooden house or break a few trees).
- **Debris:** mostly blocks 20–40 cm thick, from 20×20 cm to 100×100 cm, channelled into the gully at the bottom of the bowl: a strip about 130 m long and 25 m wide. **Terrain trap.**
- **Victims:** buried 60–120 cm deep, about mid-debris, within 1.5 m of each other, at **2,220 m**, N 38°41.0645' E 022°08.6867'. Small items on or near them suggest a short ride, triggered low on the slope.
- **Speeds:** probably low (short slope, marginal angle). The ice bed surface helped the slab slide despite the marginal angle.

## Weather before (at about 2,000 m), from the report

| When | Conditions |
|---|---|
| 22–24 Dec | Temperatures around **0 °C** |
| 24 Dec | Snowfall, heavier in the afternoon: **20–30 cm**, heavy and moist given the temperatures, cohesive enough to form a slab |
| 24 Dec, during snowfall | Wind weak to moderate, **7–14 kn**, turning SW → S → SE |
| 25 Dec, before dawn | Snowfall stopped; possibly up to **17 kn W** |
| 25 Dec, morning | Wind dropped to **4 kn S–SW** |
| After the avalanche | Light snowfall, 1–2 cm |

## Snowpack (observed 27 Dec, about 48 h after)

- **Pits:** two on the E side (2,270 and 2,300 m), one on the N side (2,330 m).
- **Wind signs:** weak overall, unusual for Greek mountains; some erosion on the windward side of rocks. The E side had a deeper crown, probably from wind-deposited snow (it is lee to W and SW winds).
- **Slab:** homogeneous, hand hardness **4F**.
- **Weak layers:** in two of the three pits, **two crusts of 1–2 cm** at the base of the slab, each with **faceted grains above and below** (hand hardness **F**).
- **Bed surface:** a thick (**10–20 cm**) layer of **ice** (hand hardness **I**).
- **Stability tests:** E aspect, 2,270 m: **ECTP 11 @ 40 cm↓** (collapse under moderate loading, full propagation). N aspect, 2,300 m: **ECTN** (no result), explained by the roughly 48 h since release and sun exposure.

## The report's analysis

- The **weak layer** (facets around crusts, on an ice bed) was decisive: it let the collapse propagate across the whole bowl. 27–29° is marginal for slab release; the weak layer and the ice bed made it possible.
- **Wind** loaded the E side and contributed, but was of **secondary importance**.
- **Greek context:** crusts and icy bed surfaces are common in Greek mountains. Early winter brings strong temperature swings that create icy layers; temperature changes during snowfall can alternate rain and snow and create crusts. Hard layers favour large temperature gradients (**> 10 °C per metre**) that grow facets.
- Greece has no avalanche bulletin; mountaineers must gather information themselves.

## Rucksack analysis 1 — mechanism, from the literature (2026-11-29)

Hypotheses, tracked in [assumptions.md](../assumptions.md) (A-19):

- `JAMIESON-2006` found that **thin crusts (0.2–1.6 cm) from little rain grew no facets** by the "dry snow on a wet layer" mechanism; the worst facets formed over thick wet layers. Vardousia's crusts were 1–2 cm, so that mechanism is a weaker fit.
- Better candidates: **near-surface faceting** under clear skies on crusts close to the surface (down to about 15 cm) before the 24 Dec snowfall; **faceting below a crust** where vapour condenses under a less permeable layer; several thin crusts close together concentrating the gradient.
- Rule-design consequence: the faceting-window rule must also flag **clear, cold nights over a shallow snowpack with crusts near the surface**, not only "rain followed by dry snow".

## Rucksack analysis 2 — SNOWPACK trial (D-35, run 2026-11-30)

**Setup:** Open-Meteo historical forecasts at the victims' location (38.684 N, 22.145 E), temperature corrected to 2,000 and 2,300 m; SNOWPACK 3.7.0 through the AWSOME tools (`openavy`, adapted to the 3.7.0 release); flat plus N/E/S/W slopes at 30°, each simulated separately (no wind transfer between slopes, A-11); 1 Oct – 27 Dec 2025. Eight variants: ICON-EU or ECMWF IFS × longwave from shortwave clearness (MeteoIO, Omstedt) or from cloud cover (Brutsaert / Unsworth–Monteith) × rain/snow line +1.2 °C or −0.5 °C. Code: `trial/vardousia_trial.py`, `trial/vardousia_report.py`. Profiles read at **25 Dec 09:00 UTC**.

**Result: the accident's structure — a new-snow slab on facets on a crust or ice — appears at 2,300 m in 6 of 8 variants, and in none at 2,000 m** (where the snowpack is shallow and wet; the release zone was 2,140–2,300 m).

Closest variant, **ECMWF + longwave from shortwave + +1.2 °C**, at 2,300 m:

| Slope | Slab | Facets under it | Crusts in the old snow | Report |
|---|---|---|---|---|
| N | 37 cm | 23 cm (facets, depth hoar) | 2, facets between them | crown 20 cm; crusts with facets; ECTN 48 h later |
| E | 37 cm | 21 cm | 3, facets between them | crown up to 60 cm; ECTP 11 |
| flat | 35 cm | 19 cm | 3 | — |
| S | 32 cm | 2 cm | 1 thick | not part of the release |
| W | 36 cm | 1 cm | 6 thin | not part of the release |

ICON-EU with the same settings gave the shape on E (22 cm of facets on a **14 cm melt-freeze crust**, close to the report's 10–20 cm ice bed).

**What the variants showed:**
- Longwave from shortwave clearness produced more faceting than the cloud-cover method, and matched better (A-08).
- The −0.5 °C rain/snow line turned most of the storm into rain at 2,000 m (ICON: 9 cm of snow) and put a crust inside the new snow (ECMWF); +1.2 °C fitted better (A-09).
- ECMWF fitted better than ICON-EU in this case (A-05).

**What doesn't match:**
- **Slab density 85–117 kg/m³**, against "heavy, moist" snow in the report (A-10).
- **Slab thickness 32–37 cm** against 20–30 cm of new snow; some of it may be earlier snow (deposition dates not yet checked).
- **The facet layer is thicker (about 20 cm)** than the report's facets around 1–2 cm crusts; the multi-crust layering appears with ECMWF only.
- **The persistent weak layer is not recognised by AVAPRO** (see the AVAPRO table below).

**AVAPRO (avalanche problems, AWSOME `snowpacktools`, default thresholds), 20–27 Dec:**

| Variant | 2,300 m | 2,000 m |
|---|---|---|
| ECMWF · shortwave LW · +1.2 °C | **new-snow slab, triggerable, on 25 Dec** on N, E, W, flat (continuing 26 Dec); nothing on S | nothing |
| ECMWF · shortwave LW · −0.5 °C | new-snow slab, triggerable: N on 25–26 Dec, E and flat on 26 Dec | nothing |
| ICON-EU · shortwave LW · +1.2 °C | persistent problem on flat only, 26–27 Dec (a day late) | nothing |
| the other 5 variants | nothing | nothing |

- **Right day, elevation and aspects** in the two ECMWF variants: a human-triggerable slab at 2,300 m on N and E on the accident morning.
- **Wrong problem type:** AVAPRO calls it new snow, not persistent, although SNOWPACK's profile has facets on a crust under the slab. From AVAPRO's code (`find_aps.identify_new_nap_or_pap`): on a day with more than 5 cm of new snow it checks only the 5 simulated layers around the old snow surface (about 10 cm) for persistent grains; here a layer of slightly older, decomposing snow lies between the new snow and the facets, so the facets fall outside the window.
- **Most variants flag nothing,** including every cloud-cover longwave variant.
- Run notes: AVAPRO needed pandas < 3 and a one-line fix (`propthrshnap` read as an integer); see `trial/README.md`.

**Swiss layer-instability model (`punstable`, Mayer et al. 2022) with a whole-profile weak-layer search (AWSOME `pwl` logic, candidate rule A-22), 25 Dec 09:00 UTC.** A layer counts as a persistent weak layer if its grain is persistent (SH, DH, FC, FCxr) **and** its instability probability is at least 0.77. Script: `trial/vardousia_punstable.py`.

| Slope | Variants (of 8) with a persistent weak layer | Depth of the uppermost weak layer |
|---|---|---|
| **N, 2,300 m** | **7** (all except ECMWF · cloud LW · −0.5 °C) | 26–43 cm, mostly **34–41 cm** |
| **E, 2,300 m** | 2 (both ECMWF · shortwave LW) | 43 cm |
| W, 2,300 m | 1 | 28 cm |
| flat, 2,300 m | 2 | 26–41 cm |
| **S, 2,300 m** | **0** | — |
| any slope, 2,000 m | 2 of 40 (N only) | 34–37 cm |

- **The weak layer sits at about 37–43 cm on N and E**, the top of the facet layer directly under the slab. The report's positive stability test fractured at **40 cm** (ECTP 11 @ 40 cm↓, E aspect, 2,270 m), and its crown was 20–60 cm deep. That's a close match, from weather data alone.
- **Aspects:** most often N, then E; never S. The release faced E, NE and N.
- **Caveat:** the model also gives new snow a high instability probability (0.7–0.86) on every slope, including S. Only the persistent-grain condition separates the weak layer from the fresh slab, which is why both conditions are required.
- **Compared with AVAPRO,** which classified the same situation as new snow: the whole-profile search finds the persistent layer AVAPRO's surface-only window missed (A-15, A-22).

## Rucksack analysis 3 — Tirol setup and 38° slopes (D-37 step 2, run 2026-12-01)

Two more variants on the same ECMWF data, points and dates. Script: `trial/vardousia_tirol.py`.
- **Tirol:** AWSOME's operational Tirol settings (profsnow `nwp-pre`, as `recipes/tirol26.yaml` uses them), with longwave generated inside SNOWPACK from cloud cover, and slopes at 38°. Adapted to SNOWPACK 3.7.0. Two pieces are inferred because the module that sets them isn't public: the cloud-cover conversion and the choice of longwave generator.
- **Best at 38°:** the best existing variant (ECMWF, longwave from shortwave, +1.2 °C) with only the slope changed from 30° to 38°.

Profiles at 2,300 m, 25 Dec 09:00 UTC:

| Slope | Best (30°) | Best at 38° | Tirol (38°) |
|---|---|---|---|
| N | slab 37 cm on 23 cm facets, 2 crusts | slab 38 cm on 25 cm, 2 crusts | slab 37 cm on 24 cm, **2 crusts** |
| E | slab 37 cm on 21 cm, 3 crusts | slab 38 cm on 23 cm, 2 crusts | slab 37 cm on 24 cm, **2 crusts** |
| W | 1 cm of facets, 6 thin crusts | 2 cm, 5 crusts | 23 cm, 2 crusts |
| S | 2 cm of facets on a 9 cm crust | 3 cm on a 6 cm crust | 1 cm on a **21 cm** crust |

Whole-profile weak-layer search (`punstable` ≥ 0.77 on persistent grains), uppermost weak layer:

| Slope | Best (30°) | Best at 38° | Tirol (38°) |
|---|---|---|---|
| N, 2,300 m | 38 cm | 41 cm | **37 cm** |
| E, 2,300 m | 43 cm | 45 cm | **39 cm** |
| flat, 2,300 m | none | none | 36 cm |
| W, 2,300 m | none | none | 77 cm (base only) |
| S, 2,300 m | none | none | none |
| 2,000 m | N 37 cm | N 38 cm | N 42 cm, E 42 cm, flat 38 cm |

AVAPRO, 20–27 Dec: the best variant flags a new-snow slab on 25 Dec on N, E, W and flat (as before). At 38° that drops to N and flat on 25 Dec, and E and W on 26 Dec. Tirol flags only N on 25 Dec, and a persistent problem on flat on 27 Dec.

**What it shows:**
- **The Tirol setup reproduces the accident:** a slab on facets between crusts on N and E at 2,300 m, with exactly two crusts as in two of the three pits, and a weak layer at 37–39 cm against the ECT fracture at 40 cm. It passes, and joins the M1 test.
- **The slope angle barely matters here:** 38° instead of 30° changes the weak-layer depth by 2–3 cm and nothing else of note (A-13). So the Tirol differences come from the rest of its setup.
- **Cloud cover isn't the problem in itself:** our earlier cloud-cover variants faceted too little, but the Tirol variant also uses cloud cover, through MeteoIO's generator, and matches (A-08). The Tirol setup changes other settings too (15-minute step, Holtslag stability), so this doesn't isolate the longwave method.
- **Where Tirol differs:** it flags more weak layers, including N and E at 2,000 m and flat at 2,300 m, where nothing was observed (the release zone was 2,140–2,300 m). It also puts a crust inside the new snow at 2,000 m. Whether these are hits or false alarms needs more cases.
- **AVAPRO flags less with Tirol.** That doesn't change A-15: AVAPRO's surface-only window is the weak point either way.
- **Unchanged:** slab density is still 90–99 kg/m³ against "heavy, moist" snow in the report (A-10).

**Verdict:** provisional pass (D-35) for the snowpack simulation; **partial** for AVAPRO's problem assignment (A-15); **promising** for the whole-profile search with `punstable` (A-22, A-23), still one case. One case is not proof: these results move A-05, A-07–A-10 to `testing`, none to `accepted`.

**Next checks:** deposition dates and new-snow density for 24 Dec; a candidate rule that searches the whole profile under the slab for facets on crusts (A-22); repeat on Chelmos 2022 and on bulletin days in comparison regions.

## No follow-up with the authors

The report already contains the full snow-pit data, and its authors were the rescue team, not witnesses to the preceding days, so there's nothing further to ask them (decided 2026-11-30). When the crusts formed has to come from the weather archive and from other observers who were in the area in Nov–Dec 2025, if any are found.
