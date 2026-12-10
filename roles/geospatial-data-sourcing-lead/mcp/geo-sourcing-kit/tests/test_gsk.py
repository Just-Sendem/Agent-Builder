import asyncio
import csv
import json
import math
import os

import pytest
from click.testing import CliRunner

from gsk.cli import main
from gsk.core import jsonld, licenses, match, portals, quality, register, wayback

FX = os.path.join(os.path.dirname(__file__), "fixtures")
M_PER_DEG = math.pi / 180 * 6371008.8  # metres per degree of latitude on the haversine sphere


def fake_fetch(responses: dict, log: list | None = None):
    """URL -> (status, text). Unknown URLs return 404 so URL construction is tested exactly."""
    def f(url):
        if log is not None:
            log.append(url)
        v = responses.get(url)
        if v is None:
            return 404, "not found"
        return (200, v if isinstance(v, str) else json.dumps(v)) if not isinstance(v, tuple) else v
    return f


# ---------------- licenses ----------------
@pytest.mark.parametrize("s,spdx,tier", [
    ("CC0-1.0", "CC0-1.0", "green"),
    ("PDDL-1.0", "PDDL-1.0", "green"),
    ("U.S. Government Work", None, "green"),
    ("CC-BY-4.0", "CC-BY-4.0", "green"),
    ("cc by 3.0", "CC-BY-3.0", "green"),
    ("Creative Commons Attribution 2.0", "CC-BY-2.0", "green"),
    ("CC BY-SA 4.0", "CC-BY-SA-4.0", "yellow"),
    ("CC-BY-SA-2.0", "CC-BY-SA-2.0", "yellow"),
    ("CC BY-NC 4.0", "CC-BY-NC-4.0", "red"),
    ("Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International", "CC-BY-NC-SA-4.0", "red"),
    ("CC BY-NC-ND 3.0", "CC-BY-NC-ND-3.0", "red"),
    ("cc by-nd 4.0", "CC-BY-ND-4.0", "yellow"),
    ("Open Database License", "ODbL-1.0", "green"),
    ("odbl", "ODbL-1.0", "green"),
    ("ODC-By-1.0", "ODC-By-1.0", "green"),
    ("Apache License 2.0", "Apache-2.0", "green"),
    ("MIT", "MIT", "green"),
    ("CDLA-Permissive-2.0", "CDLA-Permissive-2.0", "green"),
    ("cdla sharing 1.0", "CDLA-Sharing-1.0", "yellow"),
    ("Open Government Licence v3.0", "OGL-UK-3.0", "green"),
    ("Open Government Licence - Canada", "OGL-Canada-2.0", "green"),
    ("Licence Ouverte / Open Licence 2.0", "etalab-2.0", "green"),
    ("dl-de/by-2-0", "DL-DE-BY-2.0", "green"),
])
def test_license_table(s, spdx, tier):
    r = licenses.classify(s)
    assert (r["spdx"], r["tier"]) == (spdx, tier), r


def test_license_obligations_and_notes():
    odbl = licenses.classify("ODbL-1.0")
    assert odbl["share_alike"] and odbl["attribution_required"] and odbl["commercial_use"]
    assert "Derivative Database" in odbl["notes"] and "Produced Work" in odbl["notes"]
    nc = licenses.classify("cc by-nc-sa 4.0")
    assert nc["commercial_use"] is False and nc["tier"] == "red"
    assert licenses.classify("CC BY 3.0")["notes"].count("sui generis") == 1
    assert "Open Government" in licenses.classify("OGL-UK-3.0")["attribution_text"]


@pytest.mark.parametrize("s,tier,cid", [
    ("Proprietary/commercial license", "yellow", "proprietary"),
    ("terms of service", "yellow", "terms-of-service"),
    ("unknown", "yellow", "unknown"),
    ("none", "yellow", "unknown"),
    ("", "yellow", "unknown"),
    ("some bespoke wording", "yellow", "unknown"),
    ("non-commercial use only", "red", "red-flag"),
    ("scraped from directory site", "red", "red-flag"),
    ("leaked customer database", "red", "red-flag"),
    ("Google Maps Platform Terms", "red", "red-flag"),
    ("CC BY 4.0 (scraped)", "red", "red-flag"),
])
def test_license_review_and_red_flags(s, tier, cid):
    r = licenses.classify(s)
    assert (r["tier"], r["id"]) == (tier, cid)
    if cid == "unknown":
        assert r["reason"] == "unrecognised; needs review"


# ---------------- register ----------------
def _green(reg, **kw):
    args = dict(id="overture-places", name="Overture Maps Places", license="CDLA-Permissive-2.0",
                url="https://overturemaps.org", method="download", method_allowed="yes", personal_data="no",
                region="US", country_rules="none known", license_copy_path="sources/licenses/cdla.txt",
                checked_at="2026-12-10")
    args.update(kw)
    return register.add(reg, **args)


def test_register_add_green_and_sign_off(tmp_path):
    reg = str(tmp_path / "sources" / "register.json")
    r = _green(reg)
    e = r["entry"]
    assert r["ok"] and e["tier"] == "green" and e["sign_off_required"] == "sourcing-lead"
    assert e["status"] == "pending-sign-off" and e["checked_at"] == "2026-12-10"
    assert set(e["intake"]) == set(register.QUESTIONS)
    assert all(v["answer"] for k, v in e["intake"].items() if not k.startswith("q7"))
    chk = register.check(reg)
    assert not chk["ok"] and chk["problems"][0]["issues"][0]["issue"].startswith("unsigned green")
    s = register.sign_off(reg, "overture-places", "Dana", "sourcing-lead", "2026-12-10")
    assert s["ok"] and s["entry"]["status"] == "approved" and s["warnings"] == []
    assert register.check(reg)["ok"]
    assert "Dana" in register.load(reg)["sources"][0]["intake"]["q7_register_and_sign_off"]["answer"]


def test_register_tier_rules(tmp_path):
    reg = str(tmp_path / "r.json")
    crawl = _green(reg, id="brand-site", license="CC-BY-4.0", method="crawl")["entry"]
    assert crawl["tier"] == "yellow" and crawl["sign_off_required"] == "counsel"
    assert any("crawl" in x for x in crawl["tier_reasons"])
    pd = _green(reg, id="npi", license="public domain", personal_data="unknown")["entry"]
    assert pd["tier"] == "yellow" and any("GDPR" in n for n in pd["compliance_notes"])
    assert pd["intake"]["q5_personal_data"]["answer"] is None
    pdy = _green(reg, id="docs", license="CC0", personal_data="yes", lawful_basis="legitimate interest; Art.14 notice page")
    assert pdy["entry"]["tier"] == "yellow" and pdy["entry"]["intake"]["q5_personal_data"]["answer"]
    nc = _green(reg, id="nc", license="CC BY-NC 4.0")["entry"]
    assert nc["tier"] == "red" and nc["status"] == "blocked" and nc["sign_off_required"] == "blocked"
    forbidden = _green(reg, id="tos-no", license="terms of service", method="crawl", method_allowed="no")["entry"]
    assert forbidden["tier"] == "red"
    cn = _green(reg, id="cn", region="CN")["entry"]
    assert cn["tier"] == "yellow" and any("China" in n for n in cn["compliance_notes"])
    ohio = _green(reg, id="ohio", region="stores in Ohio")["entry"]
    assert ohio["tier"] == "green" and ohio["compliance_notes"] == []
    assert register.list_sources(reg, tier="red")["count"] == 2
    assert register.list_sources(reg, open_only=True)["count"] == 5


def test_register_refusals(tmp_path):
    reg = str(tmp_path / "r.json")
    _green(reg)
    assert not _green(reg)["ok"]                           # duplicate id
    assert _green(reg, name="Overture Places v2", replace=True)["replaced"]
    assert not register.add(reg, id="bad id!", name="x", license="MIT")["ok"]
    _green(reg, id="nc", license="CC BY-NC 4.0")
    r = register.sign_off(reg, "nc", "Sam", "counsel")
    assert not r["ok"] and "red" in r["error"]
    _green(reg, id="sa", license="CC BY-SA 4.0")
    r = register.sign_off(reg, "sa", "Dana", "sourcing-lead")
    assert not r["ok"] and "counsel" in r["error"]
    assert register.sign_off(reg, "sa", "Sam", "counsel")["ok"]
    _green(reg, id="open-q", license="MIT", country_rules=None, personal_data="unknown")
    r = register.sign_off(reg, "open-q", "Sam", "counsel")
    assert not r["ok"] and set(r["questions"]) == {"q5_personal_data", "q6_country_rules"}
    assert not register.sign_off(reg, "missing", "Sam", "counsel")["ok"]


def test_register_check_flags(tmp_path):
    reg = str(tmp_path / "r.json")
    register.add(reg, id="county", name="County parcels", license="unknown", method="api")
    chk = register.check(reg, "county")
    issues = " | ".join(i["issue"] for i in chk["problems"][0]["issues"])
    assert "missing intake answers" in issues and "license_copy_path" in issues
    assert "unsigned yellow" in issues and "method=api" in issues
    assert not register.check(reg, "nope")["ok"]


def test_register_attribution(tmp_path):
    reg = str(tmp_path / "r.json")
    _green(reg, id="osm", name="OpenStreetMap", license="ODbL-1.0", url="https://www.openstreetmap.org")
    _green(reg, id="uk-poi", name="UK council POIs", license="OGL-UK-3.0", url="https://example.gov.uk")
    _green(reg, id="overture-places")
    _green(reg, id="nc", name="NC thing", license="CC BY-NC 4.0")
    register.sign_off(reg, "osm", "Dana", "sourcing-lead")
    res = register.attribution(reg)
    md = res["markdown"]
    assert "© OpenStreetMap contributors" in md and "Overture Maps Foundation" in md
    assert "Contains public sector information licensed under the Open Government Licence v3.0" in md
    assert "NC thing" not in md
    assert "Share-alike" in md and res["share_alike_warnings"] and "Derivative Database" in res["share_alike_warnings"][0]
    assert "(pending sign-off)" in md and res["written_to"] is None
    assert not (tmp_path / "ATTRIBUTION.md").exists()
    assert register.attribution(reg, approved_only=True)["sources"] == 1
    out = tmp_path / "ATTRIBUTION.md"
    register.attribution(reg, out=str(out))
    assert out.read_text().startswith("# Attribution")


# ---------------- wayback ----------------
def test_wayback_url_construction():
    u = wayback.cdx_url("shop.example/store/42", "2019", "20221231", 100, "digest")
    assert u == ("https://web.archive.org/cdx/search/cdx?url=shop.example%2Fstore%2F42&output=json"
                 "&fl=timestamp%2Coriginal%2Cstatuscode%2Cdigest%2Cmimetype&from=2019&to=20221231"
                 "&limit=100&collapse=digest")
    assert wayback.closest_url("example.com", "20200101") == \
        "https://archive.org/wayback/available?url=example.com&timestamp=20200101"
    assert wayback.archive_url("20200101000000", "https://a.example/") == \
        "https://web.archive.org/web/20200101000000/https://a.example/"
    with pytest.raises(ValueError):
        wayback.cdx_url("x", from_="2019-01-01")


def test_wayback_status_change_detection():
    url = "shop.example/store/42"
    q = wayback.cdx_url(url, limit=1000)
    log = []
    res = wayback.snapshots(url, fetch=fake_fetch({q: open(os.path.join(FX, "cdx.json")).read()}, log))
    assert len(log) == 1 and res["ok"] and res["count"] == 5 and not res["truncated"]
    assert res["first"]["date"] == "2019-01-05T12:00:00Z" and res["last"]["timestamp"] == "20220120101010"
    assert res["status_changes"] == [{
        "from": "200", "to": "404", "last_before": "20210301093000", "first_after": "20210915170000",
        "first_after_date": "2021-09-15T17:00:00Z",
        "archive_url": "https://web.archive.org/web/20210915170000/https://shop.example/store/42"}]
    assert res["distinct_200_versions"] == 2
    assert "2021-03-01" in res["hint"] and "2021-09-15" in res["hint"]


def test_wayback_empty_and_errors_and_closest():
    q = wayback.cdx_url("none.example")
    assert wayback.snapshots("none.example", fetch=fake_fetch({q: ""}))["count"] == 0
    assert not wayback.snapshots("none.example", fetch=fake_fetch({}))["ok"]
    cq = wayback.closest_url("example.com", "20200101")
    body = {"archived_snapshots": {"closest": {"available": True, "status": "200", "timestamp": "20200102030405",
                                               "url": "http://web.archive.org/web/20200102030405/http://example.com/"}}}
    r = wayback.closest("example.com", "20200101", fetch=fake_fetch({cq: body}))
    assert r["found"] and r["closest"]["date"] == "2020-01-02T03:04:05Z"
    r = wayback.closest("example.com", "20200101", fetch=fake_fetch({cq: {"archived_snapshots": {},
                                                                          "error": {"code": "timeout"}}}))
    assert not r["ok"]


# ---------------- portals ----------------
ROOT = "https://gis.example.gov/arcgis/rest/services"
ARC = {
    f"{ROOT}?f=json": {"folders": ["Public"], "services": [{"name": "Parcels", "type": "MapServer"},
                                                          {"name": "Geocoder", "type": "GeocodeServer"}]},
    f"{ROOT}/Parcels/MapServer?f=json": {"copyrightText": "County GIS. Not for commercial use.",
                                         "layers": [{"id": 0, "name": "Parcels"},
                                                    {"id": 1, "name": "Group", "subLayerIds": [2]}]},
    f"{ROOT}/Parcels/MapServer/0?f=json": {"name": "Parcels", "type": "Feature Layer",
                                           "geometryType": "esriGeometryPolygon", "maxRecordCount": 1000,
                                           "fields": [{"name": "OBJECTID", "type": "esriFieldTypeOID"},
                                                      {"name": "APN", "type": "esriFieldTypeString"}]},
    f"{ROOT}/Parcels/MapServer/0/query?where=1%3D1&returnCountOnly=true&f=json": {"count": 12345},
    f"{ROOT}/Public?f=json": {"services": [{"name": "Public/Businesses", "type": "FeatureServer"}]},
    f"{ROOT}/Public/Businesses/FeatureServer?f=json": {"layers": [{"id": 0, "name": "Business Licenses"}]},
    f"{ROOT}/Public/Businesses/FeatureServer/0?f=json": {
        "name": "Business Licenses", "type": "Feature Layer", "geometryType": "esriGeometryPoint",
        "maxRecordCount": 2000, "licenseInfo": "<p>CC BY 4.0</p>",
        "fields": [{"name": "NAME", "type": "esriFieldTypeString"}]},
    f"{ROOT}/Public/Businesses/FeatureServer/0/query?where=1%3D1&returnCountOnly=true&f=json": {"count": 500},
}


def test_arcgis_walk():
    log = []
    r = portals.arcgis(ROOT + "/", fetch=fake_fetch(ARC, log))
    assert r["ok"] and r["requests_used"] == 8 and not r["truncated"] and r["errors"] == []
    assert [s["name"] for s in r["services"]] == ["Parcels", "Public/Businesses"]
    parcels = r["services"][0]["layers"]
    assert parcels[0]["record_count"] == 12345 and parcels[0]["geometryType"] == "esriGeometryPolygon"
    assert parcels[0]["fields"][1] == {"name": "APN", "type": "esriFieldTypeString"}
    assert parcels[1]["type"] == "Group Layer"
    biz = r["services"][1]["layers"][0]
    assert biz["record_count"] == 500 and biz["licenseInfo"] == "CC BY 4.0"
    assert r["other_services"][0]["type"] == "GeocodeServer"
    wheres = {t["where"] for t in r["terms_flags"]}
    assert f"{ROOT}/Parcels/MapServer" in wheres and f"{ROOT}/Public/Businesses/FeatureServer/0" in wheres
    assert r["folders"] == [f"{ROOT}/Public"]


def test_arcgis_request_cap_and_single_layer():
    r = portals.arcgis(ROOT, max_requests=3, fetch=fake_fetch(ARC))
    assert r["requests_used"] == 3 and r["truncated"] and r["skipped_requests"] > 0
    one = portals.arcgis(f"{ROOT}/Parcels/MapServer/0", fetch=fake_fetch(ARC))
    assert one["requests_used"] == 2 and one["services"][0]["layers"][0]["record_count"] == 12345
    nodepth = portals.arcgis(ROOT, depth=0, count=False, fetch=fake_fetch(ARC))
    assert [s["name"] for s in nodepth["services"]] == ["Parcels"] and nodepth["requests_used"] == 3
    tok = portals.arcgis(ROOT, fetch=fake_fetch({f"{ROOT}?f=json": {"error": {"code": 499, "message": "Token Required"}}}))
    assert not tok["ok"] and tok["errors"][0]["error"]["code"] == 499


def test_socrata_parsing():
    q = portals.socrata_url("restaurant inspections", "data.cityofnewyork.us", 5)
    assert q == ("https://api.us.socrata.com/api/catalog/v1?q=restaurant+inspections"
                 "&domains=data.cityofnewyork.us&only=dataset&limit=5")
    body = {"resultSetSize": 1, "results": [{
        "resource": {"name": "Restaurant Inspections", "id": "43nn-pn8j", "description": "<b>Every</b> violation",
                     "data_updated_at": "2026-12-01T00:00:00.000Z", "attribution": "DOHMH",
                     "columns_field_name": ["camis", "dba"]},
        "metadata": {"domain": "data.cityofnewyork.us", "license": "Public Domain"},
        "link": "https://data.cityofnewyork.us/d/43nn-pn8j"}]}
    r = portals.socrata("restaurant inspections", "data.cityofnewyork.us", 5, fetch=fake_fetch({q: body}))
    d = r["datasets"][0]
    assert r["total"] == 1 and d["id"] == "43nn-pn8j" and d["license"] == "Public Domain"
    assert d["description"] == "Every violation" and d["columns"] == ["camis", "dba"]
    assert not portals.socrata("x", fetch=fake_fetch({}))["ok"]


def test_ckan_parsing_variants():
    flavor, q = portals.ckan_url("https://demo.ckan.org/", "parks", 2)
    assert (flavor, q) == ("ckan", "https://demo.ckan.org/api/3/action/package_search?q=parks&rows=2")
    body = {"success": True, "result": {"count": 1, "results": [{
        "name": "city-parks", "title": "City Parks", "organization": {"title": "Parks Dept"},
        "license_id": "odc-odbl", "license_title": "Open Data Commons Open Database License (ODbL)",
        "metadata_modified": "2026-11-30T10:00:00",
        "resources": [{"format": "GeoJSON", "url": "https://demo.ckan.org/parks.geojson", "name": "parks"}]}]}}
    r = portals.ckan("https://demo.ckan.org/", "parks", 2, fetch=fake_fetch({q: body}))
    d = r["datasets"][0]
    assert d["link"] == "https://demo.ckan.org/dataset/city-parks" and d["resources"][0]["format"] == "GeoJSON"
    assert d["organization"] == "Parks Dept" and r["total"] == 1

    flavor, eq = portals.ckan_url("https://data.europa.eu", "hospitals", 1)
    assert eq == "https://data.europa.eu/api/hub/search/ckan/package_search?q=hospitals&rows=1"
    eu = {"success": True, "result": {"count": 9, "results": [{
        "id": "abc", "translation": {"en": {"title": "Hospitals"}, "it": {"title": "Ospedali"}},
        "organization": {"title": {"it": "data.gov.it", "en": "data.gov.it EN"}}, "license_id": "CC_BY_4_0",
        "metadata_modified": "2026-12-03T22:56:16Z",
        "resources": [{"format": "XLSX", "access_url": "[https://x.example/a.xlsx]"}]}]}}
    d = portals.ckan("https://data.europa.eu", "hospitals", 1, fetch=fake_fetch({eq: eu}))["datasets"][0]
    assert d["title"] == "Hospitals" and d["organization"] == "data.gov.it EN"
    assert d["resources"][0]["url"] == "https://x.example/a.xlsx"
    assert d["link"] == "https://data.europa.eu/data/datasets/abc"

    flavor, gq = portals.ckan_url("https://catalog.data.gov", "hospitals", 3)
    assert (flavor, gq) == ("datagov", "https://catalog.data.gov/search?q=hospitals&per_page=3")
    dg = {"after": "tok", "results": [{"title": "County Hospitals", "slug": "county-hospitals",
                                       "organization": {"name": "Chester County"}, "publisher": "GIS",
                                       "dcat": {"license": None, "modified": "2026-01-09", "distribution": [
                                           {"format": "CSV", "downloadURL": "https://h.example/h.csv"}]}}]}
    r = portals.ckan("https://catalog.data.gov", "hospitals", 3, fetch=fake_fetch({gq: dg}))
    assert r["flavor"] == "datagov" and r["datasets"][0]["link"] == "https://catalog.data.gov/dataset/county-hospitals"
    assert r["datasets"][0]["resources"][0]["url"] == "https://h.example/h.csv" and r["next_after"] == "tok"


# ---------------- jsonld ----------------
def test_jsonld_extract_graph_subtypes_and_fallback():
    r = jsonld.extract_from_source(os.path.join(FX, "business.html"))
    assert r["ok"] and r["jsonld_blocks"] == 3 and len(r["parse_errors"]) == 1
    names = [e["name"] for e in r["entities"]]
    assert names == ["Luigi's Trattoria", "Acme Holdings", "Petal Shop"]
    lu = r["entities"][0]
    assert lu["address"] == {"street": "12 Main St", "locality": "Springfield", "region": "IL",
                             "postal_code": "62701", "country": "US"}
    assert lu["geo"] == {"lat": 39.8, "lon": -89.64} and lu["telephone"] == "+1-217-555-0100"
    assert lu["openingHoursSpecification"][0]["days"] == ["Monday", "Tuesday"]
    assert lu["sameAs"] == ["https://www.facebook.com/luigis"] and lu["matched_on"] == "type"
    assert r["entities"][1]["matched_on"] == "name+address" and r["entities"][1]["address"] == {"text": "1 Corporate Way, Springfield"}
    assert r["entities"][2]["type"] == ["Store", "Florist"] and r["entities"][2]["openingHours"] == ["Mo-Sa 09:00-18:00"]
    assert "register" in r["register_reminder"]
    only = jsonld.extract(open(os.path.join(FX, "business.html")).read(), types=["Restaurant"])
    assert [e["matched_on"] for e in only["entities"]] == ["type", "name+address", "name+address"]


def test_jsonld_robots():
    html = open(os.path.join(FX, "business.html")).read()
    robots = "User-agent: *\nDisallow: /private/\n"
    log = []
    f = fake_fetch({"https://shop.example/robots.txt": robots, "https://shop.example/stores/1": html}, log)
    bad = jsonld.extract_from_source("https://shop.example/private/x", fetch=f)
    assert not bad["ok"] and "disallows" in bad["reason"] and bad["register_reminder"]
    assert log == ["https://shop.example/robots.txt"]
    good = jsonld.extract_from_source("https://shop.example/stores/1", fetch=f)
    assert good["ok"] and good["count"] == 3 and good["requests_used"] == 2
    blocked = fake_fetch({"https://b.example/robots.txt": (403, "forbidden")})
    assert not jsonld.extract_from_source("https://b.example/a", fetch=blocked)["ok"]
    no_robots = fake_fetch({"https://n.example/a": html})  # robots 404 -> allowed
    assert jsonld.extract_from_source("https://n.example/a", fetch=no_robots)["count"] == 3
    assert jsonld.extract_from_source(html="<html></html>")["count"] == 0


# ---------------- match ----------------
def _fc(points):
    return {"type": "FeatureCollection", "features": [
        {"type": "Feature", "id": fid, "properties": props, "geometry": {"type": "Point", "coordinates": [lon, lat]}}
        for fid, lat, lon, props in points]}


@pytest.fixture
def ab(tmp_path):
    north = lambda m: m / M_PER_DEG  # noqa: E731
    a = _fc([("a1", 40.0, -75.0, {"name": "Joe's Pizza, Inc.", "phone": "(215) 555-0101",
                                  "website": "https://www.joespizza.com/menu"}),
             ("a2", 40.01, -75.0, {"name": "Main Street Dental"}),
             ("a3", 40.02, -75.0, {"name": "Corner Cafe"}),
             ("a4", 41.0, -75.0, {"name": "Lonely Books"})])
    b = _fc([("b1", 40.0 + north(30), -75.0, {"name": "Joes Pizza", "phone": "+1 215-555-0101",
                                              "website": "joespizza.com"}),
             ("b2", 40.01 + north(10), -75.0, {"name": "Starbucks Coffee"}),
             ("b3", 40.02 + north(149), -75.0, {"name": "Corner Cafe LLC"}),
             ("b4", 40.02 - north(151), -75.0, {"name": "Corner Cafe"})])
    pa, pb = tmp_path / "a.geojson", tmp_path / "b.geojson"
    pa.write_text(json.dumps(a))
    pb.write_text(json.dumps(b))
    return str(pa), str(pb)


def test_name_normalisation():
    assert match.normalise_name("Joe's Pizza, Inc.") == "joes pizza"
    assert match.normalise_name("Café Nero GmbH") == "cafe nero"
    assert match.normalise_name("A & B Ltd.") == "a and b"
    assert match.normalise_name("Co-op Food") == "co op food"
    assert match.name_similarity("Joe's Pizza, Inc.", "JOES PIZZA", "difflib") == 1.0
    assert match.name_similarity("Starbucks", "Starbucks Coffee", "difflib") == 1.0
    assert match.name_similarity("Main Street Dental", "Starbucks Coffee", "difflib") < 0.5
    assert match.phone_key("+1 (215) 555-0101") == match.phone_key("215.555.0101")
    assert match.domain_key("https://www.joespizza.com/menu") == match.domain_key("joespizza.com")


@pytest.mark.parametrize("scorer", ["difflib", "auto"])
def test_match_pairs(ab, scorer, tmp_path):
    out = tmp_path / "pairs.csv"
    r = match.match(*ab, radius_m=150, min_score=0.6, scorer=scorer, out=str(out))
    ids = [(p["a_id"], p["b_id"]) for p in r["pairs"]]
    assert ids == [("a1", "b1"), ("a3", "b3")]                 # b4 is 151 m away: outside radius
    top = r["pairs"][0]
    assert top["phone_match"] is True and top["domain_match"] is True and top["score"] == 1.0
    assert 29.9 < top["distance_m"] < 30.1
    corner = r["pairs"][1]
    assert corner["name_similarity"] == 1.0 and 148.9 < corner["distance_m"] <= 150
    assert corner["score"] == pytest.approx(0.6 + 0.4 * (1 - corner["distance_m"] / 150), abs=1e-4)
    assert r["candidate_pairs_within_radius"] == 3              # a1-b1, a2-b2 (rejected on name), a3-b3
    assert (r["a_unmatched"], r["b_unmatched"]) == (2, 2)
    rows = list(csv.DictReader(open(out)))
    assert len(rows) == 2 and rows[0]["a_id"] == "a1"
    again = match.match(*ab, radius_m=150, min_score=0.6, scorer=scorer)
    assert again["pairs"] == r["pairs"]                         # deterministic
    wide = match.match(*ab, radius_m=200, min_score=0.6, scorer=scorer)
    assert ("a3", "b4") in [(p["a_id"], p["b_id"]) for p in wide["pairs"]]


def test_match_csv_input(tmp_path):
    a = tmp_path / "a.csv"
    a.write_text("id,name,latitude,longitude\n1,Joes Pizza,40.0,-75.0\n2,No coords,,\n")
    b = tmp_path / "b.csv"
    b.write_text("id,name,lat,lng\nx,Joe's Pizza LLC,40.0001,-75.0001\n")
    r = match.match(str(a), str(b), scorer="difflib")
    assert r["a_without_point"] == 1 and r["pairs"][0]["b_id"] == "x"


# ---------------- quality ----------------
@pytest.fixture
def places(tmp_path):
    feats = []
    for i in range(100):
        cat = "cafe" if i < 60 else "shop" if i < 90 else "bank"
        feats.append((f"p{i}", 40 + i / 1000, -75.0, {"name": f"Place {i}", "category": cat,
                                                      "region": "north" if i % 2 else "south"}))
    p = tmp_path / "places.geojson"
    p.write_text(json.dumps(_fc(feats)))
    return str(p)


def test_sample_size_formula():
    assert quality.sample_size(0.9, 0.03, 0.95)["n"] == 385
    assert quality.sample_size(0.5, 0.05, 0.95)["n"] == 385      # 384.15 -> 385
    # FPC: n0 = 384.146; N = 1000 -> 384.146 / (1 + 383.146/1000) = 277.74 -> 278
    assert quality.sample_size(0.9, 0.03, 0.95, population=1000)["n"] == 278
    assert not quality.sample_size(1.2, 0.03)["ok"]


def test_sample_allocations_and_determinism(places, tmp_path):
    prop = quality.sample(places, ["category"], 20, seed=7)
    assert {t["stratum"]: t["n_h"] for t in prop["strata"]} == {"bank": 2, "cafe": 12, "shop": 6}
    again = quality.sample(places, ["category"], 20, seed=7)
    assert [s["id"] for s in again["sample"]] == [s["id"] for s in prop["sample"]]
    other = quality.sample(places, ["category"], 20, seed=8)
    assert [s["id"] for s in other["sample"]] != [s["id"] for s in prop["sample"]]
    eq = quality.sample(places, ["category"], 20, allocation="equal")
    assert {t["stratum"]: t["n_h"] for t in eq["strata"]} == {"bank": 7, "cafe": 7, "shop": 6}
    ney = quality.sample(places, ["category"], 20, allocation="neyman",
                         stratum_p={"cafe": 0.5, "shop": 0.9, "bank": 0.9})
    assert {t["stratum"]: t["n_h"] for t in ney["strata"]} == {"bank": 2, "cafe": 14, "shop": 4}
    capped = quality.sample(places, ["category"], 95, allocation="equal")
    assert {t["stratum"]: t["n_h"] for t in capped["strata"]} == {"bank": 10, "cafe": 55, "shop": 30}
    two = quality.sample(places, ["category", "region"], 10, min_per_stratum=1)
    assert len(two["strata"]) == 6 and all(t["n_h"] >= 1 for t in two["strata"]) and two["n"] == 10
    out = tmp_path / "audit.csv"
    quality.sample(places, ["category"], 20, out=str(out))
    rows = list(csv.DictReader(open(out)))
    assert len(rows) == 20 and rows[0]["in_reference"] == "false" and "position_error_m" in rows[0]


def test_wilson_hand_values():
    w = quality.wilson(90, 100)
    assert (w["lo"], w["hi"]) == (0.8256, 0.9448)
    w = quality.wilson(17, 20)
    assert (w["lo"], w["hi"]) == (0.6396, 0.9476)
    w = quality.wilson(0, 10)
    assert w["lo"] == 0.0 and w["hi"] == pytest.approx(3.841459 / (10 + 3.841459), abs=1e-4)
    assert quality.wilson(0, 0) is None


def test_quality_score(tmp_path):
    rows = []
    for i in range(10):   # cafe: 9 exist, errors 1..9 m, one name wrong
        ex = i < 9
        rows.append({"id": f"c{i}", "stratum": "cafe", "exists": "true" if ex else "false",
                     "name_ok": ("false" if i == 0 else "true") if ex else "",
                     "category_ok": "true" if ex else "", "position_error_m": str(i + 1) if ex else "",
                     "current": "true" if ex else ""})
    for i in range(10):   # shop: 8 exist
        rows.append({"id": f"s{i}", "stratum": "shop", "exists": "yes" if i < 8 else "no", "name_ok": "",
                     "category_ok": "", "position_error_m": "", "current": ""})
    for i in range(5):    # reference sample: 4 of 5 found
        rows.append({"id": f"r{i}", "stratum": "cafe", "in_reference": "true", "found": "true" if i < 4 else "false"})
    cols = ["id", "stratum", "in_reference", "exists", "found", "name_ok", "category_ok", "position_error_m", "current"]
    p = tmp_path / "audit.csv"
    with open(p, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    r = quality.score(str(p))
    o = r["overall"]
    assert o["precision"]["k"] == 17 and o["precision"]["n"] == 20
    assert (o["precision"]["lo"], o["precision"]["hi"]) == (0.6396, 0.9476)
    assert o["commission_rate"]["rate"] == 0.15 and o["commission_rate"]["hi"] == round(1 - 0.6396, 4)
    assert o["recall"]["rate"] == 0.8 and o["omission_rate"]["rate"] == 0.2
    assert o["precision"]["iso19157"].startswith("completeness / commission")
    assert o["attribute_accuracy"]["name_ok"]["rate"] == round(8 / 9, 4)
    assert o["attribute_accuracy"]["category_ok"]["iso19157"] == "thematic accuracy / classification correctness"
    pa = o["positional_accuracy"]
    assert (pa["n"], pa["mean_m"], pa["median_m"], pa["p90_m"]) == (9, 5.0, 5.0, 8.2)
    assert pa["rmse_m"] == round(math.sqrt(285 / 9), 3)
    assert pa["ce90_from_rmse_m"] == round(1.5175 * math.sqrt(285 / 9), 3)
    assert o["temporal_validity"]["rate"] == 1.0
    assert r["strata"]["shop"]["precision"]["rate"] == 0.8 and r["strata"]["shop"]["recall"] is None
    assert r["strata"]["cafe"]["recall"]["n"] == 5
    assert not quality.score(str(tmp_path / "nope.csv"))["ok"]


# ---------------- CLI ----------------
def test_cli_license_json_and_human():
    r = CliRunner().invoke(main, ["--json", "license", "classify", "CC BY-NC 4.0"])
    assert r.exit_code == 0 and json.loads(r.output)["tier"] == "red"
    r = CliRunner().invoke(main, ["license", "classify", "ODbL"])
    assert r.exit_code == 0 and r.output.startswith("GREEN  ODbL-1.0")


def test_cli_register_flow_and_exit_codes(tmp_path):
    reg = str(tmp_path / "reg.json")
    run = CliRunner().invoke
    r = run(main, ["--json", "register", "add", "--register", reg, "--id", "osm", "--name", "OpenStreetMap",
                   "--license", "ODbL-1.0", "--method", "download", "--method-allowed", "yes",
                   "--personal-data", "no", "--country-rules", "none known", "--license-copy", "lic/odbl.txt"])
    assert r.exit_code == 0 and json.loads(r.output)["entry"]["tier"] == "green"
    assert run(main, ["register", "check", "--register", reg]).exit_code == 1
    r = run(main, ["register", "sign-off", "osm", "--register", reg, "--by", "Dana", "--role", "sourcing-lead"])
    assert r.exit_code == 0 and "approved osm" in r.output
    assert run(main, ["register", "check", "--register", reg]).exit_code == 0
    r = run(main, ["register", "add", "--register", reg, "--id", "osm", "--name", "x", "--license", "MIT"])
    assert r.exit_code == 1                                   # duplicate
    r = run(main, ["register", "attribution", "--register", reg])
    assert r.exit_code == 0 and "© OpenStreetMap contributors" in r.output
    r = run(main, ["register", "add", "--register", reg, "--id", "x", "--name", "x", "--license", "MIT",
                   "--method", "fax"])
    assert r.exit_code == 2                                   # click usage error
    r = run(main, ["--json", "register", "list", "--register", reg])
    assert json.loads(r.output)["count"] == 1


def test_cli_wayback_mocked(monkeypatch):
    q = wayback.cdx_url("shop.example/store/42", limit=1000)
    monkeypatch.setattr(wayback, "default_fetch", fake_fetch({q: open(os.path.join(FX, "cdx.json")).read()}))
    r = CliRunner().invoke(main, ["wayback", "snapshots", "shop.example/store/42"])
    assert r.exit_code == 0 and "200 -> 404" in r.output
    r = CliRunner().invoke(main, ["--json", "wayback", "snapshots", "other.example"])
    assert r.exit_code == 1 and json.loads(r.output)["ok"] is False
    assert CliRunner().invoke(main, ["wayback", "snapshots", "x", "--from", "2019-01"]).exit_code == 2


def test_cli_quality_and_match(ab, places, tmp_path):
    r = CliRunner().invoke(main, ["quality", "sample-size", "--p", "0.9", "--margin", "0.03"])
    assert r.exit_code == 0 and r.output.startswith("n=385")
    r = CliRunner().invoke(main, ["--json", "quality", "sample", places, "--strata-field", "category", "--n", "20"])
    assert r.exit_code == 0 and json.loads(r.output)["n"] == 20
    r = CliRunner().invoke(main, ["--json", "match", *ab, "--scorer", "difflib"])
    assert r.exit_code == 0 and json.loads(r.output)["pairs_returned"] == 2
    r = CliRunner().invoke(main, ["--json", "quality", "score", str(tmp_path / "missing.csv")])
    assert r.exit_code == 1
    r = CliRunner().invoke(main, ["jsonld", os.path.join(FX, "business.html")])
    assert r.exit_code == 0 and "Luigi's Trattoria" in r.output


# ---------------- MCP ----------------
EXPECTED_TOOLS = {
    "license_classify", "register_add", "register_list", "register_check", "register_attribution",
    "register_sign_off", "wayback_snapshots", "wayback_closest", "portal_arcgis", "portal_socrata",
    "portal_ckan", "jsonld_extract", "match_candidates", "quality_sample", "quality_sample_size",
    "quality_score",
}


def test_mcp_server_registers_every_tool():
    from gsk.mcp_server import server
    tools = asyncio.run(server.list_tools())
    assert {t.name for t in tools} == EXPECTED_TOOLS
    assert all(t.description for t in tools)


# ---------------- review regressions (2026-12-10) ----------------
@pytest.mark.parametrize("s", ["CC BY 4.0, not for commercial use", "CC BY 4.0 (research use only)",
                               "CC BY-SA 4.0 personal use only"])
def test_regression_cc_with_noncommercial_qualifier_is_red(s):
    assert licenses.classify(s)["tier"] == "red"
    assert licenses.classify("CC BY-NC 4.0")["id"] == "CC-BY-NC-4.0"   # CC parser keeps the precise id


def test_regression_cdla_permissive_2_has_no_attribution_clause():
    r = licenses.classify("CDLA-Permissive-2.0")
    assert (r["tier"], r["commercial_use"], r["share_alike"], r["attribution_required"]) == ("green", True, False, False)
    assert "license text" in r["notes"]


def test_regression_region_false_positives(tmp_path):
    for region in ("Indiana, US", "US-IN", "Chinatown, Boston", "Koreatown, LA"):
        assert register.restricted_region_notes(region) == [], region
    for region, word in (("IN-MH", "India"), ("India", "India"), ("CN-BJ", "China"), ("South Korea", "Korea")):
        assert any(word in n for n in register.restricted_region_notes(region)), region
    e = _green(str(tmp_path / "r.json"), id="indy", region="US-IN")["entry"]
    assert e["tier"] == "green"


def test_regression_match_across_antimeridian_and_near_pole(tmp_path):
    a = _fc([("a1", 10.0, 179.9995, {"name": "Dateline Cafe"}), ("a2", -89.9995, 10.0, {"name": "Pole Hut"})])
    b = _fc([("b1", 10.0, -179.9995, {"name": "Dateline Cafe"}), ("b2", -89.9995, 170.0, {"name": "Pole Hut"})])
    pa, pb = tmp_path / "a.geojson", tmp_path / "b.geojson"
    pa.write_text(json.dumps(a))
    pb.write_text(json.dumps(b))
    r = match.match(str(pa), str(pb), radius_m=150, scorer="difflib")
    assert sorted((p["a_id"], p["b_id"]) for p in r["pairs"]) == [("a1", "b1"), ("a2", "b2")]
    assert all(p["distance_m"] < 150 for p in r["pairs"])


def test_regression_grid_never_misses_a_pair_within_radius():
    import random
    rnd, grid = random.Random(5), match._Grid(500)
    pts = [(rnd.choice([rnd.uniform(-90, 90), 89.999, -89.999]), rnd.choice([rnd.uniform(-180, 180), 179.999, -179.999]))
           for _ in range(400)]
    for j, (la, lo) in enumerate(pts):
        grid.add(j, la, lo)
    for i, (la, lo) in enumerate(pts):
        near = set(grid.near(la, lo))
        assert all(j in near for j, (lb, lob) in enumerate(pts) if match.haversine_m(la, lo, lb, lob) <= 500)


def test_regression_legal_suffix_only_name_keeps_a_token():
    assert match.normalise_name("Co") == "co"
    assert match.normalise_name("Acme Co Ltd") == "acme"


def test_regression_robots_5xx_is_disallow():
    log = []
    f = fake_fetch({"https://s.example/robots.txt": (503, "down"), "https://s.example/a": "<html></html>"}, log)
    r = jsonld.extract_from_source("https://s.example/a", fetch=f)
    assert not r["ok"] and "disallow" in r["reason"] and log == ["https://s.example/robots.txt"]


def test_regression_network_errors_return_ok_false():
    def down(url):
        raise OSError("network unreachable")
    assert not portals.socrata("x", fetch=down)["ok"]
    assert not portals.ckan("https://demo.ckan.org", "x", fetch=down)["ok"]
    assert not wayback.snapshots("example.com", fetch=down)["ok"]
    assert not wayback.closest("example.com", "20200101", fetch=down)["ok"]
    arc = portals.arcgis("https://h.example/arcgis/rest/services", fetch=down)
    assert not arc["ok"] and "network error" in arc["errors"][0]["error"]


@pytest.mark.parametrize("base", ["https://demo.ckan.org", "https://demo.ckan.org/api", "https://demo.ckan.org/api/3",
                                  "https://demo.ckan.org/api/3/action", "https://demo.ckan.org/api/3/action/package_search"])
def test_regression_ckan_base_url_variants(base):
    assert portals.ckan_url(base, "parks", 5)[1] == "https://demo.ckan.org/api/3/action/package_search?q=parks&rows=5"


def test_regression_cli_missing_input_file_exits_1(tmp_path):
    r = CliRunner().invoke(main, ["--json", "match", str(tmp_path / "nope.geojson"), str(tmp_path / "nope2.csv")])
    assert r.exit_code == 1 and json.loads(r.output)["ok"] is False
    r = CliRunner().invoke(main, ["--json", "quality", "sample", str(tmp_path / "nope.geojson"), "--n", "5"])
    assert r.exit_code == 1 and "no such file" in json.loads(r.output)["error"]
