"""gsk: Geo Sourcing Kit CLI.

CLI-Anything conventions: Click command groups, human output by default, `--json`
for agents, non-zero exit on failure. Read-only against the outside world except
single HTTP GETs to public APIs; writes only the register file and `--out` files.
"""
from __future__ import annotations

import json
import sys

import click

from . import __version__
from .core import jsonld as jsonld_core
from .core import licenses as lic_core
from .core import match as match_core
from .core import portals as portal_core
from .core import quality as quality_core
from .core import register as reg_core
from .core import wayback as wb_core


def emit(ctx: click.Context, data, human=None, ok: bool | None = None):
    if ctx.obj.get("json"):
        click.echo(json.dumps(data, indent=2, default=str, ensure_ascii=False))
    else:
        click.echo(human(data) if human and data.get("ok", True) else json.dumps(data, indent=2, default=str,
                                                                                ensure_ascii=False))
    if ok is None:
        ok = data.get("ok", True) if isinstance(data, dict) else True
    if not ok:
        ctx.exit(1)


@click.group()
@click.option("--json", "as_json", is_flag=True, help="Machine-readable JSON output.")
@click.version_option(__version__)
@click.pass_context
def main(ctx, as_json):
    """Geo Sourcing Kit: license tiers, source register, Wayback dating, portal sweeps,
    JSON-LD place facts, place matching and ISO 19157 audits."""
    ctx.ensure_object(dict)
    ctx.obj["json"] = as_json


# ---------------- license ----------------
@main.group()
def license():
    """Classify licenses into green / yellow / red tiers."""


@license.command("classify")
@click.argument("license_string")
@click.pass_context
def license_classify(ctx, license_string):
    """Classify a license string or SPDX id, e.g. "CC BY-NC 4.0" or "ODbL-1.0"."""
    def text(d):
        return (f"{d['tier'].upper():6} {d['spdx'] or d['id']}  ({d['name']})\n"
                f"  commercial={d['commercial_use']} share_alike={d['share_alike']} "
                f"attribution={d['attribution_required']}\n  why: {d['reason']}\n  notes: {d['notes']}")
    emit(ctx, lic_core.classify(license_string), text)


# ---------------- register ----------------
@main.group()
def register():
    """Source compliance register: intake, tiers, sign-off, attribution."""


def _reg_opt(f):
    return click.option("--register", "register_path", default=reg_core.DEFAULT_REGISTER, show_default=True,
                        help="Register JSON file.")(f)


@register.command("add")
@_reg_opt
@click.option("--id", "sid", required=True)
@click.option("--name", required=True)
@click.option("--license", "license_", required=True, help="License string or SPDX id.")
@click.option("--url", default=None)
@click.option("--terms-url", default=None)
@click.option("--method", type=click.Choice(reg_core.METHODS), default=None)
@click.option("--method-allowed", type=click.Choice(reg_core.YES_NO_UNKNOWN), default="unknown",
              show_default=True, help="Do the terms allow this collection method?")
@click.option("--personal-data", type=click.Choice(reg_core.YES_NO_UNKNOWN), default="unknown", show_default=True)
@click.option("--lawful-basis", default=None, help="Lawful basis and notice plan if personal data.")
@click.option("--region", default=None)
@click.option("--country-rules", default=None, help='Answer to Q6, e.g. "none known".')
@click.option("--coverage", default=None)
@click.option("--cadence", default=None)
@click.option("--cost", default=None)
@click.option("--notes", default=None)
@click.option("--license-copy", default=None, help="Path to the saved dated copy of license/terms.")
@click.option("--attribution", default=None, help="Exact attribution string, if the source specifies one.")
@click.option("--checked-at", default=None, help="YYYY-MM-DD (default today).")
@click.option("--replace", is_flag=True, help="Overwrite an existing entry with this id.")
@click.pass_context
def register_add(ctx, register_path, sid, name, license_, url, terms_url, method, method_allowed,
                 personal_data, lawful_basis, region, country_rules, coverage, cadence, cost, notes,
                 license_copy, attribution, checked_at, replace):
    """Add a source: classify its license, compute tier and sign-off path, record intake answers."""
    res = reg_core.add(register_path, id=sid, name=name, license=license_, url=url, terms_url=terms_url,
                       method=method, method_allowed=method_allowed, personal_data=personal_data,
                       lawful_basis=lawful_basis, region=region, country_rules=country_rules,
                       coverage=coverage, cadence=cadence, cost=cost, notes=notes,
                       license_copy_path=license_copy, attribution=attribution, checked_at=checked_at,
                       replace=replace)

    def text(d):
        e = d["entry"]
        miss = [k for k, v in e["intake"].items() if v["answer"] is None and not k.startswith("q7")]
        return (f"{e['tier'].upper():6} {e['id']}  license={e['license_id']}  sign-off: {e['sign_off_required']}"
                f"  status={e['status']}\n" + "\n".join(f"  - {r}" for r in e["tier_reasons"])
                + (f"\n  unanswered: {', '.join(miss)}" if miss else "")
                + "".join(f"\n  ! {n}" for n in e["compliance_notes"]))
    emit(ctx, res, text)


@register.command("list")
@_reg_opt
@click.option("--tier", type=click.Choice(["green", "yellow", "red"]), default=None)
@click.option("--open", "open_only", is_flag=True, help="Only sources awaiting sign-off.")
@click.pass_context
def register_list(ctx, register_path, tier, open_only):
    """List sources in the register."""
    def text(d):
        if not d["sources"]:
            return "(no sources)"
        return "\n".join(f"{s['tier']:6} {s['status']:17} {s['id']:24} {s['license_id']:20} {s['name']}"
                         for s in d["sources"])
    emit(ctx, reg_core.list_sources(register_path, tier, open_only), text)


@register.command("check")
@_reg_opt
@click.argument("sid", required=False)
@click.pass_context
def register_check(ctx, register_path, sid):
    """Report missing intake answers, missing license copies, red tier, unsigned sources.
    Exits 1 when any problem is found."""
    def text(d):
        if d.get("error"):
            return d["error"]
        lines = [f"checked={d['checked']} with_issues={d['with_issues']}"]
        for p in d["problems"]:
            lines.append(f"- {p['id']} [{p['tier']}]")
            lines += [f"    {i['issue']}" + (f": {', '.join(i['questions'])}" if i.get("questions") else "")
                      for i in p["issues"]]
        return "\n".join(lines)
    res = reg_core.check(register_path, sid)
    if ctx.obj.get("json"):
        emit(ctx, res)
    else:
        click.echo(text(res))
        if not res["ok"]:
            ctx.exit(1)


@register.command("attribution")
@_reg_opt
@click.option("--format", "fmt", type=click.Choice(["md", "json"]), default="md", show_default=True)
@click.option("--out", default=None, help="Write ATTRIBUTION.md (or JSON) here. Default: print only.")
@click.option("--approved-only", is_flag=True)
@click.pass_context
def register_attribution(ctx, register_path, fmt, out, approved_only):
    """Build ATTRIBUTION text grouped by license, with share-alike warnings."""
    res = reg_core.attribution(register_path, fmt, out, approved_only)
    emit(ctx, res, lambda d: d["markdown"] if fmt == "md" else json.dumps(d["groups"], indent=2))


@register.command("sign-off")
@_reg_opt
@click.argument("sid")
@click.option("--by", required=True)
@click.option("--role", type=click.Choice(["sourcing-lead", "counsel"]), required=True)
@click.option("--date", default=None, help="YYYY-MM-DD (default today).")
@click.option("--note", default=None)
@click.pass_context
def register_sign_off(ctx, register_path, sid, by, role, date, note):
    """Sign off a source. Refuses red; refuses sourcing-lead sign-off on yellow."""
    emit(ctx, reg_core.sign_off(register_path, sid, by, role, date, note),
         lambda d: f"approved {d['entry']['id']} ({d['entry']['tier']}) by {by} as {role}"
                   + "".join(f"\n  ! {w}" for w in d["warnings"]))


# ---------------- wayback ----------------
@main.group()
def wayback():
    """Wayback Machine captures: date openings, closures and changes."""


@wayback.command("snapshots")
@click.argument("url")
@click.option("--from", "from_", default=None, help="YYYY[MMDD...]")
@click.option("--to", default=None, help="YYYY[MMDD...]")
@click.option("--limit", default=1000, show_default=True)
@click.option("--collapse", default=None, help="e.g. digest or timestamp:8 (one per day)")
@click.pass_context
def wayback_snapshots(ctx, url, from_, to, limit, collapse):
    """List captures of URL from the CDX API (one request) and find status changes."""
    def text(d):
        lines = [f"captures={d['count']}{' (truncated)' if d['truncated'] else ''}  "
                 f"first={d['first']['date'] if d['first'] else '-'}  last={d['last']['date'] if d['last'] else '-'}"]
        for c in d["status_changes"]:
            lines.append(f"  {c['from']} -> {c['to']} between {c['last_before']} and {c['first_after']}  {c['archive_url']}")
        if d.get("hint"):
            lines.append(d["hint"])
        lines.append(f"query: {d['query_url']}")
        return "\n".join(lines)
    try:
        res = wb_core.snapshots(url, from_, to, limit, collapse)
    except ValueError as e:
        raise click.UsageError(str(e))
    emit(ctx, res, text)


@wayback.command("closest")
@click.argument("url")
@click.option("--date", required=True, help="YYYYMMDD")
@click.pass_context
def wayback_closest(ctx, url, date):
    """Capture closest to a date (Wayback Availability API)."""
    try:
        res = wb_core.closest(url, date)
    except ValueError as e:
        raise click.UsageError(str(e))
    emit(ctx, res, lambda d: (f"{d['closest']['date']} status={d['closest'].get('status')} {d['closest']['url']}"
                              if d.get("closest") else "no capture found"))


# ---------------- portal ----------------
@main.group()
def portal():
    """Read-only metadata sweeps of open-data portals (never bulk downloads)."""


@portal.command("arcgis")
@click.argument("services_url")
@click.option("--depth", default=2, show_default=True, help="Folder levels to descend.")
@click.option("--max-requests", default=60, show_default=True)
@click.option("--no-count", is_flag=True, help="Skip per-layer record counts.")
@click.pass_context
def portal_arcgis(ctx, services_url, depth, max_requests, no_count):
    """Walk an ArcGIS REST services directory, service or layer."""
    def text(d):
        lines = [f"services={len(d['services'])} layers={d['layer_count']} requests={d['requests_used']}/"
                 f"{d['max_requests']}{' TRUNCATED' if d['truncated'] else ''} errors={len(d['errors'])}"]
        for s in d["services"]:
            lines.append(f"- {s['type']} {s['name']}  {s['url']}")
            for lyr in s["layers"]:
                lines.append(f"    [{lyr.get('id')}] {lyr.get('name')}  {lyr.get('geometryType') or lyr.get('type') or ''}"
                             f"  count={lyr.get('record_count')}  fields={len(lyr.get('fields') or [])}"
                             + ("  (skipped: request cap)" if lyr.get("skipped") else ""))
        for t in d["terms_flags"]:
            lines.append(f"! terms at {t['where']}: {t.get('copyrightText') or t.get('licenseInfo')}")
        lines.append(d["terms_reminder"])
        return "\n".join(lines)
    emit(ctx, portal_core.arcgis(services_url, depth, max_requests, not no_count), text)


@portal.command("socrata")
@click.argument("query")
@click.option("--domain", default=None, help="e.g. data.cityofnewyork.us")
@click.option("--limit", default=20, show_default=True)
@click.pass_context
def portal_socrata(ctx, query, domain, limit):
    """Search Socrata portals via the Discovery API."""
    emit(ctx, portal_core.socrata(query, domain, limit),
         lambda d: f"total={d['total']}\n" + "\n".join(
             f"- {x['name']}  [{x['domain']}/{x['id']}] updated={x['updatedAt']} license={x['license']}\n  {x['link']}"
             for x in d["datasets"]))


@portal.command("ckan")
@click.argument("base_url")
@click.argument("query")
@click.option("--rows", default=20, show_default=True)
@click.pass_context
def portal_ckan(ctx, base_url, query, rows):
    """Search a CKAN catalog (package_search). Also handles data.europa.eu and catalog.data.gov."""
    emit(ctx, portal_core.ckan(base_url, query, rows),
         lambda d: f"total={d['total']} flavor={d['flavor']}\n" + "\n".join(
             f"- {x['title']}  org={x['organization']} license={x['license_id']} modified={x['metadata_modified']}"
             f"\n  formats={sorted({str(r['format']) for r in x['resources']})}  {x['link'] or ''}"
             for x in d["datasets"]))


# ---------------- jsonld ----------------
@main.command("jsonld")
@click.argument("source")
@click.option("--types", default=None, help="Comma list of schema.org types to accept (default: LocalBusiness and subtypes).")
@click.pass_context
def jsonld(ctx, source, types):
    """Extract schema.org LocalBusiness facts from an HTML file or one URL (robots.txt checked)."""
    tl = [t.strip() for t in types.split(",")] if types else None
    def text(d):
        lines = [f"entities={d['count']} blocks={d['jsonld_blocks']}"]
        for e in d["entities"]:
            a = e["address"] or {}
            lines.append(f"- {e['name']} ({'/'.join(e['type'])}) {a.get('street') or a.get('text') or ''}, "
                         f"{a.get('locality') or ''} tel={e['telephone']} geo={e['geo']}")
        lines.append(d["register_reminder"])
        return "\n".join(lines)
    emit(ctx, jsonld_core.extract_from_source(source, tl), text)


# ---------------- match ----------------
@main.command("match")
@click.argument("a")
@click.argument("b")
@click.option("--radius-m", default=150.0, show_default=True)
@click.option("--min-score", default=0.6, show_default=True)
@click.option("--name-field", default="name", show_default=True)
@click.option("--b-name-field", default=None, help="Name field in B if different.")
@click.option("--scorer", type=click.Choice(["auto", "rapidfuzz", "difflib"]), default="auto", show_default=True)
@click.option("--out", default=None, help="Write pairs CSV here.")
@click.option("--max-pairs", type=int, default=None, help="Limit pairs in output (CSV keeps all).")
@click.pass_context
def match(ctx, a, b, radius_m, min_score, name_field, b_name_field, scorer, out, max_pairs):
    """Candidate matches between two point files (GeoJSON or CSV with lat/lon)."""
    def text(d):
        lines = [f"pairs={d['pairs_returned']} candidates_in_radius={d['candidate_pairs_within_radius']} "
                 f"a_unmatched={d['a_unmatched']}/{d['a_total']} b_unmatched={d['b_unmatched']}/{d['b_total']} "
                 f"scorer={d['name_scorer']}"]
        for p in d["pairs"][:50]:
            lines.append(f"  {p['score']:.3f}  {p['a_id']} ~ {p['b_id']}  {p['a_name']!r} / {p['b_name']!r}  "
                         f"{p['distance_m']} m name={p['name_similarity']}")
        return "\n".join(lines)
    emit(ctx, match_core.match(a, b, radius_m, min_score, name_field, b_name_field, scorer, out, max_pairs), text)


# ---------------- quality ----------------
@main.group()
def quality():
    """Audit sample design and ISO 19157 scoring."""


@quality.command("sample")
@click.argument("input_path")
@click.option("--strata-field", "strata_fields", multiple=True, help="Repeatable, e.g. category and region.")
@click.option("--n", "n", type=int, required=True)
@click.option("--seed", default=7, show_default=True)
@click.option("--allocation", type=click.Choice(["proportional", "equal", "neyman"]), default="proportional",
              show_default=True)
@click.option("--expected-p", default=0.9, show_default=True, help="Expected accuracy (Neyman).")
@click.option("--stratum-p", multiple=True, help="Per-stratum expected rate for Neyman, KEY=P (repeatable).")
@click.option("--min-per-stratum", default=0, show_default=True)
@click.option("--out", default=None, help="Write an audit CSV template here.")
@click.pass_context
def quality_sample(ctx, input_path, strata_fields, n, seed, allocation, expected_p, stratum_p,
                   min_per_stratum, out):
    """Stratified random sample of features (deterministic with --seed)."""
    sp = {}
    for kv in stratum_p:
        k, _, v = kv.rpartition("=")
        sp[k] = float(v)
    res = quality_core.sample(input_path, list(strata_fields), n, seed, allocation, expected_p,
                              sp or None, min_per_stratum, out)
    emit(ctx, res, lambda d: f"population={d['population']} n={d['n']} allocation={d['allocation']} seed={d['seed']}\n"
         + "\n".join(f"  {t['stratum']:30} N={t['N_h']:6} n={t['n_h']}" for t in d["strata"])
         + "".join(f"\n  ! {w}" for w in d["warnings"])
         + (f"\nwrote {d['written_to']}" if d.get("written_to") else ""))


@quality.command("sample-size")
@click.option("--p", default=0.9, show_default=True, help="Expected proportion.")
@click.option("--margin", default=0.03, show_default=True)
@click.option("--confidence", default=0.95, show_default=True)
@click.option("--population", type=int, default=None)
@click.pass_context
def quality_sample_size(ctx, p, margin, confidence, population):
    """Sample size for estimating a proportion (normal approximation, optional FPC)."""
    emit(ctx, quality_core.sample_size(p, margin, confidence, population),
         lambda d: f"n={d['n']} (n0={d['n0']}, z={d['z']}{', N=' + str(population) if population else ''})")


@quality.command("score")
@click.argument("audit_csv")
@click.option("--confidence", default=0.95, show_default=True)
@click.pass_context
def quality_score(ctx, audit_csv, confidence):
    """Score an audit CSV: precision, recall, attribute and positional accuracy with Wilson CIs."""
    def ci(x):
        return f"{x['rate']:.3f} [{x['lo']:.3f}, {x['hi']:.3f}] n={x['n']}" if x else "-"

    def block(name, b):
        lines = [f"{name}: rows={b['rows']}",
                 f"  precision {ci(b['precision'])}   recall {ci(b['recall'])}"]
        for k, v in b["attribute_accuracy"].items():
            lines.append(f"  {k:12} {ci(v)}")
        if b["positional_accuracy"]:
            p = b["positional_accuracy"]
            lines.append(f"  position n={p['n']} median={p['median_m']} m p90={p['p90_m']} m rmse={p['rmse_m']} m")
        if b["temporal_validity"]:
            lines.append(f"  current      {ci(b['temporal_validity'])}")
        return "\n".join(lines)

    emit(ctx, quality_core.score(audit_csv, confidence),
         lambda d: "\n".join([block("overall", d["overall"])] + [block(k, v) for k, v in d["strata"].items()]))


if __name__ == "__main__":
    sys.exit(main())
