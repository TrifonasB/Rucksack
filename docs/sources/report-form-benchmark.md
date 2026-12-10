# Report form benchmark: how other avalanche services build public field reports

Read 2026-12-10. This compares the Rucksack report form (Conditions; Snow pit & tests: `app/src/components/ConditionsForm.vue`, `PitForm.vue`, `app/src/lib/pit.js`) with the forms, schemas and exports of established services. It also checks our codes against the standards (EAWS, CAAML v6, the ECT papers). Every claim links to its source. **Unverified** marks a claim we couldn't trace to a primary source.

**What we could and couldn't read.** Read: the Euregio source code on GitHub, the Euregio incident export, the regObs API (code lists and OpenAPI document), records from the Avalanche Canada MIN API, the CAIC API, the CAAML v6 snow-profile XSD on GitHub, the EAWS standards and accident-parameter sheet, and the ECT papers. Not readable: caaml.org (connection reset), the Canadian OGRS PDF (403), SWAG 2022 (sold, not free), the SLF/White Risk and avalanche.org forms (JavaScript apps with no public schema), the Utah form (403), and the NATLEFS and LO.LA apps (not public).

---

## 1. Platforms

### 1.1 avalanche.report (Euregio Tyrol–South Tyrol–Trentino)

**Where observations come from.** The admin tool merges these sources (`ObservationSource` enum): `AvalancheWarningService`, `Observer`, `LwdKip`, `Lawis`, `LoLaObserver`, `LoLaKronos`, `Snobs`, `WikisnowECT`, plus webcams (`FotoWebcamsEU`, `Panomax`, `PanoCloud`), `RasBzIt` and `Wyssen` ([generic-observation.model.ts](https://raw.githubusercontent.com/albina-euregio/albina-admin-gui/master/src/app/observations/models/generic-observation.model.ts)).
- **Their own observers.** Stationary observers report every day if they can, between 6:00 and 8:00 or at midday. Mobile observers report whenever they have something relevant, by messenger or email. Selected mountain guides use the **NATLEFS** app, which is not public. Observers report new snow, snowdrift, alarm signs, released avalanches and a personal danger assessment. Surface hoar, graupel and the rain/snow line are also asked for. **Every report should give location, altitude or altitude band, aspect and slope angle. Coordinates and photos come second** ([handbook](https://avalanche.report/content/education/handbook/en.html)).
- **LAWIS has closed.** lawis.at says its official lifecycle has ended. Profiles and incidents now live on each warning service's own site ([lawis.at](https://lawis.at/)). The Alpenverein names **SNOBS** (snobs.live) as the successor. Anyone can register and upload a map location, a photo and a short, precise description. The signs most wanted are whumpfs, cracks and fresh avalanches; fresh wind slab, surface hoar and graupel are also wanted ([Alpenverein](https://www.alpenverein.de/artikel/snobs-unterstuetze-die-lawinenwarnung-mit-deiner-beobachtung_6cf2e376-1565-4662-8ca0-95ee2c5caed8)). snobs.live loads as the "LO.LA Kronos Tool", so SNOBS and `LoLaKronos` are probably one system (**unverified**). Its fields are not public.

**Normalised observation record (`GenericObservation`).** Fields: source, type (`SimpleObservation`, `Evaluation`, `Avalanche`, `Blasting`, `Closure`, `Profile`, `TimeSeries`, `Webcam`, `DrySnowfallLevel`), `aspect`, `elevation`, `elevationLowerBound`/`UpperBound`, `eventDate`, `reportDate`, `latitude`/`longitude`, `locationName`, `region`, `content` (free text), `stability`, `avalancheProblems[]`, `dangerPatterns[]`, `importantObservations[]`, `personInvolvement` and external images ([model](https://raw.githubusercontent.com/albina-euregio/albina-admin-gui/master/src/app/observations/models/generic-observation.model.ts)). Enums ([enums.ts](https://raw.githubusercontent.com/albina-euregio/albina-admin-gui/master/src/app/enums/enums.ts)):
- `ImportantObservation`: `SurfaceHoar`, `Graupel`, `StabilityTest`, `IceFormation`, `VeryLightNewSnow`, `ForBlog`
- `SnowpackStability`: `good`, `fair`, `poor`, `very_poor`
- `AvalancheProblem`: `new_snow`, `wind_slab`, `persistent_weak_layers`, `wet_snow`, `gliding_snow`, `cornices`, `no_distinct_avalanche_problem`
- `DangerPattern`: `dp1` … `dp10`
- `PersonInvolvement`: `Dead`, `Injured`, `Uninjured`, `No`, `Unknown`
- `AvalancheType`: `slab`, `loose`, `glide`. `IncidentAvalancheType` adds `cornice` and `unknown`
- `AvalancheSize`: `small`, `medium`, `large`, `very_large`, `extreme`. `IncidentAvalancheSize` adds the half steps (`small_medium` …) and `unknown`
- `Frequency`: `none`, `few`, `some`, `many`
- `Aspect`: `N` … `NW`

**Incident export (public, no login).** `GET https://avalanche.report/api/incidents?region=AT-07&seasonYear=2025` returns JSON ([documented on lawis.at](https://lawis.at/)). Each record is `{id, publishedAt, publicData}` ([sample](https://avalanche.report/api/incidents?region=AT-07&seasonYear=2025)). The full schema ([incident-report.model.ts](https://raw.githubusercontent.com/albina-euregio/albina-admin-gui/master/src/app/incidents/incident-report.model.ts)) includes:
- **Time and place:** `dateTime`; `timeAccuracy` (`exact`, `PT15M`, `PT30M`, `PT1H`, `PT2H`, `PT4H`, `PT6H`, `PT12H`, `P1D`, `P2D`, `P3D`, `unknown`); `latitude`/`longitude`; `locationAccuracy` (`exact`, `within15m`, `within30m`, `within100m`, `within250m`, `within500m`, `within1km` … `within50km`, `unknown`); `avalancheRegion`.
- **Avalanche:** `avalancheType`; `avalancheSize`; `relevantAvalancheProblem`; `startZoneAspect` with `startZoneAspectAccuracy` (`Accurate`, `Uncertain`); `startZoneElevation` with `startZoneElevationAccuracy` (`exact`, `within50m`, `within100m`, `within200m`, `unknown`); `startZoneIncline`; `startZoneMoisture` (`Dry`, `Moist`, `Wet`, `Unknown`); `startZoneTerrainType[]`.
- **Trigger:** `trigger` (`natural`, `person`, `explosives`, `vehicle`, `unknown`, + other); `remoteTriggering` (`Yes`, `No`); `natural` (`Natural`, `CorniceFall`, `Earthquake`, `IceFall`, `RockFall`); `person` (`PersonAccidental`, `PersonControlled`); `additionalLoad` (`Low`, `High`).
- **Weak layer:** `weakLayerGrainType1` (`PP`, `PPgp`, `DF`, `RG`, `FC`, `FCxr`, `DH`, `SH`, `MF`, `MM`); `weakLayerLocation` (`WithinNewSnow`, `AtInterfaceWithOldSnow`, `WithinOldSnowpack`, `NearTheGround`); `bedSurfaceStepped`.
- **Dimensions and debris:** `slabWidth`, `crownDepthAvg/Min/Max`, `avalancheLength`, deposit fields.
- **People:** `personInvolvement` (`Yes`, `No`, `Unknown`); `involvementsFatalitiesBurials` {`numberInvolved`, `fatalities`, `injuredSurvivors`, `uninjuredSurvivors`, `caughtOnly`, `fullyBuried`, `partlyBuriedHeadCovered`, `partlyBuriedHeadUncovered`, `partlyBuried`}; groups and victims, with gear, burial and rescue fields.
- **Analysis**, a three-way answer: `recentSlabAvalanches`, `signsOfInstability`, `recentLoading`, `criticalWarming`, each `Present` / `Absent` / `Unknown`.
- **Attachments:** `credit`, `caption`, `altText`, `public`, `attachmentCategory` (`Incident`, `Avalanche`, `Snowpack`, `Group`, `Person`, `Weather`).

**Snow profiles export.** `GET https://avalanche.report/profiles-app/api/profiles/export?format=zip&regions=AT-07&dateFrom=…&dateTo=…` ([lawis.at](https://lawis.at/)). Their profile editor is open source and records and exchanges CAAML 6 profiles ([profea-app](https://gitlab.com/albina-euregio/profea-app)).

**"Nothing observed".** The incident analysis has an explicit `Absent` next to `Unknown` ([model](https://raw.githubusercontent.com/albina-euregio/albina-admin-gui/master/src/app/incidents/incident-report.model.ts)). How NATLEFS and SNOBS handle it isn't public.

### 1.2 Norway: regObs / Varsom (most standardised public scheme)

A registration requires `GeoHazardTID` and `DtObsTime`; everything else is optional. Its parts are `ObsLocation`, `Attachments[]`, `DangerObs[]`, `AvalancheActivityObs2[]`, `AvalancheObs`, `SnowSurfaceObservation`, `WeatherObservation`, `CompressionTest[]`, `SnowProfile2`, `AvalancheEvalProblem2[]`, `AvalancheEvaluation3`, `Incident`, `GeneralObservation` and an `Anonymous` flag ([OpenAPI V5](https://api.regobs.no/v5/swagger/docs/V5)). Code lists come from [KdvElements](https://api.regobs.no/v5/KdvElements?langkey=2&isActive=true&sortOrder=true):

- **Danger signs** (`DangerObs`: one sign + comment per entry): 0 Not given, **1 No signs observed**, 2 Recent avalanches, 3 Whumpf sound, 14 Shooting cracks, 5 Large snowfall, 7 Quick temperature change, 8 Much water in the snow, 9 Recent snowdrift, 15 Glide cracks, 17 A blue or grey hue in the snow, 19 Intense snowmelt, 99 Other.
- **Snow surface** (`SnowSurfaceObservation`): `SnowDepth`, `NewSnowDepth24`, `NewSnowLine`, `SnowLine`, `HeightLimitLayeredSnow`, `SnowDriftTID`, `SurfaceWaterContentTID`, `SnowSurfaceTID`, `SkiConditionsTID`.
  - Drift: **0 Not observed**, **1 No snowdrift**, 2 Some, 3 Moderate, 4 Heavy.
  - Surface: 0 Not observed; 101 Very much loose snow (>30 cm); 102 Much loose snow (10–30 cm); 103 Some loose snow (1–10 cm); 61 Surface hoar on a hard surface; 62 Surface hoar on a soft surface; 50 Near-surface facets; 107 Crust; 105 Wind slab (hard slab); 106 Storm slab (soft slab); 104 Wet loose snow; 108 Other.
  - Water content: 0 Not observed, 1 No snow, 2 Dry, 3 Moist, 4 Wet, 5 Very wet, 6 Slush.
  - Ski conditions: Perfect, Very good, Good, Ok, Bad.
- **Weather**: `PrecipitationTID` (0 Not observed, **1 No precipitation**, 2 Drizzle, 3 Rain, 4 Sleet, 5 Snow, 6 Hail, 8 Freezing rain); `AirTemperature` (−50…50 °C); **`WindSpeed` as a number, 0–50 m/s**; `WindDirection` 0–359°; `CloudCover` 0–100 %.
- **Avalanche activity** (`AvalancheActivityObs2`, a summary of many avalanches): `EstimatedNumTID` (**1 No avalanche activity**, 2 One, 3 Few (2–5), 4 Several (6–10), 5 Numerous (10+)); a time window `DtStart`/`DtEnd`; `ValidExposition` (aspects); `ExposedHeight1/2` + `ExposedHeightComboTID`; `AvalancheExtTID` (loose dry, loose wet, dry slab, wet slab, glide, slush, cornice); `AvalCauseTID`; `AvalTriggerSimpleTID`; `DestructiveSizeTID`.
- **Single avalanche** (`AvalancheObs`): `DtAvalancheTime` is required, with `DtEarliestAvalancheTime` beside it. Also `Aspect`, `HeightStartZone`, `HeightStopZone`, `DestructiveSizeTID` (1 Small … 5 Extremely large, **9 Unknown**), `AvalancheTriggerTID` (10 Natural, 26 Human, 27 Vehicle, 23 Artificial test slope, 25 Explosives, **99 Unknown**), `AvalancheTID` (dry/wet loose, dry/wet slab, glide, slush flow, cornice, unknown), `TerrainStartZoneTID`, `FractureHeight`, `FractureWidth`, `RemotelyTriggered`, start and stop points, extent polygons.
- **Tests** (`CompressionTest`): `PropagationTID` (21 ECTPV, 22 ECTP, 23 ECTN, 24 ECTX, 11–15 CTV…CTN, 31–33 PST End/SF/Arr, 41 RB), `TapsFracture`, `TapsFullPropagation`, `FractureDepth`, `ComprTestFractureTID` (Q1–Q3, SP, SC, PC, RP, BRK), `StabilityEvalTID` (Good, Medium, Poor).
- **Assessment** (`AvalancheEvaluation3`): danger level 1–5; `ForecastCorrectTID` (correct, too low, too high, …).
- **Incident**: activity, people involved, injured or dead, safety gear (everyone, some, none), slope activity (ascending, descending, …).
- **Location**: `Latitude` and `Longitude` are required. **`Uncertainty` is an integer in metres** (from GPS in the app). There is also a location name and description.
- **Media**: each attachment has `Photographer`, `Copyright`, **`Aspect` (compass direction the photo faces)**, `Comment` and `IsMainAttachment`.

**"Nothing observed":** regObs separates **"not given / not observed"** (code 0) from **"observed: none"** (code 1) in signs, drift, precipitation and avalanche activity. This is the clearest model of the three states.

### 1.3 Avalanche Canada: Mountain Information Network (MIN)

- **Report types:** Quick, Avalanche, Snowpack, Weather and Incident. All sections of the Quick report are optional; each is a set of checkboxes, plus a comment and photos ([Buhler & Floyer, ISSW 2016](https://arc.lib.montana.edu/snow-science/objects/ISSW16_P2.21.pdf)). The FAQ says the Quick report is for anyone and takes "a few clicks"; the advanced reports assume AST 2 training. Posts go live unmoderated ([FAQ](https://www.avalanche.ca/mountain-information-network/faq)). Fatalities must not be posted; they go to the forecasters by email ([guidelines](https://www.avalanche.ca/mountain-information-network/submission-guidelines)).
- **Quick report options** (labels from the ISSW 2016 tables; API keys from [records](https://api.avalanche.ca/min/en/submissions/cbba896d-1760-11f1-9993-0a58a9feac02)):
  - `ridingQuality`: amazing, good, OK, terrible
  - `snowConditions`: crusty, deepPowder, hard, heavy, powder, wet, windAffected
  - `rideType` (terrain used) and `stayedAway` (terrain avoided): alpine slopes, convex slopes, cut blocks, dense trees, mellow slopes, open trees, steep slopes, sunny slopes
  - `weather`: cloudy, cold, foggy, stormy, sunny, warm, wet, windy
  - `avalancheConditions`: four red flags, namely slab avalanches today or yesterday; 30 cm+ new snow, significant drifting or rain in the last 48 h; whumpfing, drum-like sounds or shooting cracks; rapid temperature rise to near 0 °C or wet surface snow. API keys look like `avalancheConditionSlab` and `avalancheConditionTemp`.
- **Advanced reports** (observed keys, so the option lists are incomplete):
  - Avalanche: `avalancheOccurrenceDatetime`, `avalancheObservation` (e.g. `12hrsAgo`), `numberOfAvalanches`, `avalancheSize` (e.g. `"2"`, `"2.5"`; North American half sizes), `avalancheCharacter` (e.g. `windSlab`), `triggerType` (e.g. `skier`), `triggerSubType` (e.g. `remote`), `startZoneAspect[]`, `startZoneElevation`, `startZoneElevationBand` (e.g. `alp`), `startZoneIncline`, `slabThickness`, `slabWidth`, `runLength`, `vegetationCover` ([record](https://api.avalanche.ca/min/en/submissions/ba3e3834-16b5-11f1-9993-0a58a9feac02), [record](https://api.avalanche.ca/min/en/submissions/a64e9292-1734-11f1-9993-0a58a9feac02)).
  - Snowpack: `obsType: summary`, `siteAspect`, `siteElevation`, `surfaceConditions`, **`whumpfingObserved: false`, `crackingObserved: false`** (an explicit "no"), and a simplified test: `testInitiation` (e.g. `moderate`), `testFracture` (e.g. `sudden`), `testFailureDepth` ([record](https://api.avalanche.ca/min/en/submissions/e33ed230-1778-11f1-9993-0a58a9feac02), [record](https://api.avalanche.ca/min/en/submissions/8bc22dff-175b-11f1-9993-0a58a9feac02)).
  - Weather: `skyCondition`, `precipitationType: none` (an explicit "none"), `newSnow24Hours`, `precipitation24Hours`.
  - Incident: `groupActivity`, `groupSize`, `numberInvolved`, `numberCaughtOnly`, `numberFullyBuried`, `numberPartlyBuriedAbleBreathing`, `numberPartlyBuriedImpairedBreathing`, `numberInjured`, `terrainTrap[]`, `terrainShapeTriggerPoint`.
- **Location:** a point (`latitude`, `longitude`) plus the forecast region ([list](https://api.avalanche.ca/min/en/submissions?fromdate=2026-03-01&todate=2026-03-03)).
- **"Nothing observed":** in the Quick report, unticked means not reported, as in Rucksack; the study counts a section only if at least one box is ticked ([ISSW 2016](https://arc.lib.montana.edu/snow-science/objects/ISSW16_P2.21.pdf)). The advanced reports have explicit "no" and "none" values. One user wrote in a comment: "We saw no new avalanches today, but we didn't see much at all" ([record](https://api.avalanche.ca/min/en/submissions/cbba896d-1760-11f1-9993-0a58a9feac02)), which is exactly the gap between "saw nothing" and "didn't look".

### 1.4 Switzerland: SLF / White Risk

- The SLF asks the public for observed alarm signs, avalanches, **your own estimate of the avalanche danger**, or simply a picture. Reports go through an interactive form, the White Risk app or email. For the 17:00 bulletin they should arrive by 14:30 ([SLF](https://slf.ch/en/avalanche-bulletin-and-snow-situation)).
- Since December 2025 White Risk has a graphical avalanche report: mark the release point on a map, then add size and type. Photos and videos should show the whole avalanche and the release area ([WSL news, 2025-12-03](https://www.wsl.ch/en/news/new-to-white-risk-avalanche-reporting-made-easy/)).
- The public "current avalanches" map shows location (release point or top of the fracture line), size, type, **trigger type as the additional load needed** and moisture in the release zone. The data is unverified ([SLF current avalanches](https://www.slf.ch/en/avalanches/avalanches-and-avalanche-accidents/current-avalanches/)). No export or API is offered there.
- Exact option lists: **unverified** (the form is a JavaScript app).

### 1.5 USA: CAIC and avalanche.org centres

- **CAIC** (public API, [observation_reports](https://api.avalanche.state.co.us/api/v2/observation_reports?page=1&per=2&r[observed_at_gteq]=2026-03-01T00:00:00Z&r[observed_at_lteq]=2026-03-02T00:00:00Z)):
  - Report level: `saw_avalanche`, `triggered_avalanche`, `caught_in_avalanche` (booleans); `date_known`/`time_known` (`Known`, `Estimated`, `Unknown`); `is_anonymous`, **`is_anonymous_location`**; free-text avalanche, snowpack and weather sections; image assets with captions.
  - Snowpack: **`cracking`** (`None`, `Minor`, `Shooting`; `null` when not recorded) and **`collapsing`** (`None`, `Minor`, `Moderate`), values from the [API sample](https://api.avalanche.state.co.us/api/v2/observation_reports?page=1&per=50&r[observed_at_gteq]=2026-02-01T00:00:00Z&r[observed_at_lteq]=2026-02-15T00:00:00Z). A search snippet also lists "Moderate" for cracking (**unverified**).
  - Avalanches use the US codes: `type_code` (e.g. `SS`, `L`), `primary_trigger` (e.g. `N`, `AS`, `AR`), `secondary_trigger` (e.g. `u`, `c`, `y`), `relative_size` `R1`–`R5`, `destructive_size` `D1`–`D5` in half steps, `elevation` band (`<TL`, `TL`, `>TL`), `problem_type`.
  - So CAIC separates `None` (looked, nothing) from `null` (not recorded).
- **avalanche.org** lists six red flags: recent avalanche activity, collapse (whumpf), shooting cracks, rapid warming, heavy snowfall or rain, and wind loading ([avalanche.org](https://avalanche.org/avalanche-encyclopedia/snowpack/snowpack-observations/signs-of-instability-red-flags/)). The public form's fields and API (api.avalanche.org returns 401) are **unverified**.

### 1.6 EAWS standards

- **Avalanche problems:** five core ones (new snow, wind slab, persistent weak layers, wet snow, gliding snow), plus two optional ones (cornices, no distinct avalanche problem). The recognition signs for each are summarised in section 4 ([EAWS](https://www.avalanches.org/standards/avalanche-problems/)).
- **Avalanche size:** five classes ([EAWS](https://www.avalanches.org/standards/avalanche-size/)); details in section 4.
- **Accident parameters** (EAWS sheet, uploaded 2025-11). Light green marks the most important fields ([PDF](https://www.avalanches.org/wp-content/uploads/2025/11/Avalanche_accident_parameters_EAWS.pdf)):
  - **Avalanche type:** slab, loose snow, gliding, **unknown**.
  - **Size:** 1–5 + **unknown**.
  - **Moisture**, as a separate field for the release zone: dry, wet, **unknown**.
  - **Trigger:** natural, person, preventing control (explosives), vehicle, other, **unknown**. Person detail: ski, snowboard, snowshoe, foot. Plus remote triggering yes/no.
  - **Weak layer location:** within new and drifting snow, at the transition to old snow, in the old snow, close to the ground.
  - **Time accuracy:** exact, ±15 min … ±3 d, unknown. **Coordinate accuracy:** exact, ±15 m … ±50 km, unknown.
  - **Starting zone:** aspect (8 points), altitude, gradient, terrain type, fracture-line height.
  - **People:** victims fatal/injured/caught; degree of burial; rescued by; equipment; danger level of the bulletin in force.
- **No EAWS standard for public field observations** is listed on the standards page ([EAWS standards](https://www.avalanches.org/standards/)).

### 1.7 CAAML v6 snow profile

Read from the XSD on GitHub, version 6.0.3 ([CAAMLv6_SnowProfileIACS.xsd](https://raw.githubusercontent.com/caaml/caaml-snow-profile-iacs/master/CAAMLv6_SnowProfileIACS.xsd)). Note: `pit.js` writes `caamlVersion: '6.0.5'`; check that this version exists and differs only in ways that don't matter here.
- **ECT `testScore`:** `ECTPV`, `ECTP1`–`ECTP30`, `ECTN1`–`ECTN30`. **There is no ECTX value: ECTX is written as a `noFailure` element.**
- **CT:** `testScore` is an integer 0–30 *or* `CTV`/`CTE`/`CTM`/`CTH`. **CTN is `noFailure`.**
- **RB:** `testScore` `RB1`–`RB6`; **RB7 is `noFailure`**; `releaseType` `WB`, `MB`, `EB`.
- **PST:** `fracturePropagation` `End`, `SF`, `Arr`, plus `cutLength` and `columnLength`.
- **`fractureCharacter`:** Canadian list `SDN`, `SP`, `SC`, `RES`, `PC`, `RP`, `BRK`; Swiss `Clean`, `Rough`, `Irregular`; US `Q1`, `Q2`, `Q3`.
- **Hardness:** `F-` … `I`, including half steps such as `4F-1F`. **Wetness:** `D`, `D-M`, `M` … `S`.
- **Grain forms:** the Fierz main classes and subclasses (`PP` … `IFsc`, including `PPgp`, `SHsu`, `FCxr`, `MFcr`).
- **Aspect:** `N` … `NW`, `n/a`, or 0–360.

CAAML v6 covers profiles and bulletins. We found **no CAAML v6 schema for field observations** (avalanches, signs, weather); caaml.org could not be reached to check further.

---

## 2. Comparison table

"–" means not collected or not found. "?" means unverified.

| Data item | Rucksack | Euregio (obs / incidents) | regObs | MIN | SLF | CAIC | EAWS accident sheet |
|---|---|---|---|---|---|---|---|
| Signs of instability | whumpf, cracks, recent avalanches (multi-select, no "none") | alarm signs in free text; incidents: Present/Absent/Unknown | 12 signs + **No signs observed** + Not given | 4 red-flag checkboxes (quick); `whumpfingObserved`/`crackingObserved` true/false (snowpack) | alarm signs (fields ?) | cracking/collapsing None…Shooting; null = not recorded | Present/Absent/Unknown (via Euregio) |
| New snow | 0/5/10/20/30/50+ cm, no time window | new snow (handbook) | `NewSnowDepth24` cm, `NewSnowLine` | `newSnow24Hours` | ? | free text | – |
| Surface | powder, wind affected, crust, wet, ice, sastrugi, other | `SurfaceHoar`, `Graupel`, `IceFormation`, `VeryLightNewSnow` flags | 11 surface codes incl. surface hoar, near-surface facets + water content | crusty, deep powder, hard, heavy, powder, wet, wind affected | ? | free text | – |
| Wind / blowing snow | one "blowing snow" chip; wind words; 8 directions | snowdrift (handbook) | drift None/Some/Moderate/Heavy; wind **m/s**, direction ° | "windy" (quick) | ? | free text | – |
| Weather | sky 5 classes, precipitation + intensity, air temperature | – | precipitation 7 types incl. **No precipitation**; cloud %; air temperature | 8 day words (quick); sky, `precipitationType: none` (weather) | ? | free text | – |
| Avalanches seen | list {count, elevation, size 1–5, type 5, trigger 3, aspect} | type, size, trigger, remote, moisture, aspect (+accuracy), elevation (+accuracy), incline | activity summary (**No avalanche activity**, counts, time window) or single avalanche (time required, size + Unknown, trigger + Unknown, remote) | time, count, size (half steps), character, trigger + subtype (remote), aspect, band, slab dimensions | size, type, trigger (load), moisture, release point | `saw_avalanche`; D and R size, trigger codes, date/time known | type + unknown, size + unknown, moisture, trigger + unknown, remote |
| Incident / involvement | – | full incident model | `Incident` | Incident report | – (emergency lines) | `caught_in_avalanche`, involvement | full |
| Snowpack tests | ECT, CT, RB, PST (CAAML) | via profiles, `WikisnowECT` | ECT, CT, RB, PST, LBT + stability eval | simplified: initiation, fracture, depth | profiles (map) | in profile records | weak layer grain, location |
| Layers | thickness, hardness, marks / grain, wetness, size, density, temperatures | CAAML profiles (profea-app) | `SnowProfile2` | – | profiles | weak/slab layer fields | weak layer grain |
| Travel / riding quality | – | – | ski conditions 5 levels | riding quality 4; terrain used/avoided | – | – | – |
| Danger / stability judgement | none (by design) | personal danger assessment; `stability` good…very_poor | danger 1–5; forecast correct?; test stability eval | – | **own danger estimate** | – | bulletin level at the time |
| Location precision | GPS + optional blur | `locationAccuracy` classes | `Uncertainty` (m) | point | release point | `is_anonymous_location` | accuracy classes |
| Time precision | report time | `timeAccuracy` classes | avalanche time + earliest time | occurrence time + "how long ago" | ? | `date_known`, `time_known` | accuracy classes |
| Media | photo, video, voice | images; attachment caption, credit, alt text, category | photographer, copyright, **photo direction**, comment, main | photos | photos, video | images with caption | – |

---

## 3. Standard vocabularies, and where our values don't map

| Field | Our values | Standard to use | Problem |
|---|---|---|---|
| ECT result | `ECTN`, `ECTP`, `ECTX`, `ECTV` | CAAML v6: `ECTPV`, `ECTP{1-30}`, `ECTN{1-30}`, ECTX → `noFailure` ([XSD](https://raw.githubusercontent.com/caaml/caaml-snow-profile-iacs/master/CAAMLv6_SnowProfileIACS.xsd)) | See section 5. `ECTV` must be written `ECTPV`; the tap count has to be inside `testScore`, not separate; ECTX can't be a `testScore` |
| CT result | `CTV CTE CTM CTH CTN` + taps | integer 0–30 or `CTV/CTE/CTM/CTH`; CTN → `noFailure` | write the taps as the integer when known; CTN → `noFailure` |
| RB | `RB1`–`RB7` | `RB1`–`RB6`; RB7 → `noFailure`; `releaseType` WB/MB/EB | RB7 must become `noFailure`; release type missing |
| Fracture character | `SC SP RP PC BRK` | CAAML CND list adds `SDN` (sudden) and `RES` (resistant) | maps; consider adding SDN/RES as the simple choice (MIN asks only "sudden" or not) |
| Hardness, wetness, grains | F…I; D…S; main classes | CAAML / Fierz | map cleanly (subsets). `rucksackMarks` is our own extension, not CAAML |
| Avalanche size | 1–5 | EAWS 1–5 + **unknown** ([accident sheet](https://www.avalanches.org/wp-content/uploads/2025/11/Avalanche_accident_parameters_EAWS.pdf)); regObs 1–5 + 9 Unknown; North America D1–D5 in half steps | maps; no "unknown" |
| Avalanche type | slab, loose, **wet**, glide, cornice | EAWS: slab, loose, gliding, unknown, with **moisture separate** (dry/wet/unknown); Euregio incidents add `cornice` | "wet" mixes type and moisture: a wet slab is both. Split into type + moisture |
| Trigger | natural, human, explosive | EAWS: natural, person, preventing control, vehicle, other, unknown, plus remote yes/no; regObs: natural, human, vehicle, explosives, unknown; Euregio: natural, person, explosives, vehicle, unknown | rename human → person; add vehicle, unknown, remote |
| Aspect | 8 points | EAWS / CAAML `N`…`NW` | maps. regObs and MIN allow several aspects for one observation |
| Wind speed | calm, light, moderate, strong, extreme | regObs stores m/s (0–50). US/Canadian guidelines use classes C/L/M/S/X with km/h bounds (**unverified**: SWAG section 1.26 and OGRS couldn't be read) | our words have no defined bounds, so give each a km/h range in the help text |
| Sky | clear, few, broken, overcast, fog | regObs cloud % | no SCT ("scattered") step; "fog" is visibility, not cover. Mapping to regObs % is possible but loose |
| Precipitation | snow, graupel, mixed, rain + intensity | regObs: no precipitation, drizzle, rain, sleet, snow, hail, freezing rain | "graupel" has no regObs code (closest: hail); "mixed" ≈ sleet |
| Surface | powder, wind affected, crust, wet, ice, **sastrugi**, **other** | regObs surface codes; MIN snow conditions | **surface hoar, near-surface facets and graupel are missing.** "sastrugi" is used by no one else (fold into "wind affected"). "other" says nothing without a note |
| New snow | cm, no time window | regObs `NewSnowDepth24`; MIN `newSnow24Hours` | define the window (last 24 h) |
| "None" / "unknown" | not offered | regObs code 0 vs 1; CAIC `null` vs `None`; EAWS `unknown`; Euregio `Absent`/`Unknown` | see section 6 |

---

## 4. Education content a form can ask about directly

**Danger patterns.** Euregio teaches ten (`dp1`–`dp10`) ([danger patterns](https://avalanche.report/content/education/danger-patterns/en.html)):
1. Deep persistent weak layer
2. Gliding snow
3. Rain on snow
4. Cold on warm / warm on cold
5. Snowfall after a long cold period
6. Loose snow and wind
7. Shallow snow next to deep snow
8. Buried surface hoar
9. Buried graupel
10. Springtime situation

Their incident export tags each incident with patterns, e.g. `["dp6","dp1"]` ([export](https://avalanche.report/api/incidents?region=AT-07&seasonYear=2025)). The public shouldn't be asked to pick a pattern. **The observable facts behind them can be asked for:** rain on snow (GM3), surface hoar seen (GM8), graupel falling or in the snow (GM9), glide cracks (GM2), loose snow being blown (GM6), shallow and deep snow side by side (GM7).

**Recognition signs per problem** ([Euregio](https://avalanche.report/content/education/avalanche-problems/en.html), [EAWS](https://www.avalanches.org/standards/avalanche-problems/)):

| Problem | Signs to look for |
|---|---|
| New snow | critical new-snow amount, recent avalanches |
| Wind slab | wind signs and drift deposits, recent avalanches, shooting cracks, whumpfs |
| Persistent weak layer | whumpfs (typical, not always present); stability tests; long-running cracks; remote triggering |
| Wet snow | onset of rain, snowballs and pinwheels, small wet avalanches, deep foot or ski penetration |
| Gliding snow | glide cracks (they don't mean release is imminent) |

**Other alarm-sign lists:**
- regObs: the 12 danger signs in section 1.2, among them quick temperature change, much water in the snow, recent snowdrift, glide cracks, intense snowmelt ([KDV](https://api.regobs.no/v5/KdvElements?langkey=2&isActive=true&sortOrder=true)).
- avalanche.org: six red flags ([avalanche.org](https://avalanche.org/avalanche-encyclopedia/snowpack/snowpack-observations/signs-of-instability-red-flags/)).
- MIN: four red flags ([ISSW 2016](https://arc.lib.montana.edu/snow-science/objects/ISSW16_P2.21.pdf)).
- **Shared core:** recent avalanches, whumpf, shooting cracks, heavy new snow, wind drifting, rapid warming or rain.

**Avalanche sizes** ([Euregio](https://avalanche.report/content/education/avalanche-sizes/en.html)):

| Size | Name | Typical length | Volume |
|---|---|---|---|
| 1 | small | < 50 m | ~100 m³ |
| 2 | medium | 50–200 m | ~1,000 m³ |
| 3 | large | several hundred m | ~10,000 m³ |
| 4 | very large | 1–2 km | ~100,000 m³ |
| 5 | extremely large | > 2 km | > 100,000 m³ |

Size 2 is "the typical skier-triggered avalanche". Showing this table next to our size picker would help.

**Additional load** (EAWS glossary, used for the SLF trigger type) ([EAWS glossary](https://www.avalanches.org/glossary/)):
- **Low:** a single skier riding softly, a group spaced ≥ 10 m apart, or a snowshoer.
- **High:** skiers closer than 10 m, a snow machine, explosives, or a single person on foot.

---

## 5. ECT: what changed, and our codes

**The article.** [The Avalanche Review, 2020-11-04](https://theavalanchereview.org/ect-test-update/) (Techel, Birkeland, Chabot, Earl, Moner, Simenhois) doesn't change the test or the notation. **It changes the interpretation.** The tap count matters as much as P/N:
- ECTP in fewer than 14 taps was the most unstable result (about 60 % unstable sites against a 32 % base rate).
- ECTP above 22 taps and ECTN at 8 taps or fewer are "intermediate".
- ECTN above 8 taps and all ECTX go with stability.
- They propose the classes **poor** (ECTP, low to moderate taps), **fair** (ECTP with high taps, or ECTN with low taps) and **good** (ECTN with moderate or high taps, and all ECTX).
- A second ECT helps most when the first gave ECTP > 14 or ECTN < 10.
- The paper behind it is Techel et al. 2020, [NHESS 20, 1941](https://nhess.copernicus.org/articles/20/1941/2020/). It cites the US guidelines (Greene et al. 2016) for the codes. **ECTP requires propagation within one tap of crack initiation; otherwise it is ECTN.** avalanche.org likewise says ECTN under 10 taps can warrant caution ([avalanche.org ECT](https://avalanche.org/avalanche-encyclopedia/snowpack/snowpack-tests/extended-column-test/)).

**Notation** ([Simenhois & Birkeland 2009, CRST 59, p. 211](https://avalanche.org/wp-content/uploads/2018/08/09_CRST_Simenhois_ECT.pdf); CAAML v6 XSD):

| Code | Meaning | Taps |
|---|---|---|
| **ECTPV** (written ECTV in some US texts, e.g. the Avalanche Review article) | fracture propagates across the whole column while it is being isolated | none |
| **ECTP##** | fracture starts on tap ## and propagates across the column on tap ## or ##+1 | required (1–30) |
| **ECTN##** | fracture starts on tap ## but does **not** propagate across the column on ## or ##+1 | **required** (1–30) |
| **ECTX** | **no fracture** in the 30 taps | none |

**Our code is wrong** (checked in `app/src/lib/pit.js` on 2026-12-10):
- Line 12: `ECT_CODES = ['ECTN','ECTP','ECTX','ECTV'] // no fracture, propagates, partial, very easy` swaps the meanings of ECTN and ECTX. **ECTX = no fracture. ECTN = fracture without propagation, with a tap count.**
- Line 31: `testLabel()` drops the taps for `ECTN`. ECTN needs its tap count: the tap count is exactly what separates "fair" (≤ 8–10) from "good". (Dropping them for CTN and ECTV is right.)
- `toCaaml()` writes `result: 'ECTP'` and `testScore: 12` separately. CAAML v6 wants one `testScore` string (`ECTP12`). ECTX, CTN and RB7 should become `noFailure`, and `ECTV` should be `ECTPV`.
- Suggested help text: "ECTP: the crack crosses the whole column on the same or next tap. ECTN: a crack forms but doesn't cross. ECTX: no crack in 30 taps."

---

## 6. Findings for our form

### "Nothing ticked = nothing seen": what others do

**Nobody else relies on it alone for the signs that matter.**
- regObs has a separate **"No signs observed"**, **"No snowdrift"**, **"No precipitation"** and **"No avalanche activity"**, each distinct from "not given".
- CAIC stores `None` for cracking and collapsing, and `null` when the field wasn't filled.
- MIN's advanced reports store `whumpfingObserved: false` and `precipitationType: none`.
- Euregio's incidents use `Present` / `Absent` / `Unknown`; EAWS adds `unknown` to type, size, moisture and trigger.
- **Only MIN's Quick report works like ours** (unticked = unreported). One MIN user had to explain in free text that they saw no avalanches but didn't see much.

### ADD

| Priority | What | Why / who does it |
|---|---|---|
| High | **One "Saw none" chip per sign group** (signs; avalanches), exclusive with the others. Nothing ticked stays "not reported" | Turns absence into data for the model (O-16). regObs codes 1, CAIC `None`, MIN `false`. One extra button, not a "none" on every field |
| High | **Surface hoar, near-surface facets, graupel** in Surface | Danger patterns GM8 and GM9; Euregio `ImportantObservation`; regObs surface codes; SNOBS asks for them. Greek setups (crusts plus facets, M7) need them |
| High | **Rain on snow / rapid warming** and **glide cracks** as signs | MIN, avalanche.org and regObs all have warming; GM3 rain on snow is "the classic alarm signal" (Euregio); glide cracks in regObs and EAWS. Mechanism M3 and the field table (wet snow) |
| High | **Fix ECT semantics and CAAML output** (section 5) | Our stored data is wrong for ECTN/ECTX and won't validate against the XSD |
| Medium | Avalanche **moisture** (dry / wet), split out of type; **remote** trigger yes/no; **vehicle** trigger | EAWS accident sheet, Euregio, regObs, MIN |
| Medium | **When it released**: today / yesterday / earlier / unsure, or an earliest–latest window | regObs `DtEarliestAvalancheTime`; MIN `avalancheObservation`; EAWS time accuracy |
| Medium | **Location uncertainty in metres**: store the blur radius and GPS accuracy as numbers | regObs `Uncertainty`; EAWS and Euregio accuracy classes; CAIC anonymous location. Lets exports carry precision |
| Medium | **Minimal involvement block**: "Was anyone caught?" with counts caught / buried / injured / killed | MIN incident; regObs `Incident`; EAWS light-green fields. Greek accidents (Vardousia) are otherwise lost. Text must say: call 112 first |
| Medium | **Snow line** (elevation where continuous snow starts) | regObs `SnowLine`, `NewSnowLine`; cheap and useful for the Greek model |
| Low | Photo direction (compass) and caption | regObs attachment `Aspect`; Euregio attachment caption and category |
| Low | Blowing-snow amount (some / moderate / heavy) in details | regObs `SnowDriftTID` |
| Low | Simple test choice "sudden / not sudden" (`SDN` / `RES`) | CAAML CND list; MIN `testFracture` |

### CHANGE

- `ECT_CODES`: fix the comment; `ECTV` → `ECTPV` (or map on export); always keep taps for ECTN. Export `testScore` as `ECTP12`/`ECTN15`/`ECTPV`; write ECTX, CTN and RB7 as `noFailure`.
- Trigger `t_human` → `person` (EAWS and Euregio wording); add `unknown` *only* if the "saw none" approach is extended to "not sure".
- Avalanche type: drop `a_wet` as a type; use slab / loose / glide / cornice + moisture dry / wet.
- Wind words: give each a km/h range in the help text, or store m/s like regObs. The North American C/L/M/S/X bounds are **unverified**; check SWAG section 1.26 before copying them.
- New snow: label it "in the last 24 h".
- Surface `sastrugi` → fold into `wind_affected`. `other` → only with a note.
- Show the EAWS size table next to the size picker (section 4).

### DROP or demote

- **Sastrugi** as its own chip (no one else; adds nothing over wind affected).
- **Sky "few" vs "broken"**: neither regObs (cloud %) nor MIN (cloudy / sunny / foggy) splits cover this finely for the public. A 3-step choice (clear / partly / overcast) + fog is enough. Low value for the model.
- **Precipitation intensity**: not in regObs or MIN quick reports; keep only in details, or drop.
- Not to add: riding quality and terrain used/avoided (MIN). Useful for usage studies, not for snowpack modelling.

### OPEN QUESTIONS for the author

1. **"Saw none" chip:** accept one exclusive chip per group (signs; avalanches), or keep the strict rule and accept the gap? This is the biggest data-quality decision.
2. **Danger or stability judgement:** SLF asks for the user's own danger estimate, regObs asks "was the forecast right?", and Euregio observers give a personal assessment. Does the "observations, not judgements" rule stay for everyone, or is there an optional field for trained users?
3. **Incidents:** collect involvement counts in-app, or point people to rescue services and a later contact (as MIN does for fatalities)?
4. **Several aspects per avalanche observation** (regObs, MIN), or keep one per entry?
5. **Half sizes** (2.5, as in MIN and CAIC) or EAWS whole sizes only? We suggest EAWS whole sizes + unknown.
6. **Export target:** regObs-like JSON for observations, plus CAAML v6 for pits? There is no CAAML v6 schema for field observations, so the observation export will be our own JSON, with codes mapped to EAWS / regObs.

---

## Sources

- avalanche.report handbook: https://avalanche.report/content/education/handbook/en.html
- avalanche.report danger patterns: https://avalanche.report/content/education/danger-patterns/en.html
- avalanche.report avalanche problems: https://avalanche.report/content/education/avalanche-problems/en.html
- avalanche.report avalanche sizes: https://avalanche.report/content/education/avalanche-sizes/en.html
- Euregio incidents API: https://avalanche.report/api/incidents?region=AT-07&seasonYear=2025
- albina-admin-gui observation model: https://raw.githubusercontent.com/albina-euregio/albina-admin-gui/master/src/app/observations/models/generic-observation.model.ts
- albina-admin-gui enums: https://raw.githubusercontent.com/albina-euregio/albina-admin-gui/master/src/app/enums/enums.ts
- albina-admin-gui incident model: https://raw.githubusercontent.com/albina-euregio/albina-admin-gui/master/src/app/incidents/incident-report.model.ts
- albina-euregio GitLab projects (profea-app): https://gitlab.com/albina-euregio/profea-app
- LAWIS end-of-life notice and API pointers: https://lawis.at/
- Alpenverein on SNOBS: https://www.alpenverein.de/artikel/snobs-unterstuetze-die-lawinenwarnung-mit-deiner-beobachtung_6cf2e376-1565-4662-8ca0-95ee2c5caed8
- regObs code lists: https://api.regobs.no/v5/KdvElements?langkey=2&isActive=true&sortOrder=true
- regObs OpenAPI: https://api.regobs.no/v5/swagger/docs/V5
- regObs app source: https://github.com/NVE/regObs4
- MIN FAQ: https://www.avalanche.ca/mountain-information-network/faq
- MIN submission guidelines: https://www.avalanche.ca/mountain-information-network/submission-guidelines
- MIN API (list and records): https://api.avalanche.ca/min/en/submissions?fromdate=2026-03-01&todate=2026-03-03
- Buhler & Floyer, ISSW 2016: https://arc.lib.montana.edu/snow-science/objects/ISSW16_P2.21.pdf
- SLF reporting page: https://slf.ch/en/avalanche-bulletin-and-snow-situation
- SLF current avalanches: https://www.slf.ch/en/avalanches/avalanches-and-avalanche-accidents/current-avalanches/
- WSL news, White Risk avalanche reporting: https://www.wsl.ch/en/news/new-to-white-risk-avalanche-reporting-made-easy/
- CAIC API: https://api.avalanche.state.co.us/api/v2/observation_reports
- avalanche.org red flags: https://avalanche.org/avalanche-encyclopedia/snowpack/snowpack-observations/signs-of-instability-red-flags/
- avalanche.org ECT: https://avalanche.org/avalanche-encyclopedia/snowpack/snowpack-tests/extended-column-test/
- EAWS standards: https://www.avalanches.org/standards/
- EAWS avalanche problems: https://www.avalanches.org/standards/avalanche-problems/
- EAWS avalanche size: https://www.avalanches.org/standards/avalanche-size/
- EAWS glossary: https://www.avalanches.org/glossary/
- EAWS avalanche accident parameters: https://www.avalanches.org/wp-content/uploads/2025/11/Avalanche_accident_parameters_EAWS.pdf
- CAAML v6 snow profile XSD (6.0.3): https://raw.githubusercontent.com/caaml/caaml-snow-profile-iacs/master/CAAMLv6_SnowProfileIACS.xsd
- The Avalanche Review, ECT update (2020): https://theavalanchereview.org/ect-test-update/
- Techel et al. 2020, NHESS: https://nhess.copernicus.org/articles/20/1941/2020/
- Simenhois & Birkeland 2009, CRST: https://avalanche.org/wp-content/uploads/2018/08/09_CRST_Simenhois_ECT.pdf
- Not readable (listed for follow-up): OGRS 2016 (https://cdn.ymaws.com/www.avalancheassociation.ca/resource/resmgr/standards_docs/OGRS2016web.pdf, 403); SWAG 2022 (https://www.americanavalancheassociation.org/swag, sold); caaml.org (connection reset)
