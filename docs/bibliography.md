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

- **Citation:** European Avalanche Warning Services (EAWS). *European Avalanche Danger Scale.* ⚠ Revision year not printed; the PDF was created Feb 2019 and uploaded Sep 2022.
- **Link:** https://www.avalanches.org/standards/avalanche-danger-scale/ · PDF https://www.avalanches.org/wp-content/uploads/2022/09/European_Avalanche_Danger_Scale-EAWS.pdf
- **Access:** 🔓 free to read; no licence stated.
- **Claims:** Five levels, 1 Low to 5 Very high. Each is described by how easily avalanches are triggered (high or low additional load), how widespread the trigger points are, and the size and number of natural avalanches.
- **Numbers we'd use:** Typical share of a winter at each level: about 20% at level 1, 50% at level 2, 30% at level 3, a few days at level 4. Used as a sanity check on how often Rucksack issues each level over a season.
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
- **Numbers we'd use:** The full cell table. ⚠ Not yet transcribed: read it from the 2025 PDF directly, then encode it as data in the rules engine.
- **Applies to Greece:** Directly, as the final step of every assessment.
- **Status:** accepted.

### MULLER-2025 — The EAWS Matrix, Part A

- **Citation:** Müller K., Techel F., Mitterer C. (2025). The EAWS matrix, a decision support tool to determine the regional avalanche danger level (Part A): conceptual development. *Natural Hazards and Earth System Sciences* 25, 4503–4525. doi:10.5194/nhess-25-4503-2025
- **Access:** 🔓 CC BY 4.0.
- **Claims:** Why the matrix is built as it is, and the definitions of its classes.
- **Numbers we'd use:** The class definitions behind each input. ⚠ Sections to be cited on full read.
- **Applies to Greece:** Directly.
- **Status:** accepted.

### TECHEL-2026 — The EAWS Matrix, Part B

- **Citation:** Techel F., Müller K., Marquardt C., Mitterer C. (2026). The EAWS matrix … (Part B): operational testing and use. *NHESS* 26, 1161–1181. doi:10.5194/nhess-26-1161-2026
- **Access:** 🔓 CC BY 4.0.
- **Claims:** How forecasters actually use the matrix in operations, and where they disagree.
- **Numbers we'd use:** ⚠ To be extracted on full read: how consistently cells are used in practice.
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
- **Claims:** Five sizes, defined by length, volume, runout and destructive potential.
- **Numbers we'd use:** For example, size 2 is 50–200 m long and about 10³ m³; size 4 is 1–2 km and about 10⁵ m³. ⚠ Full table to transcribe.
- **Applies to Greece:** Directly. Greek slopes are often short, which caps the possible size; terrain traps raise the consequences regardless of size (see Vardousia).
- **Status:** accepted.

### EAWS-SF — Snowpack stability and frequency

- **Citation:** EAWS. *Snowpack stability and frequency.*
- **Link:** https://www.avalanches.org/standards/snowpack-stability-frequency/
- **Access:** 🔓 free.
- **Claims:** Defines the stability classes and the frequency classes.
- **Numbers we'd use:** Class definitions only. It explicitly gives **no numeric thresholds for frequency**, so Rucksack must set and justify its own proxies in tier 3.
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
- **Claims:** ⚠ Not yet read. Rules for the size of forecast regions and how long a forecast is valid.
- **Numbers we'd use:** To be extracted; it decides how Rucksack draws its Greek regions.
- **Applies to Greece:** Directly.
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

- **Citation:** Fierz C., Armstrong R.L., Durand Y., Etchevers P., Greene E., McClung D.M., Nishimura K., Satyawali P.K., Sokratov S.A. (2009). *The International Classification for Seasonal Snow on the Ground.* IHP-VII Technical Documents in Hydrology No 83, IACS Contribution No 1, UNESCO-IHP, Paris. ⚠ Confirm the author list against the title page.
- **Link:** https://cryosphericsciences.org/publications/snow-classification/ · https://unesdoc.unesco.org/ark:/48223/pf0000186462
- **Access:** 🔓 free; no licence stated.
- **Claims:** The standard classes for grain shape (e.g. faceted grains, depth hoar, surface hoar, melt forms), hardness, density, wetness and liquid water content.
- **Numbers we'd use:** Class names and codes for the simple snow model's layers and for field reports in version 2. Hand-hardness classes (F, 4F, 1F, P, K, I) as used in the Vardousia report.
- **Applies to Greece:** Directly.
- **Status:** accepted.

### TECHEL-2020 — Stability, frequency and size vs. danger level

- **Citation:** Techel F., Müller K., Schweizer J. (2020). On the importance of snowpack stability, the frequency distribution of snowpack stability, and avalanche size in assessing the avalanche danger level. *The Cryosphere* 14, 3503–3521. doi:10.5194/tc-14-3503-2020
- **Access:** 🔓 CC BY 4.0.
- **Claims:** The data behind the matrix. The frequency of the weakest points rises with danger level; size separates the levels mainly at 3 and above.
- **Numbers we'd use:** Its data-driven look-up table, to cross-check the matrix cells. ⚠ To extract on full read.
- **Applies to Greece:** The method transfers; the data are Swiss.
- **Status:** accepted.

### SCHWEIZER-2020 — Avalanche occurrence vs. danger level

- **Citation:** Schweizer J., Mitterer C., Techel F., Stoffel A., Reuter B. (2020). On the relation between avalanche occurrence and avalanche danger level. *The Cryosphere* 14, 737–750. doi:10.5194/tc-14-737-2020
- **Access:** 🔓 CC BY 4.0.
- **Claims:** The number of avalanches per day rises strongly with danger level.
- **Numbers we'd use:** Expected avalanche activity per level, as a plausibility check. ⚠ To extract.
- **Applies to Greece:** The pattern transfers; the absolute numbers are Swiss.
- **Status:** accepted.

### SCHWEIZER-2021 — Danger-level characteristics from field observations

- **Citation:** Schweizer J., Mitterer C., Reuter B., Techel F. (2021). Avalanche danger level characteristics from field observations of snow instability. *The Cryosphere* 15, 3293–3315. doi:10.5194/tc-15-3293-2021
- **Access:** 🔓 CC BY 4.0.
- **Claims:** Characterises each level by whumpfs, shooting cracks, stability class and new-snow height.
- **Numbers we'd use:** **New-snow height typical of each level.** It is one of the few direct links between something we can compute and the danger level. ⚠ To extract.
- **Applies to Greece:** Swiss data; to be checked against Greek cases and the analogue regions in tier 4.
- **Status:** accepted.

### SCHWEIZER-2003 — Snow avalanche formation

- **Citation:** Schweizer J., Jamieson J.B., Schneebeli M. (2003). Snow avalanche formation. *Reviews of Geophysics* 41(4). doi:10.1029/2002RG000123. ⚠ Confirm the article number (1016).
- **Access:** 🔒 Wiley/AGU; an author copy circulates.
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

- **Citation:** Lanzanasto N., Trachsel J., Knerr J., Legner S., Mütschele F. (2023). Standardizing avalanche information: an overview of CAAML version 6 for EAWS bulletins. *Proc. International Snow Science Workshop 2023*, Bend OR, 1550–1551. Schema: http://caaml.org/Schemas/BulletinEAWS
- **Access:** 🔓 free. ⚠ Schema version and licence not verified (caaml.org refused the connection).
- **Claims:** Each problem carries its type, aspects, elevation bounds, valid time, stability, frequency and avalanche size.
- **Numbers we'd use:** The field names and value lists, as Rucksack's output format and for reading the test bulletins.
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
| `PEREZ-2022` | Pérez-Guillén et al. 2022, automated danger-level prediction, *NHESS* 22, 2031–2056 (🔓) | 4 | Closest benchmark (72–78% correct). ⚠ Confirm author list |
| `REUTER-2022` | Reuter et al. 2022, avalanche problem types from snow-cover simulations, *Cold Regions Sci. Technol.* 194, 103462 | 3 | Rules that derive problem types from a simulated snowpack. ⚠ Open access not verified |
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
