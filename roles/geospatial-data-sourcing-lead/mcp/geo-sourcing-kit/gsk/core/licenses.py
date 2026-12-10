"""License string -> risk tier and obligations.

Tiers follow the internal source-risk table: green = usable with the license's
conditions, yellow = needs review / counsel sign-off, red = never use.
This is a triage aid, not legal advice.
"""
from __future__ import annotations

import re

ODBL_NOTE = (
    "Share-alike on databases. A Derivative Database (ODbL data merged with ours and used "
    "publicly) must be offered under ODbL. A Collective Database (layers kept separate) and a "
    "Produced Work (rendered tiles, images) do not carry share-alike on our other data, but a "
    "Produced Work needs attribution and the derivative database behind it may have to be "
    "offered on request. Follow OSMF Community Guidelines. ODbL strategy is a leadership call."
)

# canonical id -> record
TABLE: dict[str, dict] = {
    "CC0-1.0": dict(spdx="CC0-1.0", name="Creative Commons Zero 1.0 (public domain dedication)",
                    tier="green", commercial_use=True, share_alike=False, attribution_required=False,
                    notes="No conditions. Credit the source anyway as good practice."),
    "PDDL-1.0": dict(spdx="PDDL-1.0", name="Open Data Commons Public Domain Dedication and License 1.0",
                     tier="green", commercial_use=True, share_alike=False, attribution_required=False,
                     notes="No conditions. Credit the source anyway as good practice."),
    "public-domain": dict(spdx=None, name="Public domain / US Government work (17 U.S.C. 105)",
                          tier="green", commercial_use=True, share_alike=False, attribution_required=False,
                          notes="US federal works are generally public domain. Check for contractor-produced "
                                "or third-party parts and agency-added terms. State and foreign government "
                                "data is NOT automatically public domain."),
    "ODbL-1.0": dict(spdx="ODbL-1.0", name="Open Database License 1.0", tier="green",
                     commercial_use=True, share_alike=True, attribution_required=True, notes=ODBL_NOTE),
    "ODC-By-1.0": dict(spdx="ODC-By-1.0", name="Open Data Commons Attribution License 1.0", tier="green",
                       commercial_use=True, share_alike=False, attribution_required=True,
                       notes="Attribution and keep license notices."),
    "Apache-2.0": dict(spdx="Apache-2.0", name="Apache License 2.0", tier="green", commercial_use=True,
                       share_alike=False, attribution_required=True,
                       notes="Keep the license and any NOTICE text when redistributing."),
    "MIT": dict(spdx="MIT", name="MIT License", tier="green", commercial_use=True, share_alike=False,
                attribution_required=True, notes="Keep the copyright and license notice."),
    "CDLA-Permissive-2.0": dict(spdx="CDLA-Permissive-2.0", name="Community Data License Agreement Permissive 2.0",
                                tier="green", commercial_use=True, share_alike=False, attribution_required=False,
                                notes="No attribution clause. When sharing the data itself, include the license "
                                      "text (a notice duty, not credit). Results (models, analyses) are "
                                      "unrestricted. Overture Places uses this per source; Overture asks for "
                                      "credit anyway (\"Data from <Source>. Available under CDLA Permissive 2.0.\")."),
    "CDLA-Permissive-1.0": dict(spdx="CDLA-Permissive-1.0", name="Community Data License Agreement Permissive 1.0",
                                tier="green", commercial_use=True, share_alike=False, attribution_required=True,
                                notes="Keep notices when sharing the data."),
    "CDLA-Sharing-1.0": dict(spdx="CDLA-Sharing-1.0", name="Community Data License Agreement Sharing 1.0",
                             tier="yellow", commercial_use=True, share_alike=True, attribution_required=True,
                             notes="Share-alike on the data itself if we publish it. Keep separate or accept."),
    "OGL-UK-3.0": dict(spdx="OGL-UK-3.0", name="Open Government Licence v3.0 (UK)", tier="green",
                       commercial_use=True, share_alike=False, attribution_required=True,
                       notes="Excludes personal data, third-party rights, logos. Check the dataset page "
                             "for OS/third-party exclusions.",
                       attribution_text="Contains public sector information licensed under the Open "
                                        "Government Licence v3.0."),
    "OGL-UK-2.0": dict(spdx="OGL-UK-2.0", name="Open Government Licence v2.0 (UK)", tier="green",
                       commercial_use=True, share_alike=False, attribution_required=True,
                       notes="Superseded by v3.0; same practical terms.",
                       attribution_text="Contains public sector information licensed under the Open "
                                        "Government Licence v2.0."),
    "OGL-Canada-2.0": dict(spdx="OGL-Canada-2.0", name="Open Government Licence - Canada 2.0", tier="green",
                           commercial_use=True, share_alike=False, attribution_required=True,
                           notes="Provinces and cities have their own OGL variants; read the exact text.",
                           attribution_text="Contains information licensed under the Open Government "
                                            "Licence - Canada."),
    "etalab-2.0": dict(spdx="etalab-2.0", name="Licence Ouverte / Open Licence 2.0 (Etalab, France)",
                       tier="green", commercial_use=True, share_alike=False, attribution_required=True,
                       notes="Credit the producer and the last update date."),
    "DL-DE-BY-2.0": dict(spdx="DL-DE-BY-2.0", name="Datenlizenz Deutschland - Namensnennung - 2.0",
                         tier="green", commercial_use=True, share_alike=False, attribution_required=True,
                         notes="Credit the provider and the license, with a link to the data."),
    "DL-DE-ZERO-2.0": dict(spdx="DL-DE-ZERO-2.0", name="Datenlizenz Deutschland - Zero - 2.0",
                           tier="green", commercial_use=True, share_alike=False, attribution_required=False,
                           notes="No conditions."),
    "proprietary": dict(spdx=None, name="Proprietary / commercial license or contract", tier="yellow",
                        commercial_use=None, share_alike=False, attribution_required=None,
                        notes="Depends on the contract. It must allow storage, display, derivatives, resale "
                              "and survive termination as we need. Counsel reviews the contract."),
    "terms-of-service": dict(spdx=None, name="Website or API terms of service", tier="yellow",
                             commercial_use=None, share_alike=False, attribution_required=None,
                             notes="Terms govern by contract: check scraping, caching, storage and "
                                   "competing-product clauses. Counsel sign-off per site."),
    "unknown": dict(spdx=None, name="No license stated / unknown", tier="yellow", commercial_use=None,
                    share_alike=False, attribution_required=None,
                    notes="No license means all rights reserved by default. Find the license or ask the "
                          "publisher before use."),
}

RED_FLAGS = [
    (r"non[\s-]?commercial|\bnc\b only|personal use only|research use only|not for commercial",
     "Non-commercial or research-only terms: we are a commercial product. Only with a separate "
     "commercial license."),
    (r"scrap(e|ed|ing)", "Scraped data: provenance and terms breach risk. Never use."),
    (r"leak(ed)?|breach(ed)?|grey[\s-]?market|gray[\s-]?market|stolen|dump(ed)? from",
     "Leaked, breached or grey-market data: unknown provenance, possibly stolen. Never use."),
    (r"google maps|google places|apple maps|bing maps|street ?view",
     "Content from Google/Apple/Bing maps: their terms ban scraping, storing results beyond place IDs, "
     "tracing and building a competing map. Never use as a map source."),
]

_CC_ELEMENTS = {
    "by": "by", "attribution": "by",
    "sa": "sa", "sharealike": "sa", "share alike": "sa",
    "nc": "nc", "noncommercial": "nc", "non commercial": "nc",
    "nd": "nd", "noderivatives": "nd", "noderivs": "nd", "no derivatives": "nd", "no derivs": "nd",
}


def _norm(s: str) -> str:
    s = s.lower().replace("licence", "license")
    s = re.sub(r"[^a-z0-9.]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _result(cid: str, raw: str, matched_by: str, reason: str, **over) -> dict:
    rec = dict(TABLE[cid]) if cid in TABLE else {}
    rec.update(over)
    rec.setdefault("attribution_text", None)
    return {"ok": True, "input": raw, "id": cid, **rec, "matched_by": matched_by, "reason": reason}


def _cc(norm: str, raw: str) -> dict | None:
    words = norm.replace(".", " ")
    if not re.search(r"\bcc\b|creative commons|\bcc0\b|\bcc by", words):
        return None
    if re.search(r"\bcc0\b|\bcc 0\b|cc zero|\bzero\b|public domain dedication", words):
        return _result("CC0-1.0", raw, "cc-parser", "Creative Commons Zero")
    found = set()
    padded = f" {words} "
    for k, v in _CC_ELEMENTS.items():
        if f" {k} " in padded:
            found.add(v)
    if "by" not in found and not found:
        return None
    m = re.search(r"(\d)\.(\d)", norm) or re.search(r"\b(\d)\s(\d)\b", words)
    version = f"{m.group(1)}.{m.group(2)}" if m else "4.0"
    parts = ["CC-BY"] + (["NC"] if "nc" in found else []) + \
            (["ND"] if "nd" in found else (["SA"] if "sa" in found else []))
    spdx = "-".join(parts) + f"-{version}"
    name = "Creative Commons " + " ".join(p for p in ["Attribution",
                                                     "NonCommercial" if "nc" in found else "",
                                                     "NoDerivatives" if "nd" in found else "",
                                                     "ShareAlike" if "sa" in found and "nd" not in found else ""]
                                          if p) + f" {version}"
    db_note = "" if version.startswith("4") else (
        " Versions before 4.0 do not license EU sui generis database rights; check the ported version.")
    vnote = "" if m else " Version not stated; assumed 4.0."
    base = dict(spdx=spdx, name=name, attribution_required=True, attribution_text=None)
    if "nc" in found:
        return _result(spdx, raw, "cc-parser", "Non-commercial clause: we are a commercial product",
                       **base, tier="red", commercial_use=False, share_alike="sa" in found,
                       notes="NC licenses bar commercial use. Only with a separate commercial license."
                             + db_note + vnote)
    if "nd" in found:
        return _result(spdx, raw, "cc-parser", "No-derivatives clause: cannot modify or merge",
                       **base, tier="yellow", commercial_use=True, share_alike=False,
                       notes="ND: only verbatim redistribution; conflating or editing is an adaptation. "
                             "Use as evidence only, or get permission." + db_note + vnote)
    if "sa" in found:
        return _result(spdx, raw, "cc-parser", "Share-alike can spread to what we build",
                       **base, tier="yellow", commercial_use=True, share_alike=True,
                       notes="Adapted material must be shared under the same license. Keep separate, or "
                             "accept share-alike (e.g. Mapillary imagery is CC BY-SA 4.0)." + db_note + vnote)
    return _result(spdx, raw, "cc-parser", "Attribution-only Creative Commons license",
                   **base, tier="green", commercial_use=True, share_alike=False,
                   notes="Credit the creator, link the license, indicate changes." + db_note + vnote)


_SPDX_LOWER = {k.lower(): k for k, v in TABLE.items() if v["spdx"]}

_ALIASES: list[tuple[str, str]] = [
    (r"\bpddl\b|public domain dedication and license", "PDDL-1.0"),
    (r"\bodbl\b|open database license|odc odbl", "ODbL-1.0"),
    (r"\bodc by\b|\bodc-by\b|open data commons attribution", "ODC-By-1.0"),
    (r"cdla permissive 1\.0|cdla permissive 1 0", "CDLA-Permissive-1.0"),
    (r"cdla permissive|community data license agreement permissive", "CDLA-Permissive-2.0"),
    (r"cdla sharing|community data license agreement sharing", "CDLA-Sharing-1.0"),
    (r"\bapache\b", "Apache-2.0"),
    (r"(ogl|open government license).*canada|canada.*(ogl|open government license)", "OGL-Canada-2.0"),
    (r"(ogl|open government license).*\b2\.0\b|\bogl uk 2", "OGL-UK-2.0"),
    (r"\bogl\b|open government license", "OGL-UK-3.0"),
    (r"etalab|license ouverte|open license 2\.0 france", "etalab-2.0"),
    (r"dl de zero|datenlizenz deutschland zero", "DL-DE-ZERO-2.0"),
    (r"dl de by|datenlizenz deutschland namensnennung|datenlizenz deutschland", "DL-DE-BY-2.0"),
    (r"\bmit\b|mit license", "MIT"),
    (r"public domain|government work|us gov|u s gov|17 u ?s ?c 105|usgov", "public-domain"),
    (r"terms of service|terms of use|\btos\b|api terms|site terms", "terms-of-service"),
    (r"proprietary|commercial license|vendor license|licensed from|contract|eula|subscription", "proprietary"),
    (r"^(unknown|none|n a|na|no license|not specified|unspecified|other|)$", "unknown"),
]


def classify(license_string: str | None) -> dict:
    """Classify a license string or SPDX id. Never raises."""
    raw = (license_string or "").strip()
    norm = _norm(raw)
    if raw.lower() in _SPDX_LOWER:
        return _result(_SPDX_LOWER[raw.lower()], raw, "spdx", "Exact SPDX id")
    cc = _cc(norm, raw)
    if cc is not None and cc["tier"] == "red":
        return cc  # NC clause found by the CC parser: keep the precise CC id
    for pat, why in RED_FLAGS:
        # also applies to CC strings: "CC BY 4.0, not for commercial use" is non-commercial
        if re.search(pat, norm.replace(".", " ")) or re.search(pat, raw.lower()):
            res = _result("unknown", raw, "red-flag", why)
            res.update(id="red-flag", spdx=None, name="Red-flag terms", tier="red",
                       commercial_use=False, share_alike=False, attribution_required=None, notes=why)
            return res
    if cc:
        return cc
    for pat, cid in _ALIASES:
        if re.search(pat, norm):
            reason = "unrecognised; needs review" if cid == "unknown" else f"Matched alias for {cid}"
            return _result(cid, raw, "alias" if cid != "unknown" else "unrecognised", reason)
    return _result("unknown", raw, "unrecognised", "unrecognised; needs review")


def tier_rank(tier: str) -> int:
    return {"green": 0, "yellow": 1, "red": 2}.get(tier, 1)


def max_tier(*tiers: str) -> str:
    return max(tiers, key=tier_rank)
