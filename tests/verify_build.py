"""Build verification for TornadoWire (family pattern: counted
checks against the source data, template checks on samples of every
page type, and a full internal link check across dist/).

    python3 tests/verify_build.py

Exits non-zero and prints FAIL lines when anything is off; prints a
counted summary either way. Recomputes every expectation from
data/archive.json rather than trusting build.py's own counters.
"""
import json
import os
import re
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DIST = os.path.join(ROOT, "dist")
BASE = "https://tornadowire.net"

failures = []
checks = 0


def check(cond, label, detail=""):
    global checks
    checks += 1
    if not cond:
        failures.append(f"{label} {detail}".strip())
        print(f"FAIL: {label} {detail}")


def read(rel):
    with open(os.path.join(DIST, rel), encoding="utf-8") as fh:
        return fh.read()


def dirs(rel):
    p = os.path.join(DIST, rel)
    if not os.path.isdir(p):
        return []
    return sorted(d for d in os.listdir(p)
                  if os.path.isdir(os.path.join(p, d)))


def main():
    arch = json.load(open(os.path.join(ROOT, "data", "archive.json"),
                          encoding="utf-8"))
    recs = arch["records"]
    counties = arch["counties"]

    # ---- counted verification, recomputed from the source data ----
    check(len(recs) == 73458, "archive record count", f"got {len(recs)}")
    exp_events = sum(1 for r in recs
                     if (r["mag"] is not None and r["mag"] >= 2)
                     or (r["fat"] or 0) > 0)
    got_events = len(dirs("tornadoes"))
    check(got_events == exp_events, "event page count",
          f"expected {exp_events}, got {got_events}")
    touched = {r["county"] for r in recs if r["county"]}
    crossed = set()
    for r in recs:
        crossed.update(r["crossed"])
    exp_counties = len(touched | crossed)
    county_dirs = []
    for st_dir in dirs("counties"):
        for c_dir in dirs(os.path.join("counties", st_dir)):
            county_dirs.append(f"{st_dir}/{c_dir}")
    check(len(county_dirs) == exp_counties, "county page count",
          f"expected {exp_counties}, got {len(county_dirs)}")
    by_date = defaultdict(list)
    for r in recs:
        by_date[r["date"]].append(r)
    exp_outbreaks = sum(1 for d, rs in by_date.items()
                        if len(rs) >= 40
                        or any(r["mag"] == 5 for r in rs))
    got_outbreaks = len(dirs("outbreaks"))
    check(got_outbreaks == exp_outbreaks, "outbreak page count",
          f"expected {exp_outbreaks}, got {got_outbreaks}")
    check(len(dirs("states")) == 53, "state page count",
          f"got {len(dirs('states'))}")
    check(len(dirs("years")) == 76, "year page count",
          f"got {len(dirs('years'))}")
    check(len(dirs("on-this-day")) == 366, "on-this-day page count",
          f"got {len(dirs('on-this-day'))}")
    check(len(dirs("guides")) == 8, "guide page count",
          f"got {len(dirs('guides'))}")
    check(sum(r["fat"] for r in recs) == 6341, "archive fatalities",
          f"got {sum(r['fat'] for r in recs)}")
    check(sum(r["inj"] for r in recs) == 99311, "archive injuries",
          f"got {sum(r['inj'] for r in recs)}")

    # ---- sitemap checks ----
    index = read("sitemap.xml")
    for sec in ("core", "states-counties", "events", "days"):
        check(f"sitemap-{sec}.xml" in index, f"sitemap index lists {sec}")
        body = read(f"sitemap-{sec}.xml")
        check(body.count("<url>") > 0, f"sitemap-{sec} non-empty")
    all_maps = "".join(read(f"sitemap-{s}.xml") for s in
                       ("core", "states-counties", "events", "days"))
    n_urls = all_maps.count("<url>")
    n_index_pages = 0
    for dirpath, _dn, files in os.walk(DIST):
        if "index.html" in files:
            n_index_pages += 1
    check(n_urls == n_index_pages,
          "sitemap URL total equals emitted page count",
          f"sitemap {n_urls}, pages {n_index_pages}")
    lastmods = set(re.findall(r"<lastmod>([^<]+)</lastmod>", all_maps))
    check(len(lastmods) == 1, "sitemap lastmod uniform (build date)",
          f"got {sorted(lastmods)[:5]}")
    lm = next(iter(lastmods)) if lastmods else ""
    check(lm >= "2026-01-01", "sitemap lastmod is a build date", lm)
    check(read("CNAME").strip() == "tornadowire.net", "CNAME content")
    robots = read("robots.txt")
    check(f"{BASE}/sitemap.xml" in robots, "robots points at sitemap")

    # ---- template checks on one sample of each page type ----
    joplin = next(r for r in recs if r["date"] == "2011-05-22"
                  and r["st"] == "MO" and r["fat"] == 158)
    samples = {
        "home": "index.html",
        "event": f"tornadoes/{joplin['slug']}/index.html",
        "county": "counties/texas/harris/index.html",
        "state": "states/texas/index.html",
        "year": "years/2011/index.html",
        "on-this-day": "on-this-day/04-27/index.html",
        "outbreak": "outbreaks/2011-04-27/index.html",
        "guide": "guides/ef-scale/index.html",
        "about": "about/index.html",
        "disclaimer": "disclaimer/index.html",
        "alerts": "alerts/index.html",
        "today": "today/index.html",
        "articles": "articles/index.html",
    }
    for kind, rel in samples.items():
        html = read(rel)
        check('<link rel="canonical" href="' in html,
              f"{kind}: canonical present")
        m = re.search(r'<link rel="canonical" href="([^"]+)"', html)
        check(bool(m) and m.group(1).startswith(BASE + "/"),
              f"{kind}: canonical on tornadowire.net",
              m.group(1) if m else "none")
        check("Not a warning system" in html,
              f"{kind}: not-a-warning line present")
        check("break-all" not in html and "hyphens:auto" not in html
              and "hyphens: auto" not in html,
              f"{kind}: no split-word CSS")
    check("googletagmanager" not in read("index.html"),
          "no GA snippet while ga_id is empty")
    check("Edited by Morgan Hill" in read("about/index.html"),
          "About carries the editor line")
    # content spot checks against the record itself
    ev = read(samples["event"])
    check("158" in ev and "EF5" in ev, "Joplin event page facts")
    ob = read(samples["outbreak"])
    check("210 tornadoes" in ob, "Apr 27 2011 outbreak count on page")
    tx = read(samples["state"])
    check("9,610" in tx, "Texas total on state page")
    check("Preliminary reports" in read("today/index.html")
          or "No report data" in read("today/index.html")
          or "No tornado reports" in read("today/index.html"),
          "today page carries preliminary labelling")

    # ---- full internal link check ----
    href_re = re.compile(r'href="([^"]+)"')
    broken = []
    n_links = 0
    for dirpath, _dn, files in os.walk(DIST):
        for fn in files:
            if not fn.endswith(".html"):
                continue
            full = os.path.join(dirpath, fn)
            rel_dir = os.path.relpath(dirpath, DIST)
            with open(full, encoding="utf-8") as fh:
                content = fh.read()
            for href in href_re.findall(content):
                if href.startswith(("http://", "https://", "mailto:",
                                    "#", "data:")):
                    continue
                n_links += 1
                target = href.split("#")[0]
                if not target:
                    continue
                resolved = os.path.normpath(
                    os.path.join(rel_dir, target))
                cand = os.path.join(DIST, resolved)
                if os.path.isdir(cand):
                    cand = os.path.join(cand, "index.html")
                if not os.path.exists(cand):
                    broken.append((os.path.join(rel_dir, fn), href))
    check(not broken, "internal link check",
          f"{len(broken)} broken of {n_links}: {broken[:5]}")

    total_bytes = 0
    n_files = 0
    for dirpath, _dn, files in os.walk(DIST):
        for fn in files:
            total_bytes += os.path.getsize(os.path.join(dirpath, fn))
            n_files += 1
    print(f"dist: {n_files} files, {total_bytes / 1e6:.1f} MB content")
    print(f"links checked: {n_links}, broken: {len(broken)}")
    print(f"{checks} checks, {len(failures)} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
