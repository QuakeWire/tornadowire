# TornadoWire

A fully automated tornado website fed entirely by free US government
data, built on the QuakeWire stack: a static site on GitHub Pages
under https://tornadowire.net, rebuilt and republished by GitHub
Actions every 30 minutes. Governing document: the detailed build
spec of 2026-12-17 (goal workspace, `files/`).

Three layers:

1. **Live** — every active NWS tornado warning, watch and tornado
   emergency, republished verbatim, refreshed every 30 minutes, plus
   today's preliminary SPC tornado storm reports.
2. **Daily** — a permanent page for every day with tornado reports,
   finalized the next morning from SPC's dated report file.
3. **Archive** — the complete official US tornado record, 1950–2025:
   73,458 tornadoes as event, county, state, year, outbreak and
   "on this day" pages.

## Pipeline

| Script | Job |
|---|---|
| `collect.py` | NWS active alerts (tornado-filtered, full text verbatim) + SPC storm reports (today's preliminary file; dated files finalize days) → `data/store.json` |
| `ingest.py` | One-time/~annual: SPC 1950–2025 shapefiles + Census TIGER county spatial join → `data/archive.json` (raw downloads staged in `data/raw/`, not committed) |
| `ncei_check.py` | Cross-check tool for spatial-join edge points against NCEI Storm Events details files (corrected `pub/data/swdi/stormevents/csvfiles/` path) |
| `build.py` | Renders `data/archive.json` + `data/store.json` into `dist/` (~17,400 pages, sectioned sitemaps) |
| `run.py` | `collect.py` + `build.py` in one command (`--no-collect` to skip) |
| `tests/verify_build.py` | Counted verification against the source data, template checks, full internal link check |
| `make_icons.py` | One-time PWA icon generation (uses Pillow; the site pipeline itself is stdlib-only) |

No third-party dependencies for the pipeline: Python 3.11+ standard
library only, locally and in CI.

## Hard rules (spec section 12)

- **Not a warning system.** Every page carries the strengthened
  disclaimer; live pages carry the stronger version. NWS warning
  text is republished verbatim — protective-action language is never
  paraphrased.
- **Never invent a number.** Fields the source did not publish
  render as "Not reported".
- **Preliminary is labelled preliminary** until the dated SPC file
  (and later the NCEI record) replaces it.
- **F vs EF honesty:** ratings show the scale of record — F before
  2007-02-01, EF from that date.
- **Sitemap lastmod is always the build date** — a real page-change
  date, never a data/event date.
- GA4: `config.json`'s `ga_id` is empty until a TornadoWire
  property exists; no snippet is emitted. Never reuse a sibling
  site's measurement ID.
