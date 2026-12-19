"""Archive ingest: SPC Tornado Database 1950-2025 + Census county join.

One-time (then ~annual) build step. Downloads are staged in data/raw/
by hand (see README); this script reads:

  * data/raw/x/1950-2025-torn-initpoint/  (touchdown points + full DBF)
  * data/raw/x/1950-2025-torn-aspath/     (track polylines, same DBF)
  * data/raw/x/cb_2024_us_county_20m.*    (Census cartographic counties)

and writes data/archive.json: every SPC record with its touchdown
county (spatial join of the touchdown point against the Census county
polygons, spec route (a)), the counties its track crossed (sampled
point-in-polygon along the aspath polyline), and a simplified track
for the tornadoes that earn their own page. Points that fall outside
every polygon (coarse 20 m boundaries leave slivers along coasts and
borders) fall back to the nearest polygon within 0.2 degrees; the
ingest report states exactly how many took each route and how many
stayed unassigned, so the county counts are auditable.

No third-party packages: DBF and SHP are parsed with the standard
library only, matching the family rule.

    python3 ingest.py            # build data/archive.json + report
"""
import json
import math
import os
import struct
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "data", "raw", "x")
INIT_DIR = os.path.join(RAW, "1950-2025-torn-initpoint")
PATH_DIR = os.path.join(RAW, "1950-2025-torn-aspath")
COUNTY_SHP = os.path.join(RAW, "cb_2024_us_county_20m.shp")
COUNTY_DBF = os.path.join(RAW, "cb_2024_us_county_20m.dbf")
OUT = os.path.join(HERE, "data", "archive.json")

NEAREST_MAX_DEG = 0.2      # fallback assignment radius for sliver points
PATH_SAMPLE_DEG = 0.025    # sampling step along tracks (~2.5 km)


# ---------------- minimal DBF reader ----------------

def dbf_rows(path):
    with open(path, "rb") as fh:
        data = fh.read()
    nrec = struct.unpack("<I", data[4:8])[0]
    hlen = struct.unpack("<H", data[8:10])[0]
    rlen = struct.unpack("<H", data[10:12])[0]
    fields = []
    off = 32
    while data[off] != 0x0D:
        d = data[off:off + 32]
        name = d[:11].split(b"\x00")[0].decode("ascii", "replace").lower()
        fields.append((name, chr(d[11]), d[16]))
        off += 32
    rows = []
    pos = hlen
    for _ in range(nrec):
        rec = data[pos:pos + rlen]
        pos += rlen
        if rec[:1] == b"*":  # deleted record
            continue
        row = {}
        p = 1
        for name, ftype, flen in fields:
            raw = rec[p:p + flen]
            p += flen
            if ftype == "C":
                row[name] = raw.decode("utf-8", "replace").strip()
            else:  # N / F numeric
                s = raw.decode("ascii", "replace").strip()
                if s == "":
                    row[name] = None
                else:
                    try:
                        row[name] = int(s)
                    except ValueError:
                        try:
                            row[name] = float(s)
                        except ValueError:
                            row[name] = None
        rows.append(row)
    return rows


# ---------------- minimal SHP reader ----------------

def shp_geoms(path):
    """Yield one geometry per record: ('point', (x, y)) or
    ('parts', [[(x, y), ...], ...]) for polyline/polygon records."""
    with open(path, "rb") as fh:
        data = fh.read()
    pos = 100  # file header
    n = len(data)
    while pos + 8 <= n:
        _recno, clen = struct.unpack(">ii", data[pos:pos + 8])
        body = data[pos + 8: pos + 8 + clen * 2]
        pos += 8 + clen * 2
        if len(body) < 4:
            yield None
            continue
        stype = struct.unpack("<i", body[:4])[0]
        if stype == 0:
            yield None
        elif stype in (1, 11, 21):  # Point / PointZ / PointM
            x, y = struct.unpack("<dd", body[4:20])
            yield ("point", (x, y))
        elif stype in (3, 5, 13, 15, 23, 25):  # PolyLine / Polygon (+Z/M)
            nparts, npoints = struct.unpack("<ii", body[36:44])
            parts_idx = struct.unpack("<%di" % nparts, body[44:44 + 4 * nparts])
            poff = 44 + 4 * nparts
            pts = struct.unpack("<%dd" % (2 * npoints),
                                body[poff:poff + 16 * npoints])
            points = [(pts[2 * i], pts[2 * i + 1]) for i in range(npoints)]
            parts = []
            for i, start in enumerate(parts_idx):
                end = parts_idx[i + 1] if i + 1 < nparts else npoints
                parts.append(points[start:end])
            yield ("parts", parts)
        else:
            yield None


# ---------------- geometry helpers ----------------

def ring_bbox(ring):
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    return (min(xs), min(ys), max(xs), max(ys))


def point_in_ring(x, y, ring):
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if ((yi > y) != (yj > y)) and \
                (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
            inside = not inside
        j = i
    return inside


def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    if dx == 0 and dy == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


class CountyIndex:
    """Grid-indexed county polygons for point lookup + nearest fallback."""

    def __init__(self, counties):
        self.counties = counties  # list of dicts with 'rings' and 'bbox'
        self.grid = defaultdict(list)
        for idx, c in enumerate(counties):
            x0, y0, x1, y1 = c["bbox"]
            for gx in range(int(math.floor(x0)), int(math.floor(x1)) + 1):
                for gy in range(int(math.floor(y0)), int(math.floor(y1)) + 1):
                    self.grid[(gx, gy)].append(idx)

    def _candidates(self, x, y, ring=0):
        seen = set()
        out = []
        gx, gy = int(math.floor(x)), int(math.floor(y))
        for dx in range(-ring, ring + 1):
            for dy in range(-ring, ring + 1):
                for idx in self.grid.get((gx + dx, gy + dy), ()):
                    if idx not in seen:
                        seen.add(idx)
                        out.append(idx)
        return out

    def lookup(self, x, y):
        for idx in self._candidates(x, y):
            c = self.counties[idx]
            x0, y0, x1, y1 = c["bbox"]
            if x0 <= x <= x1 and y0 <= y <= y1:
                inside = False
                for ring in c["rings"]:
                    if point_in_ring(x, y, ring):
                        inside = not inside
                if inside:
                    return idx
        return None

    def nearest(self, x, y, max_deg):
        best, best_d = None, max_deg
        for ring in (1, 2, 3):
            for idx in self._candidates(x, y, ring=ring):
                c = self.counties[idx]
                x0, y0, x1, y1 = c["bbox"]
                # cheap reject: bbox distance already worse than best
                bdx = max(x0 - x, 0.0, x - x1)
                bdy = max(y0 - y, 0.0, y - y1)
                if math.hypot(bdx, bdy) >= best_d:
                    continue
                for ring_pts in c["rings"]:
                    j = len(ring_pts) - 1
                    for i in range(len(ring_pts)):
                        d = seg_dist(x, y, ring_pts[j][0], ring_pts[j][1],
                                     ring_pts[i][0], ring_pts[i][1])
                        if d < best_d:
                            best, best_d = idx, d
                        j = i
            if best is not None:
                return best, best_d
        return None, None


def simplify(points, max_pts=30):
    if len(points) <= max_pts:
        chosen = points
    else:
        step = (len(points) - 1) / (max_pts - 1)
        chosen = [points[round(i * step)] for i in range(max_pts)]
    return [[round(x, 4), round(y, 4)] for x, y in chosen]


def sample_track(parts):
    """All vertices plus interpolated points every PATH_SAMPLE_DEG."""
    out = []
    for part in parts:
        for i in range(len(part)):
            x, y = part[i]
            out.append((x, y))
            if i + 1 < len(part):
                x2, y2 = part[i + 1]
                dist = math.hypot(x2 - x, y2 - y)
                steps = int(dist / PATH_SAMPLE_DEG)
                for s in range(1, steps + 1):
                    t = s / (steps + 1)
                    out.append((x + (x2 - x) * t, y + (y2 - y) * t))
    return out


# ---------------- main ingest ----------------

def main():
    print("Reading county boundaries ...")
    county_rows = dbf_rows(COUNTY_DBF)
    counties = []
    for row, geom in zip(county_rows, shp_geoms(COUNTY_SHP)):
        rings = []
        bbox = None
        if geom and geom[0] == "parts":
            rings = [r for r in geom[1] if len(r) >= 3]
            if rings:
                xs = [p[0] for r in rings for p in r]
                ys = [p[1] for r in rings for p in r]
                bbox = (min(xs), min(ys), max(xs), max(ys))
        counties.append({
            "fips": row["geoid"], "name": row["name"],
            "namelsad": row["namelsad"], "stusps": row["stusps"],
            "state_name": row["state_name"], "aland": row["aland"],
            "rings": rings, "bbox": bbox,
        })
    counties = [c for c in counties if c["bbox"]]
    print(f"  {len(counties)} county polygons with geometry")
    index = CountyIndex(counties)

    print("Reading SPC initpoint DBF ...")
    rows = dbf_rows(os.path.join(INIT_DIR, "1950-2025-torn-initpoint.dbf"))
    print(f"  {len(rows)} records")
    print("  sample:", {k: rows[0][k] for k in
                         ("om", "yr", "mo", "dy", "date", "time", "tz", "st",
                          "stf", "mag", "inj", "fat", "slat", "slon", "len",
                          "wid")})
    print("Reading SPC aspath DBF + geometry ...")
    path_rows = dbf_rows(os.path.join(PATH_DIR, "1950-2025-torn-aspath.dbf"))
    assert len(path_rows) == len(rows), "DBF record counts differ"
    path_geoms = list(shp_geoms(os.path.join(PATH_DIR,
                                             "1950-2025-torn-aspath.shp")))
    assert len(path_geoms) == len(rows), "aspath geometry count differs"
    init_geoms = list(shp_geoms(os.path.join(
        INIT_DIR, "1950-2025-torn-initpoint.shp")))
    assert len(init_geoms) == len(rows), "initpoint geometry count differs"
    print(f"  {len(path_geoms)} track geometries")

    records = []
    stats = {"direct": 0, "nearest": 0, "unassigned": 0, "no_coords": 0,
             "nearest_max_deg": 0.0}
    used_slugs = set()
    for i, (row, prow, pgeom) in enumerate(zip(rows, path_rows, path_geoms)):
        assert (row["yr"], row["om"], row["st"]) == \
               (prow["yr"], prow["om"], prow["st"]), f"row {i} DBF mismatch"
        # (yr, om) is unique for all but 3 known source quirks (an
        # om=9999 sentinel pair in 1995 and two same-state pairs), so
        # the slug carries a deterministic disambiguation suffix when
        # a (date, state, om) slug would repeat.
        om = str(row["om"]).strip()
        slug = f"{row['date']}-{str(row['st']).lower()}-{om}"
        if slug in used_slugs:
            slug = f"{slug}-{row['stn']}"
        if slug in used_slugs:
            slug = f"{slug}-{i}"
        used_slugs.add(slug)
        slat, slon = row["slat"], row["slon"]
        county_fips = None
        if slat and slon:
            idx = index.lookup(slon, slat)
            if idx is not None:
                county_fips = counties[idx]["fips"]
                stats["direct"] += 1
            else:
                idx, dist = index.nearest(slon, slat, NEAREST_MAX_DEG)
                if idx is not None:
                    county_fips = counties[idx]["fips"]
                    stats["nearest"] += 1
                    stats["nearest_max_deg"] = max(stats["nearest_max_deg"],
                                                   dist)
                else:
                    stats["unassigned"] += 1
        else:
            stats["no_coords"] += 1
        mag = row["mag"]
        page = bool((mag is not None and mag >= 2) or (row["fat"] or 0) > 0)
        # counties crossed by the track (touchdown county always included)
        crossed = set()
        if county_fips:
            crossed.add(county_fips)
        track = None
        if pgeom:
            if pgeom[0] == "point":
                samples = [pgeom[1]]
                raw_track = [pgeom[1]]
            else:
                samples = sample_track(pgeom[1])
                raw_track = [p for part in pgeom[1] for p in part]
            for sx, sy in samples:
                idx = index.lookup(sx, sy)
                if idx is not None:
                    crossed.add(counties[idx]["fips"])
            if page:
                track = simplify(raw_track)
        records.append({
            "seq": i, "slug": slug,
            "yr": row["yr"], "mo": row["mo"], "dy": row["dy"],
            "date": row["date"], "time": row["time"], "st": row["st"],
            "stf": row["stf"], "om": om, "mag": mag,
            "inj": row["inj"] or 0, "fat": row["fat"] or 0,
            "slat": slat, "slon": slon, "elat": row["elat"],
            "elon": row["elon"], "len": row["len"], "wid": row["wid"],
            "county": county_fips,
            "crossed": sorted(crossed),
            "page": page,
            "track": track,
        })
        if (i + 1) % 20000 == 0:
            print(f"  ... {i + 1} records joined")

    county_meta = {}
    for c in counties:
        county_meta[c["fips"]] = {
            "name": c["name"], "namelsad": c["namelsad"],
            "stusps": c["stusps"], "state_name": c["state_name"],
            "aland": c["aland"],
        }
    out = {
        "source": "SPC Tornado Database 1950-2025 (NOAA/NWS Storm "
                  "Prediction Center), county assignment by spatial join "
                  "against Census TIGER cartographic county boundaries "
                  "(2024, 20 m generalized)",
        "records": records,
        "counties": county_meta,
        "join_stats": stats,
    }
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
    touched = {r["county"] for r in records if r["county"]}
    crossed_only = set()
    for r in records:
        crossed_only.update(r["crossed"])
    crossed_only -= touched
    print(f"Wrote {OUT} ({os.path.getsize(OUT) / 1e6:.1f} MB)")
    print(f"  records: {len(records)}")
    print(f"  join: {stats}")
    print(f"  counties with >=1 touchdown: {len(touched)}")
    print(f"  additional path-only counties: {len(crossed_only)}")
    print(f"  page-rule tornadoes: {sum(1 for r in records if r['page'])}")
    print(f"  states in file: {len({r['st'] for r in records})} "
          f"{sorted({r['st'] for r in records})}")
    print(f"  years: {min(r['yr'] for r in records)}-"
          f"{max(r['yr'] for r in records)}")
    print(f"  fatalities total: {sum(r['fat'] for r in records)}, "
          f"injuries total: {sum(r['inj'] for r in records)}")


if __name__ == "__main__":
    main()
