# Rucksack — bibliography

The sources behind the Conditions pillar's rules ([conditions.md](conditions.md), D-19). Rules cite entries by ID, e.g. `[STATHAM-2018]`.

## How this file works

Agreed 2026-11-28 (B1–B7):

- **B1 — Entry format.** ID · citation · link · access · what it claims · the numbers we'd use (with page or section) · where it applies and how well it transfers to Greece · status (*proposed / accepted / rejected*, with a reason).
- **B2 — Open by default.** Closed works (🔒) are allowed when nothing open covers the same ground. Every number taken from one is quoted with its page.
- **B3 — Tiers, built in order:**
  1. Standards and frameworks.
  2. Snowpack and weather basics.
  3. One set per mechanism, in rule-session order: new snow → wind slab → wet snow → persistent weak layers → gliding snow → hazards other than avalanches.
  4. Testing and data-sparse regions.
- **B4 — Review process.** Each tier starts as a table of candidates. The author answers per row; accepted entries get the full write-up.
- **B5 — Greek sources** are actively sought (club and federation manuals, school notes, theses, accident reports).
- **B6 — Gentle slopes.** Vardousia slid on 27–29°, so steep-slope marking also flags 27–30° when a persistent weak layer or wet-snow problem is active (see [trips.md](trips.md), T-05).
- **B7 — Accident reports.** Recorded as private case studies until their authors allow public citation.

🔓 open access · 🔒 paywalled · ⚠ detail still to verify on a full read.

---

## Tier 1 — standards and frameworks

Status of this tier: accepted 2026-11-28.

### The key finding of this tier

The EAWS workflow for setting a danger level is the algorithm Rucksack follows:

1. For each avalanche problem, find where (aspects, elevations) and when it applies.
2. Estimate **snowpack stability**, **frequency** and **avalanche size**.
3. Read the level from the **EAWS Matrix**.
4. The region's level is the highest level across its problems.

Rucksack's rules therefore estimate stability, frequency and size for each problem from weather-model data and the simple snow model, then apply the official matrix. They do not jump from weather straight to a danger level. Bulletins in CAAML v6 encode the same three inputs, so our output and the test labels speak the same language. The hard part is stability, which forecasters normally get from field tests and we must infer; that is what tiers 2–3 have to support.

### EAWS-DS — European Avalanche Danger Scale

- **Citation:** European Avalanche Warning Services (EAWS). *European Avalanche Danger Scale (2018/19).* Updated before the 2018–19 season on decisions of the 2017 General Assembly (EAWS News, August 2018). The 2018/19 change only renamed the avalanche sizes; "the definition of the danger levels doesn't change at all". The 2025 matrix documents refer to it as the current scale.
- **Link:** https://www.avalanches.org/standards/avalanche-danger-scale/ · PDF https://www.avalanches.org/wp-content/uploads/2019/05/European_Avalanche_Danger_Scale-EAWS.pdf
- **Access:** 🔓 free to read; no licence stated.
- **Claims:** Five levels, 1 Low to 5 Very high. Each is described by how easily avalanches are triggered (high or low additional load), how widespread the trigger points are, and the size and number of natural avalanches.
- **Numbers we'd use:**
  - Typical share of a winter at each level: about 20% at level 1, 50% at level 2, 30% at level 3, a few days at level 4. Used as a sanity check on how often Rucksack issues each level over a season.
  - Slope classes (scale footnotes): moderately steep "<~30°"; steep "> about 30 degrees"; very steep, extreme terrain "more than about 40 degrees".
  - Low additional load: "individual skier / snowboarder, riding softly, not falling; snowshoer; group with good spacing (minimum 10m)". High additional load: "two or more skiers / snowboarders etc. without good spacing…; snowmachine; explosives".
- **Applies to Greece:** The definitions are universal. The typical shares are Alpine; Greek shares may differ.
- **Status:** accepted.

### EAWS-AP — Typical avalanche problems

- **Citation:** EAWS. *Avalanche problems.* (PDFs dated 2022.)
- **Link:** https://www.avalanches.org/standards/avalanche-problems/
- **Access:** 🔓 free; no licence stated.
- **Claims:** Five core problems: new snow, wind slab, persistent weak layers, wet snow, gliding snow. Two optional ones: cornices, and "no distinct avalanche problem". Each comes with its release type, timing, typical locations and recognition cues.
- **Numbers we'd use:**
  - New-snow problem lasts up to a few days after snowfall.
  - Persistent weak layers last weeks to months.
  - Wind slabs sit on leeward slopes, mostly above treeline.
  - Persistent weak layers favour shaded, sheltered slopes.
- **Applies to Greece:** Directly; these are Rucksack's output categories.
- **Status:** accepted.

### EAWS-MX25 — EAWS Matrix (2025)

- **Citation:** EAWS. *EAWS Matrix*, adopted June 2025 at the General Assembly in Seggau; replaces the 2022 Davos version. Plus *EAWS matrix definitions* (Aug 2025).
- **Link:** https://www.avalanches.org/wp-content/uploads/2025/06/EAWS-Matrix-2025-EN-EAWS.pdf · definitions https://www.avalanches.org/wp-content/uploads/2025/08/EAWS_matrix_definitions_EN.pdf
- **Access:** 🔓 free.
- **Claims:**
  - Danger level comes from three inputs: stability (very poor, poor, fair, good), frequency (none or nearly none, a few, some, many) and avalanche size (1–5).
  - The matrix has three panels (very poor, poor, fair). In each, rows are frequency and columns are size; each cell gives a main level, sometimes with a bracketed second one.
  - If the lowest stability is good, the level is 1.
  - The 2025 revision removed the colour from 6 rarely used cells and the bracketed second level from 4 cells.
- **Numbers we'd use:** The full cell table and the usage rules, transcribed below in [The EAWS Matrix 2025, transcribed](#the-eaws-matrix-2025-transcribed). They are encoded as data in the rules engine.
- **Applies to Greece:** Directly, as the final step of every assessment. Note (definitions p. 9): the matrix is "most suitable to assess dry-snow avalanche problems (new snow, wind slab, persistent weak layer)"; for wet-snow and gliding-snow problems with very poor stability, forecasters tended to assign a lower level.
- **Status:** accepted.

### MULLER-2025 — The EAWS Matrix, Part A

- **Citation:** Müller K., Techel F., Mitterer C. (2025). The EAWS matrix, a decision support tool to determine the regional avalanche danger level (Part A): conceptual development. *Natural Hazards and Earth System Sciences* 25, 4503–4525. doi:10.5194/nhess-25-4503-2025
- **Access:** 🔓 CC BY 4.0.
- **Claims:** Why the matrix is built as it is, and the definitions of its classes. Built from a survey: 76 responses from 12 countries, 45 cells; 27 of 45 cells had a second level; on average one level was supported by 67% of votes. Fig. 3b is the current matrix (after operational testing, Sect. 5).
- **Numbers we'd use:** The class definitions behind each input. Note a discrepancy: the paper (Sect. 6) says cells are left uncoloured if fewer than **80%** of respondents gave an estimate; the EAWS definitions document says **70%**, citing the 2024 preprint. It doesn't change any cell value.
- **Applies to Greece:** Directly.
- **Status:** accepted.

### TECHEL-2026 — The EAWS Matrix, Part B

- **Citation:** Techel F., Müller K., Marquardt C., Mitterer C. (2026). The EAWS matrix … (Part B): operational testing and use. *NHESS* 26, 1161–1181. doi:10.5194/nhess-26-1161-2026
- **Access:** 🔓 CC BY 4.0.
- **Claims:** Forecasters "predominantly assigned a consistent single danger level to most Matrix input factor combinations"; bracketed cells "function as transition zones"; "pronounced inconsistencies emerged in the classification of snowpack stability". A formal validation is not possible.
- **Numbers we'd use:**
  - Disagreement with the matrix level: median 4% for dry-snow problems, 7% for wet and gliding snow.
  - Transition cells in practice: poor–some–size 2 gave level 2 in 31% and level 3 in 13% of cases; very poor–some–size 3 gave 3 in 12% and 4 in 7%.
  - **Error propagation:** a one-class difference in one input, in half of cases, gives a different matrix level in about **21%** of cases. This is the main argument for showing the inputs (stability, frequency, size) next to every level Rucksack issues.
  - ⚠ Only about the first 100,000 of 130,000 characters of the HTML were read.
- **Applies to Greece:** Directly.
- **Status:** accepted.

### EAWS-WF — Workflow to determine the danger level

- **Citation:** EAWS. *Workflow to determine the avalanche danger level.*
- **Link:** https://www.avalanches.org/standards/workflow-to-determine-the-avalanche-danger-level/
- **Access:** 🔓 free.
- **Claims:** For each problem, determine aspects, elevations and times; take the lowest stability, its frequency and the largest likely size; read the level from the matrix. The region's level is the highest across problems.
- **Numbers we'd use:** None. This is the algorithm itself (see "The key finding of this tier").
- **Applies to Greece:** Directly.
- **Status:** accepted.

### EAWS-SZ — Avalanche size

- **Citation:** EAWS. *Avalanche size.*
- **Link:** https://www.avalanches.org/standards/avalanche-size/
- **Access:** 🔓 free.
- **Claims:** Five sizes, defined by length, volume, runout and destructive potential. The page has no date.
- **Numbers we'd use:**

  | Size | Name | Potential damage | Runout | Length | Volume |
  |---|---|---|---|---|---|
  | 1 | Small (sluff) | Unlikely to bury a person, except in runout zones with terrain traps; in extremely steep terrain the danger of a fall prevails | Stops within steep slopes | 10–30 m | 100 m³ |
  | 2 | Medium | May bury, injure or kill a person; the typical skier-triggered avalanche | May reach the end of the relevant steep slope | 50–200 m | 1,000 m³ |
  | 3 | Large | May bury and destroy cars, damage trucks, destroy small buildings, break a few trees; very high probability of severe consequences for people caught | May cross flat terrain (well below 30°) for less than 50 m | several 100 m | 10,000 m³ |
  | 4 | Very large | May bury and destroy trucks and trains, fairly large buildings, small areas of forest; may occur at level 3, typical at 4 and 5 | Crosses flat terrain for more than 50 m; may reach the valley floor | 1–2 km | 100,000 m³ |
  | 5 | Extremely large | May devastate the landscape; typical of level 5 | Reaches the valley floor; largest known avalanche | > 2 km | > 100,000 m³ |
- **Applies to Greece:** Directly. Greek slopes are often short, which caps the possible size; terrain traps raise the consequences regardless of size (see Vardousia).
- **Status:** accepted.

### EAWS-SF — Snowpack stability and frequency

- **Citation:** EAWS. *Snowpack stability and frequency.*
- **Link:** https://www.avalanches.org/standards/snowpack-stability-frequency/
- **Access:** 🔓 free.
- **Claims:** Defines the stability classes and the frequency classes (full definitions in [The EAWS Matrix 2025, transcribed](#the-eaws-matrix-2025-transcribed)).
- **Numbers we'd use:** The web page gives **no numeric thresholds for frequency**. The matrix definitions document (Appendix B) gives indicative ones from research, listed with the matrix below. Rucksack still has to set and justify its own weather-based proxies in tier 3.
- **Applies to Greece:** Directly.
- **Status:** accepted.

### EAWS-GL — Glossary

- **Citation:** EAWS. *Glossary.*
- **Link:** https://www.avalanches.org/glossary/
- **Access:** 🔓 free; multilingual.
- **Claims:** 100+ standard terms.
- **Numbers we'd use:**
  - "Low additional load" = a single skier, or a group spaced at least 10 m apart.
  - "High additional load" = people closer than 10 m apart, a snowmobile, explosives, or a single person on foot.
- **Applies to Greece:** Directly. Note that a single person on foot counts as a high additional load, which is relevant to Greek winter hikers (Vardousia was a walking party).
- **Status:** accepted.

### EAWS-SCALE — Setting the spatial and temporal scale

- **Citation:** EAWS. *Setting the spatial and temporal scale.*
- **Link:** https://www.avalanches.org/standards/setting-the-spatial-and-temporal-scale/
- **Access:** 🔓 free.
- **Claims:** Defines the spatial units, with **no numeric sizes and no validity period**:
  - *Forecasting domain:* the service's area of responsibility, generally static.
  - *Micro-region:* the smallest geographically defined area used for assessment; static; may follow administrative, climatological, hydrological, meteorological or orographic boundaries.
  - *Reference unit:* the smallest spatial-temporal entity a level can be assessed for, split by elevation and/or aspect within a micro-region; must still contain a variety of avalanche terrain; must be consistent within a service.
  - *Warning region:* micro-regions aggregated for a day because they share level, aspects and elevations; between a micro-region and the forecasting domain in size.
  - Resolution depends on data and varies between services. The figure's example uses eight aspect sectors and a morning/afternoon split; its elevation step is 100 m in the PDF and 200 m on the web page.
- **Numbers we'd use:** None given. For context, Schweizer et al. 2021 describe forecasts as "for areas typically larger than 100 km²" (a description, not an EAWS rule).
- **Applies to Greece:** Directly. Rucksack's design maps onto it: each mountain is a **micro-region**, each elevation band × aspect a **reference unit**, and the season overview can aggregate mountains into **warning regions**. The frequency class must be judged over a warning region at least as large as the reference unit (definitions, Remark 2).
- **Status:** accepted.

### EAWS-PYR — Information pyramid

- **Citation:** EAWS. *Information pyramid* (figure dated 2022).
- **Link:** https://www.avalanches.org/standards/information-pyramid/
- **Access:** 🔓 free.
- **Claims:** A bulletin's contents in order of importance: danger level; core zone (aspects and elevations); avalanche problems; danger description; snowpack and weather; then weather-station data.
- **Numbers we'd use:** None. It is the template for the order of Rucksack's briefings (D-04).
- **Applies to Greece:** Directly.
- **Status:** accepted.

### STATHAM-2018 — A conceptual model of avalanche hazard

- **Citation:** Statham G., Haegeli P., Greene E., Birkeland K., Israelson C., Tremper B., Stethem C., McMahon B., White B., Kelly J. (2018). A conceptual model of avalanche hazard. *Natural Hazards* 90(2), 663–691. doi:10.1007/s11069-017-3070-5
- **Access:** 🔓 Springer open access.
- **Claims:** Breaks hazard into avalanche problem type, location in the terrain, likelihood and destructive size. It is the basis of the problem-driven EAWS workflow.
- **Numbers we'd use:** The likelihood and size scales, and the problem-by-problem structure. ⚠ Sections to cite on full read.
- **Applies to Greece:** Directly.
- **Status:** accepted.

### FIERZ-2009 — International Classification for Seasonal Snow on the Ground

- **Citation:** Fierz C., Armstrong R.L., Durand Y., Etchevers P., Greene E., McClung D.M., Nishimura K., Satyawali P.K., Sokratov S.A. (2009). *The International Classification for Seasonal Snow on the Ground.* IHP-VII Technical Documents in Hydrology No 83, IACS Contribution No 1, UNESCO-IHP, Paris, 90 pp. (Author list as cited in Schweizer et al. 2021.)
- **Link:** https://cryosphericsciences.org/publications/snow-classification/ · https://unesdoc.unesco.org/ark:/48223/pf0000186462
- **Access:** 🔓 free; no licence stated.
- **Claims:** The standard classes for grain shape (e.g. faceted grains, depth hoar, surface hoar, melt forms), hardness, density, wetness and liquid water content.
- **Numbers we'd use:** Class names and codes for the simple snow model's layers and for field reports in version 2. Hand-hardness classes (F, 4F, 1F, P, K, I) as used in the Vardousia report.
- **Applies to Greece:** Directly.
- **Status:** accepted.

### TECHEL-2020 — Stability, frequency and size vs. danger level

- **Citation:** Techel F., Müller K., Schweizer J. (2020). On the importance of snowpack stability, the frequency distribution of snowpack stability, and avalanche size in assessing the avalanche danger level. *The Cryosphere* 14, 3503–3521. doi:10.5194/tc-14-3503-2020
- **Access:** 🔓 CC BY 4.0.
- **Claims:** The data behind the matrix (9,310 stability tests, 39,017 avalanches). The frequency of the weakest points rises with danger level; size separates the levels mainly at 3 and above.
- **Numbers we'd use:**
  - Frequency classes as the share of very poor Rutschblock tests (Table 2): none 0%; a few > 0–4%; several > 4–20%; many > 20%.
  - Share of very poor Rutschblock tests by level: 2%, 5%, 17%, 38% (levels 1–4, Fig. 3a).
  - Most frequent combinations (Sect. 4.3): level 1 — frequency none (53%), size 2 (48%); level 2 — a few (37%), size 2 (50%); level 3 — several (75%), sizes 2–3 (79%); level 4 — many (86%), size 3 (43%).
  - Its data-driven look-up table (Fig. 6) is the predecessor of the EAWS Matrix; the current matrix supersedes it for Rucksack.
- **Applies to Greece:** The method transfers; the data are Swiss.
- **Status:** accepted.

### SCHWEIZER-2020 — Avalanche occurrence vs. danger level

- **Citation:** Schweizer J., Mitterer C., Techel F., Stoffel A., Reuter B. (2020). On the relation between avalanche occurrence and avalanche danger level. *The Cryosphere* 14, 737–750. doi:10.5194/tc-14-737-2020
- **Access:** 🔓 CC BY 4.0.
- **Claims:** The number of avalanches per day rises strongly with danger level. Data: Davos region (about 300 km²), 13,745 avalanches over 3,533 days.
- **Numbers we'd use** (levels 1 → 5):

  | Measure | 1 | 2 | 3 | 4 | 5 |
  |---|---|---|---|---|---|
  | Days with any avalanche activity | 8.6% | 25% | 54% | 99% | 100% |
  | Days with natural avalanches ≥ size 2 | 6.3% | 16% | 35% | 95% | 100% |
  | Days with human-triggered avalanches ≥ size 2 | 2.7% | 8.2% | 25% | 38% | 0% |
  | Average natural **dry-snow** avalanches per day | 1.3 | 2.2 | 4.8 | 22 | – |

  - We quote the dry-snow row, as Schweizer et al. 2021 does. The paper also gives an all-snow-types series (2.1, 2.5, 6.0, 48, 33) and a wet-snow one (1.8, 2.5, 7.7, 56).
  - "Many avalanches" at level 4 means "on the order of at least 10 avalanches per 100 km²".
- **Applies to Greece:** The pattern transfers; the absolute numbers are Swiss. Rucksack can't observe avalanche activity, so this is a check on whether our levels behave plausibly over a season, not an input.
- **Status:** accepted.

### SCHWEIZER-2021 — Danger-level characteristics from field observations

- **Citation:** Schweizer J., Mitterer C., Reuter B., Techel F. (2021). Avalanche danger level characteristics from field observations of snow instability. *The Cryosphere* 15, 3293–3315. doi:10.5194/tc-15-3293-2021
- **Access:** 🔓 CC BY 4.0.
- **Claims:** Characterises each level by whumpfs, shooting cracks, recent avalanches, stability class and new-snow height. Data: 589 snow profiles, Davos, 2001/02–2018/19, with local danger-level estimates.
- **Numbers we'd use:**
  - **New snow over 3 days (HN3d),** the one indicator here that Rucksack can compute. There is no per-level table; what the paper gives is:
    - HN3d correlates with danger level (r = 0.51).
    - As a single split, HN3d **< 11 cm** classified 91% of level-1 and 64% of level-3 cases correctly (Sect. 3.3.7).
    - Median new snow in the 10 level-4 cases: **52 cm**.
    - Typical situations (Table 5): level 2 — no signs of instability but **10–30 cm** of new snow; level 4 — signs of instability and **more than 35 cm** of new snow.
  - Share of profiles with poor or very poor stability: 5%, 13%, 49%, 63% (levels 1–4).
  - At least one sign of instability (whumpf, shooting crack, recent avalanche): 12%, 31%, 81%, 100%.
- **Applies to Greece:** Swiss data, from a dry inner-Alpine climate. The new-snow numbers are a starting point for the new-snow rules (tier 3), to be checked against Greek cases and the analogue regions in tier 4.
- **Status:** accepted.

### SCHWEIZER-2003 — Snow avalanche formation

- **Citation:** Schweizer J., Jamieson J.B., Schneebeli M. (2003). Snow avalanche formation. *Reviews of Geophysics* 41(4). doi:10.1029/2002RG000123. (The often-quoted article number 1016 could not be verified; cite by DOI.)
- **Access:** 🔓 free to read on the publisher's site (OpenAlex lists it as "bronze" open access).
- **Claims:** The core review of how terrain, snowpack and weather interact to release a slab.
- **Numbers we'd use:** Slope-angle ranges for slab release; the role of weak layers and slab properties. Pages to be quoted.
- **Applies to Greece:** Directly (physics).
- **Status:** accepted.

### McCLUNG-2022 — The Avalanche Handbook

- **Citation:** McClung D., Schaerer P. (2022). *The Avalanche Handbook*, 4th ed. The Mountaineers Books. ISBN 978-1-68051-539-8.
- **Access:** 🔒 book.
- **Claims:** The field's standard reference.
- **Numbers we'd use:** Quoted with page numbers as needed in tiers 2–3.
- **Applies to Greece:** Directly (physics and practice).
- **Status:** accepted (allowed under B2).

### CAAML-6 — Bulletin data format

- **Citation:** Lanzanasto N., Trachsel J., Knerr J., Legner S., Mütschele F. (2023). Standardizing avalanche information: an overview of CAAML version 6 for EAWS bulletins. *Proc. International Snow Science Workshop 2023*, Bend OR, 1550–1551. Schema: **CAAML v6.0.0** (tag of 25 July 2023), https://github.com/canadianavalancheassociation/caaml-bulletin-eaws; XML namespace `http://caaml.org/Schemas/V6.0/Profiles/BulletinEAWS`.
- **Access:** 🔓 free. The schema's licence is **unstated** (no licence file). SLF bulletin data are CC BY 4.0; other providers' licences not verified.
- **Claims:** Each problem carries its type, aspects, elevation bounds, valid time, stability, frequency and avalanche size.
- **Numbers we'd use:** The value lists from the JSON schema (`CAAMLv6_BulletinEAWS.json`):
  - Problem type: `new_snow`, `wind_slab`, `persistent_weak_layers`, `wet_snow`, `gliding_snow`, `cornices`, `no_distinct_avalanche_problem`, `favourable_situation`.
  - Aspects: `N`, `NE`, `E`, `SE`, `S`, `SW`, `W`, `NW`, `n/a`.
  - Elevation bounds: a multiple of 100 m, or `treeline`.
  - Stability: `good`, `fair`, `poor`, `very_poor`. Frequency: `none`, `few`, `some`, `many`. Avalanche size: 1–5.
  - Danger rating: `low`, `moderate`, `considerable`, `high`, `very_high`, `no_snow`, `no_rating`.
  - Valid time period: `all_day`, `earlier`, `later`. Tendency: `decreasing`, `steady`, `increasing`.

  Rucksack's output uses these exact values, so its assessments can be compared field by field with real bulletins.
- **Applies to Greece:** Directly.
- **Status:** accepted.

### SLF-GUIDE — Avalanche Bulletin Interpretation Guide

- **Citation:** WSL Institute for Snow and Avalanche Research SLF. *Avalanche Bulletin Interpretation Guide*, edition November 2025, English, 51 pp. ⚠ Edition date from search results.
- **Link:** https://www.slf.ch/en/avalanche-bulletin-and-snow-situation/about-the-avalanche-bulletin/interpretation-guide
- **Access:** 🔓 free to read.
- **Claims:** How a mature avalanche service writes and explains its bulletins.
- **Numbers we'd use:** Wording and explanations, as a model for Rucksack's briefings.
- **Applies to Greece:** As a writing model.
- **Status:** proposed (maybe).

---

## The EAWS Matrix 2025, transcribed

Source: `EAWS-MX25` (matrix image) and *EAWS matrix definitions* (updated May 2025, accepted by the EAWS General Assembly June 2025). Transcribed 2026-11-28 and checked cell by cell against the official image.

Each cell is "level (bracketed alternative)". The colour of a cell is its main level; **uncoloured** cells (marked ⬜) are combinations forecasters rarely use or don't agree on. Levels: 1 Low, 2 Moderate, 3 Considerable, 4 High, 5 Very high.

### Stability: very poor

| Frequency | Size 1 | Size 2 | Size 3 | Size 4 | Size 5 |
|---|---|---|---|---|---|
| Many | 2 (3) | 3 (4) | 4 | 5 (4) | 5 |
| Some | 2 | 3 | 3 (4) | 4 | 5 (4) |
| A few | 1 (2) | 2 | 3 | 3 (4) | 4 ⬜ |
| (Nearly) none | → use the **poor** panel | | | | |

### Stability: poor

| Frequency | Size 1 | Size 2 | Size 3 | Size 4 | Size 5 |
|---|---|---|---|---|---|
| Many | 2 | 3 | 4 (3) | 4 | 5 (4) ⬜ |
| Some | 2 | 2 (3) | 3 | 4 (3) | 4 ⬜ |
| A few | 1 | 2 | 2 (3) | 3 | 3 (4) ⬜ |
| (Nearly) none | → use the **fair** panel | | | | |

### Stability: fair

| Frequency | Size 1 | Size 2 | Size 3 | Size 4 | Size 5 |
|---|---|---|---|---|---|
| Many | 1 (2) ⬜ | 2 ⬜ | 3 (2) ⬜ | 3 (4) ⬜ | 4 (3) ⬜ |
| Some | 1 (2) | 2 | 2 (3) | 3 ⬜ | 3 (4) ⬜ |
| A few | 1 | 1 (2) | 2 (1) | 2 (3) ⬜ | 3 ⬜ |
| (Nearly) none | **level 1 (Low)** | | | | |

### Stability: good

Level 1 (Low), "regardless of the values of the other two factors".

### Class definitions

- **Snowpack stability** — "How easy is it to trigger an avalanche?", assessed locally (from a trigger point or a stability test up to a starting zone):

  | Class | Meaning |
  |---|---|
  | very poor | natural release, or very easy to trigger |
  | poor | easy to trigger (e.g. a single skier) |
  | fair | difficult to trigger (e.g. explosives) |
  | good | stable conditions |

- **Frequency** — the share of points with a given stability class among all points in avalanche terrain, judged over a warning region at least as large as the reference unit:

  | Class | Description | Evidence |
  |---|---|---|
  | many | abundant | evidence of instability is often easy to find |
  | some | neither many nor a few; typically in terrain features with common characteristics (near ridgelines, in gullies) | evidence exists but is not always obvious |
  | a few | limited in number, but still relevant | evidence is hard to find |
  | (nearly) none | absent, or too rare to be relevant | — |

  Indicative thresholds from research (definitions, Appendix B): share of very poor Rutschblock tests — none 0%, a few > 0 to < 4%, some 4–20%, many > 20% (Techel et al. 2020). Satellite mapping of three level-5 periods found 6–17% of the area active, which "may represent the frequency class many".

- **Avalanche size** — "the largest size class that can occur if an avalanche is triggered or released" (see `EAWS-SZ`).

### How to use it (definitions, pp. 8–9)

1. Which avalanche problems are present? If none, the level is **1 (Low)**.
2. For each problem: where (elevation, aspect) and when (time of day).
3. The **lowest** stability class present is usually decisive. Start at very poor; if it is (nearly) absent, move to the next panel.
4. Its frequency.
5. The **largest** size to be reckoned with is usually decisive. If the factors differ a lot by aspect, elevation or time, repeat steps 3–5 to find the worst combination.
6. Read the level from the matrix; repeat for each problem.
7. Take the **highest** level across problems.

Also from the definitions:
- Sometimes both the lowest and the next-lowest stability class are considered, particularly when the next one is much more frequent. The result is one or occasionally two cells.
- Stability and frequency are linked; size is assessed independently.
- Exception: when two problems combine so that trigger locations become much more numerous, the level can be higher than either alone.
- The main value of a cell is the most common forecaster answer and sets its colour; a bracketed value appears when the middle half of answers included a second level.

### What this means for Rucksack

- The rules engine stores this table as data and records which cell (and which bracket) produced each level.
- A one-class change in a single input changes the level in about 21% of cases (`TECHEL-2026`), so every level Rucksack shows comes with its stability, frequency and size, and their reasons.
- Rucksack infers stability without field tests. When the inferred class is uncertain between two classes, it reports both cells, as the definitions allow.
- Uncoloured cells: if Rucksack lands on one, the briefing says that forecasters rarely use that combination.

---

## Greek sources

### VARDOUSIA-2025 — Vardousia avalanche accident report

- **Citation:** Κωνσταντάκης Γ., Δασκαλάκης Δ., Καραχάλιος Λ., Παναγάκος Α., Δημόπουλος Φ., Αρμογένης Γ., Λαζανάς Ν., Ροϊδούλιας Η. *Έκθεση ατυχήματος Βαρδουσίων στις 25/12/2025.* Volunteer team of mountain guides (ΣΕΟΒ) and EOOA instructors. Part 2 (cause analysis) by Α. Παναγάκος. 10 pp.
- **Access:** Shared with the author; not yet cleared for public citation (see [contacts.md](contacts.md)).
- **Claims:** A human-triggered slab on a persistent weak layer of facets around crusts, on an ice bed surface, under a moist new-snow slab; wind secondary. Crusts and icy layers are common in Greek mountains.
- **Numbers we'd use:** The case-study facts are recorded privately until permission is given.
- **Applies to Greece:** It is Greek. It is the reference test case (D-27).
- **Status:** accepted; private until permission.

### EOA-1980 — «Ένας κίνδυνος που υποτιμάται»

- **Citation:** Ενημερωτικό δελτίο του ΕΟΑ Αθηνών, Νοέμβριος–Δεκέμβριος 1980.
- **Access:** Not online. Needs a copy from a club archive or the ΕΟΑ library.
- **Claims:** Historical evidence that Greek mountaineers were warning about avalanche danger in 1980.
- **Status:** wanted (if a copy is found).

### MANDROU-2000 — «Χιονοστιβάδες»

- **Citation:** Μάνδρου Λένια. *Χιονοστιβάδες* (εργασία), 2000.
- **Access:** Not found online.
- **Claims:** Unknown.
- **Status:** proposed. Keep only if a copy turns up with Greek observations or accident records.

### HRT-ARCHIVE — Hellenic Rescue Team avalanche records

- **Citation:** Records kept by the Hellenic Rescue Team (ΕΟΔ) since 1976 of avalanche spots and accidents in Greece, per co-founder Ζ. Τρόμπακας ([in.gr, 2021](https://www.in.gr/2021/02/02/greece/mayro-xroniko-ton-xionostivadon-stin-ellada-poio-itan-pio-polynekro-dystyxima-ston-olympo/)). Includes an April 1985 count of one avalanche every 45 minutes on Olympus.
- **Access:** Not public; request via [contacts.md](contacts.md).
- **Status:** wanted. It would be the best source for Greek case studies and known avalanche spots.

---

## Queued for later tiers

| ID | Source | Tier | Why there |
|---|---|---|---|
| `TECHEL-2017` | Techel & Schweizer 2017, forecast verification, *Cold Regions Sci. Technol.* 144, 52–62 (🔒, author PDF on slf.ch) | 4 | Regional forecasts run higher than local estimates; affects test labels |
| `TECHEL-2018` | Techel et al. 2018, spatial consistency and bias in avalanche forecasts, *NHESS* 18, 2697–2716 (🔓) | 4 | Issued level depends on region size and service; affects test labels |
| `PEREZ-2022` | Pérez-Guillén C., Techel F., Hendrick M., Volpi M., van Herwijnen A., Olevski T., Obozinski G., Pérez-Cruz F., Schweizer J. (2022), data-driven automated predictions of the avalanche danger level for dry-snow conditions in Switzerland, *NHESS* 22, 2031–2056, doi:10.5194/nhess-22-2031-2022 (🔓 CC BY 4.0) | 4 | Closest benchmark (72–78% correct) |
| `REUTER-2022` | Reuter B., Viallon-Galinier L., Horton S., van Herwijnen A., Mayer S., Hagenmuller P., Morin S. (2022), characterizing snow instability with avalanche problem types derived from snow cover simulations, *Cold Regions Sci. Technol.* 194, 103462, doi:10.1016/j.coldregions.2021.103462 (🔓 CC BY-NC-ND, per OpenAlex) | 3 | Rules that derive problem types from a simulated snowpack |
| `NSIDC` | National Snow and Ice Data Center, snow basics (https://nsidc.org/) | 2 | Introductory snow science; also distributes the NOAA IMS snow cover we use |

## Rejected

| Source | Reason |
|---|---|
| North American Public Avalanche Danger Scale (Statham et al. 2010) | EAWS covers Europe; comparison only |
| Canadian observation standards (OGRS 2016) | Not needed now; revisit for version-2 field-report forms |
| Bavarian matrix | Superseded by the EAWS Matrix; history only |
| ICAR rescue recommendations | Nothing on danger rating |
| Armstrong & Williams, *The Avalanche Book* (Fulcrum, 1986; rev. 1992) | Predates the problem framework and the EAWS matrix; covered by McCLUNG-2022 |
| avalanche.org (US National Avalanche Center) | North American standards; maybe later as a model for teaching pages |
| REI (retailer advice) | Not a science source; maybe later for gear checklists |
| Outside Online (magazine) | Journalism; only a lead to real sources |
