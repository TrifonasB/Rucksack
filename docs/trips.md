# Rucksack — Planning and trips pillar

Status: agreed design, 2026-11-28. Part of [product.md](product.md).

## Before the trip

- **T-01 — A trip starts with a place and a future date.** Then gear list, friends, notes. Conditions for that place and date come from the Conditions pillar ([conditions.md](conditions.md)).
- **T-02 — Checklist templates.**
  - Trip type: day hike / hut / bivouac / tent.
  - Activity: hike / ski tour / ice / alpine.
  - Season: detected from the forecast. Winter conditions add the winter categories (crampons, axe, shovel, probe, transceiver if there's avalanche terrain, a warmer sleep system).

  Together these produce a category checklist. Users can save their own templates.
- **T-03 — Packing from the closet.** For each category, the user picks items they own. They see the total pack weight and its share of body weight (if given). The pack is checked against the trip, for example "no shovel or probe, but the route crosses avalanche terrain".
- **T-04 — Logistics.**
  - Calories: from duration, distance, elevation gain, pack weight and body weight (a default if not given), using established walking-energy formulas.
  - Water: about 0.5–1 L per hour, adjusted for the forecast temperature and effort.
  - Where to get water and food: springs, huts and refuges from OpenStreetMap plus ones users add, each with a "last confirmed" date (in winter, springs freeze and huts close).
  - In winter conditions, a reminder to carry fuel to melt snow.
- **T-05 — GPX upload and avalanche terrain.**
  - Slope angles from an elevation model. Route segments on slopes of 30–45°, or below them (exposed to slides from above), are marked in red.
  - Segments on **27–30°** are marked in amber, but only when a persistent weak layer or wet-snow problem is flagged for that date, band and aspect. The fatal Vardousia slab of 25 Dec 2025 released on 27–29° (see [bibliography.md](bibliography.md), B6).
  - **Terrain traps** below the route (gullies, bowls) are always marked where they can be detected, since a trap turned a modest avalanche deadly at Vardousia.
  - For the trip date, they are cross-checked against the hazard screen: "crosses NE slopes at 2,100 m while wind slab is flagged NE 1,900 m+".
  - The Copernicus 30 m model is used at first, with a stated note that it smooths and underestimates steep slopes. Switch to the Greek Cadastre 5 m model if its licence allows.
  - A per-route risk score in the style of Skitourenguru comes later.
- **T-06 — Notifications before the trip.**
  - From 7 days out, only when something changes: a hazard flag turns amber or red on the route's elevation bands and aspects; a storm, strong wind or jump in freezing level appears; conditions call for extra gear ("wind chill −20 °C, add goggles and a balaclava", "icy, crampons and axe").
  - A briefing 48 hours before, and a final check the evening before.
- **T-07 — Online route map.** Shows the route with the steep-slope marking and the hazard cross-check.
- **T-08 — Trip plan for safety.** Planned route, expected return time and a grace period, for check-in and overdue alerts (T-12).
- **T-09 — GPX export with warnings.** The route is exported as a GPX file with the warnings attached as waypoints and notes, for the navigation app the user carries offline. No offline base map of our own in release 1.

## On the trip

- **T-10 — No activity tracking.** Location is used only for safety: "where was the last recorded position?"
- **T-11 — Safety position pings.**
  - Only while a trip is active (from start until check-in).
  - A position every 15 minutes, adjustable.
  - Stored on the phone and sent as soon as there's any signal, latest position first.
  - Visible only to the user's emergency contacts, and only through an overdue alert or an SOS.
  - Deleted 72 hours after check-in.
  - inReach users can link their MapShare feed instead.
- **T-12 — Check-in and overdue alerts.** If the user hasn't checked in by the expected return time plus the grace period, their emergency contacts get the trip plan, the route, the last known position and the gear list.
- **T-13 — "Add report" button.** Captures the current location for a field report (snow observations, ECT stability tests). Community field reports are version 2; the button and its location capture come with this slice.

## SOS

Facts behind the design (2026-11-28):
- In Greece, mountain rescue is dispatched through 112 (Fire Service ΕΜΑΚ units). The Hellenic Rescue Team (ΕΟΔ) runs a 24-hour operations centre.
- A call or SMS to 112 sends the phone's location automatically (AML); SMS to 112 needs no registration.
- No app can send data straight into Greek 112: there's no interface for it.
- Clubs have no 24/7 emergency line.
- iPhone satellite SOS does not work in Greece. Pixel 9 and later (not the 9a) and Pixel Watch 4 do support it.
- Android and iOS forbid silent auto-dialling. Android lets an app send SMS by itself only for emergency apps approved by Google Play.

- **T-14 — The SOS screen.** One press opens it.
  1. **Call 112**, ready to dial — the primary action, largest on screen. The phone sends the location automatically.
  2. **Text 112**, ready to send in Greek and English, with coordinates, altitude, activity, and the type, location and injuries fields 112 asks for.
  3. At the same moment, automatically: **emergency contacts** and the **curated organisations that agreed** (T-15) get an SMS, push notification and email with a live-location link, the trip plan, the route, the gear being carried, and whether 112 has been called. Without a data signal, a plain SMS is sent: automatically if Google Play approves the emergency exception, otherwise ready for the user to send.
  4. **One-tap call** to the Hellenic Rescue Team's 24-hour centre (+30 2310 310649); 199 and 166 as secondary numbers.
  5. **Never** an automatic call or text to 112.
  6. **Disclaimer:** network only, not satellite, not a replacement for 112.
- **T-15 — Curated organisation contacts.**
  - A list the author maintains on the server, with a copy built into the app as a fallback.
  - Refuges, club sections, Hellenic Rescue Team branches and local volunteer teams.
  - Each entry has the mountains or area it covers, how to reach it (SMS, email, phone), and whether it has agreed to receive alerts.
  - Organisations that agreed are notified automatically; the others are only shown on the SOS screen as numbers to call.
  - Each organisation that agrees is a first step towards the partner programme.
- **T-16 — The user's own club** can be added as an optional notification, if the club gives a contact.
- **T-17 — Nearby responders (version 3), GoodSAM-style.**
  - Opt-in responders only, ideally with a certificate from their profile (first aid, mountain rescue, guide).
  - Responders share coarse location only while on an active trip, deleted after 72 hours.
  - An alert goes out only after the person in trouble has contacted 112 or confirmed they can't. It has a cancel/confirm step, a rate limit, and "help may be coming, don't put yourself in danger".
  - A data protection impact assessment (DPIA) and legal review before launch.

## After the trip

- **T-18 — Close-out.**
  - What you used, what you didn't, what you forgot.
  - One quick question per system you carried: "Sleep warm enough? Stayed dry? Feet OK?" (👍/👎).
  - An optional voice memo or a detailed review (G-08).
  - Culprit inference as in G-09.
- **T-19 — Activities are first-class records.** An activity is a finished outing, created from a plan (actual times and route replace the planned ones) or afterwards with no plan. Its real place and time drive the automatic weather, and the same close-out follows.
- **T-20 — How activities come in.**
  - Release 1: by hand (place, date, duration), or by importing a GPX or FIT file.
  - Later: Health Connect sync (check whether Garmin and Strava write routes there), Strava, Garmin once it reopens developer applications.
- **T-21 — Rule for imported data.**
  - Strava's terms allow its data to be shown only to the user it belongs to, so activity data pulled through Strava stays visible only to that user and never feeds community statistics or AI training.
  - A file the user exports themselves is their own data and can be shared if they choose.
  - What Rucksack adds (place, date, gear, review, Open-Meteo weather) can always be shared.
  - Re-check Strava's terms when this is built.
