# Rucksack — Gear pillar

Status: agreed design, 2026-11-28. Part of [product.md](product.md).

## Closet and catalog

- **G-01 — Gear closet.** Your items: category, brand, model, year/season, colourway, weight, price, your rating. Your own measured weight always wins over catalog values.
- **G-02 — Shared catalog, built by users.** The first person to own a model creates its catalog entry; later users pick it. Duplicates are merged; the author moderates at first. Grouping reviews by model is the point of the pillar.
- **G-03 — Photo recognition.**
  - An AI vision model reads logos, colourways and patterns (colourways change by season, which helps pin the year).
  - It returns brand, model, a year range and a confidence, with up to three candidates.
  - The user confirms with one tap, or enters the item by hand if there's no match.
  - Google's Cloud Vision web detection (matching web pages) can be added only if the AI model alone misses too much.
  - Google Lens has no public API, and services that scrape it are being sued, so they are not used.
- **G-04 — AI-checked manual entry.**
  1. Tidy the input: match the brand against the brands list, fix typos, make names consistent ("arcteryx alpha sv" → Arc'teryx · Alpha SV Jacket).
  2. Check the catalog first and offer an existing entry, to avoid duplicates.
  3. If nothing matches, search the web for that one product (restricted to the brand's site where possible), confirm it exists, and pull the maker's key specs with a link to the source.
  4. Show a short card for the user to confirm.

  One manufacturer page is fetched per product, then cached. Fetching on a user's request is fine; bulk crawling is not done. We respect robots.txt and text-and-data-mining opt-outs.
- **G-05 — Unverified specs.** Specs proposed by AI or taken from a single source are labelled "unverified" until a second user or a manufacturer source agrees. Every spec stores its source URL and date. Only facts are stored, never marketing text or product photos.
- **G-06 — Seeding.**
  - Brands: a one-off pull from Wikidata (CC0), tidied by hand, plus the UIAA certified-label brands once the UIAA gives permission. Users can add brands; the author reviews them.
  - Products: mainly from AI-checked entry, so the catalog grows from what people actually own.
  - With UIAA permission, the certified-product list is imported so safety gear (ropes, harnesses, helmets, crampons, carabiners) shows its certification.
  - No affiliate feeds at launch; they are a funding option for the freemium stage (Awin / Bergfreunde), only with written confirmation of catalog use.
- **G-07 — Catalog licence: ODbL.** Open, reusable with credit, improvements shared back.

## Category specs that matter

Examples, used for reviews and culprit inference:
- **Sleeping bag:** comfort and limit temperature (EN 13537 / ISO 23537).
- **Sleeping pad:** R-value (ASTM F3340).
- **Shell jacket:** waterproofness, breathability.
- **Boots:** crampon rating B0–B3.
- **Rope, harness, helmet, crampons, carabiners:** UIAA / EN certification.

## Reviews and notes

- **G-08 — Reviews as light or as detailed as the user wants.**
  - A thumbs up or down per system, an overall rating, free text, a voice memo (AI transcribes and analyses it), or an extended detailed report.
  - Structured ratings per category are offered, never required.
  - Every review records the activity (winter hike, ski tour, ice climb, alpine route) and effort level, plus the automatic weather (P-01).
- **G-09 — Culprit inference.**
  - A 👎 on a system ("cold at night") is a weak signal shared across that system's items.
  - AI narrows it down by comparing specs with the conditions (bag comfort temperature against the night's temperature, pad R-value against frozen ground), or from the voice memo. The user confirms.
  - It becomes a clear verdict only when it adds up across many trips and users.
  - If many users with the same or a similar product were happy in similar conditions, it works.
- **G-10 — Notes and reviews from the gear list at any time.**
  - Each closet item has a **Note** button (private, timestamped: "zip sticking", "re-proofed Oct 2026") and a **Review** button (public).
  - A review links to an activity if one is picked; otherwise a place and date can be added so weather can be attached.
  - Notes made over time can be turned into a review: AI summarises them, the user confirms.
- **G-11 — Usage counters.**
  - Each item adds up distance, hours, elevation gain, days and nights from the activities it was carried on.
  - Items can be retired with a reason (worn out, broken, lost, sold).
  - Reviews can quote usage ("delaminated after 420 km / 31 days"), which gives durability reviews something solid behind them.
  - Counters are private by default; a public review shows only the usage figure the user attaches.

## Later (version 2)

- **Gear browser:** organic reviews, "real weather comfort" (comfort against the conditions an item was actually used in), community favourites.
