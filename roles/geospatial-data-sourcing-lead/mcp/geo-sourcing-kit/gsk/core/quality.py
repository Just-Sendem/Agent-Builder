"""Audit design and scoring for place data, labelled with ISO 19157-1 element names.

sample_size: n0 = z^2 p (1-p) / e^2, with finite population correction
             n = n0 / (1 + (n0 - 1) / N); rounded up.
sample:      stratified random sample (proportional, equal or Neyman allocation),
             deterministic for a given seed.
score:       precision (commission), recall (omission), attribute accuracy, positional
             accuracy and temporal validity, each rate with a Wilson score interval.
"""
from __future__ import annotations

import csv
import math
import os
import random
import statistics
from statistics import NormalDist

from .geo import read_records

AUDIT_COLUMNS = ["id", "stratum", "name", "lat", "lon", "in_reference", "exists", "found",
                 "name_ok", "address_ok", "phone_ok", "hours_ok", "category_ok", "website_ok",
                 "position_error_m", "current", "checked_by", "checked_at", "evidence", "notes"]
ISO = {
    "commission": "completeness / commission",
    "omission": "completeness / omission",
    "category_ok": "thematic accuracy / classification correctness",
    "attribute": "thematic accuracy / non-quantitative attribute correctness",
    "position": "positional accuracy / absolute or external accuracy",
    "current": "temporal quality / temporal validity",
}
CE90_PER_RMSE_R = 1.5175   # circular normal: CE90 = 2.1460 sigma, RMSE_r = sqrt(2) sigma
NSSDA95_PER_RMSE_R = 1.7308  # FGDC NSSDA horizontal accuracy at 95 % (circular case)


def z_for(confidence: float) -> float:
    return NormalDist().inv_cdf(1 - (1 - confidence) / 2)


def sample_size(p: float = 0.9, margin: float = 0.03, confidence: float = 0.95,
                population: int | None = None) -> dict:
    if not 0 < p < 1 or not 0 < margin < 1 or not 0 < confidence < 1:
        return {"ok": False, "error": "p, margin and confidence must be between 0 and 1"}
    z = z_for(confidence)
    n0 = z * z * p * (1 - p) / (margin * margin)
    n = n0 if not population else n0 / (1 + (n0 - 1) / population)
    return {"ok": True, "p": p, "margin": margin, "confidence": confidence, "z": round(z, 6),
            "population": population, "n0": round(n0, 3), "n": math.ceil(n - 1e-9),
            "formula": "n0 = z^2 p(1-p)/e^2; n = n0/(1+(n0-1)/N) when N given; round up",
            "note": "Per stratum if you need this margin per stratum. Use p=0.5 when unknown (largest n)."}


def wilson(k: int, n: int, confidence: float = 0.95) -> dict | None:
    if n <= 0:
        return None
    z = z_for(confidence)
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return {"k": k, "n": n, "rate": round(p, 4), "lo": round(max(0.0, centre - half), 4),
            "hi": round(min(1.0, centre + half), 4), "confidence": confidence}


# ---------------- sampling ----------------
def _largest_remainder(weights: dict, n: int, caps: dict) -> dict:
    alloc = {k: 0 for k in weights}
    remaining, active = n, {k for k in weights if caps[k] > 0 and weights[k] > 0}
    while remaining > 0 and active:
        tot = sum(weights[k] for k in active)
        raw = {k: remaining * weights[k] / tot for k in active}
        step = {k: min(int(math.floor(raw[k])), caps[k] - alloc[k]) for k in active}
        given = sum(step.values())
        left = remaining - given
        order = sorted(active, key=lambda k: (-(raw[k] - math.floor(raw[k])), str(k)))
        for k in order:
            if left <= 0:
                break
            if alloc[k] + step[k] < caps[k]:
                step[k] += 1
                left -= 1
        for k in active:
            alloc[k] += step[k]
        remaining = n - sum(alloc.values())
        full = {k for k in active if alloc[k] >= caps[k]}
        if not full and remaining > 0 and sum(step.values()) == 0:
            break
        active -= full
    return alloc


def sample(input_path: str, strata_fields: list[str], n: int, seed: int = 7,
           allocation: str = "proportional", expected_p: float = 0.9,
           stratum_p: dict | None = None, min_per_stratum: int = 0, out: str | None = None) -> dict:
    if allocation not in ("proportional", "equal", "neyman"):
        return {"ok": False, "error": "allocation must be proportional, equal or neyman"}
    if n <= 0:
        return {"ok": False, "error": "n must be > 0"}
    if not os.path.exists(input_path):
        return {"ok": False, "error": f"no such file: {input_path}"}
    recs, _ = read_records(input_path)
    if not recs:
        return {"ok": False, "error": f"no records in {input_path}"}

    def key(r):
        vals = []
        for f in strata_fields:
            v = {k.lower(): v for k, v in r["props"].items()}.get(f.lower())
            vals.append("(blank)" if v in (None, "") else str(v))
        return "|".join(vals) if vals else "(all)"

    strata: dict[str, list[int]] = {}
    for i, r in enumerate(recs):
        strata.setdefault(key(r), []).append(i)
    N = len(recs)
    caps = {k: len(v) for k, v in strata.items()}
    n_eff = min(n, N)
    alloc = {k: 0 for k in strata}
    if min_per_stratum:
        for k in strata:
            alloc[k] = min(min_per_stratum, caps[k])
    rest = n_eff - sum(alloc.values())
    if rest < 0:
        return {"ok": False, "error": f"min_per_stratum x strata ({sum(alloc.values())}) exceeds n={n}"}
    if allocation == "proportional":
        w = {k: caps[k] for k in strata}
    elif allocation == "equal":
        w = {k: 1 for k in strata}
    else:
        sp = stratum_p or {}
        w = {}
        for k in strata:
            p = float(sp.get(k, expected_p))
            w[k] = caps[k] * math.sqrt(max(p * (1 - p), 1e-9))
    extra = _largest_remainder(w, rest, {k: caps[k] - alloc[k] for k in strata})
    for k in strata:
        alloc[k] += extra[k]
    rng = random.Random(seed)
    picked = []
    for k in sorted(strata):
        idx = strata[k]
        chosen = sorted(rng.sample(idx, alloc[k])) if alloc[k] else []
        for i in chosen:
            r = recs[i]
            name = {kk.lower(): v for kk, v in r["props"].items()}.get("name")
            picked.append({"id": r["id"], "stratum": k, "name": name, "lat": r["lat"], "lon": r["lon"]})
    table = [{"stratum": k, "N_h": caps[k], "n_h": alloc[k], "weight": round(caps[k] / N, 6),
              "sampling_fraction": round(alloc[k] / caps[k], 6)} for k in sorted(strata)]
    warnings = [f"stratum {t['stratum']!r} got 0 samples: no estimate for it" for t in table if t["n_h"] == 0]
    if n > N:
        warnings.append(f"n={n} exceeds population {N}: census of all records")
    if allocation == "neyman" and not stratum_p:
        warnings.append("Neyman with one expected_p for all strata equals proportional allocation; "
                        "pass stratum_p to use stratum-specific expected rates")
    res = {"ok": True, "input": input_path, "population": N, "n": len(picked), "seed": seed,
           "allocation": allocation, "strata_fields": strata_fields, "strata": table,
           "warnings": warnings, "sample": picked,
           "next": "Fill exists/name_ok/... in the audit CSV, then run `gsk quality score`. "
                   "Overall rates from a disproportionate sample must be weighted by stratum weight."}
    if out:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        with open(out, "w", newline="", encoding="utf-8") as fh:
            wtr = csv.DictWriter(fh, fieldnames=AUDIT_COLUMNS)
            wtr.writeheader()
            for p in picked:
                wtr.writerow({"id": p["id"], "stratum": p["stratum"], "name": p["name"],
                              "lat": p["lat"], "lon": p["lon"], "in_reference": "false"})
        res["written_to"] = out
    return res


# ---------------- scoring ----------------
_TRUE = {"true", "t", "yes", "y", "1"}
_FALSE = {"false", "f", "no", "n", "0"}


def _b(v):
    if v is None:
        return None
    s = str(v).strip().lower()
    return True if s in _TRUE else False if s in _FALSE else None


def _rate(rows, col, confidence):
    vals = [_b(r.get(col)) for r in rows]
    vals = [v for v in vals if v is not None]
    return wilson(sum(vals), len(vals), confidence) if vals else None


def _percentile(sorted_vals, q):
    if not sorted_vals:
        return None
    pos = (len(sorted_vals) - 1) * q
    lo, hi = math.floor(pos), math.ceil(pos)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo)


def positional(errors: list[float]) -> dict | None:
    if not errors:
        return None
    e = sorted(errors)
    rmse = math.sqrt(sum(x * x for x in e) / len(e))
    return {"iso19157": ISO["position"], "n": len(e), "mean_m": round(statistics.fmean(e), 3),
            "median_m": round(statistics.median(e), 3), "p90_m": round(_percentile(e, 0.9), 3),
            "ce90_empirical_m": round(_percentile(e, 0.9), 3), "rmse_m": round(rmse, 3),
            "ce90_from_rmse_m": round(CE90_PER_RMSE_R * rmse, 3),
            "nssda_95_m": round(NSSDA95_PER_RMSE_R * rmse, 3), "max_m": round(e[-1], 3)}


def _flip(ci):
    if not ci:
        return None
    return {"k": ci["n"] - ci["k"], "n": ci["n"], "rate": round(1 - ci["rate"], 4),
            "lo": round(1 - ci["hi"], 4), "hi": round(1 - ci["lo"], 4), "confidence": ci["confidence"]}


def _block(rows, attr_cols, confidence):
    ours = [r for r in rows if not _b(r.get("in_reference"))]
    ref = [r for r in rows if _b(r.get("in_reference"))]
    prec = _rate(ours, "exists", confidence)
    ref_found = []
    for r in ref:
        v = _b(r.get("found"))
        if v is None:
            v = _b(r.get("exists"))
        if v is not None:
            ref_found.append(v)
    rec = wilson(sum(ref_found), len(ref_found), confidence) if ref_found else None
    live = [r for r in ours if _b(r.get("exists")) is not False]
    attrs = {}
    for c in attr_cols:
        ci = _rate(live, c, confidence)
        if ci:
            attrs[c] = {"iso19157": ISO["category_ok"] if c == "category_ok" else ISO["attribute"], **ci}
    errs = []
    for r in live:
        try:
            v = float(r.get("position_error_m"))
            if math.isfinite(v):
                errs.append(abs(v))
        except (TypeError, ValueError):
            pass
    cur = _rate(live, "current", confidence)
    return {
        "rows": len(rows), "our_rows": len(ours), "reference_rows": len(ref),
        "precision": {"iso19157": ISO["commission"] + " (precision = 1 - commission rate)", **prec} if prec else None,
        "commission_rate": {"iso19157": ISO["commission"], **_flip(prec)} if prec else None,
        "recall": {"iso19157": ISO["omission"] + " (recall = 1 - omission rate)", **rec} if rec else None,
        "omission_rate": {"iso19157": ISO["omission"], **_flip(rec)} if rec else None,
        "attribute_accuracy": attrs,
        "positional_accuracy": positional(errs),
        "temporal_validity": {"iso19157": ISO["current"], **cur} if cur else None,
    }


def score(audit_csv: str, confidence: float = 0.95) -> dict:
    if not os.path.exists(audit_csv):
        return {"ok": False, "error": f"no such file: {audit_csv}"}
    with open(audit_csv, encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        return {"ok": False, "error": "audit CSV has no rows"}
    cols = list(rows[0].keys())
    attr_cols = [c for c in cols if c.endswith("_ok")]
    by = {}
    for r in rows:
        by.setdefault((r.get("stratum") or "(none)").strip() or "(none)", []).append(r)
    return {"ok": True, "audit": audit_csv, "confidence": confidence, "interval": "Wilson score",
            "overall": _block(rows, attr_cols, confidence),
            "strata": {k: _block(v, attr_cols, confidence) for k, v in sorted(by.items())},
            "notes": [
                "Rows with in_reference=true are a reference (ground-truth) sample: found=true means "
                "we have the place (omission check). Other rows are samples of our records: exists=true "
                "means the place exists as recorded (commission check).",
                "Attribute, positional and temporal measures use our rows where exists is not false.",
                "Overall rates pool all rows; weight strata by population if the sample was disproportionate.",
                "ce90_from_rmse assumes circular normal errors; ce90_empirical is the 90th percentile.",
            ]}
