# Rucksack

An app for mountaineers, Greece first, built on three pillars on one map:

- **Gear** — your closet, packing lists, and honest reviews from real use, with the real weather attached automatically.
- **Planning and trips** — conditions for your place and date, gear lists and pack weight, logistics, avalanche terrain on your route, check-in and SOS.
- **Conditions** — a snow-safety hazard screen for the major Greek ranges, built from weather models, a physical snowpack model and openly reasoned rules.

**Live site:** https://trifonasb.github.io/Rucksack/

> **Experimental, weather-model based. Not an avalanche bulletin. No field observations yet. You are responsible for your own decisions in the mountains.**

**Status (10 Dec 2026):**
- **Done:** the design, and bibliography tiers 1–2.
- **Live:** the observations app ([site](https://trifonasb.github.io/Rucksack/)), for filing field reports and snow profiles on the map.
- **Snow model:** SNOWPACK is it. It passed a first trial on the fatal Vardousia avalanche of 25 Dec 2025, provisionally.
- **In testing:** the modelling chain runs as test scripts. It is being checked against Greek bulletin days, and candidate rules are collected for an expert sign-off ([how we test](docs/model-testing.md)).
- **Not built yet:** the rest of the app (gear, planning and the conditions screen), and the scheduled modelling pipeline.

Every modelling choice is still an assumption under test ([assumptions register](docs/assumptions.md)).

---

## How the Conditions pillar works

Greece has no avalanche bulletin and almost no snow measurements in the mountains. Rucksack tries to estimate the avalanche situation the way a forecaster would, using only weather-model data, and to show every step of its reasoning.

```mermaid
flowchart LR
    A["Weather models<br/>ICON-EU · ECMWF IFS<br/>(via Open-Meteo)"] --> B["Point series per<br/>mountain, elevation band<br/>and aspect"]
    B --> C["SNOWPACK<br/>simulated snow layers"]
    C --> D["Avalanche problems<br/>(AVAPRO + Rucksack rules)"]
    D --> E["Stability · frequency · size"]
    E --> F["EAWS Matrix<br/>danger level 1–5"]
    F --> G["Overview, briefing,<br/>with the reasons"]
```

### 1. Where the weather comes from

- **Weather models, not stations.** Greek mountains have very few weather stations above treeline, so the input is numerical weather prediction:
  - **ICON-EU** (German weather service, about 7 km grid);
  - **ECMWF IFS** (European Centre, about 9 km);
  - GFS (US, about 13 km) as a third opinion where useful.
- **Through Open-Meteo**, a free API (non-commercial, CC BY 4.0) that serves all of them in one format:
  - **the past:** the *Historical Forecast API* stitches together the first hours of every model run since about 2021. Rucksack uses it as "what the weather was", so the snowpack can be rebuilt for the whole season;
  - **the days ahead:** the *Forecast API*.
- **Hourly variables used:** air temperature and humidity at 2 m, wind speed and direction at 10 m, precipitation, incoming solar (shortwave) radiation, cloud cover, ground temperature.
- **Where.** 14 Greek ranges (Olympus, Kaimaktsalan, Vermio, Falakro, Smolikas, Tymfi, Vasilitsa, Tzoumerka, Vardousia, Giona, Parnassos, Chelmos, Taygetos, Lefka Ori), each at 2–3 elevation bands.

### 2. How the weather is prepared

- **Elevation correction.** Model grids smooth the mountains: a 7–9 km cell is far lower than the summit. Open-Meteo corrects temperature to the elevation we ask for, using a 90 m terrain model. Snowfall and wind are **not** corrected, so summit totals are probably understated (assumptions A-02, A-04).
- **Aspects.** Each band is simulated as virtual slopes of 30° (38° in the Tirol setup), one per aspect: N, E, S and W, or all 8 in the bulletin tests. Sunshine and melt depend strongly on aspect. Each slope runs on its own, so wind doesn't yet move snow from one slope to another (A-11).
- **Missing longwave radiation.** Open-Meteo doesn't provide downward longwave (heat radiated by the sky). Longwave controls how cold the snow surface gets at night, and so crusts and weak layers. Two methods are on the shortlist (A-08, A-24):
  - estimate it from how much sunshine gets through compared with a clear sky (MeteoIO's Omstedt method);
  - generate it inside SNOWPACK from cloud cover, as the Tyrol service does.
- **Rain or snow.** Precipitation above +1.2 °C counts as rain, below as snow; −0.5 °C is the tested alternative (A-09). Rain on snow is what makes many Greek crusts.
- **Format.** Everything is written as SMET files, the input format of the snow model, using tools from the Tyrol avalanche warning service (AWSOME `openavy`).

### 3. How the snowpack is simulated

- **SNOWPACK** (WSL Institute for Snow and Avalanche Research SLF, Switzerland) is the physical snowpack model the Swiss avalanche service uses.
- It builds the snow cover **layer by layer through the whole season**, from bare ground on 1 October:
  - **every snowfall** becomes a new layer with its own density;
  - **each layer changes** with temperature, sun and wind: it settles, melts, refreezes into **crusts**, or turns into weak sugary **facets** when strong temperature gradients run through it;
  - **surface hoar** forms on clear, calm nights and can be buried.
- **Output:** for every hour, a full simulated snow profile (layer thickness, density, grain type, hardness, temperature, wetness), the same things a mountaineer records in a snow pit.

### 4. How results are interpreted

1. **Avalanche problems.** The simulated profiles are searched for weak layers under a slab, and each situation is classified as one of the European avalanche problems:
   - **new snow:** a fresh slab;
   - **wind slab:** snow moved by the wind;
   - **persistent weak layers:** buried facets, surface hoar or crusts that stay reactive for weeks;
   - **wet snow;**
   - **gliding snow.**

   - **AVAPRO** (AWSOME `snowpacktools`, after Reuter et al. 2022) gives a first pass.
   - **The Swiss layer-instability model** (`punstable`, Mayer et al. 2022) searches the whole profile for buried weak layers, which AVAPRO can miss.
   - **Rucksack's own candidate rules** come from the literature and from Greek practitioners' bulletins. Each is tested on Greek days, and experts give the final OK on the full list.
2. **Stability, frequency, size.** For each problem the rules estimate the three inputs European avalanche services use: how easily it releases (stability), how widespread the weak spots are (frequency), and how big an avalanche could be (size).
3. **Danger level.** Those three inputs are read off the **EAWS Matrix (2025)**, the official European table, to give a danger level from 1 (Low) to 5 (Very high). The highest level across problems is the result for that mountain, band and aspect.
4. **Explanation.** Every result shows the problem, where (elevations, aspects) and the reasoning: which layer, which weather caused it, which rule applied, and which assumptions that rule rests on. Results resting on an unaccepted assumption are marked "unvalidated".
5. **Uncertainty.** ICON-EU and ECMWF are run side by side. When they disagree, both are shown: model disagreement is itself a warning sign.

### 5. How we know whether it works

- **Greek accident cases**, rebuilt from the weather archive. First case: [Vardousia, 25 Dec 2025](docs/case-studies/vardousia-2025.md).
  - At 2,300 m, SNOWPACK reproduced the structure that released, a new-snow slab on facets on a crust, in 6 of 8 test variants.
  - The weak-layer search put the weak layer at 37–43 cm, where the field stability test fractured at 40 cm.
  - It also showed what's still wrong: the new snow came out too light.
- **Greek bulletins:** the 2024–2026 posts of Avalanche Safety in Greece (a team of certified guides), used as labels for problems, aspects and elevations.
- **The full test log:** [how we test and tune the model](docs/model-testing.md).
- **Expert bulletins from similar mountains** (Apennines, Pyrenees, Slovenia, Romania), from the European bulletin archive since 2021: the same pipeline is run there and compared day by day, aiming first at **not missing dangerous days**.
- **Greek field observations,** planned through an observations app (in design).
- **The assumptions register.** Nothing becomes part of the rule system until the assumption behind it has passed its test. One case is never enough.
- **Realistic expectations.** Research systems with dense station networks match expert danger levels about 70–78% of the time. A weather-model-only system should expect less, and will be weakest on buried weak layers. The app will say so.

### Built on

| Work | By | Licence |
|---|---|---|
| SNOWPACK, MeteoIO | WSL Institute for Snow and Avalanche Research SLF | LGPL-3.0 |
| AWSOME tools: `opensmeteo`, `openavy`, `snowpacktools` (AVAPRO), `punstable`, `pwl`, Tirol settings (`recipes`, `profsnow`) | Tyrol avalanche warning service and contributors | AGPL-3.0 |
| Weather data | Open-Meteo.com (ICON-EU: DWD; ECMWF IFS: ECMWF) | CC BY 4.0 |
| EAWS danger scale, avalanche problems, Matrix | European Avalanche Warning Services | public standards |

Sources for every number: [bibliography](docs/bibliography.md).

---

## Documents

- [Product overview](docs/product.md)
- [Conditions pillar](docs/conditions.md) — all design decisions for the snow-safety screen
- [Gear pillar](docs/gear.md)
- [Planning and trips pillar](docs/trips.md)
- [Bibliography](docs/bibliography.md) · [papers to obtain](docs/papers-to-obtain.md)
- [Assumptions register](docs/assumptions.md) — what the model assumes, and how each assumption is being tested
- [Model testing](docs/model-testing.md) — how the model is tested and tuned, benchmarks, test log
- [Avalanche Safety in Greece bulletins](docs/sources/avalanche-safety-greece.md) — Greek test labels and candidate mechanisms
- [Case study: Vardousia, 25 Dec 2025](docs/case-studies/vardousia-2025.md)
- [Backlog](docs/backlog.md)
- [Contacts and requests](docs/contacts.md)

## Licence

Code: AGPL-3.0 ([LICENSE](LICENSE)). Documents: CC BY 4.0. Details and credits: [NOTICE.md](NOTICE.md). Copyright (C) 2026 the Rucksack contributors.
