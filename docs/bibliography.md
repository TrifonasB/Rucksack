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
- **B7 — Accident reports.** Public reports are cited and summarised in public case studies (`docs/case-studies/`); reports shared privately stay in `private/` until their authors allow public citation. (Updated 2026-11-30: the Vardousia report is public.)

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

Rucksack's rules therefore estimate stability, frequency and size for each problem from weather-model data and the snowpack model (SNOWPACK, D-35), then apply the official matrix. They do not jump from weather straight to a danger level. Bulletins in CAAML v6 encode the same three inputs, so our output and the test labels speak the same language. The hard part is stability, which forecasters normally get from field tests and we must infer; that is what tiers 2–3 have to support.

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
- **Numbers we'd use:** Class names and codes for the model's layers (SNOWPACK uses the same grain codes) and for field reports in version 2. Hand-hardness classes (F, 4F, 1F, P, K, I) as used in the Vardousia report.
- **Applies to Greece:** Directly.
- **Status:** accepted.

### TECHEL-2020 — Stability, frequency and size vs. danger level

- **Citation:** Techel F., Müller K., Schweizer J. (2020). On the importance of snowpack stability, the frequency distribution of snowpack stability, and avalanche size in assessing the avalanche danger level. *The Cryosphere* 14, 3503–3521. doi:10.5194/tc-14-3503-2020
- **Access:** 🔓 CC BY 4.0.
- **Claims:** The data behind the matrix (9,310 stability tests, 39,017 avalanches). The frequency of the weakest points rises with danger level. The largest avalanche per day and region mainly separates level 3 from 4, and the authors expect size 5 to separate 4 from 5. The most frequent size (1–2 at every level) separates nothing.
- **Numbers we'd use:**
  - Frequency classes as the share of very poor Rutschblock tests (Table 2): none 0%; a few > 0–4%; several > 4–20%; many > 20%.
  - Share of very poor Rutschblock tests by level: 2%, 5%, 17%, 38% (levels 1–4, Fig. 3a).
  - Most frequent combinations (Sect. 4.3): level 1 — frequency none (53%), size 2 (48%); level 2 — a few (37%), size 2 (50%); level 3 — several (75%), sizes 2–3 (79%); level 4 — many (86%), size 3 (43%).
  - Its data-driven look-up table (Fig. 6) is the predecessor of the EAWS Matrix; the current matrix supersedes it for Rucksack.
  - A single test says little: one test's class correlates with level at ρ = 0.4 for Rutschblock and only ρ = 0.22 for ECT (Sect. 4.1.1, 4.5.1). Level 4 rests on 21 Rutschblocks and 13 ECTs.
  - Stability classes per test (Fig. 1):
    - Rutschblock, whole block: scores 1–2 very poor, 3 poor, 4–5 fair. Partial release: 1 very poor, 2 poor, 3 fair, 4 and above good.
    - ECT, four classes: ECTP about 1–13 taps poor, 14–21 poor-to-fair, 22–30 fair; ECTN up to about 10 taps fair, above that good; ECTX good. These cut-offs were read off the figure, not from a table; the source is Techel et al. 2020, NHESS 20, 1941.
  - **Superseded for ECT by** the [Avalanche Review ECT update](https://theavalanchereview.org/ect-test-update/) (Techel, Birkeland, Chabot, Earl, Moner, Simenhois, 2020-11-04), which uses the same NHESS data for field use. It gives three classes instead of four: poor (ECTP at low to moderate taps), fair (ECTP at high taps, or ECTN at low taps) and good (ECTN at moderate or high taps, and all ECTX). For Rucksack's ECT interpretation, use the three-class version; see [report-form-benchmark.md §5](sources/report-form-benchmark.md).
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
  - **The forecasts were corrected before analysis.** 129 of 3,533 forecast levels (3.7%) were changed after checking them against weather, snow and avalanche records; 106 of the 129 went up. 57 level-3 days with many natural avalanches were raised to 4. Of 51 days forecast at 4 or 5, 23 were lowered for having little or no activity.
  - **Wet-snow avalanches** were more frequent and larger than dry ones at the same level. The authors read this as inconsistent use of the danger scale in wet-snow situations.
- **Affects our test labels:** Even the published Swiss forecasts needed correction, mostly upward, and level 3 with high natural activity was often really 4. So when Rucksack disagrees with a bulletin at the 3/4 boundary, part of that is noise in the label, not model error. Score wet-snow and mixed bulletin days separately from dry ones. See also TECHEL-2017.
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

## Tier 2 — snowpack and weather basics

Status of this tier: accepted 2026-11-29; a follow-up search (T2-3) is pending, and entries marked ⚠ have citations still to verify.

Decisions taken with this tier:
- **T2-1 — A small layered snow model with crusts** (see [conditions.md](conditions.md), D-23). *Dropped 2026-12-01: SNOWPACK is the snow model (D-35). The sources in section C stay as background, and for checks on SNOWPACK's output.*
- **T2-2 — Ridge wind from 700 hPa stays a marked, unvalidated assumption** until tested (D-13).
- **T2-3 — Follow-up search** for Greek theses, Mediterranean snowpack structure and avalanche climate, and DOI checks.

### A. Snow metamorphism and weak layers

| ID | Citation | Access | What Rucksack uses | Status |
|---|---|---|---|---|
| `JAMIESON-2006` | Jamieson B. (2006). Formation of refrozen snowpack layers and their role in slab avalanche release. *Reviews of Geophysics* 44, RG2001. doi:10.1029/2005RG000176 | 🔒 (read 2026-11-29) | The core source for crust-heavy Greek snowpacks. Pages are "x of 15".<br>**Crust types and where they lie (pp. 3–4, Table 1):** rain crusts below an elevation, thicker on windward and gentler slopes; "temperature" crusts (warm air, daily maximum above 0 °C) at lower elevations, more on windward slopes, little slope-angle effect; sun crusts on steep SE–SW slopes, thinner on gentler or less southerly slopes, often absent on north faces. Freezing-rain and wind crusts aren't covered.<br>**Faceting threshold (p. 6):** "typically 10–20 °C m⁻¹"; faster near 0 °C, in low-density snow and with large grains. A few hours at ≥ 100 °C/m; several days near 10 °C/m.<br>**Dry snow on a wet layer, "DW" (pp. 8–10, 12), the main mechanism:** the wet layer's latent heat drives gradients above 50 °C/m for hours (91–143 °C/m measured); facets form within a day and keep growing after the layer freezes (lab freezing times 5–22 h). Only if the new snow is **dry** and the wet layer holds enough water. It happens in a **narrow elevation band** between the freezing levels of the two storms (p. 10, Fig. 11): below it moist snow or rain falls on a wet surface; above it the crust is too thin. Thin crusts (0.2–1.6 cm) from little rain grew **no** facets; the worst layer formed where more rain made a thicker wet layer (facets 1–2 mm on a > 10 cm rain crust, later buried 52–72 cm).<br>**Other faceting near crusts:** near-surface diurnal faceting under clear skies, down to about 15 cm, on crusts close to the surface (p. 7); radiation recrystallization, most common at low latitudes and high altitudes (p. 7); **below a crust**, where vapour condenses under a less permeable layer, with facets that stay sharp for weeks or months (pp. 7, 13); facets inside rain crusts (p. 13).<br>**Persistence (pp. 2, 5, 12):** facets on crusts caused 17% of releases in one Canadian dataset; one 1996 layer released over 700 large slabs. Facet layers typically failed 15–27 days after burial (surface hoar 8–17 days); facets of 0.8–1.7 mm fracture consistently 2–4 weeks after burial; median persistence 67 days for crystals larger than 2.3 mm. Small facets round once the gradient drops below about 10 °C/m.<br>**Forecasting from weather (pp. 10–11):** a warm front (rain or melt below some elevation) followed by a cold front (dry snow in the same band) is the classic sequence; if the wet layer freezes before the next snowfall, DW faceting won't occur but faceting on the dry crust may. Implied model inputs: freezing levels of successive storms, amount of rain or melt, timing of dry snow on a still-wet surface, cloud cover, solar radiation on SE–SW aspects.<br>**Climate:** Columbia Mountains, Canada; crusts most common in maritime ranges and early or late in the season (p. 1). No mention of the Mediterranean. | accepted |
| `COLBECK-2001` | Colbeck S.C., Jamieson J.B. (2001). The formation of faceted layers above crusts. *Cold Regions Science and Technology* 33(2–3), 247–252. doi:10.1016/S0165-232X(01)00045-3 | 🔒 | Heat released as a wet layer freezes drives a strong local gradient that grows facets in the dry snow above. Basis of a faceting window of about 1–3 days after rain on snow or melt followed by cold snowfall. | accepted |
| `FUKUZAWA-1993` | Fukuzawa T., Akitaya E. (1993). Depth-hoar crystal growth in the surface layer under high temperature gradient. *Annals of Glaciology* 18. doi:10.3189/S026030550001123X | 🔓 | Near-surface faceting under very strong gradients (> 100 °C/m) in thin layers: a near-surface facet rule for shallow early-season snow on clear nights. | accepted |
| `HACHIKUBO-1997` | Hachikubo A., Akitaya E. (1997). Effect of wind on surface hoar growth on snow. *Journal of Geophysical Research* 102(D4), 4367–4373. doi:10.1029/96JD03456 | 🔓 (repository PDF) | Surface hoar grows best in light wind (about 1–2 m/s at 1 m); calm or strong wind suppresses it. The wind window of the surface-hoar rule. | accepted |
| `HORTON-2015` | Horton S., Schirmer M., Jamieson B. (2015). Meteorological, elevation, and slope effects on surface hoar formation. *The Cryosphere* 9, 1523–1533. doi:10.5194/tc-9-1523-2015 | 🔓 CC BY | A snowpack model driven by a 2.5 km weather forecast captured **where** surface hoar forms (warm humid air, light wind, cold surface under clear sky) but not crystal size on south-facing slopes. Precedent for a forecast-driven surface-hoar flag. | accepted |
| `JAMIESON-2002` | Jamieson B., van Herwijnen A. (2002). Preliminary results from controlled experiments on the growth of faceted crystals above a wet snow layer. *Proc. ISSW 2002*, 337–342. https://arc.lib.montana.edu/snow-science/objects/issw-2002-337-342.pdf | 🔓 | Cold-lab check: facets grew above a wet layer in 7 of 7 experiments. Supporting evidence for `COLBECK-2001`. | maybe |
| `COLBECK-1983` | Colbeck S.C. (1983). Theory of metamorphism of dry snow. *Journal of Geophysical Research*. ⚠ citation | ? | Theory behind the bulk faceting threshold of about 10 °C/m (also in `McCLUNG-2022`). Local gradients around ice crusts can be far higher than the bulk gradient, so faceting near crusts happens below it, which justifies a separate crust rule. | maybe (for the threshold) |

### B. New-snow density, settling, rain or snow

| ID | Citation | Access | What Rucksack uses | Status |
|---|---|---|---|---|
| `HEDSTROM-1998` | Hedstrom N.R., Pomeroy J.W. (1998). Measurements and modelling of snow interception in the boreal forest. *Hydrological Processes* 12(10–11), 1611–1625. doi:10.1002/(SICI)1099-1085(199808/09)12:10/11<1611::AID-HYP684>3.0.CO;2-4 | 🔒 (read 2026-11-29) | Baseline new-snow density, **Eq. 13 (p. 1620): ρ = 67.92 + 51.25·exp(T/2.59) kg/m³**, T = ambient air temperature (°C); r² = 0.84, standard error 9.31 kg/m³. Fitted to US Army Corps of Engineers (1956) and Schmidt & Gluns (1991) data between about −22 and +1 °C (Fig. 4): roughly 68 kg/m³ below about −10 °C, rising steeply above −4 °C to about 130 kg/m³ near 0 °C. Caveats: a side relation inside a boreal-forest snow-interception paper (low-elevation Saskatchewan); no wind term, so wind-packed ridge snow will be denser (see `LEHNING-2002`, `HELFRICHT-2018`). | accepted | accepted |
| `LEHNING-2002` | Lehning M., Bartelt P., Brown B., Fierz C. (2002). A physical SNOWPACK model for the Swiss avalanche warning, Part III: meteorological forcing, thin layer formation and evaluation. *Cold Regions Science and Technology* 35(3), 169–184. doi:10.1016/S0165-232X(02)00072-1 (from the PII printed on the paper) | 🔒 (read 2026-11-29) | **New-snow density, Eq. 2 (pp. 171–172, Table 1):** ρ = 70 + 6.5·TA + 7.5·TSS + 0.26·RH + 13·VW − 4.5·TA·TSS − 0.65·TA·VW − 0.17·RH·VW + 0.06·TA·TSS·RH (kg/m³; TA air and TSS snow-surface temperature in °C, RH in %, VW wind in m/s). Fitted on 84 observations at 1,560–2,550 m (Davos), r² ≈ 0.83; data ranges TA −12 to +2 °C, RH 46–100%, VW 0–12 m/s; output **limited to 30–150 kg/m³**; valid for 30–60 min intervals, **not for 24 h new snow** (p. 171). Wind raises density, which is the wind-packing effect missing from `HEDSTROM-1998`. Needs snow-surface temperature, so it pairs with our snow model.<br>**Surface hoar (p. 173):** grows from the latent heat flux, **only with wind below 3 m/s**; stops at "larger than moderate" wind.<br>**Rain on snow (Eq. 11, p. 173):** rain at air temperature adds its heat and mass to the top layer; below 0 °C the refreezing releases latent heat (the crust mechanism).<br>**Missing longwave (Eqs. 14–15, p. 174):** Brutsaert clear-sky emissivity; cloudiness neglected.<br>**Evaluation (pp. 176–182):** thin-layer sequences (new snow, melt-freeze crust, near-surface facets, second crust) reproduced well at Weissfluhjoch; all observed surface-hoar layers modelled, plus some that weren't observed; profile scores above 0.8 on average.<br>**Not in this paper:** a rain/snow threshold, layer-merging rules, faceting criteria, crust-formation criteria (in Parts I–II). The density and albedo fits are site-specific and "need further evaluation" in other climates (p. 182). | accepted |
| `SCHMUCKI-2014` | Schmucki E., Marty C., Fierz C., Lehning M. (2014). Evaluation of modelled snow depth and snow water equivalent at three contrasting sites in Switzerland using SNOWPACK simulations driven by different meteorological data input. *Cold Regions Science and Technology* 99, 27–37. doi:10.1016/j.coldregions.2013.12.004 | 🔓 (EPFL repository) | Revised new-snow density. A precipitation correction cut snow-depth error by 14%; the low site was very sensitive to the rain/snow threshold. | accepted |
| `HELFRICHT-2018` | Helfricht K. et al. (2018). Obtaining sub-daily new snow density from automated measurements in high mountain regions. *Hydrology and Earth System Sciences* 22, 2655–2668. doi:10.5194/hess-22-2655-2018 | 🔓 CC BY | Hourly new-snow density averaged 68 ± 9 kg/m³; none of 7 published formulas fitted well; higher density at the wind-exposed site. Our error bars on density. | accepted |
| `ANDERSON-1976` | Anderson E.A. (1976). *A point energy and mass balance model of a snow cover.* NOAA Technical Report NWS 19, Silver Spring, MD. | 🔓 (NOAA) | Standard compaction equations (overburden and metamorphism), used by many simple models. | accepted |
| `VIONNET-2012` | Vionnet V. et al. (2012). The detailed snowpack scheme Crocus and its implementation in SURFEX v7.2. *Geoscientific Model Development* 5, 773–791. doi:10.5194/gmd-5-773-2012 | 🔓 CC BY | Reference equations from the French snowpack model: new-snow density with a wind term, compaction, wind densification. | accepted |
| `JENNINGS-2018` | Jennings K.S., Winchell T.S., Livneh B., Molotch N.P. (2018). Spatial variation of the rain–snow temperature threshold across the Northern Hemisphere. *Nature Communications* 9, 1148. doi:10.1038/s41467-018-03629-7 | 🔓 CC BY | The 50% rain–snow threshold averages **1.0 °C** (95% of stations between −0.4 and 2.4 °C). Methods using humidity do better between 0.6 and 3.4 °C. Logistic model on humidity and pressure; code on Dryad. **Our main rain/snow method.** | accepted |
| `DING-2014` | Ding B. et al. (2014). The dependence of precipitation types on surface elevation and meteorological conditions and its parameterization. *Journal of Hydrology* 513, 154–163. doi:10.1016/j.jhydrol.2014.03.038 | 🔒 | Rain, sleet or snow from wet-bulb temperature with an elevation term. The mixed phase matters for crust formation. | accepted |
| `JUDSON-2000` | Judson A., Doesken N. (2000). Density of freshly fallen snow in the central Rocky Mountains. *Bulletin of the American Meteorological Society* 81(7), 1577–1587. doi:10.1175/1520-0477(2000)081<1577:DOFFSI>2.3.CO;2 | 🔓 | Observed new-snow densities of 10–350 kg/m³ by temperature and wind. | maybe |
| `HARDER-2013` | Harder P., Pomeroy J. (2013). Estimating precipitation phase using a psychrometric energy balance method. *Hydrological Processes* 27(13). doi:10.1002/hyp.9799 | 🔒 | An alternative rain/snow method. | maybe |

### C. Simple snow models

| ID | Citation | Access | What Rucksack uses | Status |
|---|---|---|---|---|
| `HOCK-2003` | Hock R. (2003). Temperature index melt modelling in mountain areas. *Journal of Hydrology* 282(1–4), 104–115. doi:10.1016/S0022-1694(03)00257-9 | 🔒 | Degree-day factors for snow of about 2.5–6 mm water per °C per day, and the variant with solar radiation (melt = (f + a·I)·T), which suits sunny Greek slopes and uses our radiation input. | accepted |
| `SALORANTA-2012` | Saloranta T.M. (2012). Simulating snow maps for Norway: description and statistical evaluation of the seNorge snow model. *The Cryosphere* 6, 1323–1337. doi:10.5194/tc-6-1323-2012 | 🔓 CC BY | Degree-day model with liquid water, refreezing and compaction, driven by daily temperature and precipitation. Overestimates snow water and density at high elevation. Closest template for our model. (Version 2: Saloranta 2016, *J. Hydrol.*, doi:10.1016/j.jhydrol.2016.03.061.) | accepted |
| `ESSERY-2015` | Essery R. (2015). A factorial snowpack model (FSM 1.0). *Geoscientific Model Development* 8, 3867–3876. doi:10.5194/gmd-8-3867-2015. FSM2: https://github.com/RichardEssery/FSM2 | 🔓 CC BY, open code (Fortran) | 32 configurations of five processes; shows which complexity matters. Our benchmark. | accepted |
| `ASCHAUER-2023` | Aschauer J., Michel A., Jonas T. et al. (2023). An empirical model to calculate snow depth from daily snow water equivalent: SWE2HS 1.0. *Geoscientific Model Development* 16, 4063–4081. doi:10.5194/gmd-16-4063-2023 | 🔓 CC BY, **Python (`pip install swe2hs`)** | Layered settling with exponential densification. No crusts, refreezing or rain on snow, which we add ourselves. Candidate for our settling step. | accepted |
| `SNOW17` | Anderson E.A. (2006). *Snow Accumulation and Ablation Model – SNOW-17.* US National Weather Service, January 2006. https://www.cbrfc.noaa.gov/help/snow17.pdf (original: NWS Technical Memorandum HYDRO-17, 1973) | 🔓 | Operational temperature-based model with heat deficit, liquid water and rain-on-snow melt. | maybe |
| `LUTE-2022` | Lute A.C., Abatzoglou J.T., Link T.E. (2022). SnowClim v1.0: high-resolution snow model and data for the western United States. *Geoscientific Model Development* 15, 5045–5071. doi:10.5194/gmd-15-5045-2022 | 🔓 CC BY (MATLAB code) | Simplified energy balance validated in Mediterranean-type climates. | maybe |

### D. What weather models get wrong in mountains

| ID | Citation | Access | What Rucksack uses | Status |
|---|---|---|---|---|
| `OPENMETEO-DOCS` | Open-Meteo API documentation (https://open-meteo.com/en/docs) and blog post "Improving weather forecasts with elevation models" | 🔓 | The elevation correction uses a 90 m terrain model; `elevation` overrides it and `elevation=nan` turns it off. The blog quotes about 0.7 °C per 100 m. ⚠ Confirm the constant in the source code. We always pass each band's elevation. | accepted |
| `HNMS-ECMWF` | Hellenic National Meteorological Service, *Application and verification of ECMWF products – Greece* (yearly, e.g. 2024), ecmwf.int; and COSMO verification over the Greek domain, 2023–24 | 🔓 | The only Greek model verification found. ICON is slightly better than ECMWF on 2 m temperature; ECMWF runs cold at midday, ICON warm at night. **No mountain-specific scores.** | accepted |
| `BELLAIRE-2011` | Bellaire S., Jamieson J.B., Fierz C. (2011). Forcing the snow-cover model SNOWPACK with forecasted weather data. *The Cryosphere* 5, 1115–1125. doi:10.5194/tc-5-1115-2011. **Corrigendum:** *The Cryosphere* 7, 511–513 (2013) changes the precipitation correction factor from 1.32 to 0.62. Companion: `BELLAIRE-2013` (below). | 🔓 CC BY | Snowpack modelled from forecast data showed a winter cold bias and a precipitation bias that changes by month. | maybe |
| `BELLAIRE-2013` | Bellaire S., Jamieson B. (2013). Forecasting the formation of critical snow layers using a coupled snow cover and weather model. *Cold Regions Science and Technology* 94, 37–44. doi:10.1016/j.coldregions.2013.06.007 | 🔓 CC BY-NC-ND (read 2026-11-29) | **The closest study to Rucksack:** the Canadian GEM15 forecast model (15 km) drove SNOWPACK at Mt Fidelity (1,905 m), checked against 104 profiles over 7 winters, for **surface hoar and melt-freeze crusts** only (facets were not studied).<br>**Corrections needed (pp. 39–40):** forecast RH too low by about 7% (added +7.2%, capped at 100%); forecast 3-hour shortwave below the measured peaks (a quadratic correction, Eq. 2); precipitation corrected by a ratio method; 2 m temperature cold by 0.8–1.7 K (not corrected, offset by the grid point being 100 m lower).<br>**Rain/snow:** the default +1.2 °C threshold missed rain crusts; **−0.5 °C or lower** worked best for this transitional climate (pp. 41, 43). Freezing rain under a warm layer at 700–800 hPa needs upper-air temperatures (p. 43).<br>**Results:** crusts detected 65–77% of the time within ±3–4 days; surface hoar 89–100% within 1–3 days before burial; buried layers 91% (10 of 11) in the systematic season, with false alarms for extra surface hoar and crusts (pp. 41–43). North-aspect sun crusts were mostly missed (33%).<br>**Failure causes:** low forecast shortwave (possibly too much cloud), local effects missing on virtual slopes, orographic precipitation errors (pp. 42–43). Conclusion: "promising for data-sparse areas". | accepted (tier 3: crusts and surface hoar) |
| `ROE-2005` | Roe G.H. (2005). Orographic precipitation. *Annual Review of Earth and Planetary Sciences* 33, 645–671. doi:10.1146/annurev.earth.33.092203.122541 | 🔓 (author PDF) | Background for why models underestimate precipitation on windward summits. | maybe |

**Gap:** no peer-reviewed support was found for 700 hPa wind as a stand-in for ridge-top wind (T2-2). Studies with the French AROME model report that forecast models underestimate wind on exposed ridges.

### E. Greek and Mediterranean snow climate

| ID | Citation | Access | What Rucksack uses | Status |
|---|---|---|---|---|
| `ALEXOPOULOS-2026` | Alexopoulos K., Willis I.C., Pritchard H.D., Kyros G., Kotroni V., Lagouvardos K. (2026). Greek mountain snow cover halved in past four decades due to regional warming. *The Cryosphere* 20(4), 2209–2236. doi:10.5194/tc-20-2209-2026 | 🔓 CC BY | Daily snow cover at 100 m for 10 Greek massifs, 1984–2025: snow-cover area **down about 58%**, seasons starting later and ending sooner, driven by temperature rather than precipitation. Season-length checks for our snow model. **Key Greek source.** | accepted |
| `MASLOUMIDIS-2025` | Masloumidis I., Dafis S., Kyros G., Lagouvardos K., Kotroni V. (2025). Snow cover and depth climatology and trends in Greece. *Climate* 13(2), 34. doi:10.3390/cli13020034. Based on Masloumidis' MSc thesis, University of Ioannina (https://olympias.lib.uoi.gr/jspui/handle/123456789/39229). Data also at meteo.gr/snowclim (SNOWCLIM-GR). | 🔓 CC BY | Greek snow depth and duration, 1991–2020, from the CERRA-Land reanalysis (5.5 km); snow-cover days falling up to 1.5 days per year in the northern and central mountains. Sanity bounds. | accepted |
| `FAYAD-2017` | Fayad A., Gascoin S., Faour G., López-Moreno J.I., Drapeau L., Le Page M., Escadafal R. (2017). Snow hydrology in Mediterranean mountain regions: a review. *Journal of Hydrology* 551, 374–396. doi:10.1016/j.jhydrol.2017.05.063 | 🔓 (HAL repository) | Review of 620 papers (Lebanon, Spain, Morocco): sublimation matters at high elevation; ground observations are scarce. | accepted |
| `NOTARNICOLA-2024` | Notarnicola C. (2024). Snow cover phenology dataset over global mountain regions from 2000 to 2023. *Data in Brief* 56, 110860. doi:10.1016/j.dib.2024.110860 (a dataset paper) | 🔓 | Satellite snow-duration trends by massif (up to −4.1 days per year in Greece, as cited by Alexopoulos). | maybe |

### F. Wind transport basics

| ID | Citation | Access | What Rucksack uses | Status |
|---|---|---|---|---|
| `LI-1997` | Li L., Pomeroy J.W. (1997). Estimates of threshold wind speeds for snow transport using meteorological data. *Journal of Applied Meteorology* 36(3), 205–213. doi:10.1175/1520-0450(1997)036<0205:EOTWSF>2.0.CO;2 | 🔓 (read 2026-11-29) | Threshold 10 m wind at which snow starts to move, from visual observations of drifting and blowing snow (16 Canadian prairie stations, 1970–76; wind converted to 10 m, temperature at 2 m):<br>• **Dry snow, Eq. 3 (p. 211): U = 9.43 + 0.18·T + 0.0033·T² m/s**, T = air temperature (°C); 95% limits 9.27–9.60, 0.16–0.21, 0.003–0.004; standard error **1.97 m/s**. Most dry-snow thresholds were 4–11 m/s, mean **7.7 m/s** (p. 209).<br>• **Wet snow: a single value of 9.9 m/s** (most 7–14 m/s); it doesn't vary much with temperature (p. 209). "Wet snow" = snow that has seen ≥ 0 °C or freezing rain/drizzle since the last snowfall; "dry snow" = neither (p. 209). Almost no transport after air temperatures above 5 °C.<br>• **Fresh snow 7.5 m/s, aged snow 8.0 m/s** on average (p. 212).<br>• Freeze-thaw-bonded snow needs > 30 m/s (Mellor 1965, quoted p. 206): a crusted surface yields almost nothing to the wind.<br>• Individual events scatter widely; the formula fits averages well, not single events (p. 211).<br>Caveats: flat, open prairie, not mountains; the paper itself suggests a probabilistic treatment (p. 212). | accepted |
| `MOTT-2018` | Mott R., Vionnet V., Grünewald T. (2018). The seasonal snow cover dynamics: review on wind-driven coupling processes. *Frontiers in Earth Science* 6, 197. doi:10.3389/feart.2018.00197 | 🔓 CC BY | Review of drift, preferential deposition and models of different complexity. Foundation for the wind-slab session. | accepted |
| `WINSTRAL-2002` | Winstral A., Elder K., Davis R.E. (2002). Spatial snow modeling of wind-redistributed snow using terrain-based parameters. *Journal of Hydrometeorology* 3(5), 524–538. doi:10.1175/1525-7541(2002)003<0524:SSMOWR>2.0.CO;2 | 🔓 | A shelter/exposure index computed from terrain and wind direction. | queued for tier 3 |

### G. Snow climate and avalanche climate (added by the T2-3 follow-up)

| ID | Citation | Access | What Rucksack uses | Status |
|---|---|---|---|---|
| `MOCK-2000` | Mock C.J., Birkeland K.W. (2000). Snow avalanche climatology of the western United States mountain ranges. *Bulletin of the American Meteorological Society* 81(10), 2367–2392. ⚠ DOI (AMS pattern, not resolved) | 🔓 likely | The standard maritime / transitional / continental snow-climate classification. | accepted |
| `HAEGELI-2007` | Haegeli P., McClung D.M. (2007). Expanding the snow-climate classification with avalanche-relevant information: initial description of avalanche winter regimes for southwestern Canada. *Journal of Glaciology* 53(181), 266–276. doi:10.3189/172756507782202801 | 🔓 | Adds typical weak-layer patterns ("avalanche winter regimes") to the classification. | accepted |
| `PYRENEES-2018` | Eastern Pyrenees snow climate from about 600 manual snow profiles. *Proc. ISSW 2018*, paper P10.13. https://arc.lib.montana.edu/snow-science/objects/ISSW2018_P10.13.pdf. ⚠ Authors (García-Sellés et al.?) | 🔓 | Applies Mock & Birkeland: Aran is oceanic; Cadí-Moixeró, Prepirineu and Ter-Freser are Mediterranean, with different shares of faceted grains and melt forms. Our closest analogue. | accepted |
| `REUTER-2023` | Reuter B., Hagenmuller P., Eckert N. (2023). Snow and avalanche climates in the French Alps using avalanche problem frequencies. *Journal of Glaciology* 69(277), 1292–1304. doi:10.1017/jog.2023.23 | 🔓 | Method for deriving snow and avalanche climate from how often each avalanche problem occurs (T2-4). | accepted |
| `BONSOMS-2024` | Bonsoms J., López-Moreno J.I., Alonso-González E., Deschamps-Berger C., Oliva M. (2024). Rain-on-snow responses to warmer Pyrenees. *Natural Hazards and Earth System Sciences* 24, 245–264. doi:10.5194/nhess-24-245-2024 | 🔓 CC BY | Rain on snow up to about 17 days a year in the high south-western Pyrenees. Comparison for our rain-on-snow counts. | accepted |
| `CAPOZZI-2025` | Capozzi V. et al. (2025). Historical snow measurements in the central and southern Apennine Mountains. *The Cryosphere* 19, 565–595. doi:10.5194/tc-19-565-2025 | 🔓 CC BY | Apennine snow climatology from 129 stations; pairs with the Apennine testing region (D-24). | accepted |
| `GARCIA-SELLES-2010` | García-Sellés C. et al. (2010). WeMOI and NAOi influence on major avalanche activity in the Eastern Pyrenees. *Cold Regions Science and Technology* 64(2), 137–145. doi:10.1016/j.coldregions.2010.08.003 | 🔒 | The Pyrenees as a boundary between oceanic and Mediterranean snow climates; the Western Mediterranean Oscillation drives eastern avalanche cycles. | maybe |
| `HERRERO-2016` | Herrero J., Polo M.J. (2016). *The Cryosphere* 10, 2981. ⚠ Title | 🔓 | Sierra Nevada, Spain: several mid-winter melt cycles. | maybe |

**Decision T2-4 — Greek snow climate, classified in tier 4.** Using Rucksack's own output (how often each problem occurs, crust events, rain-on-snow days), each Greek range is placed on the maritime-to-continental scale with the methods of `MOCK-2000`, `HAEGELI-2007` and `REUTER-2023`, and compared with the eastern Pyrenees and the Apennines. Testing regions and rule thresholds can then be weighted by snow climate rather than geography. Prior from Greek practitioners: the Avalanche Safety in Greece bulletins describe mid-winter wet-snow cycles, a rain → crust → wind → warming sequence, storm-dependent lee aspects and a fairly frequent persistent problem ([sources/avalanche-safety-greece.md](sources/avalanche-safety-greece.md), section 4).

### Rejected in tier 2

| Source | Reason |
|---|---|
| Xigaki, EGU 2011 (MODIS snow cover, Lefka Ori) | Conference talk only |
| Theologou I. (2017), NTUA MSc thesis on avalanches and transport networks (https://dspace.lib.ntua.gr/xmlui/handle/123456789/44558) | Off topic for the rules |
| Lebanon snowpack studies (Fayad et al. 2017 *ESSD* 9, 573; Alonso-González et al. 2021 *HESS* 25, 4455) | Snow water, not avalanches; covered by `FAYAD-2017` |
| Yildiz & Bulut 2024, Palandöken (Turkey) avalanche hazard map | A single-site modelling study |

---

## Greek sources

### VARDOUSIA-2025 — Vardousia avalanche accident report

- **Citation:** Κωνσταντάκης Γ., Δασκαλάκης Δ., Καραχάλιος Λ., Παναγάκος Α., Δημόπουλος Φ., Αρμογένης Γ., Λαζανάς Ν., Ροϊδούλιας Η. *Έκθεση ατυχήματος Βαρδουσίων στις 25/12/2025.* Volunteer team of mountain guides (ΣΕΟΒ) and EOOA instructors. Part 2 (cause analysis) by Α. Παναγάκος. 10 pp.
- **Access:** 🔓 Published by EOOA ([eooa.gr article 706](https://www.eooa.gr/portal/?view=article&id=706:%CE%B7-%CE%B5%CE%BA%CF%84%CE%B5%CE%BD%CE%AE%CF%82-%CE%B1%CE%BD%CE%B1%CF%86%CE%BF%CF%81%CE%AC-%CF%84%CF%89%CE%BD-%CE%B5%CE%B8%CE%B5%CE%BB%CE%BF%CE%BD%CF%84%CF%8E%CE%BD-%CF%84%CE%B7%CF%82-eooa-%CE%B3%CE%B9%CE%B1-%CF%84%CE%BF-%CF%84%CF%81%CE%B1%CE%B3%CE%B9%CE%BA%CF%8C-%CF%83%CF%85%CE%BC%CE%B2%CE%AC%CE%BD-%CF%83%CF%84%CE%B1-%CE%B2%CE%B1%CF%81%CE%B4%CE%BF%CF%8D%CF%83%CE%B9%CE%B1&catid=12)) and widely covered in the news ([To Vima](https://www.tovima.com/society/technical-report-sheds-light-on-deadly-avalanche-in-the-vardousia-mountains)).
- **Claims:** A human-triggered slab on a persistent weak layer of facets around crusts, on an ice bed surface, under a moist new-snow slab; wind secondary. Crusts and icy layers are common in Greek mountains.
- **Numbers we'd use:** All recorded in the case study: [case-studies/vardousia-2025.md](case-studies/vardousia-2025.md).
- **Applies to Greece:** It is Greek. It is the reference test case (D-27).
- **Status:** accepted.

### ASG — Avalanche Safety in Greece: bulletins and field table

- **Citation:** Avalanche Safety in Greece (mountain guides and instructors certified by ANENA / Mountain Safety Info; bulletins signed by Ν. Παρμάκης). Facebook page facebook.com/p/Avalanche-Safety-in-Greece-61552572482160, posts 2024–2026, read 2026-12-01. Also a one-page field table of the four avalanche problems, supplied by the author on 2026-12-01 (⚠ original post and date not recorded).
- **Access:** 🔓 public posts; the table is transcribed in the source file.
- **Claims:** Desk forecasts for mountainous Greece with danger levels, problems, aspects and elevations; 14 described mechanisms (M1–M14); field signs, terrain and durations for each problem.
- **Numbers we'd use:** All recorded in [sources/avalanche-safety-greece.md](sources/avalanche-safety-greece.md): 19 labelled bulletins (section 1), the mechanisms (section 2), the field table (section 5).
- **Applies to Greece:** It is Greek. Bulletins are test labels (A-25); mechanisms and field-table statements are candidate rules, unvalidated until tested.
- **Status:** accepted as a practitioner source (one team's judgement, not verified observations).

### PSIMMENOU-2017 — Avalanche risk on Olympus from satellite and weather data

- **Citation:** Ψυμμένου Δ. (2016/17). *Εκτίμηση κινδύνου για χιονοστιβάδες στον Όλυμπο με χρήση τηλεπισκοπικών και μετεωρολογικών δεδομένων.* MSc thesis, NTUA, programme "Environment and Development of Mountainous Areas"; supervisor K. Karantzalos. 87 pp.
- **Link:** https://dspace.lib.ntua.gr/xmlui/handle/123456789/44645
- **Access:** 🔓
- **Claims:** A terrain risk map of Olympus (slope, curvature, elevation, land cover) combined with rule-based weather risk, checked against recorded Olympus avalanches.
- **Numbers we'd use:** ⚠ To extract on a full read: its weather rules and thresholds, and its list of recorded Olympus avalanches (test cases and known avalanche spots).
- **Applies to Greece:** It is Greek. The closest precedent to Rucksack.
- **Status:** accepted.

### TICHAVSKY-2022 — Past avalanches and debris flows on Chelmos (tree rings)

- **Citation:** Tichavský R. et al. (2022). Occasional but severe: past debris flows and snow avalanches in the Helmos Mountains… *Science of the Total Environment*. PubMed 35931167. ⚠ Volume, DOI and open-access status.
- **Claims:** Tree rings of 123 Greek firs record past avalanches and debris flows, with an avalanche return period of about 14 years.
- **Applies to Greece:** It is Greek: the only long avalanche record found. Useful for known avalanche paths on Chelmos and as a plausibility check on how often large avalanches reach the forest.
- **Status:** accepted.

### ILIADIS — Avalanche potential and hazard on Olympus

- **Citation:** Ηλιάδης Κ. *Χιονολισθητικό δυναμικό και χιονολισθητική επικινδυνότητα του Ολύμπου.* AUTh, Department of Forestry, 118 pp. ⚠ Year; thesis or report.
- **Link:** catalogue record https://search.biodiversity-info.gr/ekby/Record/5857da4a3e91fc916a000018
- **Access:** catalogue only; see [papers-to-obtain.md](papers-to-obtain.md).
- **Status:** maybe (if a copy can be obtained).

### STYLLAS-2018 — Winter orographic precipitation on Olympus

- **Citation:** Styllas M.N., Kaskaoutis D.G. (2018). Relationship between winter orographic precipitation with synoptic and large-scale atmospheric circulation: the case of Mount Olympus, Greece. *Bulletin of the Geological Society of Greece* 52(1), 45–70. doi:10.12681/bgsg.14363
- **Access:** 🔓 (read 2026-11-29).
- **Claims:** Winter (Dec–Mar) rainfall at 8 low and mid-elevation gauges around Olympus (30–1,150 m), 1981–2000, against weather patterns. **No summit stations, no snow measurements, no freezing levels, no model comparison.**
- **Numbers we'd use:**
  - Mean winter rainfall (Table 2, p. 56): marine (east) side Katerini 220 mm (30 m), Lofos 353 mm (250 m), Vrontou 368 mm (182 m); continental (west) side Elassona 136 mm (270 m), Pythio 233 mm (709 m), Livadi 354 mm (1,150 m). The marine side is wetter and more variable (p. 56). On the continental side that's roughly 2.6× more between 270 and 1,150 m (our calculation, not the paper's).
  - **Heavy-precipitation patterns:** on the marine side, **SE flow** with lows over southern Italy and the Ionian (wettest winter 1996; pp. 45, 60–61, 67); on the continental side, **S–SW flow** with Genoa lows (1987; p. 59). Driest winter: a blocking high over the central Mediterranean (1990).
  - Stations above 700 m barely correlate with the large-scale pressure fields: **at height, local orographic processes dominate** (pp. 63, 66), which coarse model grids don't resolve.
  - Snow season on Olympus: from late October / early November to July (direct observations 2003–2017, p. 51). Tree line 2,400 m on the marine side, below 1,800 m on the continental side (p. 49).
- **Applies to Greece:** It is Greek. It can't calibrate summit precipitation, but it tells the rules which synoptic patterns load which side of Olympus, and supports D-13's caution that model precipitation at height is unreliable.
- **Status:** accepted.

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
| `DUST-SEARCH` | Search for Saharan-dust layers in seasonal snowpacks: albedo, accelerated melt, crust and sliding-surface formation (Alps, Pyrenees, Mediterranean studies) | 3 | Mechanism M8 of the Avalanche Safety in Greece bulletins (dust-ice layer as sliding surface, March 2026); not covered by tiers 1–2 |
| `NSIDC` | National Snow and Ice Data Center, snow basics (https://nsidc.org/) | 2 → teaching pages | Introductory snow science; also distributes the NOAA IMS snow cover we use. Tier 2 found research sources for every topic it covers, so it moves to the version-2 teaching pages. |

## Rejected

| Source | Reason |
|---|---|
| North American Public Avalanche Danger Scale (Statham et al. 2010) | EAWS covers Europe; comparison only |
| Canadian observation standards (OGRS 2016) | Not needed now; revisit for version-2 field-report forms |
| Bavarian matrix | Superseded by the EAWS Matrix; history only |
| ICAR rescue recommendations | Nothing on danger rating |
| Armstrong & Williams, *The Avalanche Book* (Fulcrum, 1986; rev. 1992) | Predates the problem framework and the EAWS matrix; covered by McCLUNG-2022 |
| avalanche.org, including its Avalanche Encyclopedia (https://avalanche.org/avalanche-encyclopedia/) | Not a rule source: about 255 short entries with no authors, dates or cited sources, and no reuse licence ("All content © 2017–2026 Avalanche.org"). Uses the North American problem set (see the mapping below). Kept as a model for the app's plain-language teaching pages in version 2, written in our own words. |
| REI (retailer advice) | Not a science source; maybe later for gear checklists |
| Outside Online (magazine) | Journalism; only a lead to real sources |

## North American ↔ European avalanche problems

Many Greek mountaineers learn from North American books and courses, so Rucksack's teaching pages map the two sets. Rucksack itself uses the EAWS problems (`EAWS-AP`, `CAAML-6`).

| North American | European (EAWS) |
|---|---|
| Storm slab, dry loose | New snow |
| Wind slab | Wind slab |
| Persistent slab, deep persistent slab | Persistent weak layers |
| Wet loose, wet slab | Wet snow |
| Glide avalanche | Gliding snow |
| Cornice fall | Cornices |
