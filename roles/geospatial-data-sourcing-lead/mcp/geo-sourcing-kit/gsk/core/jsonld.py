"""Extract schema.org LocalBusiness facts from JSON-LD in one HTML page.
URLs: robots.txt is checked first (UA "geo-sourcing-kit"); a disallowed page is
refused. One page per call. Facts only; site terms must be in the register first."""
from __future__ import annotations

import json
import os
import re
import urllib.parse
import urllib.robotparser
from html.parser import HTMLParser

from .http import Fetch, default_fetch

ROBOTS_UA = "geo-sourcing-kit"
REGISTER_REMINDER = ("Check the site's terms of use and record the site in the source register "
                     "(gsk register add --method crawl ...) before collecting from it. Collect facts "
                     "only (name, address, phone, hours, coordinates), never descriptions, photos or "
                     "reviews. One page per call; prefer a partner feed for anything recurring.")

BUSINESS_TYPES = {
    "LocalBusiness", "AnimalShelter", "ArchiveOrganization", "AutomotiveBusiness", "AutoBodyShop",
    "AutoDealer", "AutoPartsStore", "AutoRental", "AutoRepair", "AutoWash", "GasStation",
    "MotorcycleDealer", "MotorcycleRepair", "ChildCare", "Dentist", "DryCleaningOrLaundry",
    "EmergencyService", "FireStation", "Hospital", "PoliceStation", "EmploymentAgency",
    "EntertainmentBusiness", "AmusementPark", "ArtGallery", "Casino", "ComedyClub", "MovieTheater",
    "NightClub", "FinancialService", "AccountingService", "AutomatedTeller", "BankOrCreditUnion",
    "InsuranceAgency", "FoodEstablishment", "Bakery", "BarOrPub", "Brewery", "CafeOrCoffeeShop",
    "Distillery", "FastFoodRestaurant", "IceCreamShop", "Restaurant", "Winery", "GovernmentOffice",
    "PostOffice", "HealthAndBeautyBusiness", "BeautySalon", "DaySpa", "HairSalon", "HealthClub",
    "NailSalon", "TattooParlor", "HomeAndConstructionBusiness", "Electrician", "GeneralContractor",
    "HVACBusiness", "HousePainter", "Locksmith", "MovingCompany", "Plumber", "RoofingContractor",
    "InternetCafe", "LegalService", "Attorney", "Notary", "Library", "LodgingBusiness",
    "BedAndBreakfast", "Campground", "Hostel", "Hotel", "Motel", "Resort", "VacationRental",
    "MedicalBusiness", "CommunityHealth", "MedicalClinic", "Optician", "Pharmacy", "Physician",
    "ProfessionalService", "RadioStation", "RealEstateAgent", "RecyclingCenter", "SelfStorage",
    "ShoppingCenter", "SportsActivityLocation", "BowlingAlley", "ExerciseGym", "GolfCourse",
    "PublicSwimmingPool", "SkiResort", "SportsClub", "StadiumOrArena", "TennisComplex", "Store",
    "BikeStore", "BookStore", "ClothingStore", "ComputerStore", "ConvenienceStore", "DepartmentStore",
    "ElectronicsStore", "Florist", "FurnitureStore", "GardenStore", "GroceryStore", "HardwareStore",
    "HobbyShop", "HomeGoodsStore", "JewelryStore", "LiquorStore", "MensClothingStore",
    "MobilePhoneStore", "MovieRentalStore", "MusicStore", "OfficeEquipmentStore", "OutletStore",
    "PawnShop", "PetStore", "ShoeStore", "SportingGoodsStore", "TireShop", "ToyStore",
    "WholesaleStore", "TelevisionStation", "TouristInformationCenter", "TravelAgency",
    "VeterinaryCare", "MedicalOrganization",
}


class _ScriptGrabber(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks, self._in, self._buf = [], False, []

    def handle_starttag(self, tag, attrs):
        if tag == "script":
            t = (dict(attrs).get("type") or "").lower().split(";")[0].strip()
            if t == "application/ld+json":
                self._in, self._buf = True, []

    def handle_data(self, data):
        if self._in:
            self._buf.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self._in:
            self.blocks.append("".join(self._buf))
            self._in = False


def _types(node: dict) -> list[str]:
    t = node.get("@type") or []
    t = t if isinstance(t, list) else [t]
    return [re.sub(r"^(https?://schema\.org/|schema:)", "", str(x)) for x in t]


def _walk(node, out: list):
    if isinstance(node, list):
        for x in node:
            _walk(x, out)
    elif isinstance(node, dict):
        if "@type" in node:
            out.append(node)
        for k, v in node.items():
            if k != "@context" and isinstance(v, (dict, list)):
                _walk(v, out)


def _first(v):
    return v[0] if isinstance(v, list) and v else v


def _text(v):
    v = _first(v)
    if isinstance(v, dict):
        return v.get("name") or v.get("@id")
    return v


def _address(a):
    a = _first(a)
    if a is None:
        return None
    if isinstance(a, str):
        return {"text": a}
    return {"street": _text(a.get("streetAddress")), "locality": _text(a.get("addressLocality")),
            "region": _text(a.get("addressRegion")), "postal_code": _text(a.get("postalCode")),
            "country": _text(a.get("addressCountry"))}


def _float(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _geo(node):
    g = _first(node.get("geo"))
    if not isinstance(g, dict):
        loc = _first(node.get("location"))
        g = _first(loc.get("geo")) if isinstance(loc, dict) else None
    if not isinstance(g, dict):
        return None
    lat, lon = _float(g.get("latitude")), _float(g.get("longitude"))
    return {"lat": lat, "lon": lon} if lat is not None and lon is not None else None


def _ohs(v):
    if not v:
        return None
    out = []
    for s in (v if isinstance(v, list) else [v]):
        if not isinstance(s, dict):
            continue
        days = s.get("dayOfWeek")
        days = days if isinstance(days, list) else [days] if days else []
        out.append({"days": [re.sub(r"^https?://schema\.org/", "", str(d)) for d in days],
                    "opens": s.get("opens"), "closes": s.get("closes"),
                    "validFrom": s.get("validFrom"), "validThrough": s.get("validThrough")})
    return out


def _as_list(v):
    if v is None:
        return None
    return v if isinstance(v, list) else [v]


def normalise(node: dict) -> dict:
    addr = node.get("address")
    loc = _first(node.get("location"))
    if not addr and isinstance(loc, dict):
        addr = loc.get("address")
    return {
        "type": _types(node), "id": node.get("@id"), "name": _text(node.get("name")),
        "address": _address(addr),
        "geo": _geo(node), "telephone": _text(node.get("telephone")), "url": _text(node.get("url")),
        "openingHours": _as_list(node.get("openingHours")),
        "openingHoursSpecification": _ohs(node.get("openingHoursSpecification")),
        "sameAs": _as_list(node.get("sameAs")), "branchCode": node.get("branchCode"),
    }


def extract(html: str, types: list[str] | None = None) -> dict:
    g = _ScriptGrabber()
    g.feed(html)
    accept = set(types) if types else BUSINESS_TYPES
    nodes, errors = [], []
    for i, block in enumerate(g.blocks):
        txt = block.strip().removeprefix("<!--").removesuffix("-->").strip()
        if not txt:
            continue
        try:
            data = json.loads(txt)
        except json.JSONDecodeError:
            try:  # common breakage: trailing commas
                data = json.loads(re.sub(r",\s*([}\]])", r"\1", txt))
            except json.JSONDecodeError as e:
                errors.append({"block": i, "error": str(e)})
                continue
        _walk(data, nodes)
    ents, seen = [], set()
    for n in nodes:
        ts = set(_types(n))
        has_name_addr = bool(n.get("name")) and bool(n.get("address"))
        if not (ts & accept or has_name_addr):
            continue
        e = normalise(n)
        e["matched_on"] = "type" if ts & accept else "name+address"
        key = (e["name"], json.dumps(e["address"], sort_keys=True))
        if key in seen:
            continue
        seen.add(key)
        ents.append(e)
    return {"ok": True, "jsonld_blocks": len(g.blocks), "nodes_seen": len(nodes),
            "entities": ents, "count": len(ents), "parse_errors": errors}


def robots_allowed(url: str, fetch: Fetch | None = None) -> tuple[bool, str]:
    p = urllib.parse.urlparse(url)
    robots = f"{p.scheme}://{p.netloc}/robots.txt"
    status, text = (fetch or default_fetch)(robots)
    rp = urllib.robotparser.RobotFileParser()
    if status in (401, 403):
        return False, f"robots.txt returned {status}: treated as disallow all"
    if status == 429 or status >= 500:  # RFC 9309 2.3.1.4: unreachable -> assume complete disallow
        return False, f"robots.txt unreachable (HTTP {status}): treated as disallow all"
    if status >= 400:
        return True, f"robots.txt returned {status}: no rules"
    rp.parse(text.splitlines())
    ok = rp.can_fetch(ROBOTS_UA, url)
    return ok, f"robots.txt {'allows' if ok else 'disallows'} {ROBOTS_UA} for {p.path or '/'}"


def extract_from_source(source: str | None = None, types: list[str] | None = None,
                        html: str | None = None, fetch: Fetch | None = None) -> dict:
    if html is not None:
        res = extract(html, types)
        res.update(source="inline-html", register_reminder=REGISTER_REMINDER)
        return res
    if not source:
        return {"ok": False, "error": "give a file path, a URL or html"}
    if re.match(r"^https?://", source, re.I):
        try:
            allowed, why = robots_allowed(source, fetch)
        except Exception as e:  # network failure on robots: do not fetch the page
            return {"ok": False, "source": source, "reason": f"could not read robots.txt: {e}",
                    "register_reminder": REGISTER_REMINDER}
        if not allowed:
            return {"ok": False, "source": source, "reason": why, "register_reminder": REGISTER_REMINDER}
        try:
            status, text = (fetch or default_fetch)(source)
        except Exception as e:
            return {"ok": False, "source": source, "reason": f"fetch failed: {e}",
                    "register_reminder": REGISTER_REMINDER}
        if status >= 400:
            return {"ok": False, "source": source, "reason": f"HTTP {status}", "robots": why,
                    "register_reminder": REGISTER_REMINDER}
        res = extract(text, types)
        res.update(source=source, robots=why, requests_used=2, register_reminder=REGISTER_REMINDER)
        return res
    if not os.path.exists(source):
        return {"ok": False, "error": f"no such file: {source}"}
    with open(source, encoding="utf-8", errors="replace") as fh:
        res = extract(fh.read(), types)
    res.update(source=source, register_reminder=REGISTER_REMINDER)
    return res
