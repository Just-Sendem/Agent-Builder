"""Candidate place matches between two point datasets.

Spatial blocking on a lat/lon grid sized to the radius, haversine distance, name
similarity (rapidfuzz token_set_ratio, else a difflib token-set equivalent), plus
phone and website-domain agreement. Deterministic.

score = clamp01(0.6 * name_similarity + 0.4 * (1 - distance_m / radius_m)
                + 0.15 if phones agree, -0.10 if both present and differ
                + 0.10 if website domains agree)
"""
from __future__ import annotations

import csv
import difflib
import math
import os
import re
import unicodedata
import urllib.parse

from .geo import EARTH_RADIUS_M, haversine_m, prop, read_records

try:
    from rapidfuzz import fuzz as _rf_fuzz
except ImportError:  # optional extra
    _rf_fuzz = None

W_NAME, W_DIST, PHONE_AGREE, PHONE_DISAGREE, DOMAIN_AGREE = 0.6, 0.4, 0.15, -0.10, 0.10
M_PER_DEG_LAT = 110000.0  # deliberately low (true ~111195) so grid cells are never too small
LEGAL_SUFFIXES = {
    "inc", "incorporated", "llc", "llp", "lp", "ltd", "limited", "corp", "corporation", "co", "plc",
    "gmbh", "ag", "kg", "ug", "sa", "sas", "sarl", "srl", "spa", "bv", "nv", "oy", "ab", "as", "aps",
    "pty", "pte", "pvt", "kk", "company",
}
PHONE_FIELDS = ("phone", "telephone", "tel", "phone_number")
WEB_FIELDS = ("website", "url", "web", "websites")


def normalise_name(s) -> str:
    if s is None:
        return ""
    s = unicodedata.normalize("NFKD", str(s))
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = s.replace("&", " and ").replace("'", "").replace("’", "")
    s = re.sub(r"[^a-z0-9]+", " ", s).split()
    while len(s) > 1 and s[-1] in LEGAL_SUFFIXES:  # keep the last token: "Co" alone stays "co"
        s.pop()
    return " ".join(s)


def _ratio(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, a, b).ratio() if a or b else 0.0


def token_set_ratio_difflib(a: str, b: str) -> float:
    ta, tb = set(a.split()), set(b.split())
    if not ta or not tb:
        return 0.0
    inter = " ".join(sorted(ta & tb))
    sa = (inter + " " + " ".join(sorted(ta - tb))).strip()
    sb = (inter + " " + " ".join(sorted(tb - ta))).strip()
    cands = [_ratio(sa, sb)]
    if inter:
        cands += [_ratio(inter, sa), _ratio(inter, sb)]
    return max(cands)


def name_similarity(a, b, scorer: str = "auto") -> float:
    na, nb = normalise_name(a), normalise_name(b)
    if not na or not nb:
        return 0.0
    if scorer == "rapidfuzz" or (scorer == "auto" and _rf_fuzz is not None):
        if _rf_fuzz is None:
            raise RuntimeError("rapidfuzz not installed: pip install 'geo-sourcing-kit[match]'")
        return _rf_fuzz.token_set_ratio(na, nb) / 100.0
    return token_set_ratio_difflib(na, nb)


def phone_key(v) -> str | None:
    if v is None:
        return None
    d = re.sub(r"\D", "", str(v))
    return d[-10:] if len(d) >= 7 else None


def domain_key(v) -> str | None:
    if not v:
        return None
    v = str(v).split(",")[0].strip()
    if "://" not in v:
        v = "http://" + v
    host = urllib.parse.urlparse(v).netloc.lower().split(":")[0]
    host = re.sub(r"^www\d?\.", "", host)
    return host or None


def _agree(a, b):
    if a is None or b is None:
        return None
    return a == b


class _Grid:
    """Rows of dlat degrees; each row has its own lon cell width, wide enough for the
    radius at the most poleward latitude of that row and its neighbours. Rows touching
    a pole get one 360-degree cell; lookups also try lon +/- 360 so pairs across the
    antimeridian (179.999 / -179.999) are found."""

    def __init__(self, radius_m: float):
        self.dlat = radius_m / M_PER_DEG_LAT
        self.radius = radius_m
        self.cells: dict[tuple[int, int], list[int]] = {}

    def row(self, lat):
        return math.floor(lat / self.dlat)

    def dlon(self, row):
        edge = min(90.0, max(abs((row - 1) * self.dlat), abs((row + 2) * self.dlat)))
        c = math.cos(math.radians(edge))
        # exact spherical bound: sin(dlon/2) <= sin(d / 2R) / cos(lat), 2 % safety margin
        x = math.sin(self.radius / (2 * EARTH_RADIUS_M)) / c if c > 1e-12 else 2.0
        if x >= 1.0:
            return 360.0
        return min(360.0, math.degrees(2 * math.asin(x)) * 1.02)

    def add(self, i, lat, lon):
        r = self.row(lat)
        self.cells.setdefault((r, math.floor(lon / self.dlon(r))), []).append(i)

    def near(self, lat, lon):
        r0 = self.row(lat)
        for r in (r0 - 1, r0, r0 + 1):
            w = self.dlon(r)
            for lon_q in (lon, lon - 360.0, lon + 360.0):
                c0 = math.floor(lon_q / w)
                for c in (c0 - 1, c0, c0 + 1):
                    yield from self.cells.get((r, c), ())


def match(a_path: str, b_path: str, radius_m: float = 150.0, min_score: float = 0.6,
          name_field: str = "name", b_name_field: str | None = None, scorer: str = "auto",
          out: str | None = None, max_pairs: int | None = None) -> dict:
    if radius_m <= 0:
        return {"ok": False, "error": "radius_m must be > 0"}
    missing = [p for p in (a_path, b_path) if not os.path.exists(p)]
    if missing:
        return {"ok": False, "error": f"no such file: {', '.join(missing)}"}
    A, a_skip = read_records(a_path)
    B, b_skip = read_records(b_path)
    used_scorer = "rapidfuzz" if (scorer == "rapidfuzz" or (scorer == "auto" and _rf_fuzz)) else "difflib"
    grid = _Grid(radius_m)
    for j, b in enumerate(B):
        if b["lat"] is not None:
            grid.add(j, b["lat"], b["lon"])
    bn = b_name_field or name_field
    pairs, candidates = [], 0
    for a in A:
        if a["lat"] is None:
            continue
        a_name = prop(a["props"], name_field)
        a_phone, a_dom = phone_key(prop(a["props"], *PHONE_FIELDS)), domain_key(prop(a["props"], *WEB_FIELDS))
        for j in sorted(set(grid.near(a["lat"], a["lon"]))):
            b = B[j]
            d = haversine_m(a["lat"], a["lon"], b["lat"], b["lon"])
            if d > radius_m:
                continue
            candidates += 1
            b_name = prop(b["props"], bn)
            ns = name_similarity(a_name, b_name, used_scorer)
            ds = 1.0 - d / radius_m
            ph = _agree(a_phone, phone_key(prop(b["props"], *PHONE_FIELDS)))
            dm = _agree(a_dom, domain_key(prop(b["props"], *WEB_FIELDS)))
            score = W_NAME * ns + W_DIST * ds
            score += PHONE_AGREE if ph else (PHONE_DISAGREE if ph is False else 0.0)
            score += DOMAIN_AGREE if dm else 0.0
            score = max(0.0, min(1.0, score))
            if score >= min_score:
                pairs.append({"a_id": a["id"], "b_id": b["id"], "a_name": a_name, "b_name": b_name,
                              "distance_m": round(d, 2), "name_similarity": round(ns, 4),
                              "distance_score": round(ds, 4), "phone_match": ph, "domain_match": dm,
                              "score": round(score, 4)})
    pairs.sort(key=lambda p: (-p["score"], p["distance_m"], p["a_id"], p["b_id"]))
    a_matched = {p["a_id"] for p in pairs}
    b_matched = {p["b_id"] for p in pairs}
    res = {"ok": True, "a": a_path, "b": b_path, "radius_m": radius_m, "min_score": min_score,
           "name_scorer": used_scorer,
           "weights": {"name": W_NAME, "distance": W_DIST, "phone_agree": PHONE_AGREE,
                       "phone_disagree": PHONE_DISAGREE, "domain_agree": DOMAIN_AGREE},
           "a_total": len(A), "b_total": len(B), "a_without_point": a_skip, "b_without_point": b_skip,
           "candidate_pairs_within_radius": candidates, "pairs_returned": len(pairs),
           "a_unmatched": sum(1 for a in A if a["lat"] is not None and a["id"] not in a_matched),
           "b_unmatched": sum(1 for b in B if b["lat"] is not None and b["id"] not in b_matched),
           "a_multi_matched": sum(1 for x in a_matched if sum(p["a_id"] == x for p in pairs) > 1),
           "note": "Candidates only: review before merging. Chains share domains; same-name branches "
                   "within the radius produce several pairs."}
    if out:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        with open(out, "w", newline="", encoding="utf-8") as fh:
            cols = ["a_id", "b_id", "a_name", "b_name", "distance_m", "name_similarity",
                    "distance_score", "phone_match", "domain_match", "score"]
            w = csv.DictWriter(fh, fieldnames=cols)
            w.writeheader()
            w.writerows(pairs)
        res["written_to"] = out
    res["pairs"] = pairs[:max_pairs] if max_pairs else pairs
    return res
