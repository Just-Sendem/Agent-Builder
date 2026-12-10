"""Source compliance register: one JSON file, the 7 intake questions per source,
risk tier, sign-off path, and an ATTRIBUTION.md generator.

Tier rules: license tier; crawl bumps green -> yellow; personal data yes/unknown
-> at least yellow; restricted-mapping regions -> at least yellow. Sign-off:
green = sourcing-lead, yellow = counsel, red = blocked (never used).
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import re
import tempfile

from .licenses import TABLE, classify, max_tier

DEFAULT_REGISTER = os.path.join("sources", "register.json")
METHODS = ("download", "api", "partner-feed", "crawl")
YES_NO_UNKNOWN = ("yes", "no", "unknown")
SIGN_OFF_BY_TIER = {"green": "sourcing-lead", "yellow": "counsel", "red": "blocked"}

QUESTIONS = {
    "q1_creator_and_license": "Who created this data, and under what license or terms? Save a dated copy of both.",
    "q2_permitted_uses": "Does the license allow commercial use, storage, modification and redistribution?",
    "q3_obligations": "What do we owe: attribution, share-alike, notice to the source?",
    "q4_collection_method": "How will we collect it: download, API, partner feed or crawl? Do the terms allow that method?",
    "q5_personal_data": "Does it contain personal data? If so, what is our lawful basis, and what do we tell the people involved?",
    "q6_country_rules": "Are there country-specific rules for this region?",
    "q7_register_and_sign_off": "Record the answers in the source register and get sign-off: the Sourcing Lead for green, counsel for yellow. Red sources are never used.",
}

PERSONAL_DATA_NOTE = (
    "Personal data: needs a lawful basis (GDPR Art. 6), Art. 14 notice when collected from other "
    "sources, UK GDPR equivalents, and CCPA/CPRA duties for California residents. Sole traders, home "
    "businesses, named professionals, faces and plates count."
)

RESTRICTED_REGIONS = [
    ({"CN", "CHN"}, r"\bchina\b|\bprc\b", "China: mapping needs a surveying license and GCJ-02 coordinates; "
                                       "only via a licensed local partner."),
    ({"KR", "KOR"}, r"\bkorea\b", "South Korea: export of detailed map data is restricted."),
    ({"IN", "IND"}, r"\bindia\b", "India: geospatial data regulated under the 2021 guidelines; check "
                              "foreign-entity and high-accuracy limits."),
]


def restricted_region_notes(region: str | None) -> list[str]:
    """Notes for regions with national mapping rules. Codes match only as upper-case tokens
    (e.g. "IN", "IN-MH"), names match case-insensitively as whole words. In an ISO 3166-2
    code only the country part counts: "US-IN" (Indiana) is not India."""
    if not region:
        return []
    countries_only = re.sub(r"\b([A-Z]{2})-[A-Z0-9]{1,3}\b", r"\1", region)
    tokens = set(re.split(r"[^A-Za-z]+", countries_only))
    return [note for codes, name_pat, note in RESTRICTED_REGIONS
            if tokens & codes or re.search(name_pat, region.lower())]


KNOWN_ATTRIBUTION = [
    (r"overture", "© OpenStreetMap contributors, Overture Maps Foundation "
                  "(https://docs.overturemaps.org/attribution/)."),
    (r"openstreetmap|\bosm\b", "© OpenStreetMap contributors. Data available under the Open Database License "
                              "(https://www.openstreetmap.org/copyright)."),
]

SHARE_ALIKE_WARNINGS = {
    "ODbL-1.0": "ODbL share-alike: merging this into our place database and using it publicly makes a "
                "Derivative Database that must be offered under ODbL. Keep it as a separate layer "
                "(Collective Database) or accept share-alike. Leadership decides.",
    "CDLA-Sharing-1.0": "CDLA-Sharing: data we publish that includes this must be shared under the same terms.",
}


def _today() -> str:
    return _dt.date.today().isoformat()


def load(path: str | None = None) -> dict:
    path = path or DEFAULT_REGISTER
    if not os.path.exists(path):
        return {"version": 1, "sources": []}
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    data.setdefault("sources", [])
    return data


def save(data: dict, path: str | None = None) -> None:
    path = path or DEFAULT_REGISTER
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, path)


def _yn(v) -> str:
    if v is None:
        return "unknown"
    v = str(v).strip().lower()
    return {"y": "yes", "true": "yes", "n": "no", "false": "no"}.get(v, v)


def _fmt_bool(v) -> str:
    return {True: "yes", False: "no", None: "depends on contract/terms"}[v]


def add(path: str | None, *, id: str, name: str, license: str, url: str | None = None,
        terms_url: str | None = None, method: str | None = None, method_allowed: str = "unknown",
        personal_data: str = "unknown", lawful_basis: str | None = None, region: str | None = None,
        country_rules: str | None = None, coverage: str | None = None, cadence: str | None = None,
        cost: str | None = None, notes: str | None = None, license_copy_path: str | None = None,
        attribution: str | None = None, checked_at: str | None = None, replace: bool = False) -> dict:
    if not re.fullmatch(r"[A-Za-z0-9._:-]+", id or ""):
        return {"ok": False, "error": "id must be non-empty and use letters, digits, . _ : -"}
    if method is not None and method not in METHODS:
        return {"ok": False, "error": f"method must be one of {METHODS}"}
    personal_data, method_allowed = _yn(personal_data), _yn(method_allowed)
    if personal_data not in YES_NO_UNKNOWN or method_allowed not in YES_NO_UNKNOWN:
        return {"ok": False, "error": "personal_data and method_allowed must be yes, no or unknown"}

    data = load(path)
    existing = [s for s in data["sources"] if s["id"] == id]
    if existing and not replace:
        return {"ok": False, "error": f"source {id!r} already in register; pass replace to overwrite"}

    lic = classify(license)
    tier = lic["tier"]
    reasons = [f"license {lic['id']}: {lic['tier']} ({lic['reason']})"]
    if method == "crawl" and tier == "green":
        tier = "yellow"
        reasons.append("method=crawl: site terms, robots.txt and database rights apply -> at least yellow")
    if method_allowed == "no" and tier != "red":
        tier = "red"
        reasons.append("terms do not allow the planned collection method -> red")
    extra_notes = []
    if personal_data in ("yes", "unknown"):
        if tier == "green":
            tier = "yellow"
        reasons.append(f"personal_data={personal_data} -> at least yellow")
        extra_notes.append(PERSONAL_DATA_NOTE)
    region_notes = restricted_region_notes(region)
    if region_notes:
        tier = max_tier(tier, "yellow")
        reasons.append(f"region {region}: national mapping rules -> at least yellow")
        extra_notes += region_notes

    q = {k: {"question": v, "answer": None} for k, v in QUESTIONS.items()}
    if license:
        q["q1_creator_and_license"]["answer"] = (
            f"{name}; license: {license} ({lic['id']}); terms: {terms_url or 'n/a'}; "
            f"license copy saved: {'yes, ' + license_copy_path if license_copy_path else 'NO'}")
    if lic["commercial_use"] is not None:
        q["q2_permitted_uses"]["answer"] = (
            f"commercial use: {_fmt_bool(lic['commercial_use'])}; modification: "
            f"{'no (ND)' if '-ND-' in (lic['spdx'] or '') else 'yes'}; redistribution: "
            f"{'yes, under the same license' if lic['share_alike'] else 'yes'}"
            if lic["tier"] != "red" else f"no: {lic['reason']}")
    if lic["attribution_required"] is not None:
        q["q3_obligations"]["answer"] = (
            f"attribution: {_fmt_bool(lic['attribution_required'])}; share-alike: "
            f"{_fmt_bool(lic['share_alike'])}" + (f"; notice: {lic['attribution_text']}"
                                                if lic.get("attribution_text") else ""))
    if method:
        q["q4_collection_method"]["answer"] = f"{method}; terms allow this method: {method_allowed}"
    if personal_data == "no":
        q["q5_personal_data"]["answer"] = "no personal data"
    elif personal_data == "yes" and lawful_basis:
        q["q5_personal_data"]["answer"] = f"yes; lawful basis and notice: {lawful_basis}"
    if country_rules:  # must be answered explicitly, even if "none known"
        q["q6_country_rules"]["answer"] = country_rules

    entry = {
        "id": id, "name": name, "url": url, "terms_url": terms_url, "license": license,
        "license_id": lic["id"], "spdx": lic["spdx"], "license_name": lic["name"],
        "commercial_use": lic["commercial_use"], "share_alike": lic["share_alike"],
        "attribution_required": lic["attribution_required"], "license_notes": lic["notes"],
        "tier": tier, "tier_reasons": reasons, "sign_off_required": SIGN_OFF_BY_TIER[tier],
        "status": "blocked" if tier == "red" else "pending-sign-off",
        "method": method, "method_allowed": method_allowed, "personal_data": personal_data,
        "lawful_basis": lawful_basis, "region": region, "country_rules": country_rules,
        "coverage": coverage, "cadence": cadence, "cost": cost, "notes": notes,
        "compliance_notes": extra_notes, "attribution": attribution,
        "intake": q, "sign_offs": [], "checked_at": checked_at or _today(),
    }
    if license_copy_path:
        entry["license_copy_path"] = license_copy_path
    data["sources"] = [s for s in data["sources"] if s["id"] != id] + [entry]
    save(data, path)
    return {"ok": True, "register": path or DEFAULT_REGISTER, "replaced": bool(existing), "entry": entry}


def _row(s: dict) -> dict:
    return {k: s.get(k) for k in ("id", "name", "license_id", "tier", "status", "sign_off_required",
                                  "method", "region", "checked_at")}


def list_sources(path: str | None = None, tier: str | None = None, open_only: bool = False) -> dict:
    src = load(path)["sources"]
    if tier:
        src = [s for s in src if s["tier"] == tier]
    if open_only:
        src = [s for s in src if s["status"] == "pending-sign-off"]
    return {"ok": True, "register": path or DEFAULT_REGISTER, "count": len(src),
            "sources": [_row(s) for s in src]}


def _missing_answers(s: dict) -> list[str]:
    return [k for k, v in s["intake"].items() if k != "q7_register_and_sign_off" and v["answer"] is None]


def check(path: str | None = None, id: str | None = None) -> dict:
    src = load(path)["sources"]
    if id:
        src = [s for s in src if s["id"] == id]
        if not src:
            return {"ok": False, "error": f"no source {id!r} in register"}
    problems = []
    for s in src:
        issues = []
        miss = _missing_answers(s)
        if miss:
            issues.append({"issue": "missing intake answers", "questions": miss})
        if not s.get("license_copy_path"):
            issues.append({"issue": "no saved copy of the license/terms (license_copy_path)"})
        if s["tier"] == "red":
            issues.append({"issue": "red tier: never use", "reasons": s["tier_reasons"]})
        elif s["status"] != "approved":
            issues.append({"issue": f"unsigned {s['tier']}: needs {s['sign_off_required']} sign-off"})
        if s.get("method_allowed") == "unknown" and s.get("method") in ("crawl", "api"):
            issues.append({"issue": f"unknown whether terms allow method={s['method']}"})
        if issues:
            problems.append({"id": s["id"], "name": s["name"], "tier": s["tier"], "issues": issues})
    return {"ok": not problems, "register": path or DEFAULT_REGISTER, "checked": len(src),
            "with_issues": len(problems), "problems": problems}


def sign_off(path: str | None, id: str, by: str, role: str, date: str | None = None,
             note: str | None = None) -> dict:
    if role not in ("sourcing-lead", "counsel"):
        return {"ok": False, "error": "role must be sourcing-lead or counsel"}
    if not by:
        return {"ok": False, "error": "by (who signs) is required"}
    data = load(path)
    hits = [s for s in data["sources"] if s["id"] == id]
    if not hits:
        return {"ok": False, "error": f"no source {id!r} in register"}
    s = hits[0]
    if s["tier"] == "red":
        return {"ok": False, "error": "refused: red-tier sources are never used", "reasons": s["tier_reasons"]}
    if s["tier"] == "yellow" and role != "counsel":
        return {"ok": False, "error": "refused: yellow-tier sources need counsel sign-off, not the sourcing lead"}
    miss = _missing_answers(s)
    if miss:
        return {"ok": False, "error": "refused: intake questions unanswered", "questions": miss}
    date = date or _today()
    s["sign_offs"].append({"by": by, "role": role, "date": date, "note": note})
    s["status"] = "approved"
    s["intake"]["q7_register_and_sign_off"]["answer"] = f"signed off by {by} ({role}) on {date}"
    save(data, path)
    warnings = [] if s.get("license_copy_path") else ["no saved license copy recorded"]
    return {"ok": True, "register": path or DEFAULT_REGISTER, "entry": _row(s), "warnings": warnings}


def _attribution_for(s: dict) -> str:
    if s.get("attribution"):
        return s["attribution"]
    hay = f"{s['id']} {s['name']} {s.get('url') or ''}".lower()
    for pat, text in KNOWN_ATTRIBUTION:
        if re.search(pat, hay):
            return text
    lic = TABLE.get(s["license_id"], {})
    base = f"{s['name']}" + (f" ({s['url']})" if s.get("url") else "")
    lname = s["license"] if s["license_id"] == "unknown" else (s.get("license_name") or s["license"])
    text = f"{base}, {lname}."
    if lic.get("attribution_text"):
        text += " " + lic["attribution_text"]
    return text


def attribution(path: str | None = None, fmt: str = "md", out: str | None = None,
                approved_only: bool = False) -> dict:
    src = [s for s in load(path)["sources"] if s["tier"] != "red"]
    if approved_only:
        src = [s for s in src if s["status"] == "approved"]
    groups: dict[str, dict] = {}
    for s in sorted(src, key=lambda x: (x["license_id"], x["id"])):
        g = groups.setdefault(s["license_id"], {
            "license_id": s["license_id"], "license_name": s.get("license_name"), "spdx": s.get("spdx"),
            "share_alike": bool(s.get("share_alike")), "sources": []})
        g["sources"].append({"id": s["id"], "name": s["name"], "url": s.get("url"),
                             "status": s["status"], "attribution_required": s.get("attribution_required"),
                             "attribution": _attribution_for(s)})
    warnings = []
    for g in groups.values():
        if g["share_alike"]:
            w = SHARE_ALIKE_WARNINGS.get(g["license_id"]) or (
                f"{g['license_id']} is share-alike: adapted material must be shared under the same "
                "license. Keep it separate or accept share-alike.")
            g["share_alike_warning"] = w
            warnings.append(w)
    lines = ["# Attribution", "",
             "Generated by geo-sourcing-kit from the source compliance register. "
             "Show the required credits wherever the map, tiles or data appear.", ""]
    for g in groups.values():
        lines.append(f"## {g['license_name'] or g['license_id']}" + (f" ({g['spdx']})" if g["spdx"] else ""))
        lines.append("")
        if g.get("share_alike_warning"):
            lines += [f"> Share-alike: {g['share_alike_warning']}", ""]
        for s in g["sources"]:
            tag = "" if s["status"] == "approved" else " _(pending sign-off)_"
            req = "" if s["attribution_required"] is not False else " _(credit not required by the license; given as good practice)_"
            lines.append(f"- {s['attribution']}{req}{tag}")
        lines.append("")
    md = "\n".join(lines).rstrip() + "\n"
    if out:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(md if fmt == "md" else json.dumps(list(groups.values()), indent=2))
    return {"ok": True, "format": fmt, "written_to": out, "sources": len(src),
            "groups": list(groups.values()), "share_alike_warnings": warnings,
            "markdown": md if fmt == "md" else None}
