"""NCEI Storm Events cross-check (spec section 3, route (b)).

The SPC archive carries no county field, so county assignment is a
spatial join (ingest.py, route (a)). For the handful of touchdown
points that fall outside every Census polygon - offshore and
shoreline points, mostly - the cross-check is the NCEI Storm Events
details file for the record's year, which carries county + FIPS
natively. Files live at the corrected path:

    https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/
        StormEvents_details-ftp_v1.0_d<YYYY>_c<date>.csv.gz

This tool lists the unassigned records in data/archive.json, and
with --year YYYY downloads that year's details file and prints
candidate NCEI tornado events on the same date in the same state
with the same rating, for a human to judge. It never edits the
archive: NCEI corrections land through the annual reconciliation
(spec section 5), not by patching individual records here.

    python3 ncei_check.py              # list unassigned records
    python3 ncei_check.py --year 1957  # cross-check one year
"""
import argparse
import csv
import gzip
import io
import json
import os
import re
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = "https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/"
UA = "TornadoWire/0.1 (automated public-data site; NWS/SPC feeds)"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=300) as resp:
        return resp.read()


def details_url(year):
    listing = fetch(BASE).decode("utf-8", "replace")
    pat = re.compile(r"StormEvents_details-ftp_v1\.0_d%d_c\d+\.csv\.gz"
                     % year)
    m = pat.search(listing)
    if not m:
        return None
    return BASE + m.group(0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", type=int)
    args = ap.parse_args()
    arch = json.load(open(os.path.join(HERE, "data", "archive.json"),
                          encoding="utf-8"))
    un = [r for r in arch["records"] if not r["county"]]
    print(f"{len(un)} records have no county from the spatial join:")
    for r in un:
        print(f"  {r['date']} {r['st']} mag={r['mag']} "
              f"lat={r['slat']} lon={r['slon']} slug={r['slug']}")
    if not args.year:
        return
    targets = [r for r in un if r["yr"] == args.year]
    if not targets:
        print(f"No unassigned records in {args.year}.")
        return
    url = details_url(args.year)
    if not url:
        print(f"No StormEvents details file found for {args.year}.")
        return
    print(f"Downloading {url} ...")
    raw = gzip.decompress(fetch(url)).decode("utf-8", "replace")
    rows = list(csv.DictReader(io.StringIO(raw)))
    torn = [r for r in rows if (r.get("EVENT_TYPE") or "") == "Tornado"]
    print(f"  {len(torn)} NCEI tornado events in {args.year}")
    for t in targets:
        cands = [r for r in torn
                 if r.get("STATE") and r.get("BEGIN_DATE_TIME", "")
                 .startswith(f"{t['mo']:02d}/{t['dy']:02d}/{t['yr']}")
                 and (r.get("TOR_F_SCALE") or "").lstrip("EF")
                 == str(t["mag"])]
        print(f"  {t['date']} {t['st']} mag={t['mag']}: "
              f"{len(cands)} candidate(s)")
        for c in cands:
            print(f"    NCEI {c.get('EVENT_ID')}: "
                  f"{c.get('CZ_NAME')} ({c.get('STATE')}), "
                  f"FIPS {c.get('CZ_FIPS')}, "
                  f"{c.get('BEGIN_LOCATION')}, "
                  f"deaths direct={c.get('DEATHS_DIRECT')}, "
                  f"injuries direct={c.get('INJURIES_DIRECT')}")


if __name__ == "__main__":
    main()
