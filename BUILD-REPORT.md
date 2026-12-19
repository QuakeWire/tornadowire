# TornadoWire — Build Report (Phase 1, local build)

Built 2026-12-18/19 from the detailed spec of 2026-12-17
(`tornadowire-detailed-spec-2026-12-17.md`), on Morgan's deploy
order of 2026-12-18. Status: **built and verified locally, ready to
deploy.** The GitHub repo does not exist yet (see launch steps).

## Counted totals vs spec

| Figure | Spec (verified Dec 12) | This build | Note |
|---|---|---|---|
| Archive records 1950–2025 | 73,458 | **73,458** | exact |
| Fatalities / injuries in file | 6,341 / 99,311 | **6,341 / 99,311** | exact |
| Event pages (F/EF2+ = 13,404, + fatal-at-any-rating = 203) | 13,607 | **13,607** | exact (rule recomputed from the data) |
| Unknown-rating records (mag −9) | 1,546 | **1,546** | exact |
| Days with ≥1 tornado | 12,998 | **12,998** | exact |
| Outbreak pages (≥40/day OR any EF5 day) | 190 | **190** | exact |
| State pages | 53 | **53** | 50 + DC + PR + VI |
| Year pages | 76 | **76** | 1950–2025 |
| On-this-day pages | 366 | **366** | |
| County pages | ~3,041 touchdown counties | **3,064** (3,045 touchdown + 19 path-only) | see join note |
| Total pages (sitemap URLs) | ~17,300–17,400 | **17,378** | in range |
| dist size | ~165–175 MB | **178.6 MB content** | see size note |

## County join (spec section 3, route (a))

Touchdown points falling outside every 20 m county polygon:
**393 of 73,458 — exactly the spec's counted figure.** Of those,
379 were assigned to the nearest polygon (largest distance 0.17°,
all coastal/border slivers) and **14 remain unassigned** — all
genuinely offshore or shoreline points (Gulf waters off LA/TX/FL,
Alaska and Hawaii coasts, Lake Michigan, Lake of the Woods, PR/VI
shores). Those 14 tornadoes appear on state, year, outbreak and
on-this-day pages, and get no county page. The +4 touchdown counties
vs the spec's 3,041 comes from the nearest-polygon fallback reaching
4 counties the spec's direct-only count did not. `ncei_check.py`
implements the route (b) cross-check against NCEI Storm Events
details files at the corrected path; a demonstration run for 1957
downloaded `StormEvents_details-ftp_v1.0_d1957_c20260323.csv.gz`
(930 NCEI tornado events) and found no same-date/same-rating
candidate for the one unassigned 1957 record (a Gulf waterspout
point) — NCEI corrections are left to the annual reconciliation, as
the spec provides.

## Size note

178.6 MB of file content vs the spec's 165–175 MB estimate (which
assumed the family's ~9.6 KB/page average). The overage is the
mandated full tables: county pages average 11.9 KB (full
chronological tables) and on-this-day pages 51.6 KB (every tornado
ever recorded on that date). Event pages average 8.2 KB. No content
was cut to chase the estimate; the site remains the family's most
comfortable against the 1 GB Pages cap. (Local `du` shows ~229 MB
purely from 4 KB block rounding across 17,392 small files; host
accounting uses content bytes.)

## Tests

`tests/verify_build.py`: **82 checks, 0 failures**, including
independent recounts of every page family from the source data,
canonical + disclaimer + no-split-word-CSS checks on a sample of
every page type, sitemap structure (4 sections in spec order:
core → states-counties → events → days; uniform build-date
lastmod), CNAME = tornadowire.net, no GA snippet while `ga_id` is
empty, and a full internal link check: **442,438 links, 0 broken**.

Spot-checked by reading rendered text, one of each type: homepage,
Joplin EF5 event page (158 deaths, Newton County, track SVG),
Harris County TX (243 tornadoes), Texas state page (9,610), 2011
year page sample via outbreak, April 27 on-this-day, April 27 2011
outbreak (210 tornadoes, 319 deaths, ranked 1st-busiest day),
watch-vs-warning guide, today page (preliminary label present).

Bugs found and fixed during the build: 6 county slug collisions
(independent cities vs their counties — Baltimore, St. Louis,
Fairfax, Franklin, Richmond, Roanoke) now disambiguated via
NAMELSAD; "1th-busiest" ordinal; guide figures corrected to the
archive (Apr 27 2011 deaths 319 per the record, not the commonly
quoted 316; Dec 10 2021 rewritten to the record's own 33 tornadoes /
72 deaths for that SPC day).

## Live layer at build time

Quiet December night, same as the spec's own check: 518 active NWS
alerts, 0 tornado alerts; SPC today file 0 reports. Live pages,
finalization (dated-file pull for the two most recent days on every
run) and the 30-minute workflow are all in place and exercised;
alert pages will appear with the first real warning.

## Remaining launch steps (in order)

1. **Morgan creates the repo** `QuakeWire/tornadowire` in the GitHub
   web UI (the API token cannot create repos).
2. Push this local repo; confirm the token covers the third repo.
3. Enable GitHub Pages on the repo (Actions deployment), custom
   domain tornadowire.net (CNAME already in dist), enforce HTTPS.
4. DNS check: confirm tornadowire.net records at Cloudflare point at
   GitHub Pages and resolve.
5. First workflow run; verify live (homepage + one page of each
   type) against this local build.
6. Search Console: create + verify the domain property, submit the
   sitemap index AND the core sitemap standalone, request indexing
   for the hub pages (home, states index, top state pages, EF-scale
   guide) inside the daily quota; Bing import the same day.
7. Sister-site cross-links: footer bar on QuakeWire and RecallWire;
   contextual county links both directions with QuakeWire.
8. QuakeWire hook migration: the catastrophic-tornado-warning
   strand moves from QuakeWire's hook to TornadoWire.
9. Articles program: create the publishing cron (3/week) against
   `articles-queue.md`; GA4 property creation can slot in any time
   (set `ga_id` in config.json when it exists).
