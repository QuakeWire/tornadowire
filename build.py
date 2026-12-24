"""Static site builder for TornadoWire: renders the SPC archive
(data/archive.json, built by ingest.py) and the live store
(data/store.json, built by collect.py) into dist/.

Page types (spec section 3, Phase 1):
  * Homepage                       /
  * Live warning/watch pages       /alerts/<slug>/ + /alerts/
  * Today / yesterday rolling      /today/, /yesterday/
  * Permanent day pages            /days/<YYYY-MM-DD>/ (from launch)
  * Tornado event pages            /tornadoes/<slug>/  (F/EF2+, plus
                                     any rating with a fatality)
  * County pages                   /counties/<state>/<county>/
  * State pages                    /states/<slug>/ (53)
  * Year pages                     /years/<yyyy>/ (1950-2025)
  * On this day pages              /on-this-day/<mm-dd>/ (366)
  * Outbreak pages                 /outbreaks/<yyyy-mm-dd>/ (days with
                                     >= 40 tornadoes, or any EF5 day)
  * Guides (explainers)            /guides/<slug>/ (8 at launch)
  * Articles (editorial)           /articles/ and /articles/<slug>/
  * About / privacy / disclaimer   /about/, /privacy/, /disclaimer/
  * Sectioned sitemaps, robots.txt, CNAME, 404.html, PWA files

Rules baked in (spec sections 4, 6, 12):
  * Every figure comes from the stored source data; a field the
    source did not publish renders as "Not reported", never a guess.
  * Casualty figures only as the official record states them.
  * Ratings are shown with their scale of record: F before
    2007-02-01, EF from that date (the EF scale's adoption date).
  * Canonical tag on every page; sitemap lastmod is always the
    build date (a real page-change date), never a data/event date.
  * Preliminary SPC report pages carry the preliminary label until
    the dated SPC file finalizes the day.
"""
import calendar
import hashlib
import json
import os
import re
import shutil
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import guides as G  # noqa: E402
import templates as T  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(HERE, "dist")
ARTICLES_DIR = os.path.join(HERE, "articles")

with open(os.path.join(HERE, "config.json"), encoding="utf-8") as _fh:
    CONFIG = json.load(_fh)
BASE_URL = CONFIG.get("base_url", "").rstrip("/")
T.GA_ID = CONFIG.get("ga_id", "") or ""

with open(os.path.join(HERE, "data", "archive.json"),
          encoding="utf-8") as _fh:
    ARCHIVE = json.load(_fh)
RECORDS = ARCHIVE["records"]
COUNTIES = ARCHIVE["counties"]  # fips -> meta

STORE_PATH = os.path.join(HERE, "data", "store.json")
if os.path.exists(STORE_PATH):
    with open(STORE_PATH, encoding="utf-8") as _fh:
        STORE = json.load(_fh)
else:
    STORE = {"meta": {}, "alerts": {}, "reports": {}}

NOW = datetime.now(timezone.utc)
STAMP = NOW.strftime("%Y-%m-%d %H:%M")
TODAY = NOW.date()
BUILD_DATE = TODAY.isoformat()

counts = defaultdict(int)
sitemap = []  # (path, lastmod_iso, changefreq, section)

STATE_NAMES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas",
    "CA": "California", "CO": "Colorado", "CT": "Connecticut",
    "DE": "Delaware", "DC": "District of Columbia", "FL": "Florida",
    "GA": "Georgia", "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois",
    "IN": "Indiana", "IA": "Iowa", "KS": "Kansas", "KY": "Kentucky",
    "LA": "Louisiana", "ME": "Maine", "MD": "Maryland",
    "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota",
    "MS": "Mississippi", "MO": "Missouri", "MT": "Montana",
    "NE": "Nebraska", "NV": "Nevada", "NH": "New Hampshire",
    "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York",
    "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio",
    "OK": "Oklahoma", "OR": "Oregon", "PA": "Pennsylvania",
    "PR": "Puerto Rico", "RI": "Rhode Island", "SC": "South Carolina",
    "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas",
    "UT": "Utah", "VT": "Vermont", "VA": "Virginia",
    "VI": "U.S. Virgin Islands", "WA": "Washington",
    "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming",
}

EF_BOUNDARY = "2007-02-01"  # EF scale adopted 2007-02-01

RATING_INFO = {
    0: ("65-85 mph", "light damage: branches broken and some shingles peeled"),
    1: ("86-110 mph", "moderate damage: roofs badly stripped and mobile homes overturned"),
    2: ("111-135 mph", "considerable damage: roofs torn off frame houses and large trees snapped"),
    3: ("136-165 mph", "severe damage: entire stories of well-built houses destroyed"),
    4: ("166-200 mph", "devastating damage: well-built houses levelled and cars thrown"),
    5: ("over 200 mph", "incredible damage: strong frame houses swept off their foundations"),
}
F_INFO = {
    0: ("40-72 mph", "light damage: branches broken and some shingles peeled"),
    1: ("73-112 mph", "moderate damage: roofs badly stripped and mobile homes overturned"),
    2: ("113-157 mph", "considerable damage: roofs torn off frame houses and large trees snapped"),
    3: ("158-206 mph", "severe damage: entire stories of well-built houses destroyed"),
    4: ("207-260 mph", "devastating damage: well-built houses levelled and cars thrown"),
    5: ("261-318 mph", "incredible damage: strong frame houses swept clean off their foundations"),
}


# ---------------- derived record helpers ----------------

def scale_of(rec):
    return "EF" if rec["date"] >= EF_BOUNDARY else "F"


def rating_label(rec):
    mag = rec["mag"]
    if mag is None or mag < 0:
        return "Unknown"
    return f"{scale_of(rec)}{mag}"


def rating_badge(rec):
    mag = rec["mag"]
    if mag is None or mag < 0:
        return '<span class="rate ru">?</span>'
    return f'<span class="rate r{mag}">{T.esc(rating_label(rec))}</span>'


def rating_sentence(rec):
    mag = rec["mag"]
    if mag is None or mag < 0:
        return ("This tornado's rating was not recorded in the official "
                "record, so no wind estimate is published for it.")
    scale = scale_of(rec)
    info = (RATING_INFO if scale == "EF" else F_INFO)[mag]
    return (f"Rated {scale}{mag} on the {'Enhanced Fujita' if scale == 'EF' else 'Fujita'} "
            f"scale - estimated winds of {info[0]}, enough for {info[1]}.")


def fmt_int(n):
    return f"{n:,}"


def fmt_time(t):
    """SPC 'time' is 'HH:MM:SS' local time as recorded."""
    if not t:
        return "Not reported"
    try:
        hh, mm = int(t[0:2]), int(t[3:5])
    except (ValueError, IndexError):
        return t
    suffix = "AM" if hh < 12 else "PM"
    h12 = hh % 12 or 12
    return f"{h12}:{mm:02d} {suffix}"


def fmt_date_long(iso):
    d = date.fromisoformat(iso)
    return d.strftime("%B %-d, %Y")


def fmt_len(rec):
    if rec["len"] is None:
        return "Not reported"
    unit = "mile" if rec["len"] == 1 else "miles"
    return f"{rec['len']:g} {unit}"


def ordinal(n):
    if 10 <= n % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n:,}{suffix}"


def fmt_wid(rec):
    if rec["wid"] is None:
        return "Not reported"
    return f"{fmt_int(rec['wid'])} yards"


def county_name(fips):
    meta = COUNTIES.get(fips)
    if not meta:
        return None
    return meta["namelsad"]


def county_state_name(fips):
    meta = COUNTIES.get(fips)
    return meta["state_name"] if meta else None


def state_slug(st):
    return STATE_NAMES[st].lower().replace(" ", "-").replace(".", "")


def county_slug(meta):
    name = meta["name"].lower()
    name = re.sub(r"[^a-z0-9]+", "-", name).strip("-")
    return name


def _namelsad_slug(meta):
    name = meta["namelsad"].lower()
    return re.sub(r"[^a-z0-9]+", "-", name).strip("-")


COUNTY_SLUG = {}   # fips -> (state_slug, county_slug)
_base_slugs = {}
for _fips, _meta in COUNTIES.items():
    _base_slugs[_fips] = (_meta["stusps"], county_slug(_meta))
from collections import Counter as _Counter
_slug_counts = _Counter(_base_slugs.values())
for _fips, _meta in COUNTIES.items():
    _base = _base_slugs[_fips][1]
    if _slug_counts[_base_slugs[_fips]] > 1:
        # Independent cities share a NAME with their neighbouring
        # county (Baltimore city vs Baltimore County, the Virginia
        # cities): fall back to the NAMELSAD slug, which differs.
        _base = _namelsad_slug(_meta)
    COUNTY_SLUG[_fips] = (state_slug(_meta["stusps"]), _base)


def county_url(fips, root):
    if fips not in COUNTY_SLUG:
        return None
    ss, cs = COUNTY_SLUG[fips]
    return f"{root}counties/{ss}/{cs}/index.html"


def event_url(rec, root):
    return f"{root}tornadoes/{rec['slug']}/index.html"


# ---------------- aggregates ----------------

BY_COUNTY = defaultdict(list)        # touchdown records by county fips
CROSSED_BY_COUNTY = defaultdict(list)  # track crossed, no touchdown
BY_STATE = defaultdict(list)
BY_YEAR = defaultdict(list)
BY_DATE = defaultdict(list)
BY_MONTHDAY = defaultdict(list)
for _r in RECORDS:
    if _r["county"]:
        BY_COUNTY[_r["county"]].append(_r)
    for _f in _r["crossed"]:
        if _f != _r["county"]:
            CROSSED_BY_COUNTY[_f].append(_r)
    BY_STATE[_r["st"]].append(_r)
    BY_YEAR[_r["yr"]].append(_r)
    BY_DATE[_r["date"]].append(_r)
    BY_MONTHDAY[(_r["mo"], _r["dy"])].append(_r)

for _d in (BY_COUNTY, BY_STATE, BY_YEAR, BY_DATE, BY_MONTHDAY):
    for _k in _d:
        _d[_k].sort(key=lambda r: (r["date"], r["time"] or "", r["seq"]))

# Outbreak days under the ADOPTED rule (spec section 3): >= 40
# tornadoes in a day, or any EF5/F5 day.
OUTBREAK_DATES = sorted(
    d for d, rs in BY_DATE.items()
    if len(rs) >= 40 or any(r["mag"] == 5 for r in rs))
OUTBREAK_SET = set(OUTBREAK_DATES)
# all-time rank of each day by tornado count (for outbreak pages)
DAY_RANK = {}
for _i, (_d, _rs) in enumerate(
        sorted(BY_DATE.items(), key=lambda kv: (-len(kv[1]), kv[0])), 1):
    DAY_RANK[_d] = _i
TOTAL_DAYS = len(BY_DATE)
TOTAL_FAT = sum(r["fat"] for r in RECORDS)
TOTAL_INJ = sum(r["inj"] for r in RECORDS)
YEARS = sorted(BY_YEAR)
YEAR_AVG = len(RECORDS) / len(YEARS)


def strongest(recs):
    return max(recs, key=lambda r: (r["mag"] if r["mag"] is not None else -9,
                                    r["fat"], r["inj"], -r["seq"]))


def deadliest(recs):
    return max(recs, key=lambda r: (r["fat"], r["inj"],
                                    r["mag"] if r["mag"] is not None else -9))


def widest(recs):
    cand = [r for r in recs if r["wid"] is not None]
    return max(cand, key=lambda r: r["wid"]) if cand else None


def longest(recs):
    cand = [r for r in recs if r["len"] is not None]
    return max(cand, key=lambda r: r["len"]) if cand else None


def peak_month(recs):
    by_m = defaultdict(int)
    for r in recs:
        by_m[r["mo"]] += 1
    m = max(by_m, key=lambda k: by_m[k])
    return m, by_m[m]


def rec_link(rec, root, text=None):
    label = text or f"{rating_label(rec)} - {fmt_date_long(rec['date'])}"
    if rec["page"]:
        return f'<a href="{event_url(rec, root)}">{T.esc(label)}</a>'
    return T.esc(label)


def month_chart(month_counts, root, title="Tornadoes by month"):
    """Inline SVG bar chart, drawn at build time (family pattern)."""
    mx = max(month_counts) if month_counts else 0
    if mx == 0:
        return ""
    bw, gap, top, h = 62, 14, 26, 150
    w = 12 * bw + 13 * gap
    bars = []
    for i, c in enumerate(month_counts):
        bh = (h - top - 22) * c / mx
        x = gap + i * (bw + gap)
        y = top + (h - top - 22) - bh
        bars.append(
            f'<rect x="{x}" y="{y:.0f}" width="{bw}" height="{bh:.0f}" '
            f'fill="#546e7a"/>'
            f'<text x="{x + bw / 2}" y="{y - 5:.0f}" font-size="13" '
            f'text-anchor="middle">{c}</text>'
            f'<text x="{x + bw / 2}" y="{h - 4}" font-size="12" '
            f'text-anchor="middle">{calendar.month_abbr[i + 1]}</text>')
    return (f'<h2>{T.esc(title)}</h2><svg class="chart" '
            f'viewBox="0 0 {w} {h}" role="img" '
            f'aria-label="{T.esc(title)}">' + "".join(bars) + "</svg>")


def track_svg(rec):
    pts = rec.get("track")
    if not pts:
        return ""
    if len(pts) == 1:
        inner = ('<circle cx="460" cy="90" r="7" fill="#b3261e"/>'
                 '<text x="460" y="70" font-size="14" text-anchor="middle">'
                 'Touchdown point</text>')
        return (f'<h2>Track</h2><svg class="track" viewBox="0 0 920 180" '
                f'role="img" aria-label="Touchdown point">{inner}</svg>'
                '<p class="small">The recorded track for this tornado is '
                'a single point.</p>')
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    spanx = max(x1 - x0, 0.02)
    spany = max(y1 - y0, 0.02)
    W, H, pad = 920, 260, 30
    scale = min((W - 2 * pad) / spanx, (H - 2 * pad) / spany)
    ox = (W - spanx * scale) / 2
    oy = (H - spany * scale) / 2

    def proj(p):
        return (ox + (p[0] - x0) * scale, H - oy - (p[1] - y0) * scale)

    coords = " ".join(f"{proj(p)[0]:.0f},{proj(p)[1]:.0f}" for p in pts)
    sx, sy = proj(pts[0])
    ex, ey = proj(pts[-1])
    return (
        f'<h2>Track</h2><svg class="track" viewBox="0 0 {W} {H}" '
        f'role="img" aria-label="Recorded tornado track">'
        f'<polyline points="{coords}" fill="none" stroke="#b3261e" '
        f'stroke-width="3"/>'
        f'<circle cx="{sx:.0f}" cy="{sy:.0f}" r="6" fill="#1e7a34"/>'
        f'<circle cx="{ex:.0f}" cy="{ey:.0f}" r="6" fill="#263238"/>'
        f'<text x="{sx:.0f}" y="{max(sy - 12, 14):.0f}" font-size="14" '
        f'text-anchor="middle">Touchdown</text>'
        f'<text x="{ex:.0f}" y="{min(ey + 24, H - 6):.0f}" font-size="14" '
        f'text-anchor="middle">Lifted</text></svg>'
        '<p class="small">The track as recorded in the SPC database: '
        'green marks the touchdown point, dark the point where the '
        'tornado lifted. The line is the recorded path, not a damage '
        'survey map.</p>')


def tornado_table(recs, root, show_county=True, show_state=True):
    rows = []
    for r in recs:
        cname = county_name(r["county"]) if r["county"] else "Not reported"
        if r["county"] and county_url(r["county"], root):
            cname = (f'<a href="{county_url(r["county"], root)}">'
                     f'{T.esc(cname)}</a>')
        else:
            cname = T.esc(cname or "Not reported")
        date_cell = T.esc(r["date"])
        if r["page"]:
            date_cell = (f'<a href="{event_url(r, root)}">'
                         f'{T.esc(r["date"])}</a>')
        cells = [f"<td>{date_cell}</td>",
                 f"<td>{T.esc(fmt_time(r['time']))}</td>",
                 f"<td>{rating_badge(r)}</td>"]
        if show_county:
            cells.append(f"<td>{cname}</td>")
        if show_state:
            cells.append(f"<td>{T.esc(STATE_NAMES.get(r['st'], r['st']))}</td>")
        cells.append(f"<td>{T.esc(fmt_len(r))}</td>")
        cells.append(f"<td>{r['fat']}</td><td>{r['inj']}</td>")
        rows.append("<tr>" + "".join(cells) + "</tr>")
    head = ("<tr><th>Date</th><th>Time</th><th>Rating</th>"
            + ("<th>County</th>" if show_county else "")
            + ("<th>State</th>" if show_state else "")
            + "<th>Path length</th><th>Deaths</th><th>Injuries</th></tr>")
    return f'<table class="list">{head}' + "".join(rows) + "</table>"


# ---------------- output helpers ----------------

def write(rel, content):
    path = os.path.join(DIST, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(content)


def emit(rel_dir, title, desc, body, kind, section="core", freq="weekly"):
    """Write one page; rel_dir like 'states/texas/' ('' for home).
    Sitemap lastmod is ALWAYS the build date - a real page-change
    date, never a data or event date (spec section 6.4)."""
    depth = rel_dir.count("/")
    root = "../" * depth
    canonical = f"{BASE_URL}/{rel_dir}" if rel_dir else f"{BASE_URL}/"
    write(os.path.join(rel_dir, "index.html"),
          T.page(title, desc, root, body, STAMP, canonical=canonical))
    sitemap.append((rel_dir, BUILD_DATE, freq, section))
    counts[kind] += 1


# ---------------- homepage ----------------

def build_home():
    root = ""
    alerts = STORE.get("alerts", {})
    warnings = [a for a in alerts.values() if a["event"] == "Tornado Warning"]
    watches = [a for a in alerts.values() if a["event"] == "Tornado Watch"]
    reports = STORE.get("reports", {})
    today_key = max(reports) if reports else None
    today_rows = (reports.get(today_key) or {}).get("rows", []) \
        if today_key else []
    season_year = TODAY.year
    season_count = sum(
        len(d["rows"]) for k, d in reports.items()
        if k.startswith(str(season_year)))
    md = (TODAY.month, TODAY.day)
    otd = BY_MONTHDAY.get(md, [])
    parts = [T.notice_box()]
    parts.append("<h1 class=\"ptitle\">TornadoWire</h1>")
    parts.append(
        "<p class=\"pdate\">Live tornado warnings and the complete "
        "official US tornado record, 1950-2025</p>")
    # live band
    parts.append('<div class="stats">')
    parts.append(f'<div class="stat"><div class="n">{len(warnings)}</div>'
                 f'<div class="l">Active tornado warnings</div></div>')
    parts.append(f'<div class="stat"><div class="n">{len(watches)}</div>'
                 f'<div class="l">Active tornado watches</div></div>')
    parts.append(f'<div class="stat"><div class="n">{len(today_rows)}</div>'
                 f'<div class="l">Tornado reports today (preliminary)</div></div>')
    parts.append(f'<div class="stat"><div class="n">{fmt_int(len(RECORDS))}</div>'
                 f'<div class="l">Tornadoes in the 1950-2025 record</div></div>')
    parts.append("</div>")
    if warnings or watches:
        parts.append("<h2>Tornado alerts in effect now</h2>"
                     '<ul class="events">')
        for a in sorted(alerts.values(),
                        key=lambda a: a.get("expires") or ""):
            slug = alert_slug(a)
            parts.append(
                f'<li><strong>{T.esc(a["event"])}</strong> - '
                f'{T.esc(a.get("areaDesc") or "")} '
                f'(<a href="alerts/{slug}/index.html">full text</a>)</li>')
        parts.append("</ul>")
    else:
        parts.append("<h2>Tornado alerts in effect now</h2>"
                     "<p>No tornado warnings or watches are in effect "
                     "right now. <a href=\"alerts/index.html\">Live "
                     "warnings page</a></p>")
    if today_rows:
        parts.append(f"<h2>Today's tornado reports</h2>"
                     "<p>Preliminary reports for "
                     f"{T.esc(fmt_date_long(today_key))}, as published by "
                     "the Storm Prediction Center. Preliminary reports "
                     "are subject to revision. "
                     "<a href=\"today/index.html\">All of today's "
                     "reports</a></p>")
    # on this day
    if otd:
        s = strongest(otd)
        d = deadliest(otd)
        parts.append(
            f"<h2>On this day in tornado history</h2>"
            f"<p>{fmt_int(len(otd))} tornadoes have been recorded on "
            f"{T.esc(TODAY.strftime('%B %-d'))} since 1950. The "
            f"strongest was rated {T.esc(rating_label(s))} "
            f"({T.esc(fmt_date_long(s['date']))}, "
            f"{T.esc(STATE_NAMES.get(s['st'], s['st']))}); the "
            f"deadliest killed {d['fat']} "
            f"({T.esc(fmt_date_long(d['date']))}). "
            f"<a href=\"on-this-day/{TODAY.strftime('%m-%d')}/index.html\">"
            "Every tornado on this date</a></p>")
    parts.append(
        f"<h2>The archive</h2><p>The SPC Tornado Database records "
        f"{fmt_int(len(RECORDS))} tornadoes from 1950 through 2025, "
        f"with {fmt_int(TOTAL_FAT)} deaths and {fmt_int(TOTAL_INJ)} "
        f"injuries as officially recorded. Every tornado rated F/EF2 "
        f"or stronger - and every tornado that killed, at any rating - "
        f"has its own page: {fmt_int(sum(1 for r in RECORDS if r['page']))} "
        f"in all. Weaker tornadoes appear in full on their county, "
        f"year and day pages.</p>")
    top_outbreaks = OUTBREAK_DATES and sorted(
        OUTBREAK_DATES, key=lambda d: -len(BY_DATE[d]))[:5]
    if top_outbreaks:
        parts.append("<h2>The biggest outbreak days</h2>"
                     '<ul class="events">')
        for dstr in top_outbreaks:
            rs = BY_DATE[dstr]
            parts.append(
                f'<li><a href="outbreaks/{dstr}/index.html">'
                f'{T.esc(fmt_date_long(dstr))}</a> - '
                f'{fmt_int(len(rs))} tornadoes, '
                f'{fmt_int(sum(r["fat"] for r in rs))} '
                f'death{"s" if sum(r["fat"] for r in rs) != 1 else ""}</li>')
        parts.append("</ul>")
    parts.append(
        "<h2>Explore</h2><p>"
        '<a href="counties/index.html">Counties</a> &middot; '
        '<a href="states/index.html">States</a> &middot; '
        '<a href="years/index.html">Years</a> &middot; '
        '<a href="outbreaks/index.html">Outbreaks</a> &middot; '
        '<a href="guides/index.html">Guides</a> &middot; '
        '<a href="articles/index.html">Articles</a></p>')
    if season_count:
        parts.append(
            f"<p class=\"small\">Season so far: {season_count} "
            f"preliminary tornado reports tracked for {season_year} "
            "since this site began collecting. The verified record "
            "runs through 2025.</p>")
    emit("", "TornadoWire - Tornado Warnings and Every US Tornado Since 1950",
         "Live NWS tornado warnings and watches, today's SPC tornado "
         "reports, and the complete official US tornado record "
         "1950-2025: every strong or deadly tornado, county, state, "
         "year and outbreak.",
         "".join(parts), "home", section="core", freq="daily")


# ---------------- live alerts ----------------

def alert_slug(a):
    h = hashlib.sha1((a.get("id") or "").encode()).hexdigest()[:10]
    kind = "watch" if a["event"] == "Tornado Watch" else "warning"
    return f"tornado-{kind}-{h}"


def fmt_nws_time(iso):
    if not iso:
        return "Not published"
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return iso
    return dt.strftime("%B %-d, %Y, %-I:%M %p %Z").strip()


def alert_county_links(a, root):
    """Link the alert's counties (NWS SAME codes are county FIPS with
    a leading digit) to their TornadoWire county pages."""
    links = []
    seen = set()
    for code in a.get("same") or []:
        fips = code[1:] if len(code) == 6 else code
        if fips in COUNTIES and fips not in seen:
            seen.add(fips)
            url = county_url(fips, root)
            if url:
                links.append(
                    f'<li><a href="{url}">{T.esc(county_name(fips))}, '
                    f'{T.esc(county_state_name(fips))}</a> - this '
                    f"county's tornado history</li>")
    return links


def build_alerts():
    root = "../"
    alerts = STORE.get("alerts", {})
    ordered = sorted(alerts.values(),
                     key=lambda a: (a["event"] != "Tornado Warning",
                                    a.get("expires") or ""))
    parts = [T.live_notice_box(), "<h1>Live tornado warnings and watches</h1>"]
    if not ordered:
        parts.append("<p>No tornado warnings or watches are in effect "
                     "right now. This page refreshes every 30 minutes; "
                     "for the current official picture, check the "
                     "National Weather Service.</p>")
    else:
        parts.append('<ul class="events">')
        for a in ordered:
            parts.append(
                f'<li><strong>{T.esc(a["event"])}</strong> - '
                f'{T.esc(a.get("areaDesc") or "")}<br>'
                f'<span class="small">Expires '
                f'{T.esc(fmt_nws_time(a.get("expires") or a.get("ends")))}'
                f' &middot; <a href="{alert_slug(a)}/index.html">'
                "Full warning text</a></span></li>")
        parts.append("</ul>")
    emit("alerts/", "Live Tornado Warnings and Watches",
         "Every active NWS tornado warning and tornado watch, "
         "republished word for word and refreshed every 30 minutes.",
         "".join(parts), "alerts_index", section="core", freq="hourly")
    for a in ordered:
        slug = alert_slug(a)
        r2 = "../../"
        b = [T.live_notice_box()]
        b.append(f"<h1>{T.esc(a['event'])}</h1>")
        b.append(f"<p class=\"pdate\">{T.esc(a.get('areaDesc') or '')}</p>")
        expiry = a.get("expires") or a.get("ends")
        b.append(f'<div class="warnbox"><h2>Expires '
                 f'{T.esc(fmt_nws_time(expiry))}</h2>'
                 f'<p>{T.esc(a.get("headline") or "")}</p></div>')
        b.append("<h2>The warning, as issued</h2>")
        b.append(f'<div class="card"><pre class="wxtext">'
                 f'{T.esc(a.get("description") or "")}</pre></div>')
        if a.get("instruction"):
            b.append("<h2>What to do</h2>")
            b.append(f'<div class="card"><pre class="wxtext">'
                     f'{T.esc(a["instruction"])}</pre></div>')
        rows = [("Issued by", a.get("senderName")),
                ("Issued", fmt_nws_time(a.get("sent"))),
                ("Effective", fmt_nws_time(a.get("effective"))),
                ("Expires", fmt_nws_time(expiry)),
                ("Severity", a.get("severity")),
                ("Certainty", a.get("certainty")),
                ("Urgency", a.get("urgency"))]
        if a.get("detection"):
            rows.append(("Tornado detection", a["detection"]))
        if a.get("damage_threat"):
            rows.append(("Damage threat", a["damage_threat"]))
        if a.get("max_gust"):
            rows.append(("Max wind gust", a["max_gust"]))
        if a.get("max_hail"):
            rows.append(("Max hail size", a["max_hail"]))
        b.append("<h2>Details</h2><table>")
        for k, v in rows:
            if v:
                b.append(f"<tr><th>{T.esc(k)}</th><td>{T.esc(v)}</td></tr>")
        b.append("</table>")
        links = alert_county_links(a, r2)
        if links:
            b.append("<h2>Counties in this alert</h2><ul>"
                     + "".join(links) + "</ul>")
        b.append('<p class="small">Source: National Weather Service, '
                 'republished verbatim. This page disappears when the '
                 'alert expires.</p>')
        emit(f"alerts/{slug}/",
             f"{a['event']} - {a.get('areaDesc') or ''}",
             f"Official NWS {a['event']} text for "
             f"{a.get('areaDesc') or 'the warned area'}, verbatim, "
             f"expiring {fmt_nws_time(expiry)}.",
             "".join(b), "alert_page", section="core", freq="hourly")
    counts["alert_pages_total"] = len(ordered)


# ---------------- today / yesterday / day pages ----------------

def report_county_link(row, root):
    """Best-effort link from an SPC report row to its county page:
    match the report's county name within its state."""
    st = (row.get("state") or "").strip()
    cname = (row.get("county") or "").strip().lower()
    if not st or not cname:
        return T.esc(row.get("county") or "")
    for fips, meta in COUNTIES.items():
        if meta["stusps"] == st and meta["name"].lower() == cname:
            url = county_url(fips, root)
            if url:
                return f'<a href="{url}">{T.esc(row["county"])}</a>'
    return T.esc(row.get("county") or "")


def day_body(day_key, day, root, rolling_label=None):
    rows = day.get("rows", [])
    b = []
    if rolling_label:
        b.append(f"<h1 class=\"ptitle\">{T.esc(rolling_label)}</h1>")
    else:
        b.append(f"<h1 class=\"ptitle\">Tornado reports - "
                 f"{T.esc(fmt_date_long(day_key))}</h1>")
    b.append(f"<p class=\"pdate\">{T.esc(fmt_date_long(day_key))}</p>")
    if not day.get("final"):
        b.append('<div class="prelim"><strong>Preliminary reports - '
                 "subject to revision.</strong> These are the Storm "
                 "Prediction Center's preliminary storm reports for "
                 "this day. Reports can be duplicated, mislocated or "
                 "never confirmed; the verified record replaces them "
                 "when the final data is published.</div>")
    else:
        b.append("<p>Finalized from the Storm Prediction Center's "
                 "dated report file for this day. Preliminary reports "
                 "remain subject to later correction in the verified "
                 "NCEI record.</p>")
    if not rows:
        b.append("<p>No tornado reports were received for this day.</p>")
        return "".join(b)
    b.append(f"<p>{len(rows)} tornado report"
             f"{'s' if len(rows) != 1 else ''} for this day.</p>")
    trs = []
    for row in sorted(rows, key=lambda r: r["time"] or ""):
        trs.append(
            "<tr>"
            f"<td>{T.esc(row['time'] or 'Not reported')}</td>"
            f"<td>{T.esc(row['f_scale'] or 'Not reported')}</td>"
            f"<td>{T.esc(row['location'] or '')}</td>"
            f"<td>{report_county_link(row, root)}</td>"
            f"<td>{T.esc(STATE_NAMES.get(row['state'], row['state']))}</td>"
            f"<td>{T.esc(row['comments'] or '')}</td></tr>")
    b.append('<table class="list"><tr><th>Time (UTC)</th>'
             "<th>Est. rating</th><th>Location</th><th>County</th>"
             "<th>State</th><th>Comments</th></tr>"
             + "".join(trs) + "</table>")
    b.append('<p class="small">Source: NOAA Storm Prediction Center '
             'storm reports. Times are UTC as published in the report '
             'file.</p>')
    return "".join(b)


def build_days():
    reports = STORE.get("reports", {})
    keys = sorted(reports)
    if not keys:
        emit("today/", "Today's tornado reports",
             "Today's preliminary SPC tornado reports.",
             T.notice_box() + "<h1 class=\"ptitle\">Today's tornado "
             "reports</h1><p>No report data has been collected yet "
             "today.</p>", "today_page", section="core", freq="hourly")
        return
    today_key = keys[-1]
    y_key = (date.fromisoformat(today_key) - timedelta(days=1)).isoformat()
    emit("today/", "Today's tornado reports",
         "Today's preliminary SPC tornado reports, updated every "
         "30 minutes.",
         T.notice_box() + day_body(today_key, reports[today_key], "../",
                                   "Today's tornado reports"),
         "today_page", section="core", freq="hourly")
    if y_key in reports:
        emit("yesterday/", "Yesterday's tornado reports",
             "Yesterday's SPC tornado reports.",
             T.notice_box() + day_body(y_key, reports[y_key], "../",
                                       "Yesterday's tornado reports"),
             "yesterday_page", section="core", freq="hourly")
    for key in keys:
        if not reports[key].get("rows"):
            continue  # day pages exist only for days with >= 1 report
        emit(f"days/{key}/", f"Tornado reports - {fmt_date_long(key)}",
             f"SPC tornado reports for {fmt_date_long(key)}.",
             T.notice_box() + day_body(key, reports[key], "../../"),
             "day_page", section="days", freq="monthly")


# ---------------- event pages ----------------

def build_events():
    for rec in RECORDS:
        if not rec["page"]:
            continue
        root = "../../"
        label = rating_label(rec)
        st_name = STATE_NAMES.get(rec["st"], rec["st"])
        cname = county_name(rec["county"]) if rec["county"] else None
        place = f"{cname}, {st_name}" if cname else st_name
        b = [T.notice_box()]
        b.append(f"<h1>{T.esc(label)} tornado - {T.esc(place)}</h1>")
        b.append(f"<p class=\"pdate\">{T.esc(fmt_date_long(rec['date']))}"
                 f" &middot; {T.esc(fmt_time(rec['time']))} local time, "
                 "as recorded</p>")
        b.append(f"<p>{T.esc(rating_sentence(rec))}</p>")
        rows = [("Date", fmt_date_long(rec["date"])),
                ("Time", f"{fmt_time(rec['time'])} (local, as recorded)"),
                ("Rating", f"{label} ({'Enhanced Fujita' if scale_of(rec) == 'EF' else 'Fujita'} scale)"),
                ("State", f'<a href="{root}states/{state_slug(rec["st"])}/index.html">{T.esc(st_name)}</a>'),
                ("County", (f'<a href="{county_url(rec["county"], root)}">{T.esc(cname)}</a>'
                            if cname and county_url(rec["county"], root)
                            else "Not reported")),
                ("Path length", fmt_len(rec)),
                ("Maximum path width", fmt_wid(rec)),
                ("Deaths", fmt_int(rec["fat"])),
                ("Injuries", fmt_int(rec["inj"]))]
        if rec["slat"] and rec["slon"]:
            rows.append(("Touchdown point",
                         f"{rec['slat']:.2f}, {rec['slon']:.2f}"))
        if rec["elat"] and rec["elon"]:
            rows.append(("End point", f"{rec['elat']:.2f}, {rec['elon']:.2f}"))
        b.append("<table>")
        for k, v in rows:
            b.append(f"<tr><th>{T.esc(k)}</th><td>{v}</td></tr>")
        b.append("</table>")
        b.append(track_svg(rec))
        # rank context, all computed from the record itself
        ctx = []
        if rec["county"]:
            crec = BY_COUNTY[rec["county"]]
            if rec["mag"] is not None and rec["mag"] >= 0:
                higher = sum(1 for r in crec
                             if (r["mag"] if r["mag"] is not None else -9)
                             > rec["mag"])
                if higher == 0:
                    ctx.append(f"the strongest of the {fmt_int(len(crec))} "
                               f"tornadoes recorded in {cname}")
                else:
                    ctx.append(f"one of the strongest tornadoes recorded "
                               f"in {cname} ({fmt_int(len(crec))} on record "
                               "since 1950)")
            if rec["fat"] and rec["fat"] == max(r["fat"] for r in crec):
                ctx.append(f"the deadliest tornado in {cname}'s record")
        day = BY_DATE[rec["date"]]
        if len(day) > 1:
            ctx.append(f"one of {fmt_int(len(day))} tornadoes recorded "
                       "that day")
        if ctx:
            b.append(f"<h2>Context</h2><p>This was "
                     + "; ".join(ctx) + ".</p>")
        links = []
        if rec["date"] in OUTBREAK_SET:
            links.append(f'<a href="{root}outbreaks/{rec["date"]}/index.html">'
                         "The outbreak day page</a>")
        mmdd = rec["date"][5:]
        links.append(f'<a href="{root}on-this-day/{mmdd}/index.html">'
                     "On this day in tornado history</a>")
        links.append(f'<a href="{root}years/{rec["yr"]}/index.html">'
                     f"Tornadoes of {rec['yr']}</a>")
        b.append("<h2>See also</h2><p>" + " &middot; ".join(links) + "</p>")
        b.append('<p class="small">Source: SPC Tornado Database '
                 '1950-2025 (NOAA/NWS Storm Prediction Center). '
                 'Casualty and path figures are reproduced exactly as '
                 'the official record states them.</p>')
        emit(f"tornadoes/{rec['slug']}/",
             f"{label} tornado, {fmt_date_long(rec['date'])} - {place}",
             f"The {label} tornado of {fmt_date_long(rec['date'])} in "
             f"{place}: path, casualties and context from the official "
             "SPC record.",
             "".join(b), "event_page", section="events", freq="monthly")


# ---------------- county pages ----------------

def build_counties():
    root = "../"
    all_fips = sorted(set(BY_COUNTY) | set(CROSSED_BY_COUNTY),
                      key=lambda f: (COUNTIES[f]["state_name"],
                                     COUNTIES[f]["name"]))
    by_state = defaultdict(list)
    for f in all_fips:
        by_state[COUNTIES[f]["stusps"]].append(f)
    parts = [T.notice_box(), "<h1>Tornado counties</h1>",
             f"<p>{fmt_int(len(all_fips))} US counties have at least "
             "one recorded tornado touchdown - or a recorded tornado "
             "track crossing them - in the 1950-2025 official record. "
             "County assignment comes from a spatial join of the "
             "recorded touchdown points and tracks against Census "
             "county boundaries; the SPC database itself records no "
             "county field.</p>"]
    for st in sorted(by_state, key=lambda s: STATE_NAMES.get(s, s)):
        parts.append(f"<h2>{T.esc(STATE_NAMES.get(st, st))}</h2><ul>")
        for f in by_state[st]:
            n = len(BY_COUNTY.get(f, []))
            ss, cs = COUNTY_SLUG[f]
            parts.append(
                f'<li><a href="{ss}/{cs}/index.html">'
                f'{T.esc(COUNTIES[f]["namelsad"])}</a> - '
                f"{fmt_int(n)} recorded touchdown"
                f"{'s' if n != 1 else ''}</li>")
        parts.append("</ul>")
    emit("counties/", "Tornado History by County",
         "Every US county's tornado record since 1950: totals, "
         "strongest, deadliest and the full chronological list.",
         "".join(parts), "counties_index", section="core", freq="monthly")

    for fips in all_fips:
        meta = COUNTIES[fips]
        ss, cs = COUNTY_SLUG[fips]
        r3 = "../../../"
        recs = BY_COUNTY.get(fips, [])
        crossed = CROSSED_BY_COUNTY.get(fips, [])
        name = meta["namelsad"]
        st_name = meta["state_name"]
        b = [T.notice_box()]
        b.append(f"<h1>Tornadoes in {T.esc(name)}, "
                 f"{T.esc(st_name)}</h1>")
        if recs:
            s = strongest(recs)
            d = deadliest(recs)
            pm, pmn = peak_month(recs)
            b.append(
                f"<p>{T.esc(name)} has recorded {fmt_int(len(recs))} "
                f"tornadoes since 1950. The strongest was rated "
                f"{T.esc(rating_label(s))} "
                f"({T.esc(fmt_date_long(s['date']))}); the deadliest "
                f"killed {d['fat']} "
                f"({T.esc(fmt_date_long(d['date']))}); the most recent "
                f"touchdown was {T.esc(fmt_date_long(recs[-1]['date']))}. "
                f"The county's peak month is {calendar.month_name[pm]} "
                f"({pmn} tornadoes).</p>")
            b.append('<div class="stats">')
            b.append(f'<div class="stat"><div class="n">{fmt_int(len(recs))}</div>'
                     '<div class="l">Recorded tornadoes</div></div>')
            b.append(f'<div class="stat"><div class="n">'
                     f'{fmt_int(sum(r["fat"] for r in recs))}</div>'
                     '<div class="l">Deaths, all-time</div></div>')
            b.append(f'<div class="stat"><div class="n">'
                     f'{fmt_int(sum(r["inj"] for r in recs))}</div>'
                     '<div class="l">Injuries, all-time</div></div>')
            b.append(f'<div class="stat"><div class="n">'
                     f'{T.esc(rating_label(s))}</div>'
                     '<div class="l">Strongest recorded</div></div>')
            b.append("</div>")
            by_dec = defaultdict(int)
            for r in recs:
                by_dec[(r["yr"] // 10) * 10] += 1
            b.append("<h2>Tornadoes by decade</h2><table class=\"list\">"
                     "<tr><th>Decade</th><th>Tornadoes</th>"
                     "<th>Deaths</th></tr>")
            for dec in sorted(by_dec):
                dfat = sum(r["fat"] for r in recs
                           if (r["yr"] // 10) * 10 == dec)
                b.append(f"<tr><td>{dec}s</td><td>{by_dec[dec]}</td>"
                         f"<td>{dfat}</td></tr>")
            b.append("</table>")
            b.append("<h2>Every recorded tornado</h2>")
            b.append(tornado_table(recs, r3, show_county=False,
                                   show_state=False))
        else:
            b.append("<p>No tornado touchdown has been recorded in "
                     f"{T.esc(name)} in the 1950-2025 record, but "
                     "recorded tornado tracks have crossed the county "
                     "(below).</p>")
        if crossed:
            b.append("<h2>Tracks that crossed this county</h2>"
                     "<p>These tornadoes touched down in a "
                     "neighbouring county and their recorded tracks "
                     "crossed into "
                     f"{T.esc(name)}.</p>")
            b.append(tornado_table(sorted(
                crossed, key=lambda r: (r["date"], r["time"] or "")),
                r3, show_county=True, show_state=False))
        b.append(f'<p><a href="{r3}states/{ss}/index.html">'
                 f"{T.esc(st_name)} tornadoes</a></p>")
        b.append('<p class="small">Source: SPC Tornado Database '
                 '1950-2025; county assignment by spatial join '
                 'against Census TIGER county boundaries.</p>')
        emit(f"counties/{ss}/{cs}/",
             f"Tornadoes in {name}, {st_name} - History Since 1950",
             f"{name}, {st_name} has recorded {len(recs)} tornadoes "
             "since 1950. Strongest, deadliest, most recent and the "
             "full list.",
             "".join(b), "county_page", section="states-counties",
             freq="monthly")


# ---------------- state pages ----------------

def build_states():
    root = "../"
    parts = [T.notice_box(), "<h1>Tornadoes by state</h1>",
             "<p>Every state in the official record - all 50 states, "
             "the District of Columbia, Puerto Rico and the US Virgin "
             "Islands.</p>", '<table class="list"><tr><th>State</th>'
             "<th>Tornadoes</th><th>Deaths</th><th>Injuries</th>"
             "<th>Strongest</th></tr>"]
    for st in sorted(BY_STATE, key=lambda s: -len(BY_STATE[s])):
        recs = BY_STATE[st]
        s = strongest(recs)
        parts.append(
            f'<tr><td><a href="{state_slug(st)}/index.html">'
            f'{T.esc(STATE_NAMES.get(st, st))}</a></td>'
            f"<td>{fmt_int(len(recs))}</td>"
            f"<td>{fmt_int(sum(r['fat'] for r in recs))}</td>"
            f"<td>{fmt_int(sum(r['inj'] for r in recs))}</td>"
            f"<td>{T.esc(rating_label(s))} "
            f"({T.esc(fmt_date_long(s['date']))})</td></tr>")
    parts.append("</table>")
    emit("states/", "Tornadoes by State",
         "Tornado totals, records and history for all 50 states, DC, "
         "Puerto Rico and the US Virgin Islands, 1950-2025.",
         "".join(parts), "states_index", section="core", freq="monthly")

    for st, recs in sorted(BY_STATE.items()):
        r2 = "../../"
        name = STATE_NAMES.get(st, st)
        s = strongest(recs)
        d = deadliest(recs)
        w = widest(recs)
        lg = longest(recs)
        b = [T.notice_box()]
        b.append(f"<h1>Tornadoes in {T.esc(name)}</h1>")
        b.append(
            f"<p>{T.esc(name)} has recorded {fmt_int(len(recs))} "
            f"tornadoes from 1950 through 2025, with "
            f"{fmt_int(sum(r['fat'] for r in recs))} deaths and "
            f"{fmt_int(sum(r['inj'] for r in recs))} injuries in the "
            f"official record. Its strongest tornado was rated "
            f"{T.esc(rating_label(s))} "
            f"({T.esc(fmt_date_long(s['date']))}); its deadliest "
            f"killed {d['fat']} ({T.esc(fmt_date_long(d['date']))}).</p>")
        b.append('<div class="stats">')
        b.append(f'<div class="stat"><div class="n">{fmt_int(len(recs))}</div>'
                 '<div class="l">Recorded tornadoes</div></div>')
        b.append(f'<div class="stat"><div class="n">'
                 f'{fmt_int(sum(r["fat"] for r in recs))}</div>'
                 '<div class="l">Deaths</div></div>')
        b.append(f'<div class="stat"><div class="n">'
                 f'{T.esc(rating_label(s))}</div>'
                 '<div class="l">Strongest</div></div>')
        n_years = len({r["yr"] for r in recs})
        b.append(f'<div class="stat"><div class="n">{n_years}</div>'
                 '<div class="l">Years with tornadoes</div></div>')
        b.append("</div>")
        # records table
        b.append("<h2>State records</h2><table>")
        rec_rows = [("Strongest", s), ("Deadliest", d)]
        if w:
            rec_rows.append(("Widest path", w))
        if lg:
            rec_rows.append(("Longest track", lg))
        for label, r in rec_rows:
            extra = ""
            if label == "Widest path":
                extra = f" - {fmt_wid(r)} wide"
            if label == "Longest track":
                extra = f" - {fmt_len(r)} long"
            b.append(f"<tr><th>{T.esc(label)}</th><td>"
                     f"{rec_link(r, r2, f'{rating_label(r)} - {fmt_date_long(r['date'])}')}"
                     f"{T.esc(extra)}</td></tr>")
        b.append("</table>")
        # by rating
        by_r = defaultdict(int)
        for r in recs:
            by_r[r["mag"]] += 1
        b.append("<h2>Tornadoes by rating</h2><table class=\"list\">"
                 "<tr><th>Rating</th><th>Count</th></tr>")
        for mag in sorted(by_r, key=lambda m: -99 if m is None else m):
            lbl = "Unknown" if mag is None or mag < 0 else str(mag)
            b.append(f"<tr><td>{T.esc(lbl)}</td><td>{by_r[mag]}</td></tr>")
        b.append("</table>")
        b.append('<p class="small">Ratings before February 2007 are '
                 'on the Fujita (F) scale; from February 2007, on '
                 'the Enhanced Fujita (EF) scale. The table groups '
                 'them by number.</p>')
        # seasonality
        mc = [0] * 12
        for r in recs:
            mc[r["mo"] - 1] += 1
        b.append(month_chart(mc, r2, f"Tornadoes by month in {name}"))
        # by year
        b.append("<h2>Tornadoes by year</h2><table class=\"list\">"
                 "<tr><th>Year</th><th>Tornadoes</th><th>Deaths</th></tr>")
        for y in YEARS:
            yrs = [r for r in BY_YEAR[y] if r["st"] == st]
            if yrs:
                b.append(f'<tr><td><a href="{r2}years/{y}/index.html">'
                         f"{y}</a></td><td>{len(yrs)}</td>"
                         f"<td>{sum(r['fat'] for r in yrs)}</td></tr>")
        b.append("</table>")
        # counties ranked
        c_fips = [f for f in BY_COUNTY
                  if COUNTIES[f]["stusps"] == st]
        c_fips.sort(key=lambda f: -len(BY_COUNTY[f]))
        if c_fips:
            b.append("<h2>Counties ranked by tornado count</h2>"
                     '<table class="list"><tr><th>County</th>'
                     "<th>Tornadoes</th><th>Deaths</th>"
                     "<th>Per 1,000 sq mi</th></tr>")
            for f in c_fips[:25]:
                meta = COUNTIES[f]
                dens = ""
                if meta.get("aland"):
                    sqmi = meta["aland"] / 2589988.11
                    if sqmi > 0:
                        dens = f"{len(BY_COUNTY[f]) / sqmi * 1000:.1f}"
                b.append(
                    f'<tr><td><a href="{county_url(f, r2)}">'
                    f'{T.esc(meta["namelsad"])}</a></td>'
                    f"<td>{len(BY_COUNTY[f])}</td>"
                    f"<td>{sum(r['fat'] for r in BY_COUNTY[f])}</td>"
                    f"<td>{dens}</td></tr>")
            b.append("</table>")
        b.append('<p class="small">Source: SPC Tornado Database '
                 '1950-2025.</p>')
        emit(f"states/{state_slug(st)}/",
             f"Tornadoes in {name} - Totals, Records and History",
             f"{name} has recorded {len(recs)} tornadoes since 1950. "
             "Totals by year and rating, state records, seasonality "
             "and counties ranked.",
             "".join(b), "state_page", section="states-counties",
             freq="monthly")


# ---------------- year pages ----------------

def build_years():
    root = "../"
    parts = [T.notice_box(), "<h1>Tornadoes by year, 1950-2025</h1>",
             f"<p>The complete official record: {fmt_int(len(RECORDS))} "
             f"tornadoes over {len(YEARS)} years, an average of "
             f"{YEAR_AVG:,.0f} a year.</p>",
             '<table class="list"><tr><th>Year</th><th>Tornadoes</th>'
             "<th>Deaths</th><th>Injuries</th><th>Strongest</th></tr>"]
    for y in YEARS:
        recs = BY_YEAR[y]
        s = strongest(recs)
        parts.append(
            f'<tr><td><a href="{y}/index.html">{y}</a></td>'
            f"<td>{fmt_int(len(recs))}</td>"
            f"<td>{fmt_int(sum(r['fat'] for r in recs))}</td>"
            f"<td>{fmt_int(sum(r['inj'] for r in recs))}</td>"
            f"<td>{T.esc(rating_label(s))}</td></tr>")
    parts.append("</table>")
    emit("years/", "Tornadoes by Year, 1950-2025",
         "Every year of the official US tornado record: totals, "
         "records and outbreaks, 1950 through 2025.",
         "".join(parts), "years_index", section="core", freq="monthly")

    for y in YEARS:
        recs = BY_YEAR[y]
        r2 = "../../"
        s = strongest(recs)
        d = deadliest(recs)
        b = [T.notice_box()]
        b.append(f"<h1>Tornadoes of {y}</h1>")
        diff = len(recs) - YEAR_AVG
        cmp_txt = (f"{abs(diff):,.0f} {'more' if diff >= 0 else 'fewer'} "
                   "than the 1950-2025 average year")
        b.append(
            f"<p>{y} recorded {fmt_int(len(recs))} tornadoes - "
            f"{cmp_txt} ({YEAR_AVG:,.0f}). The year's strongest was "
            f"rated {T.esc(rating_label(s))} "
            f"({T.esc(fmt_date_long(s['date']))}, "
            f"{T.esc(STATE_NAMES.get(s['st'], s['st']))}); its "
            f"deadliest killed {d['fat']} "
            f"({T.esc(fmt_date_long(d['date']))}). All told, the "
            f"year's tornadoes killed "
            f"{fmt_int(sum(r['fat'] for r in recs))} people and "
            f"injured {fmt_int(sum(r['inj'] for r in recs))}, as "
            "officially recorded.</p>")
        mc = [0] * 12
        for r in recs:
            mc[r["mo"] - 1] += 1
        b.append(month_chart(mc, r2, f"Tornadoes by month, {y}"))
        by_r = defaultdict(int)
        for r in recs:
            by_r[r["mag"]] += 1
        b.append("<h2>By rating</h2><table class=\"list\">"
                 "<tr><th>Rating</th><th>Count</th></tr>")
        for mag in sorted(by_r, key=lambda m: -99 if m is None else m):
            lbl = "Unknown" if mag is None or mag < 0 else str(mag)
            b.append(f"<tr><td>{T.esc(lbl)}</td><td>{by_r[mag]}</td></tr>")
        b.append("</table>")
        y_outbreaks = [dstr for dstr in OUTBREAK_DATES
                       if dstr.startswith(str(y))]
        if y_outbreaks:
            b.append("<h2>Outbreak days</h2><ul class=\"events\">")
            for dstr in y_outbreaks:
                drs = BY_DATE[dstr]
                b.append(
                    f'<li><a href="{r2}outbreaks/{dstr}/index.html">'
                    f"{T.esc(fmt_date_long(dstr))}</a> - "
                    f"{fmt_int(len(drs))} tornadoes, "
                    f"{fmt_int(sum(r['fat'] for r in drs))} deaths</li>")
            b.append("</ul>")
        top_deadly = sorted(recs, key=lambda r: -r["fat"])[:10]
        top_deadly = [r for r in top_deadly if r["fat"] > 0]
        if top_deadly:
            b.append(f"<h2>Deadliest tornadoes of {y}</h2>")
            b.append(tornado_table(top_deadly, r2))
        b.append('<p class="small">Source: SPC Tornado Database '
                 '1950-2025.</p>')
        emit(f"years/{y}/", f"Tornadoes of {y} - The Year in Tornadoes",
             f"{y} recorded {len(recs)} tornadoes. Counts by month "
             "and rating, the year's outbreaks and records.",
             "".join(b), "year_page", section="core", freq="monthly")


# ---------------- on this day ----------------

def build_onthisday():
    root = "../"
    parts = [T.notice_box(), "<h1>On this day in tornado history</h1>",
             "<p>Pick a date: every tornado recorded on that calendar "
             "day since 1950, the strongest and the deadliest.</p>"]
    for mo in range(1, 13):
        parts.append(f"<h2>{calendar.month_name[mo]}</h2><p>")
        links = []
        for dy in range(1, calendar.monthrange(2000, mo)[1] + 1):
            n = len(BY_MONTHDAY.get((mo, dy), []))
            links.append(f'<a href="{mo:02d}-{dy:02d}/index.html">'
                         f"{dy}</a> ({n})")
        parts.append(" &middot; ".join(links))
        parts.append("</p>")
    emit("on-this-day/", "On This Day in Tornado History",
         "Every tornado recorded on each calendar date since 1950.",
         "".join(parts), "onthisday_index", section="core",
         freq="monthly")
    # all 366 month-days (use leap year 2000 for Feb 29)
    for mo in range(1, 13):
        for dy in range(1, calendar.monthrange(2000, mo)[1] + 1):
            recs = BY_MONTHDAY.get((mo, dy), [])
            mmdd = f"{mo:02d}-{dy:02d}"
            r2 = "../../"
            label = f"{calendar.month_name[mo]} {dy}"
            b = [T.notice_box()]
            b.append(f"<h1>On this day: {T.esc(label)}</h1>")
            if recs:
                s = strongest(recs)
                d = deadliest(recs)
                b.append(
                    f"<p>{fmt_int(len(recs))} tornadoes have been "
                    f"recorded on {T.esc(label)} since 1950. The "
                    f"strongest was rated {T.esc(rating_label(s))} "
                    f"({s['yr']}, "
                    f"{T.esc(STATE_NAMES.get(s['st'], s['st']))}); "
                    f"the deadliest killed {d['fat']} ({d['yr']}). "
                    f"In all, tornadoes on this date have killed "
                    f"{fmt_int(sum(r['fat'] for r in recs))} people "
                    "across the record.</p>")
                b.append(tornado_table(recs, r2))
            else:
                b.append(f"<p>No tornado has been recorded on "
                         f"{T.esc(label)} in the 1950-2025 record.</p>")
            emit(f"on-this-day/{mmdd}/",
                 f"Tornadoes on {label} - On This Day in Tornado History",
                 f"{len(recs)} tornadoes have been recorded on "
                 f"{label} since 1950: the strongest, the deadliest "
                 "and the full list.",
                 "".join(b), "onthisday_page", section="days",
                 freq="monthly")


# ---------------- outbreaks ----------------

def build_outbreaks():
    root = "../"
    parts = [T.notice_box(), "<h1>Tornado outbreak days</h1>",
             "<p>Days with at least 40 recorded tornadoes, plus every "
             "day that produced an F5 or EF5 tornado - "
             f"{len(OUTBREAK_DATES)} days in the 1950-2025 record, "
             "under the rule this site publishes by.</p>",
             '<table class="list"><tr><th>Date</th><th>Tornadoes</th>'
             "<th>Deaths</th><th>Strongest</th></tr>"]
    for dstr in sorted(OUTBREAK_DATES,
                       key=lambda d: (-len(BY_DATE[d]), d)):
        rs = BY_DATE[dstr]
        parts.append(
            f'<tr><td><a href="{dstr}/index.html">'
            f"{T.esc(fmt_date_long(dstr))}</a></td>"
            f"<td>{fmt_int(len(rs))}</td>"
            f"<td>{fmt_int(sum(r['fat'] for r in rs))}</td>"
            f"<td>{T.esc(rating_label(strongest(rs)))}</td></tr>")
    parts.append("</table>")
    emit("outbreaks/", "Tornado Outbreak Days",
         "The 190 biggest outbreak days of the 1950-2025 record: "
         "days with 40+ tornadoes, and every F5/EF5 day.",
         "".join(parts), "outbreaks_index", section="core",
         freq="monthly")
    for dstr in OUTBREAK_DATES:
        rs = BY_DATE[dstr]
        r2 = "../../"
        s = strongest(rs)
        d = deadliest(rs)
        states_hit = sorted({r["st"] for r in rs})
        counties_hit = {r["county"] for r in rs if r["county"]}
        fat = sum(r["fat"] for r in rs)
        inj = sum(r["inj"] for r in rs)
        b = [T.notice_box()]
        b.append(f"<h1>The outbreak of {T.esc(fmt_date_long(dstr))}</h1>")
        b.append(
            f"<p>{fmt_int(len(rs))} tornadoes touched down on "
            f"{T.esc(fmt_date_long(dstr))} - the "
            f"{ordinal(DAY_RANK[dstr])}-busiest tornado day of the "
            f"{fmt_int(TOTAL_DAYS)} days with tornadoes in the "
            f"1950-2025 record. The day's tornadoes crossed "
            f"{len(states_hit)} state"
            f"{'s' if len(states_hit) != 1 else ''} "
            f"({', '.join(STATE_NAMES.get(x, x) for x in states_hit)}) "
            f"and {fmt_int(len(counties_hit))} counties, killed "
            f"{fmt_int(fat)} people and injured {fmt_int(inj)}, as "
            f"officially recorded. The strongest was "
            f"{rec_link(s, r2) if s['page'] else T.esc(rating_label(s) + ' - ' + fmt_date_long(s['date']))}; the "
            f"deadliest killed {d['fat']} "
            f"({T.esc(STATE_NAMES.get(d['st'], d['st']))}).</p>")
        b.append("<h2>Every tornado that day, in touchdown order</h2>")
        b.append(tornado_table(rs, r2))
        b.append('<p class="small">Source: SPC Tornado Database '
                 '1950-2025. Figures are the official record for the '
                 'calendar day as SPC dates it.</p>')
        emit(f"outbreaks/{dstr}/",
             f"Tornado Outbreak of {fmt_date_long(dstr)} - "
             f"{len(rs)} Tornadoes",
             f"{len(rs)} tornadoes on {fmt_date_long(dstr)}: the full "
             "table in touchdown order, the strongest and deadliest, "
             "and how the day ranks all-time.",
             "".join(b), "outbreak_page", section="days", freq="monthly")


# ---------------- guides ----------------

def build_guides():
    root = "../"
    parts = [T.notice_box(), "<h1>Tornado guides</h1>",
             "<p>Plain-English explainers written from National "
             "Weather Service and Storm Prediction Center material, "
             "with the sources listed on each page.</p>",
             '<ul class="events">']
    for g in G.GUIDES:
        parts.append(f'<li><a href="{g["slug"]}/index.html">'
                     f'{T.esc(g["title"])}</a><br>'
                     f'<span class="small">{T.esc(g["description"])}</span></li>')
    parts.append("</ul>")
    emit("guides/", "Tornado Guides",
         "The EF scale, watches vs warnings, how ratings are "
         "assigned, safety, climatology and myths - from official "
         "sources.", "".join(parts), "guides_index", section="core",
         freq="monthly")
    for g in G.GUIDES:
        body = g["body"]
        # guide bodies use root-relative-ish links written for depth 2
        srcs = "".join(
            f'<li><a href="{T.esc(u)}">{T.esc(n)}</a></li>'
            for n, u in g["sources"])
        full = (T.notice_box() + f"<h1>{T.esc(g['title'])}</h1>"
                + body + f"<h2>Sources</h2><ul>{srcs}</ul>")
        emit(f"guides/{g['slug']}/", g["title"], g["description"],
             full, "guide_page", section="core", freq="monthly")


# ---------------- trust pages ----------------

def build_trust():
    about = T.notice_box() + """
<h1>About TornadoWire</h1>
<p>TornadoWire tracks tornadoes in the United States from official
sources only: live warnings and watches from the National Weather
Service, preliminary storm reports from the Storm Prediction
Center, and the SPC Tornado Database - the official historical
record of every recorded US tornado from 1950 through 2025.</p>
<h2>How the site works</h2>
<p>The site rebuilds itself every 30 minutes. Live pages republish
active NWS tornado warnings and watches word for word. Each morning,
the previous day's preliminary reports are replaced with the Storm
Prediction Center's dated file and the day becomes permanent. The
historical archive is static between the SPC's own updates.</p>
<h2>How counties are assigned</h2>
<p>The SPC database records each tornado's state, touchdown point
and track, but no county. County pages on this site come from a
spatial join of those points and tracks against US Census Bureau
county boundaries, computed once when the archive was built.
Tornadoes whose recorded point falls just outside a generalized
boundary line are assigned to the nearest county and counted as
such in the build report; a small number of records carry no usable
coordinates and appear on state and year pages only.</p>
<h2>Honesty rules</h2>
<ul>
<li>Figures appear only as the source published them. A field the
source did not publish shows as "Not reported" - it is never
estimated or filled in.</li>
<li>Preliminary storm reports are labelled preliminary, and the
label stays until verified data replaces them.</li>
<li>Ratings are shown with their scale of record: Fujita (F) before
February 2007, Enhanced Fujita (EF) from February 2007.</li>
<li>Casualty figures come only from the official record - never
from news reports, and never summed across preliminary reports.</li>
</ul>
<h2>Who runs it</h2>
<p>TornadoWire is an independent site, not affiliated with NOAA,
the National Weather Service or the Storm Prediction Center.
Edited by Morgan Hill.</p>
<p>Sister sites in the same family:
<a href="https://quakewire.net">QuakeWire</a> (earthquakes and
severe weather) and <a href="https://recallwire.net">RecallWire</a>
(US product recalls).</p>
<h2>Contact</h2>
<p>Corrections, questions and feedback:
<a href="mailto:support@tornadowire.net">support@tornadowire.net</a>.</p>
"""
    emit("about/", "About TornadoWire",
         "What TornadoWire is, where its data comes from, how "
         "counties are assigned, and the honesty rules it publishes "
         "by.", about, "about_page", section="core", freq="monthly")

    disclaimer = T.live_notice_box() + """
<h1>Disclaimer: TornadoWire is not a warning system</h1>
<p><strong>If you are under a tornado warning right now, stop
reading and follow the National Weather Service and your local
media. Take shelter as the warning instructs. In an emergency,
call 911.</strong></p>
<p>TornadoWire republishes official data for information and
historical reference. It is not a warning system, not an official
source, and never the fastest way to learn of a warning:</p>
<ul>
<li>The site rebuilds on a 30-minute cycle. A warning can be issued,
expire, or be replaced inside that window.</li>
<li>Live warning pages reproduce the National Weather Service text
verbatim, but the copy here may already be superseded by a newer
statement from the issuing office.</li>
<li>Preliminary storm reports are unverified by definition and are
labelled as such.</li>
<li>Historical records are the official record as published; the
SPC and NCEI revise records, and this site's archive follows the
SPC publication it was built from.</li>
</ul>
<p>For official, current information: the National Weather Service
at <a href="https://www.weather.gov">weather.gov</a>, your local
NWS office, NOAA Weather Radio, and local broadcast media. Nothing
on this site should ever delay anyone's response to a warning.</p>
"""
    emit("disclaimer/", "Disclaimer - Not a Warning System",
         "TornadoWire republishes official data on a 30-minute "
         "cycle and is never the fastest source. For warnings, use "
         "the National Weather Service.",
         disclaimer, "disclaimer_page", section="core", freq="monthly")

    if T.GA_ID:
        analytics_section = """
<h2>Google Analytics and cookies</h2>
<p>This site uses Google Analytics 4 to measure traffic in aggregate:
which pages are visited, how often, and in roughly what numbers. It
is how the site's editor can tell which parts of the archive readers
actually use.</p>
<p>Google Analytics sets first-party cookies (the main one is called
_ga and can last up to two years) and processes information including
the pages you visit, your approximate location as derived from your
IP address, your device and browser type, the site that referred you,
and how long you spend on pages. Google Analytics 4 does not store
your IP address. The data is used only in aggregate, to understand
readership; no advertising features are enabled, the data is not
sold, and it is never used to try to identify an individual
visitor.</p>
<p>You can opt out of Google Analytics by installing Google's
<a href="https://tools.google.com/dlpage/gaoptout">opt-out browser
add-on</a>, or by blocking or deleting cookies in your browser
settings. Google's own handling of the data is described in
<a href="https://policies.google.com/privacy">Google's privacy
policy</a> and in
<a href="https://policies.google.com/technologies/partner-sites">how
Google uses information from sites that use its services</a>.</p>
"""
    else:
        analytics_section = ('<p class="small">This site currently runs '
                             'no analytics or advertising cookies.</p>')
    privacy = T.notice_box() + """
<h1>Privacy</h1>
<p class="small">Last updated December 24, 2026.</p>
<p>TornadoWire is a static website. It has no accounts, no comments,
no sign-ups and no contact forms, and it does not collect personal
information from visitors.</p>
<h2>Hosting</h2>
<p>The site is hosted on GitHub Pages, which, like any web host,
processes standard server logs (including IP addresses) to serve
pages; see
<a href="https://docs.github.com/en/site-policy/privacy-policies/github-privacy-statement">GitHub's
privacy statement</a> for how it handles that data.</p>
""" + analytics_section + """
<h2>Links to other sites</h2>
<p>Links on this site lead to official sources (NOAA, the National
Weather Service, the Storm Prediction Center, the Census Bureau)
and to sister sites in the same family. Those sites have their own
privacy practices.</p>
<h2>Contact</h2>
<p>Questions about this policy can be sent to
<a href="mailto:support@tornadowire.net">support@tornadowire.net</a>.</p>
<h2>Changes to this policy</h2>
<p>If this policy changes, the updated version will be posted on
this page with a new date at the top.</p>
"""
    emit("privacy/", "Privacy",
         "TornadoWire collects no personal information: no accounts, "
         "no forms, no sign-ups.", privacy, "privacy_page",
         section="core", freq="monthly")


# ---------------- articles ----------------

def build_articles():
    root = "../"
    arts = []
    if os.path.isdir(ARTICLES_DIR):
        for fn in sorted(os.listdir(ARTICLES_DIR)):
            if fn.endswith(".json"):
                with open(os.path.join(ARTICLES_DIR, fn),
                          encoding="utf-8") as fh:
                    arts.append(json.load(fh))
    arts.sort(key=lambda a: a.get("date", ""), reverse=True)
    parts = [T.notice_box(), "<h1>TornadoWire articles</h1>",
             "<p>Reported features from the official record: outbreak "
             "retrospectives, safety explainers and the stories the "
             "archive tells. Every article cites its sources, and "
             "casualty figures come only from the official record.</p>"]
    if arts:
        parts.append('<ul class="events">')
        for a in arts:
            parts.append(
                f'<li><a href="{a["slug"]}/index.html">'
                f'{T.esc(a["title"])}</a><br><span class="small">'
                f'{T.esc(a.get("date", ""))} - '
                f'{T.esc(a.get("excerpt", ""))}</span></li>')
        parts.append("</ul>")
    else:
        parts.append("<p>The first articles are being prepared and "
                     "will appear here ahead of the spring season.</p>")
    emit("articles/", "TornadoWire Articles",
         "Outbreak retrospectives, EF-scale and safety explainers "
         "from the official record.", "".join(parts), "articles_index",
         section="core", freq="weekly")
    for a in arts:
        srcs = "".join(f'<li><a href="{T.esc(u)}">{T.esc(u)}</a></li>'
                       for u in a.get("sources", []))
        body = (T.notice_box() + f"<h1>{T.esc(a['title'])}</h1>"
                f"<p class=\"pdate\">{T.esc(a.get('date', ''))}</p>"
                + a.get("body_html", "")
                + (f"<h2>Sources</h2><ul>{srcs}</ul>" if srcs else ""))
        emit(f"articles/{a['slug']}/", a["title"],
             a.get("excerpt", ""), body, "article_page", section="core",
             freq="monthly")


# ---------------- PWA ----------------

SW_TEMPLATE = """// TornadoWire service worker - generated by build.py.
// Network-first for pages (data refreshes every 30 minutes and must
// never be served stale as current); cache-first for static assets.
var CACHE = "tornadowire-__VERSION__";
var STATIC_ASSETS = [
  "./",
  "./manifest.webmanifest",
  "./assets/icons/icon-192.png",
  "./assets/icons/icon-512.png",
  "./assets/icons/icon-maskable-512.png",
  "./assets/icons/apple-touch-icon.png"
];
self.addEventListener("install", function (event) {
  event.waitUntil(
    caches.open(CACHE).then(function (cache) {
      return cache.addAll(STATIC_ASSETS);
    }).then(function () { return self.skipWaiting(); })
  );
});
self.addEventListener("activate", function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.map(function (key) {
        return key === CACHE ? null : caches.delete(key);
      }));
    }).then(function () { return self.clients.claim(); })
  );
});
self.addEventListener("fetch", function (event) {
  var request = event.request;
  if (request.method !== "GET") { return; }
  var url = new URL(request.url);
  if (url.origin !== self.location.origin) { return; }
  var isPage = request.mode === "navigate" ||
    (request.headers.get("accept") || "").indexOf("text/html") !== -1;
  if (isPage) {
    event.respondWith(
      fetch(request).then(function (response) {
        if (response.ok) {
          var copy = response.clone();
          caches.open(CACHE).then(function (cache) {
            cache.put(request, copy);
          });
        }
        return response;
      }).catch(function () {
        return caches.match(request, {ignoreSearch: true}).then(
          function (cached) { return cached || caches.match("./"); });
      })
    );
    return;
  }
  event.respondWith(
    caches.match(request, {ignoreSearch: true}).then(function (cached) {
      if (cached) { return cached; }
      return fetch(request).then(function (response) {
        if (response.ok) {
          var copy = response.clone();
          caches.open(CACHE).then(function (cache) {
            cache.put(request, copy);
          });
        }
        return response;
      });
    })
  );
});
"""


def build_pwa():
    manifest = {
        "name": "TornadoWire",
        "short_name": "TornadoWire",
        "description": CONFIG.get("tagline", ""),
        "start_url": "./",
        "scope": "./",
        "display": "standalone",
        "background_color": "#f7f9fb",
        "theme_color": "#263238",
        "icons": [
            {"src": "assets/icons/icon-192.png", "sizes": "192x192",
             "type": "image/png"},
            {"src": "assets/icons/icon-512.png", "sizes": "512x512",
             "type": "image/png"},
            {"src": "assets/icons/icon-maskable-512.png",
             "sizes": "512x512", "type": "image/png",
             "purpose": "maskable"},
        ],
    }
    write("manifest.webmanifest", json.dumps(manifest, indent=2) + "\n")
    version = NOW.strftime("%Y%m%d%H%M")
    write("sw.js", SW_TEMPLATE.replace("__VERSION__", version))
    counts["pwa"] = 2


# ---------------- sitemaps ----------------

def build_sitemaps():
    def urlset(entries):
        items = []
        for path, lastmod, freq, _sec in entries:
            loc = f"{BASE_URL}/{path}" if path else f"{BASE_URL}/"
            items.append(f"<url><loc>{loc}</loc>"
                         f"<lastmod>{lastmod}</lastmod>"
                         f"<changefreq>{freq}</changefreq></url>")
        return ('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                + "\n".join(items) + "\n</urlset>\n")

    seen = set()
    sections = {}
    order = []
    for entry in sitemap:
        if entry[0] in seen:
            continue
        seen.add(entry[0])
        sec = entry[3]
        if sec not in sections:
            sections[sec] = []
            order.append(sec)
        sections[sec].append(entry)
    # spec order: core first, then states/counties, events, day archive
    order.sort(key=lambda s: {"core": 0, "states-counties": 1,
                              "events": 2, "days": 3}.get(s, 9))
    index_items = []
    n_maps = 0
    for name in order:
        entries = sections[name]
        chunks = [entries[i:i + 50000]
                  for i in range(0, len(entries), 50000)]
        for j, chunk in enumerate(chunks, 1):
            fname = (f"sitemap-{name}.xml" if len(chunks) == 1
                     else f"sitemap-{name}-{j}.xml")
            write(fname, urlset(chunk))
            index_items.append(
                f"<sitemap><loc>{BASE_URL}/{fname}</loc>"
                f"<lastmod>{BUILD_DATE}</lastmod></sitemap>")
            n_maps += 1
        print(f"  sitemap section {name}: {len(entries)} URLs")
    write("sitemap.xml",
          '<?xml version="1.0" encoding="UTF-8"?>\n'
          '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "\n".join(index_items) + "\n</sitemapindex>\n")
    write("robots.txt", f"User-agent: *\nAllow: /\n\n"
                        f"Sitemap: {BASE_URL}/sitemap.xml\n")
    write("CNAME", BASE_URL.split("://", 1)[-1].split("/")[0] + "\n")
    return n_maps


# ---------------- main ----------------

def main():
    if os.path.isdir(DIST):
        shutil.rmtree(DIST)
    os.makedirs(DIST)
    assets = os.path.join(HERE, "assets")
    if os.path.isdir(assets):
        shutil.copytree(assets, os.path.join(DIST, "assets"))

    build_home()
    build_alerts()
    build_days()
    build_events()
    build_counties()
    build_states()
    build_years()
    build_onthisday()
    build_outbreaks()
    build_guides()
    build_trust()
    build_articles()

    write("404.html", T.page(
        "Page not found", "Page not found", "",
        "<h1>Page not found</h1><p>This page does not exist. Weather "
        "alert pages are removed when the warning expires.</p>",
        STAMP, canonical=f"{BASE_URL}/404.html"))
    counts["not_found"] = 1

    build_pwa()
    n_maps = build_sitemaps()

    print("Build report:")
    print(f"  archive records:        {len(RECORDS)}")
    print(f"  event pages:            {counts['event_page']}")
    print(f"  county pages:           {counts['county_page']}")
    print(f"  state pages:            {counts['state_page']}")
    print(f"  year pages:             {counts['year_page']}")
    print(f"  on-this-day pages:      {counts['onthisday_page']}")
    print(f"  outbreak pages:         {counts['outbreak_page']}")
    print(f"  guide pages:            {counts['guide_page']}")
    print(f"  day pages (from launch):{counts['day_page']}")
    print(f"  live alert pages:       {counts['alert_page']}")
    print(f"  join stats:             {ARCHIVE.get('join_stats')}")
    total = sum(counts.values()) + 2 + n_maps
    print("Build complete:", dict(counts),
          "| URLs in sitemaps:", len(sitemap),
          "| pages+files:", total)


if __name__ == "__main__":
    main()
