# Instability thresholds: what marks a layer or a layer border as a sign of instability

Read 2026-12-29. These notes are for the profile column mark: one mark on the layer or the border that shows signs of instability, with no text, plus a later "More" explanation and an "instability signs" level (none / few / several / many). Every rule below is traced to the paper that owns it. **Unverified** marks a claim we couldn't check in a primary source. Quotes are kept to one short phrase per source.

**What we could and couldn't read.** Read in full: Simenhois & Birkeland 2006 (ISSW) and 2009 (CRST, pp. 210–213); Winkler & Schweizer 2008 (ISSW); van Herwijnen & Jamieson 2004 (ISSW); McCammon & Schweizer 2002 (ISSW); Jamieson & Schweizer 2005 (Avalanche News); Schweizer & Jamieson 2007 (CRST); Monti & Schweizer 2013 (ISSW); Monti et al. 2014 (CRST, pp. 82–85); Geldsetzer & Jamieson 2000 (ISSW); and Fierz et al. 2009 (sections 1.1, 1.4 and Appendix A tables). Read as web text, with summaries checked against the passages: Techel et al. 2020 (NHESS), Ross & Jamieson 2012 (J. Glaciol.) and Schweizer & Jamieson 2010 (Ann. Glaciol.). Not read: Gauthier & Jamieson 2008 (CRST; paywalled), Gauthier's 2007 thesis, Winkler & Schweizer 2009 (CRST; we read their 2008 ISSW version), van Herwijnen & Jamieson 2007 (CRST; we read the 2004 ISSW version), Jamieson 1999 (Avalanche Review), Schweizer 2002 (Avalanche Review, Rutschblock), Föhn 1987, the CAA OGRS (403, as in [report-form-benchmark.md](report-form-benchmark.md)) and SWAG (sold).

**Hand hardness index used below** (Fierz et al. 2009, Table 1.4; Schweizer & Jamieson 2007, p. 52): F = 1, 4F = 2, 1F = 3, P = 4, K = 5, I = 6. A "+" or "−" is ±⅓ (e.g. 4F+ = 2.3, 1F− = 2.7: Jamieson & Schweizer 2005, Table 1). An in-between step such as 4F-1F counts as 2.5.

---

## 1. Extended Column Test (ECT)

**Notation** (Simenhois & Birkeland 2009, p. 211): ECTPV propagates across the column while it is being isolated; ECTP## starts on tap ## and crosses the whole column on tap ## or ##+1; ECTN## starts on tap ## and doesn't cross on ## or ##+1; ECTX gives no fracture in 30 taps. The 2006 ISSW paper used an older notation (ECT I/P@↓D, with NP and PP), which the 2009 paper replaced.

**Correction: the "≤ 22 taps" rule is not Simenhois & Birkeland's.**
- Simenhois & Birkeland (2006, 2009) read the ECT as binary. ECTPV and ECTP mean unstable; ECTN "generally indicative of stable conditions" (2009, p. 211). There is **no tap cut-off**.
- The tap cut-off comes from **Winkler & Schweizer (2008 ISSW; 2009 CRST)**. In their 146 Swiss profiles, every correct unstable ECT result came at ≤ 21 taps, and every unstable result above 21 taps was a false alarm. Counting only ECTP ≤ 21 raised specificity from 0.79 to 0.82, with sensitivity unchanged at 0.83. They warn that the cut-off "might be specific to our dataset" (2008, p. 397).
- Simenhois & Birkeland (2009, p. 213) disagree. In their Colorado–New Zealand data, 9 of 68 unstable pits (13 %) had ECTP above 21 taps, so the cut-off would have added false-stable results.
- **Techel et al. (2020)** settle it with a larger Swiss data set. They found the best split between ECTP20 and ECTP22, and said this "agrees well" with Winkler & Schweizer. "ECTP ≤ 22" is therefore Techel's class boundary, not Simenhois's.
- Also note: the 2009 CRST title ends "…comparison with the **Propagation Saw Test**", not with the Rutschblock.

**Reported accuracy**
- Simenhois & Birkeland 2006 and 2009 (Colorado–NZ, one observer, 324 tests): 67 of 68 unstable slopes gave ECTP, and 252 of 256 stable slopes gave ECTN (TSS 0.97). SnowPilot data (311 tests, many observers): 118 of 125 unstable slopes gave ECTP (6 % false stable), and 33 of 186 stable slopes gave ECTP (18 % false unstable; TSS 0.76).
- ECTX: 37 of 45 (82 %) were on stable slopes, but 8 were on unstable ones. The authors advise doing another test after an ECTX (2009, p. 213).
- Known weak spots (2006, p. 81): the ECT can overstate instability under a thick hard slab, and it is poor for soft (F+ or softer) upper layers and storm-snow layers, where the shovel cuts through.

**Techel et al. 2020 classes** (Swiss data 2006–2019; base rate of unstable slopes 0.30):

| Class | ECT result | Share of unstable slopes |
|---|---|---|
| 1 poor | ECTP ≤ 13 (and ECTPV) | 0.60 |
| 2 poor–fair | ECTP 14–22 | 0.40 |
| 3 fair | ECTP > 22, or ECTN ≤ 10 | 0.27 |
| 4 good | ECTN > 10, or ECTX | 0.16 |

Failure layers less than 10 cm deep were put in class 4. Even class 4 occurred on unstable slopes (about 10 %).

Interpretation depends on the base rate: at danger level 1, false-unstable results outnumber correct-unstable ones. A second ECT helps most when the first result is class 2 or 3. Two ECTs agreed on the class 70 % of the time.

**Caveats.** Spatial variability: on one Colorado slope a grid of 24 pits gave ECTP in 17 and ECTN in 7, which matched a real change in the slab (2009, Fig. 4). Winkler & Schweizer found two adjacent ECTs picked the same critical layer in only 65 % of cases (2008, p. 398).

## 2. Compression Test (CT) and fracture character

**Score bands.** The bands easy 1–10, moderate 11–20 and hard 21–30 are used by van Herwijnen & Jamieson (2004, Fig. 5), following the Canadian guidelines. The bands' original source (CAA OGRS; Jamieson 1999) is **unverified**: we couldn't read it. CTV (failure during isolation) is score 0 in CAAML ([report-form-benchmark.md §1.7](report-form-benchmark.md)).

**Fracture character** (van Herwijnen & Jamieson 2004, Table 1; same categories in the 2007 CRST paper):
- PC, progressive compression: crosses the column in one tap, then the layer compresses gradually.
- RP, resistant planar: planar, but needs more than one tap to cross, or the block doesn't slide easily.
- SP, sudden planar: crosses suddenly in one tap and the block slides easily.
- SC, sudden collapse: crosses suddenly in one tap, with visible slope-normal displacement.
- B, non-planar break: an irregular fracture surface.

**What it predicts.** Data: 4621 fractures in more than 2200 CTs in the Columbia Mountains; on skier-tested slopes, the fraction of fracture layers that skiers triggered:
- By score: 0–6 taps 34 %, 7–12 taps 42 %, 13–18 taps 34 %, 19–24 taps 27 %, 25–30 taps 17 %.
- By character: PC 10 %, RP 8 %, **SP 43 %**, **SC 50 %**, B 3 %.
- Combined:
  - Easy range: SP 56 % and SC 48 %, against 6 % and 2 % for PC and RP.
  - Moderate range: SP 38 % and SC 42 %.
  - Hard range: SP 27 % and SC 19 %, and no PC, RP or B fracture there was ever the failure plane.
- Sudden fractures were mostly in persistent weak layers (FC, DH, SH). PC and RP were mostly in storm snow (PP, DF, RG).

**How score and character combine** (Winkler & Schweizer 2008, Swiss data):
- Rule: CT ≤ 13 taps = rather unstable; SC or SP = unstable; RP, PC, B or no fracture = rather stable.
- The CT scored high sensitivity (score 0.91, character 0.98) but poor specificity (0.45 and 0.22). Requiring both cut false alarms only partly: specificity 0.50, sensitivity 0.90.
- Their verdict: the CT's low specificity "cannot easily be compensated" (p. 396). The CT is a good detector of weak layers but over-warns.
- Schweizer & Jamieson (2010) likewise report a high false-alarm ratio for the CT.

## 3. Propagation Saw Test (PST)

**Rule.** Propagation in the weak layer is judged likely when a saw cut shorter than 50 % of the column starts a fracture that runs without interruption to the end of the column (End). Ross & Jamieson (2012, J. Glaciol. 58(208), 407–416) state this rule and attribute it to Gauthier (2007, PhD thesis, p. 156). We couldn't read Gauthier & Jamieson 2008 (CRST 51, 87–97) or the thesis, so the rule's original wording is **unverified**.

**Column.** 30 cm wide across the slope; upslope length the greater of 100 cm and the vertical depth of the weak layer. Ross & Jamieson cite Greene et al. 2009 (SWAG) for this, and Schweizer & Jamieson (2010) say the same.

**Accuracy.** Ross & Jamieson 2012: 247 standard PSTs were 76 % correct (TSS 0.61). Without tests done 1–3 days after an avalanche (n = 193), they were 84 % correct (TSS 0.71). Results SF (slab fracture) and Arr (arrest) are not propagation-likely.

## 4. Structural indices: lemons, yellow flags, threshold sum

Six things are checked. Three belong to a **layer** and three to an **interface** (the border between two layers):
- **Layer:** grain size, hardness, persistent grain type.
- **Interface:** grain-size difference, hardness difference, depth.

McCammon & Schweizer 2002 used a slightly different set (below).

| Source | Grain-size difference (interface) | Hardness difference (interface) | Weak-layer grain type (layer) | Weak-layer grain size (layer) | Weak-layer hardness (layer) | Depth (interface) | Other | Critical count |
|---|---|---|---|---|---|---|---|---|
| McCammon & Schweizer 2002 ("lemons"), Table 1 | ≥ 1 mm | ≥ 1 step | persistent | – | – | ≤ 1 m | weak-layer thickness ≤ 10 cm | 4–5 of 5 |
| Jamieson & Schweizer 2005 ("yellow flags", Columbia Mtns), Table 1 | > 0.5 mm | > 1 | persistent (SH, FC, DH) | > 1 mm | < 1F (3) | 20–85 cm | – | 5–6 of 6 |
| Schweizer & Jamieson 2007 (threshold sum), Table 3, unweighted | ≥ 0.75 mm | ≥ 1.7 | persistent (SH, DH, FC) | ≥ 1.25 mm | ≤ 1.3 | 18–94 cm | RB < 4 (7th variable) | ≥ 5 of 7; 4 transitional |
| Same, but 6 variables (no depth) | as above | | | | | – | RB < 4 | ≥ 4 of 6 |
| Monti & Schweizer 2013, Monti et al. 2014 (observed profiles) | ≥ 0.75 mm | ≥ 1.7 | persistent | ≥ 1.25 mm | ≤ 1.3 | ≤ 100 cm | – | 5–6 of 6 |

- **How the count works** (Jamieson & Schweizer 2005, p. 3). Flag each layer for its three layer properties, and each interface for its three interface properties. An interface's count is its own flags plus the flags of whichever adjacent layer has more (0–6). The profile's index is the highest count of any interface. Ties are possible. For crusts without a grain size, use 1 mm.
- **Which layer is the weak one at an interface** (Schweizer & Jamieson 2007, p. 52): the layer with the lower hardness index; if equal, the one with larger grains; if still equal, the lower layer. Monti et al. 2014 assign the interface flags to the softer adjacent layer in the same way.
- **Weighted version** (Schweizer & Jamieson 2007, Table 3):
  - Weights: RB 2; grain-size difference 1; weak-layer grain size 1; hardness difference 1; weak-layer hardness 0.5; persistent 0.5; depth 0.5.
  - Reading: ≥ 3.5 mostly unstable; 3.5–4 transitional ("fair"); 0–3 mostly stable.
  - Best model: 6 weighted variables plus depth as a second split. ≥ 4.5 is unstable, and 3–4 is unstable only if depth is 34–78 cm. Accuracy 77 % on the learning set, 65 % on the test set, 68 % cross-validated; false-stable rate 35 %.
- **When the weak layer is unknown** (no test, which is our case for structure alone) (Schweizer & Jamieson 2007, §4.2):
  - Detection is weaker. With the critical layer unknown, the stability rating matched for about 53 % of Swiss and 62 % of Canadian profiles. The method also flagged 43–55 % more layers than were observed.
  - Thresholds re-fitted for finding layers (Table 7):
    - Switzerland: grain size ≥ 1.125 mm; hardness ≤ 1.5 (F to 4F); grain-size difference ≥ 1.125 mm; hardness difference ≥ 1.5; persistent; depth 13–89 cm.
    - Canada: grain size ≥ 1.2 mm; hardness ≤ 2.7 (1F−); grain-size difference ≥ 0.7 mm; hardness difference ≥ 1.3; persistent; depth 19–86 cm.
- **Reported accuracy of the counts**
  - Lemons: fracture planes had a median sum of 4 (Swiss) and 3.5 (Canadian); non-fracture Teton profiles had a median of 3. In 37 of 41 profiles (90 %) the bed surface had the maximum sum. All 9 false-stable profiles (RB 6–7) still had sums of 4–5.
  - Yellow flags: 5–6 flags were found on 67 % (learning set) and 75 % (test set) of skier-triggered slopes; untriggered slopes had ≤ 4 flags in 59 % and 66 %.
  - Winkler & Schweizer 2008: as a stand-alone stability call, the threshold sum had sensitivity 0.86 but specificity only 0.38. It agreed with other tests on the critical layer in only 13–33 % of cases.
- **Relative threshold sum (RTA)**, Monti & Schweizer 2013 (ISSW, 339–343):
  - Method: the same six variables, standardised within the profile. Each is turned into a z-score, scaled to 0–1 and summed, and the sum is scaled to 0–1 again. A layer above 0.8 is a potential weak layer.
  - Result: on 107 profiles from skier-triggered slopes, sensitivity 0.85 and specificity 0.89, against 0.67 and 0.86 for the threshold sum.
  - Limit: the RTA finds the weakest layer of each profile but gives "no absolute estimate" of how weak it is. It ranks layers within one profile and says nothing about stability.
- **Caveats.** All these sets are fitted to dry snow and skier triggering, in the Columbia Mountains, the Swiss Alps or the Tetons. Jamieson & Schweizer (2005) say they "may not be relevant" for other triggers or less detailed profiles. One pit is a point sample, but structure is thought to vary less across a slope than test scores do (McCammon & Schweizer 2002; Jamieson & Schweizer 2005).

## 5. Rutschblock (score and release type)

- **Thresholds.**
  - RB score < 4 (RB1–RB3) is the critical range in the threshold sum (Schweizer & Jamieson 2007, Table 3). Winkler & Schweizer (2008) also count RB ≤ 3, and only the release type "whole block" as unstable.
  - Schweizer & Jamieson (2010) combine the two. Score ≥ 4 with a partial release was very likely stable (99 %). A low score *or* a whole-block release flagged unstable slopes in 94 % of cases.
- **Accuracy** (Winkler & Schweizer 2008, Table 3):
  - Score alone: specificity 0.90, sensitivity 0.78. Release type alone: 0.84 and 0.78.
  - Score *or* whole block: 0.75 and 0.94. Score *and* whole block: 0.99 and 0.61.
  - The study's slope rating partly used the RB, which flatters these numbers.
- **Comparison with the ECT.** Techel et al. (2020) found the RB discriminated better than the ECT at the extremes. Shares of unstable slopes by RB class were 0.76, 0.53, 0.25 and 0.11. The RB class cut-offs are in their Fig. 2, which we couldn't read (**unverified**).
- **Step definitions.** The RB1–RB7 loading steps and the release types (whole block, most of block, edge only) come from Föhn 1987 and Schweizer 2002, neither of which we could read. The step-by-step definitions are **unverified** here; CAAML stores RB1–RB6, with RB7 as `noFailure`.

## 6. Typical hand hardness by grain type

**No standard defines one.** Fierz et al. 2009 define hardness only as a hand-test index (Table 1.4) and give grain types qualitative "common effect on strength" notes (Appendix A):
- Surface hoar: "fragile, extremely low shear strength".
- Ice layers (IFil): strong, but strength decays once the snow is wetted.
- Rain crust (IFrc) and sun crust (IFsc): "thin breakable crust", so not necessarily I.
- Melt-freeze crust (MFcr): strength rises with the number of melt-freeze cycles; melt forms are weaker when wet.
- FC and DH can grow in snow denser than about 300 kg/m³ (wind slabs) as "hard" or "indurated" depth hoar. Faceted snow is therefore not always soft.

**Observed ranges.** Geldsetzer & Jamieson (2000, ISSW, pp. 121–127, Table 1) give the best primary data we found. They measured more than 5000 dry layers in the Columbia and Rocky Mountains.

| Grain type | Hand hardness range observed | Notes |
|---|---|---|
| PP | F− to P | almost all F− to 1F; only one layer at P |
| PPgp | F to P | |
| DF | F− to P+ | |
| RG | F to K+ | |
| FC | F− to K− | P is common (122 layers) |
| DH | F to K | |
| MFcr | 1F to K+ | mostly P to K |
| SH | not measured | layers too thin to sample |
| IF | not measured | excluded (data limited to four layers) |

**What this means for the app.**
- "PP at K or I" and "IF at F or 4F" never appear in the data. They break Fierz's descriptions too: ice is index 6 by definition, and PP is new snow.
- "FC at 4F" is ordinary, and "FC at P" is common. So "4F and ice" is wrong only when the *grain type* is IF and the hardness is soft, not the other way round.
- Treat these as plausibility warnings, not hard rules. They come from one region's data set, not a standard.

---

## Proposed rules for the app

This is our synthesis, not a published scheme. **Where the mark goes:**
- A test mark goes at the **failure depth** the observer recorded for that test.
- A structural mark goes on the **border** when the count was driven by interface flags. It goes on the **layer** chosen as the weak layer by the Schweizer & Jamieson 2007 rule (softer, then coarser, then lower).

| Input in the app | Mark (sign of instability) | Weaker sign (counts toward "few") | No sign | Source |
|---|---|---|---|---|
| ECT: ECTV (= ECTPV), ECTP 1–30, ECTN 1–30, ECTX | ECTV; ECTP ≤ 22 (strongest at ≤ 13) | ECTP 23–30; ECTN ≤ 10 | ECTN > 10; ECTX; any failure < 10 cm deep | Techel et al. 2020; Winkler & Schweizer 2008/2009 |
| CT: CTV/CTE/CTM/CTH/CTN + taps + character (SC, SP, RP, PC, BRK) | SC or SP at CTV, CTE or CTM (≤ 20 taps) | SC or SP at CTH; CTE or CTM with no character recorded | RP, PC or BRK at any score; CTN | van Herwijnen & Jamieson 2004/2007; Winkler & Schweizer 2008 |
| PST: End/SF/Arr + cut length + column length | End with cut / column < 0.5 | End with cut ≥ 0.5 | SF; Arr; column shorter than max(100 cm, weak-layer depth) gives no mark, only a "test too short" note | Gauthier 2007 via Ross & Jamieson 2012; Greene et al. 2009 via Ross & Jamieson 2012 |
| RB: RB1–RB7 (+ release type, if added) | RB1–RB3, or whole-block release | RB4 with whole block (once release type exists) | RB4–RB6 with partial release; RB7 | Schweizer & Jamieson 2007, 2010; Winkler & Schweizer 2008 |
| Layers: hardness (F … I, in-between steps), IACS class, grain size (mm), depth | Interface count ≥ 5 of 6. Layer flags: grain size ≥ 1.25 mm; hardness ≤ 1.3 (in the app: **F** only; F-4F = 1.5 misses); persistent = FC, DH, SH. Interface flags: grain-size difference ≥ 0.75 mm; hardness difference ≥ 1.7 (in the app: **≥ 2 index steps**); depth ≤ 100 cm | Interface count 4 | ≤ 3 | Schweizer & Jamieson 2007 Table 3; Monti et al. 2014 Table 1; counting from Jamieson & Schweizer 2005 |
| Grain class vs hardness (validation, not a mark) | – | warn: PP or DF harder than P; IF softer than K; MFcr softer than 1F | – | Geldsetzer & Jamieson 2000; Fierz et al. 2009 Appendix A |

**Notes on the table**
- **Layer properties still unmapped.**
  - Crusts (MFcr, IF) without a grain size are counted as 1 mm (Jamieson & Schweizer 2005).
  - PPgp (graupel) is non-persistent in every scheme above.
  - Euregio's danger pattern GM9 treats buried graupel as a weak layer, so a separate note may be worth it.
- **Structural marks over-warn.** Their specificity is 0.38 as a stand-alone call (Winkler & Schweizer 2008). A structural mark alone should count as one "few"-level sign, never as "many".
- **"Instability signs" level.** Proposed: count the marks.
  - **none:** 0 marks and 0 weaker signs.
  - **few:** only weaker signs, or one structural mark.
  - **several:** at least one test mark, or a structural mark together with a test mark at another depth.
  - **many:** test marks from two different test types at the same depth (±10 cm), or ECTV/CTV, or a test mark plus observed whumpfs, cracks or recent avalanches.
  - This scale is ours. No source defines it. It follows Techel's finding that an extreme class plus agreement between tests is what moves the probability.
- **Single pit.** Every source warns that one pit is a point sample. Schweizer & Jamieson (2010) expect an error rate of at least about 5–10 % even from experienced observers, and suggest spacing a second test at least about 10 m away. The "More" text should say this.

---

## Sources

- Simenhois, R., Birkeland, K.W., 2006. The Extended Column Test: A field test for fracture initiation and propagation. Proc. ISSW 2006, Telluride, 79–85. https://arc.lib.montana.edu/snow-science/objects/issw-2006-079-085.pdf
- Simenhois, R., Birkeland, K.W., 2009. The Extended Column Test: Test effectiveness, spatial variability, and comparison with the Propagation Saw Test. Cold Reg. Sci. Technol. 59, 210–216. doi:10.1016/j.coldregions.2009.04.001. https://avalanche.org/wp-content/uploads/2018/08/09_CRST_Simenhois_ECT.pdf
- Winkler, K., Schweizer, J., 2008. Comparison of different snow stability tests including the extended column test. Proc. ISSW 2008, Whistler, 393–400. https://www.wsl.ch/fileadmin/user_upload/WSL/Mitarbeitende/schweizj/Winkler_Schweizer_ECT_ISSW2008.pdf (journal version: Winkler & Schweizer 2009, Cold Reg. Sci. Technol. 59, 217–226; not read)
- Techel, F., Winkler, K., Walcher, M., van Herwijnen, A., Schweizer, J., 2020. On snow stability interpretation of extended column test results. Nat. Hazards Earth Syst. Sci. 20, 1941–1953. https://nhess.copernicus.org/articles/20/1941/2020/
- van Herwijnen, A., Jamieson, B., 2004. Fracture character in compression tests. Proc. ISSW 2004, Jackson Hole, 182–191. https://arc.lib.montana.edu/snow-science/objects/issw-2004-182-191.pdf (journal version: van Herwijnen & Jamieson 2007, Cold Reg. Sci. Technol. 47, 60–68; not read)
- Ross, C.K.H., Jamieson, B., 2012. The propagation saw test: slope scale validation and alternative test methods. J. Glaciol. 58(208), 407–416. doi:10.3189/2012JoG11J192. https://www.cambridge.org/core/journals/journal-of-glaciology/article/propagation-saw-test-slope-scale-validation-and-alternative-test-methods/A2B6261AC3952557B18B284A5435CAC3
- Gauthier, D., Jamieson, B., 2008. Evaluation of a prototype field test for fracture and failure propagation propensity in weak snowpack layers. Cold Reg. Sci. Technol. 51, 87–97 (not read)
- McCammon, I., Schweizer, J., 2002. A field method for identifying structural weaknesses in the snowpack. Proc. ISSW 2002, Penticton, 477–481. https://arc.lib.montana.edu/snow-science/objects/issw-2002-477-481.pdf
- Jamieson, B., Schweizer, J., 2005. Using a checklist to assess manual snow profiles. Avalanche News 72, 57–61. https://www.wsl.ch/fileadmin/user_upload/WSL/Mitarbeitende/schweizj/Jamieson_Schweizer_ChecklistProfiles_2005.pdf
- Schweizer, J., Jamieson, J.B., 2007. A threshold sum approach to stability evaluation of manual snow profiles. Cold Reg. Sci. Technol. 47, 50–59. doi:10.1016/j.coldregions.2006.08.011. https://www.wsl.ch/fileadmin/user_upload/WSL/Mitarbeitende/schweizj/Schweizer_Jamieson_Threshold_sum_approach_CRST_2007.pdf
- Monti, F., Schweizer, J., 2013. A relative difference approach to detect potential weak layers within a snow profile. Proc. ISSW 2013, Grenoble–Chamonix, 339–343. https://arc.lib.montana.edu/snow-science/objects/ISSW13_paper_P1-30.pdf
- Monti, F., Schweizer, J., Fierz, C., 2014. Hardness estimation and weak layer detection in simulated snow stratigraphy. Cold Reg. Sci. Technol. 103, 82–90. doi:10.1016/j.coldregions.2014.03.009. https://www.slf.ch/fileadmin/user_upload/WSL/Mitarbeitende/schweizj/Monti_etal_Hardness_estimation_WL_detection_2014.pdf
- Schweizer, J., Jamieson, J.B., 2010. Snowpack tests for assessing snow-slope instability. Ann. Glaciol. 51(54), 187–194. https://www.cambridge.org/core/journals/annals-of-glaciology/article/snowpack-tests-for-assessing-snowslope-instability/D9F4E1C8D8EFC93022F76CAF1DFD6930
- Fierz, C., et al., 2009. The International Classification for Seasonal Snow on the Ground. IHP-VII Technical Documents in Hydrology No. 83, IACS Contribution No. 1, UNESCO-IHP, Paris. https://cryosphericsciences.org/wp-content/uploads/2019/02/snowclass_2009-11-23-tagged-highres.pdf
- Geldsetzer, T., Jamieson, B., 2000. Estimating dry snow density from grain form and hand hardness. Proc. ISSW 2000, Big Sky, 121–127. https://arc.lib.montana.edu/snow-science/objects/issw-2000-121-127.pdf
- Not readable (follow-up): CAA OGRS 2016 (403), SWAG / Greene et al. 2009 and later editions (sold), Jamieson 1999 (Avalanche Review 18(1)), Schweizer 2002 (Avalanche Review 20(5)), Föhn 1987 (IAHS Publ. 162), Gauthier 2007 PhD thesis (University of Calgary)
