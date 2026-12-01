# Rucksack — contacts and requests

Everything that needs someone's permission, data or opinion (P-13). The author makes the contact; update the status as answers come in.

## Now (release 1)

| Who | Ask for | Why | Decision | Status |
|---|---|---|---|---|
| UIAA (safety label team) — https://theuiaa.org/safety-label/ | Export of, or permission to use, the certified-label database (brands, products, label numbers) | Seeding brands and showing certification on safety gear | G-06 | To do |
| Hellenic Rescue Team (ΕΟΔ) — https://hrt.org.gr/mountain-rescue.en.aspx | OK to list their 24-hour operations centre in SOS; interest in a partnership later | SOS screen | T-14 | To do |
| Hellenic Rescue Team (ΕΟΔ) — avalanche records (co-founder Ζ. Τρόμπακας is a lead) | Access to their records of Greek avalanche spots and accidents kept since 1976 (dates, mountains, locations, conditions, observations such as the April 1985 Olympus count); permission to use them, and on what terms (public or private) | Greek case studies, testing the rules on real Greek events, a map of known avalanche spots for the steep-slope marking | D-27, T-05, HRT-ARCHIVE | To do |
| ΕΟΑ Αθηνών (library or archive) | A copy of the Nov–Dec 1980 newsletter «Ένας κίνδυνος που υποτιμάται» | Greek historical source | EOA-1980 | Optional |
| Clubs, refuges, volunteer rescue teams (by mountain) | Agreement to receive SOS alerts for their area, and the contact to use | Curated organisation list | T-15 | To do |
| NOA (National Observatory of Athens) / meteo.gr — Vassiliki Kotroni and Konstantinos Lagouvardos (co-authors of the 2026 study of Greek mountain snow cover, bibliography `ALEXOPOULOS-2026`) | Access to station data (meteo.gr network; Chelmos 2,340 m, especially its wind record); interest in the project; any snow-depth or high-altitude observations | Real observations; validating the ridge-wind assumption (D-13, T2-2); Greek snow climate | D-13, D-16 | To do |
| Prof. Konstantinos Karantzalos, NTUA (supervisor of the Olympus avalanche-risk thesis, bibliography `PSIMMENOU-2017`) | The thesis data (risk map, list of recorded Olympus avalanches); interest in the project; any later Greek avalanche work | Greek precedent, Olympus test cases and avalanche spots | D-27, T-05 | To do |
| AUTh, Department of Forestry (library) | A copy of Ηλιάδης, «Χιονολισθητικό δυναμικό και χιονολισθητική επικινδυνότητα του Ολύμπου» | Olympus avalanche paths and hazard | `ILIADIS` | To do |
| AWSOME team — Tyrol avalanche warning service (Lawinenwarndienst Tirol / avalanche.report), https://gitlab.com/avalanche-warning | Introduce Rucksack and that it builds on `opensmeteo`, `openavy` and `snowpacktools`; advice on running the chain where there are no stations to correct against; interest in Greece as a Mediterranean test case. **Report two issues found:** (1) `snowpacktools` AVAPRO reads `propthrshnap` with `int()` but the template sets 0.32 (patch in `trial/patches/`); (2) `openavy` writes MeteoIO settings the 3.7.0 release doesn't accept (`TIME::filter1 = suppr` with `duplicates`; new `PSUM::ARG1::PERIOD` syntax). Also: AVAPRO needs pandas < 3 | Rucksack's snow model and avalanche problems stand on their code | D-35 | To do |
| Avalanche Safety in Greece (ANENA-certified guides; bulletins by Nektarios Parmakis) — info@avalanchesafety.gr, Facebook page | Their pit and field data (including the Vardousia data a guide posted in the 1 Feb 2026 comments); which bulletins rested on field visits; permission to quote their bulletins; whether they and their students would use the observations app | Greek test labels and mechanisms (A-25, [sources/avalanche-safety-greece.md](sources/avalanche-safety-greece.md)); first expert users of the app | D-24, D-36, O-01 | Asked for detailed data 2026-12-01; waiting |
| Kalavrita ski resort (Chelmos) and Parnassos ski centre | Their daily avalanche danger reports (Kalavrita lists problems and aspects); an archive or permission to record them daily | Greek resort-level labels next to the NOA Chelmos station | D-24, A-25 | To do |
| Hellenic Cadastre — data.ktimatologio.gr | Licence terms for the 5 m elevation model | Better slope angles on routes | T-05 | To do |
| Copernicus Data Space | Create a free account (no request needed) | Satellite snow cover and wet snow | D-16 | To do |
| A lawyer (GDPR / consumer law) | Quick opinion: SOS liability and disclaimer, location data, fetching manufacturer pages on request | Before launch | T-14, T-17, G-04 | To do |

## Before the SOS slice ships

| Who | Ask for | Decision |
|---|---|---|
| Google Play | The emergency exception for sending SMS automatically | T-14 |

## Only if we want it

| Who | Ask for | Decision |
|---|---|---|
| snowreport.gr (Cybex S.A., +30 210 361 7790) and camera owners (e.g. meteolive.gr) | Permission to archive or show webcam images | D-16 |
| Anavasi | Licence for their topographic maps | P-08 |

## Freemium stage (later)

| Who | Ask for | Decision |
|---|---|---|
| Open-Meteo | Commercial API plan | P-04 |
| Awin / Bergfreunde (and other outdoor retailers) | Affiliate programme, plus written confirmation that catalog use of the feed is allowed | G-06 |
| Strava | API access and review (more than 10 users) | T-20 |
| Garmin | Developer programme, once applications reopen | T-20 |
