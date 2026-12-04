# High-altitude weather stations (meteo.gr / National Observatory of Athens)

The list of stations comes from the user (2026-12-03). They're candidates for checking the model's ridge wind (A-27), and later its temperature and precipitation.

**Access**
- **Public files** for each station, at `https://penteli.meteo.gr/stations/<id>/`:
  - `NOAAMO.TXT` and `NOAAPRMO.TXT`: this month and last month, one row per day: mean, high and low temperature, rain, average wind, highest gust with its time, main direction;
  - `NOAAYR.TXT` and `NOAAPRYR.TXT`: this year and last year, one row per month.
  - Nothing older than last year is public.
- **Archive:** [meteosearch.meteo.gr](https://meteosearch.meteo.gr/) has the quality-checked history. It needs an account, and a user can download at most 30 files a day and 720 in all. The user has asked NOA for full access (2026-12-03).
- **Licence:** no terms of use are stated. Use the data for internal model testing only. Keep it out of git (`runs/stations/`), and ask NOA before using it in the app or publishing it.

**Winter wind screen** (2026-12-03, from the public yearly files for 2025 and 2026). Wind in km/h; "winter" is Dec 2025 – Apr 2026, plus Jan–Apr 2025 where present.

| Station id | Name in file | Elevation | Lat, lon (as printed) | Mountain | Record starts | Winter wind | Notes |
|---|---|---|---|---|---|---|---|
| `liakoura` | Liakoura | 2,457 m | 38.535, 22.622 | Parnassos, summit | Jul 2025 | **broken**: all zeros | The most exposed site, but its wind sensor never reads |
| `hercules` | Iraklis | 2,250 m | 38.545, 22.602 | Parnassos ski centre | before 2025 | **broken**: zeros, gusts of 330–398 km/h | Summer wind plausible (17–33 km/h monthly mean) |
| `drakolimni-grammos` | Drakolimni Grammou | 2,350 m | 40.368, 20.791 | Grammos, lake | Oct 2025 | **missing** | |
| `drakolimni-smolikas` | Drakolimni Smolika | 2,200 m | 40.090, 20.907 | Smolikas, lake cirque | Oct 2025 | **working, partial**: Dec–Jan good, Feb mean 2.7, Mar missing | Sheltered. First check: daily mean ≈ ICON-EU 10 m wind, ⅓ of W2; gusts ≈ W2's highest hourly mean (A-27) |
| `triggia` | (Triggia) | 2,204 m | 39.634, 21.394 | Southern Pindos | before 2025 | **missing**: zeros in winter | Summer wind present |
| `kaimaktsalan` | kaimaktsalan | 2,090 m | 40°54′N, 21°48′E | Voras (Kaimaktsalan) | before 2025 | **working Dec–Feb**, zeros Mar–Apr 2026 | Monthly means 13–19 km/h, gusts to 100 km/h |
| `sessi` | Sessi | 2,080 m | 37.60 N, longitude garbled | to check | Jan 2025 | **working** (Dec 2025 – Apr 2026); Feb–Apr 2025 missing | Gusts to 135 km/h |
| `drakolimni-tymfi` | Drakolimni Tumfis | 2,050 m | 39.994, 20.787 | Tymfi, lake | Oct 2025 | **working** | Gusts to 153 km/h (Feb 2026). On one of our six mountains |
| `parnassos1950` | Kelaria | 1,960 m | 38.3 N, 22.8 E (rounded) | Parnassos ski centre | before 2025 | **working**, both winters | Monthly means 11–16 km/h, gusts to 126 km/h |
| `vathistalos` | Bathustalo | 1,780 m | 38.569, 22.606 | Parnassos | before 2025 | **working** | |
| `seli` | Seli | 1,520 m | 40°36′N, 22°00′E | Vermio, Seli ski centre | before 2025 | **suspicious**: one 340 km/h gust (Dec 2025), otherwise plausible but low | Low site |
| `zireia` | (Zireia) | 1,520 m | 37.9 N, 22.4 E (rounded) | Ziria (Kyllini) | before 2025 | **working** | Low site |

**Reading**
- **Covers our test mountains:**
  - Parnassos: Kelaria and Vathistalos, both working;
  - Tymfi and Smolikas: lake stations, working since Oct 2025.
  - Nothing yet for Olympus, Vardousia or Chelmos.
- **Exposed ridge or summit sites have broken winter wind.** Liakoura reads only zeros and Iraklis gives zeros and impossible gusts, most likely from icing. The working stations are lakes in cirques or ski-centre sites, which are more sheltered than ridges.
- **Coverage of our test seasons:** the public files cover only 2025-26. 2023-24 and 2024-25 need the archive, and the lake stations only started in October 2025.
- **Next, with archive access:** 10-minute or hourly wind by direction for Kelaria, Vathistalos, Drakolimni Tymfi and Smolikas, Kaimaktsalan and Sessi. Compare it with the model winds (`trial/station_check.py`), separating shelter by direction from icing.
