"""Collector: pulls the live tornado layer into data/store.json.

Sources (both free, no API key):
  * api.weather.gov - all currently active NWS alerts; tornado
    warnings, tornado watches and tornado emergencies are kept
    (filtered client-side, the family pattern). The full NWS text is
    stored verbatim: warning language is never paraphrased anywhere
    on this site.
  * SPC storm reports (spc.noaa.gov/climo/reports/) - today's
    preliminary tornado reports (today_torn.csv), and the dated
    report files used to finalize a day. SPC's dated file for a day
    appears the next morning; every run tries the two most recent
    days, and a day whose dated file has been pulled is marked
    finalized (its page drops the "preliminary" label).

Design rules (from the spec):
  * Never invent a number. Fields a feed did not publish stay null.
  * Degrade gracefully: a failed feed keeps the previously stored
    data and records the error instead of aborting the run.
  * NWS alerts are transient: the alert set is replaced wholesale on
    every successful pull, so expired warnings never linger.

Usage: python3 collect.py
"""
import csv
import io
import json
import os
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
STORE_PATH = os.path.join(HERE, "data", "store.json")
USER_AGENT = "TornadoWire/0.1 (automated public-data site; NWS/SPC feeds)"

NWS_ALERTS = "https://api.weather.gov/alerts/active"
SPC_TODAY = "https://www.spc.noaa.gov/climo/reports/today_torn.csv"
SPC_DATED = "https://www.spc.noaa.gov/climo/reports/{yymmdd}_rpts_torn.csv"

TORNADO_EVENTS = ("Tornado Warning", "Tornado Watch")


def fetch_json(url, accept="application/json", timeout=120):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT,
                                               "Accept": accept})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_text(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def load_store():
    if os.path.exists(STORE_PATH):
        with open(STORE_PATH, encoding="utf-8") as fh:
            return json.load(fh)
    return {"meta": {}, "alerts": {}, "reports": {}}


def save_store(store):
    os.makedirs(os.path.dirname(STORE_PATH), exist_ok=True)
    tmp = STORE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(store, fh, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, STORE_PATH)


# ---------------- NWS alerts ----------------

def normalise_alert(feature):
    p = feature.get("properties", {})
    params = p.get("parameters") or {}

    def first(key):
        vals = params.get(key) or []
        return vals[0] if vals else None

    geocode = p.get("geocode") or {}
    return {
        "id": p.get("id") or feature.get("id"),
        "event": p.get("event") or "",
        "severity": p.get("severity"),
        "certainty": p.get("certainty"),
        "urgency": p.get("urgency"),
        "headline": p.get("headline"),
        "areaDesc": p.get("areaDesc"),
        "description": p.get("description"),
        "instruction": p.get("instruction"),
        "senderName": p.get("senderName"),
        "sent": p.get("sent"),
        "effective": p.get("effective"),
        "expires": p.get("expires"),
        "ends": p.get("ends"),
        "damage_threat": first("tornadoDamageThreat"),
        "detection": first("tornadoDetection"),
        "max_hail": first("maxHailSize"),
        "max_gust": first("maxWindGust"),
        "ugc": geocode.get("UGC") or [],
        "same": geocode.get("SAME") or [],
        "geometry": feature.get("geometry"),
    }


def is_tornado_alert(a):
    if a["event"] in TORNADO_EVENTS:
        return True
    # A tornado emergency is issued as a Tornado Warning whose damage
    # threat tag is CATASTROPHIC; it is already covered by the check
    # above, but keep the rule explicit.
    return a["event"] == "Tornado Warning" and \
        (a.get("damage_threat") or "").upper() == "CATASTROPHIC"


def collect_nws(store):
    url = NWS_ALERTS
    alerts = {}
    pages = 0
    total = 0
    while url and pages < 10:  # follow pagination, capped for safety
        data = fetch_json(url, accept="application/geo+json")
        for f in data.get("features", []):
            total += 1
            a = normalise_alert(f)
            if a["id"] and is_tornado_alert(a):
                alerts[a["id"]] = a
        url = (data.get("pagination") or {}).get("next")
        pages += 1
    store["alerts"] = alerts  # active set replaces the old one wholesale
    return len(alerts), total


# ---------------- SPC storm reports ----------------

def parse_reports(text):
    """today_torn.csv schema (verified 2026-12-12): Time, F_Scale,
    Location, County, State, Lat, Lon, Comments."""
    rows = []
    reader = csv.DictReader(io.StringIO(text))
    for r in reader:
        try:
            lat = float(r.get("Lat") or "")
            lon = float(r.get("Lon") or "")
        except ValueError:
            lat = lon = None
        rows.append({
            "time": (r.get("Time") or "").strip(),
            "f_scale": (r.get("F_Scale") or "").strip(),
            "location": (r.get("Location") or "").strip(),
            "county": (r.get("County") or "").strip(),
            "state": (r.get("State") or "").strip(),
            "lat": lat, "lon": lon,
            "comments": (r.get("Comments") or "").strip(),
        })
    return rows


def spc_day_utc(now):
    """SPC's report day runs 12:00 UTC to 12:00 UTC; before noon UTC
    'today' at SPC is still yesterday's file day. We keep calendar
    bookkeeping in UTC and label pages by the SPC file date."""
    if now.hour < 12:
        return (now - timedelta(days=1)).date()
    return now.date()


def collect_spc(store, now):
    reports = store.setdefault("reports", {})
    today = spc_day_utc(now)
    fetched = []
    # Today's preliminary file.
    try:
        rows = parse_reports(fetch_text(SPC_TODAY))
        key = today.isoformat()
        prev = reports.get(key) or {}
        if not prev.get("final"):
            reports[key] = {"rows": rows, "final": False,
                            "fetched_at": now.isoformat()}
        fetched.append(f"today ({key}): {len(rows)} reports")
    except Exception as exc:
        fetched.append(f"today FAILED: {exc}")
    # Dated files finalize a day (~06:00 ET next morning). Try the two
    # most recent SPC days every run; a 404 just means "not yet".
    for back in (1, 2):
        day = today - timedelta(days=back)
        key = day.isoformat()
        if (reports.get(key) or {}).get("final"):
            continue
        url = SPC_DATED.format(yymmdd=day.strftime("%y%m%d"))
        try:
            rows = parse_reports(fetch_text(url))
        except Exception:
            continue  # dated file not posted yet
        reports[key] = {"rows": rows, "final": True,
                        "fetched_at": now.isoformat()}
        fetched.append(f"finalized {key}: {len(rows)} reports")
    # Prune empty, non-final days older than a week (no reports ever
    # arrived); keep finalized days and any day with reports forever -
    # they are the day-page archive from launch forward.
    cutoff = (today - timedelta(days=7)).isoformat()
    for key in list(reports):
        if key < cutoff and not reports[key].get("final") \
                and not reports[key].get("rows"):
            del reports[key]
    return fetched


def main():
    store = load_store()
    now = datetime.now(timezone.utc)
    print("Collecting ...")
    meta = store.setdefault("meta", {})
    meta.setdefault("feeds", {})
    try:
        n_torn, n_all = collect_nws(store)
        meta["feeds"]["nws"] = {"ok": True, "at": now.isoformat(),
                                "active_alerts": n_all,
                                "tornado_alerts": n_torn}
        print(f"  NWS: {n_all} active alerts, {n_torn} tornado")
    except Exception as exc:
        meta["feeds"]["nws"] = {"ok": False, "at": now.isoformat(),
                                "error": str(exc)}
        print(f"  NWS FAILED: {exc}")
    try:
        notes = collect_spc(store, now)
        meta["feeds"]["spc"] = {"ok": True, "at": now.isoformat(),
                                "notes": notes}
        for n in notes:
            print(f"  SPC: {n}")
    except Exception as exc:
        meta["feeds"]["spc"] = {"ok": False, "at": now.isoformat(),
                                "error": str(exc)}
        print(f"  SPC FAILED: {exc}")
    meta["last_collect"] = now.isoformat()
    save_store(store)
    days = store.get("reports", {})
    print(f"Store: {len(store['alerts'])} tornado alerts, "
          f"{len(days)} report days "
          f"({sum(1 for d in days.values() if d.get('final'))} finalized).")


if __name__ == "__main__":
    main()
