"""Read point features from GeoJSON or CSV (lat/lon columns) with the stdlib."""
from __future__ import annotations

import csv
import json
import math

EARTH_RADIUS_M = 6371008.8  # IUGG mean radius
LAT_COLS = ("lat", "latitude", "y")
LON_COLS = ("lon", "lng", "long", "longitude", "x")


def haversine_m(lat1, lon1, lat2, lon2) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(min(1.0, math.sqrt(a)))


def _num(v):
    try:
        f = float(v)
        return f if math.isfinite(f) else None
    except (TypeError, ValueError):
        return None


def read_records(path: str) -> tuple[list[dict], int]:
    """Return (records, skipped). Each record: {id, lat, lon, props}. lat/lon None when absent."""
    if path.lower().endswith((".geojson", ".json")):
        with open(path, encoding="utf-8-sig") as fh:
            data = json.load(fh)
        feats = data.get("features", []) if data.get("type") == "FeatureCollection" else [data]
        out, skipped = [], 0
        for i, f in enumerate(feats):
            props = dict(f.get("properties") or {})
            geom = f.get("geometry") or {}
            lat = lon = None
            if geom.get("type") == "Point" and len(geom.get("coordinates") or []) >= 2:
                lon, lat = _num(geom["coordinates"][0]), _num(geom["coordinates"][1])
            if lat is None:
                skipped += 1
            fid = f.get("id", props.get("id", i))
            out.append({"id": str(fid), "lat": lat, "lon": lon, "props": props})
        return out, skipped
    with open(path, encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        return [], 0
    cols = {c.lower().strip(): c for c in rows[0].keys() if c}
    latc = next((cols[c] for c in LAT_COLS if c in cols), None)
    lonc = next((cols[c] for c in LON_COLS if c in cols), None)
    idc = cols.get("id")
    out, skipped = [], 0
    for i, r in enumerate(rows):
        lat = _num(r.get(latc)) if latc else None
        lon = _num(r.get(lonc)) if lonc else None
        if lat is None or lon is None:
            skipped += 1
            lat = lon = None
        out.append({"id": str(r.get(idc) if idc and r.get(idc) else i), "lat": lat, "lon": lon,
                    "props": dict(r)})
    return out, skipped


def prop(props: dict, *names):
    low = {k.lower(): v for k, v in props.items()}
    for n in names:
        v = low.get(n.lower())
        if v not in (None, ""):
            return v
    return None
