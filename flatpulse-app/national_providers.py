"""FlatEU National Real Estate Portal Connectors (V9, search-page-only, polite).

Implements 15 European national rental portals with server-side filter pushdown
where supported (1-2 HTTP requests per portal, zero detail-page loops, zero
CAPTCHA/anti-bot bypassing):

1.  Habitaclia (ES)     - JSON-LD / SSR cards
2.  Bien'ici (FR)       - Native JSON REST API (realEstateAds.json)
3.  Imovirtual (PT)     - __NEXT_DATA__ (OlxGroup schema)
4.  Willhaben (AT)      - __NEXT_DATA__ (advertSummaryList)
5.  Rightmove (GB)      - __NEXT_DATA__ (searchResults.properties, GBP -> EUR)
6.  Immoweb (BE)        - :results='[...]' embedded JSON
7.  Bezrealitky (CZ)    - __NEXT_DATA__ apolloCache (direct owners, CZK -> EUR)
8.  Immowelt (DE)       - SSR classified-serp cards / JSON-LD
9.  Huurwoningen (NL)   - SSR listing-search-item cards
10. Tecnocasa (IT)      - :estates='[...]' embedded JSON (affitto)
11. Wunderflats (EU)    - JSON-LD / SSR furnished apartment cards
12. Kleinanzeigen (DE)  - SSR data-adid cards + JSON-LD (0% fee)
13. BoligPortal (DK)    - JSON-LD / SSR cards (DKK -> EUR)
14. Alberlet.hu (HU)    - SSR .advert cards (HUF -> EUR)
15. Casa Sapo (PT)      - SSR .property-info-content cards

V9 Accuracy Guarantees:
- Never defaults missing ``rooms`` to ``min_rooms``.
- Strict ``entire`` vs ``studio`` vs ``privateRoom`` separation.
- Multilingual shared-room / coliving leak guard (incl. French ``chambre privative``
  & ``salle de bain partagée``).
- Physical sanity check: skips any non-room listing where ``rooms >= 2`` and
  ``0 < area_m2 < rooms * 12``.

All connectors reuse polite rate-limiting, circuit breaker, TTL cache, and the
FlatEU schema normalizer from ``europe_providers.py``. Any HTTP error, open
circuit breaker, timeout, or schema change gracefully returns ``[]``.
"""
from __future__ import annotations

import html as html_lib
import json
import re
import urllib.parse
from typing import Any, Callable, Dict, List, Optional, Tuple

from europe_providers import (
    EUR_RATE,
    _is_available_for_dates,
    _jitter_coords,
    _normalize_flat,
    _normalize_iso_date,
    _normalize_property_type,
    _parse_float_safe,
    _parse_int_safe,
    _strip_html,
    cache_get,
    cache_set,
    get_city_info,
    is_circuit_open,
    polite_fetch_json,
    polite_fetch_text,
    trip_circuit,
)

GBP_TO_EUR = 1.176
CZK_TO_EUR = 0.0397
DKK_TO_EUR = 0.134
HUF_TO_EUR = 0.0025

_NEXT_DATA_RX = re.compile(
    r'<script[^>]*id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S | re.I
)
_LD_JSON_RX = re.compile(
    r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', re.S | re.I
)

# Multilingual shared-room / coliving detector (strictly privateRoom, never entire)
_SHARED_ROOM_RX = re.compile(
    r"(?:"
    r"\bprivate\s+room\b|"
    r"\bshared\s+(?:flat|apartment|house|bathroom|bath|kitchen|living)\b|"
    r"\broom\s+in\s+(?:a\s+)?(?:\d+[-\s]?bed(?:room)?|shared|flat|apartment|house)\b|"
    r"\bdouble\s+in\s+double\s+bedroom\b|"
    r"\bbedroom\b.{0,24}\bin\s+(?:a\s+)?\d+[-\s]?bed(?:room)?\b|"
    r"\bsingle\s+room\s+in\b|\bbed\s+in\s+(?:a\s+)?shared\b|"
    r"\bchambre\s+(?:priv[eé]e|privative|en\s+colocation|meubl[eé]e\s+en\s+colocation)\b|"
    r"\bune\s+chambre\s+(?:priv[eé]e|privative)\b|"
    r"\bsalle\s+de\s+bain\s+partag[eé]|\bcolocation\b|\bcoloc\b|"
    r"\bhabitaci[oó]n\s+(?:privada|en\s+piso\s+compartido|doble\s+en|individual\s+en|suelta)\b|"
    r"\bstanza\s+(?:singola|doppia|privata)\b|\bposto\s+letto\b|\bcamera\s+in\s+condivisione\b|"
    r"\bwg[-\s]?zimmer\b|\bmitbewohner|\bwohngemeinschaft\b|"
    r"\bpok[oó]j\s+(?:w\s+mieszkaniu|dla|do\s+wynaj)|\bwynajm[a-ząćęłńóśźż]*\s+poko[ij]|\bna\s+pokoje\b|"
    r"\bquarto\s+(?:privado|em\s+apartamento|em\s+casa\s+partilhada)|"
    r"\bszoba\s+kiad[oó]\b|\bprivate\s+room\s+in\b"
    r")",
    re.I,
)

# Strict studio detector
_STUDIO_RX = re.compile(
    r"(?:"
    r"\bstudio\b|\bestudio\b|\bpeque[nñ]o\s+estudio\b|"
    r"\bmonolocale\b|\b1[-\s]?zimmer[-\s]?studio\b|\b1[-\s]?zimmer[-\s]?apartment\b|"
    r"\bgarconniere\b|\bkawalerka\b|\bbedsit\b|"
    r"\bloft\s+di[aá]fano\b|\bdisp_1_kk\b|\bdisp_garsoniera\b|"
    r"\b(?:apartamento|flat|piso)\s+t0\b|\bt0\b"
    r")",
    re.I,
)

_BIENICI_ZONE_IDS: Dict[str, str] = {
    "paris": "-7444",
    "lyon": "-120965",
    "toulouse": "-35738",
    "bordeaux": "-105270",
    "marseille": "-76469",
    "lille": "-58404",
    "montpellier": "-28722",
}

_IMOVIRTUAL_SLUGS: Dict[str, str] = {
    "lisbon": "lisboa/lisboa",
    "porto": "porto/porto",
    "coimbra": "coimbra/coimbra",
}

_CASASAPO_SLUGS: Dict[str, str] = {
    "lisbon": "lisboa",
    "porto": "porto",
    "coimbra": "coimbra",
}

_IMOVIRTUAL_ROOM_WORDS: Dict[str, int] = {
    "ONE": 1,
    "TWO": 2,
    "THREE": 3,
    "FOUR": 4,
    "FIVE": 5,
    "SIX": 6,
    "SEVEN": 7,
    "EIGHT": 8,
    "NINE": 9,
    "TEN": 10,
}

_RIGHTMOVE_REGIONS: Dict[str, str] = {
    "london": "REGION^87490",
    "edinburgh": "REGION^475",
    "manchester": "REGION^904",
}

_IMMOWEB_SLUGS: Dict[str, str] = {
    "brussels": "brussels/district",
    "ghent": "ghent/9000",
    "leuven": "leuven/3000",
}

_BEZREALITKY_SLUGS: Dict[str, str] = {
    "prague": "praha",
    "brno": "brno",
}

_IMMOWELT_SLUGS: Dict[str, str] = {
    "berlin": "berlin",
    "munich": "muenchen",
    "cologne": "koeln",
    "hamburg": "hamburg",
    "frankfurt": "frankfurt-am-main",
    "heidelberg": "heidelberg",
    "leipzig": "leipzig",
    "stuttgart": "stuttgart",
}

_KLEINANZEIGEN_LOCS: Dict[str, str] = {
    "berlin": "berlin/c203l3331",
    "munich": "muenchen/c203l6411",
    "hamburg": "hamburg/c203l9409",
    "cologne": "koeln/c203l945",
    "frankfurt": "frankfurt-am-main/c203l4292",
    "leipzig": "leipzig/c203l4233",
    "stuttgart": "stuttgart/c203l9280",
    "heidelberg": "heidelberg/c203l9166",
    "dresden": "dresden/c203l3820",
    "dusseldorf": "duesseldorf/c203l2068",
    "nuremberg": "nuernberg/c203l6810",
    "hannover": "hannover/c203l3155",
    "bremen": "bremen/c203l1",
    "bonn": "bonn/c203l1048",
    "freiburg": "freiburg-im-breisgau/c203l9354",
    "aachen": "aachen/c203l1921",
    "munster": "muenster-westfalen/c203l929",
}

_DAFT_SLUGS: Dict[str, str] = {
    "dublin": "dublin-city",
    "cork": "cork-city",
    "galway": "galway-city",
    "limerick": "limerick-city",
}

_HABITACLIA_SLUGS: Dict[str, str] = {
    "madrid": "madrid",
    "barcelona": "barcelona",
    "valencia": "valencia",
    "sevilla": "sevilla",
    "granada": "granada",
    "malaga": "malaga",
    "bilbao": "bilbao",
    "salamanca": "salamanca",
    "zaragoza": "zaragoza",
}

_TECNOCASA_PATHS: Dict[str, str] = {
    "milan": "lombardia/milano/milano",
    "rome": "lazio/roma/roma",
    "bologna": "emilia-romagna/bologna/bologna",
    "florence": "toscana/firenze/firenze",
    "turin": "piemonte/torino/torino",
    "naples": "campania/napoli/napoli",
    "padua": "veneto/padova/padova",
    "venice": "veneto/venezia/venezia",
    "pisa": "toscana/pisa/pisa",
}

_WUNDERFLATS_SLUGS: Dict[str, str] = {
    "berlin": "berlin",
    "munich": "munich",
    "hamburg": "hamburg",
    "frankfurt": "frankfurt",
    "cologne": "cologne",
    "stuttgart": "stuttgart",
    "leipzig": "leipzig",
    "dresden": "dresden",
    "dusseldorf": "dusseldorf",
    "aachen": "aachen",
    "bonn": "bonn",
    "freiburg": "freiburg",
    "nuremberg": "nuremberg",
    "hannover": "hannover",
    "bremen": "bremen",
    "heidelberg": "heidelberg",
    "munster": "munster",
    "karlsruhe": "karlsruhe",
    "mannheim": "mannheim",
    "dortmund": "dortmund",
    "essen": "essen",
    "potsdam": "potsdam",
    "vienna": "vienna",
    "zurich": "zurich",
    "geneva": "geneva",
    "luxembourg": "luxembourg",
    "lisbon": "lisbon",
    "madrid": "madrid",
    "barcelona": "barcelona",
    "valencia": "valencia",
    "paris": "paris",
    "milan": "milan",
    "brussels": "brussels",
}

# Built-in neighborhood centroids for accurate pin placement when portals omit GPS
_CITY_DISTRICT_COORDS: Dict[str, Dict[str, Tuple[float, float]]] = {
    "berlin": {
        "mitte": (52.5200, 13.4050), "kreuzberg": (52.4986, 13.4030), "friedrichshain": (52.5158, 13.4540),
        "prenzlauer berg": (52.5388, 13.4244), "neukoelln": (52.4812, 13.4353), "charlottenburg": (52.5162, 13.3041),
        "wilmersdorf": (52.4867, 13.3208), "schoeneberg": (52.4840, 13.3560), "tiergarten": (52.5145, 13.3501),
        "moabit": (52.5256, 13.3444), "wedding": (52.5484, 13.3596), "gesundbrunnen": (52.5495, 13.3886),
        "pankow": (52.5693, 13.4024), "weissensee": (52.5535, 13.4567), "lichtenberg": (52.5150, 13.5015),
        "friedrichsfelde": (52.5020, 13.5165), "karlshorst": (52.4820, 13.5260), "hohenschoenhausen": (52.5640, 13.5030),
        "marzahn": (52.5430, 13.5530), "hellersdorf": (52.5370, 13.6060), "kaulsdorf": (52.5085, 13.5880),
        "mahlsdorf": (52.5050, 13.6210), "biesdorf": (52.5090, 13.5560), "koepenick": (52.4450, 13.5750),
        "treptow": (52.4830, 13.4790), "adlershof": (52.4350, 13.5410), "steglitz": (52.4560, 13.3210),
        "zehlendorf": (52.4340, 13.2580), "tempelhof": (52.4670, 13.3850), "mariendorf": (52.4390, 13.3890),
        "spandau": (52.5360, 13.2000), "reinickendorf": (52.5730, 13.3440), "tegel": (52.5870, 13.2830),
        "lankwitz": (52.4360, 13.3480), "lichterfelde": (52.4350, 13.3100), "friedenau": (52.4730, 13.3280),
        "schmargendorf": (52.4770, 13.2900), "grunewald": (52.4840, 13.2570), "rummelsburg": (52.5000, 13.4860),
        "oberschoeneweide": (52.4620, 13.5240), "niederschoeneweide": (52.4540, 13.5160),
        "alt-treptow": (52.4920, 13.4580), "plaenterwald": (52.4780, 13.4770), "johannisthal": (52.4460, 13.5040),
        "rudow": (52.4190, 13.4950), "britz": (52.4470, 13.4380), "buckow": (52.4230, 13.4310),
        "staaken": (52.5410, 13.1360), "falkenhagener feld": (52.5510, 13.1640), "haselhorst": (52.5480, 13.2370),
        "siemensstadt": (52.5380, 13.2680), "buch": (52.6340, 13.4980), "karow": (52.6120, 13.4770),
        "franzoesisch buchholz": (52.5960, 13.4360), "niederschoenhausen": (52.5850, 13.4060),
    },
    "munich": {
        "schwabing": (48.1650, 11.5840), "maxvorstadt": (48.1490, 11.5680), "sendling": (48.1170, 11.5390),
        "haidhausen": (48.1310, 11.6000), "neuhausen": (48.1550, 11.5350), "bogenhausen": (48.1520, 11.6220),
        "giesing": (48.1110, 11.5820), "pasing": (48.1490, 11.4610), "laim": (48.1380, 11.5000),
        "trudering": (48.1240, 11.6620), "moosach": (48.1800, 11.5110), "milbertshofen": (48.1880, 11.5650),
    },
    "hamburg": {
        "altona": (53.5530, 9.9350), "eimsbuettel": (53.5750, 9.9560), "barmbek": (53.5880, 10.0450),
        "wandsbek": (53.5730, 10.0720), "st. pauli": (53.5530, 9.9620), "winterhude": (53.5960, 10.0020),
        "ottensen": (53.5540, 9.9180), "eppendorf": (53.5930, 9.9850), "harburg": (53.4600, 9.9830),
    },
    "frankfurt": {
        "sachsenhausen": (50.1000, 8.6860), "nordend": (50.1250, 8.6890), "bornheim": (50.1280, 8.7110),
        "westend": (50.1190, 8.6630), "bockenheim": (50.1260, 8.6360), "ostend": (50.1130, 8.7120),
        "gallus": (50.1030, 8.6370), "niederrad": (50.0830, 8.6410),
    },
    "cologne": {
        "ehrenfeld": (50.9490, 6.9170), "lindenthal": (50.9270, 6.9150), "suelz": (50.9160, 6.9250),
        "deutz": (50.9360, 6.9760), "nippes": (50.9640, 6.9530), "muelheim": (50.9640, 7.0070),
        "kalk": (50.9380, 7.0060), "bayenthal": (50.9090, 6.9680),
    },
    "madrid": {
        "salamanca": (40.4290, -3.6810), "chamberi": (40.4350, -3.7040), "malasana": (40.4260, -3.7050),
        "chueca": (40.4220, -3.6980), "lavapies": (40.4090, -3.7010), "retiro": (40.4150, -3.6830),
        "arguelles": (40.4300, -3.7190), "tetuan": (40.4600, -3.6990), "chamartin": (40.4620, -3.6770),
        "carabanchel": (40.3910, -3.7320), "vallecas": (40.3820, -3.6510), "usera": (40.3840, -3.7060),
    },
    "barcelona": {
        "eixample": (41.3910, 2.1620), "gracia": (41.4030, 2.1560), "sants": (41.3750, 2.1330),
        "sarria": (41.3990, 2.1210), "poblenou": (41.4010, 2.2030), "ciutat vella": (41.3800, 2.1740),
        "raval": (41.3800, 2.1680), "les corts": (41.3850, 2.1300), "horta": (41.4300, 2.1600),
        "sant andreu": (41.4350, 2.1900), "clot": (41.4080, 2.1890), "born": (41.3850, 2.1830),
    },
    "paris": {
        "1er": (48.8606, 2.3376), "2e": (48.8687, 2.3413), "3e": (48.8637, 2.3615), "4e": (48.8543, 2.3574),
        "5e": (48.8448, 2.3500), "6e": (48.8495, 2.3324), "7e": (48.8566, 2.3150), "8e": (48.8744, 2.3106),
        "9e": (48.8768, 2.3377), "10e": (48.8761, 2.3607), "11e": (48.8594, 2.3788), "12e": (48.8396, 2.3958),
        "13e": (48.8295, 2.3620), "14e": (48.8300, 2.3264), "15e": (48.8412, 2.2994), "16e": (48.8637, 2.2769),
        "17e": (48.8873, 2.3075), "18e": (48.8925, 2.3444), "19e": (48.8869, 2.3845), "20e": (48.8640, 2.3987),
    },
    "milan": {
        "centro": (45.4642, 9.1900), "brera": (45.4720, 9.1880), "navigli": (45.4510, 9.1740),
        "isola": (45.4870, 9.1890), "porta venezia": (45.4740, 9.2050), "citta studi": (45.4770, 9.2310),
        "bicocca": (45.5150, 9.2110), "bovisa": (45.5050, 9.1590), "lambrate": (45.4840, 9.2370),
        "san siro": (45.4780, 9.1240), "porta romana": (45.4510, 9.2030), "corso buenos aires": (45.4780, 9.2100),
    },
    "rome": {
        "trastevere": (41.8890, 12.4690), "prati": (41.9080, 12.4560), "san giovanni": (41.8830, 12.5090),
        "testaccio": (41.8770, 12.4760), "monti": (41.8950, 12.4910), "eur": (41.8340, 12.4710),
        "tiburtina": (41.9090, 12.5310), "san lorenzo": (41.8990, 12.5170), "parioli": (41.9250, 12.4840),
    },
    "lisbon": {
        "alfama": (38.7117, -9.1297), "baixa": (38.7110, -9.1370), "chiado": (38.7107, -9.1422),
        "bairro alto": (38.7139, -9.1456), "arroios": (38.7290, -9.1350), "alvalade": (38.7530, -9.1430),
        "campo de ourique": (38.7170, -9.1640), "parque das nacoes": (38.7680, -9.0950), "belem": (38.6960, -9.2060),
    },
    "amsterdam": {
        "centrum": (52.3731, 4.8922), "jordaan": (52.3746, 4.8806), "de pijp": (52.3547, 4.8947),
        "oud-west": (52.3654, 4.8689), "oud-zuid": (52.3507, 4.8669), "oost": (52.3578, 4.9265),
        "noord": (52.3910, 4.9110), "west": (52.3765, 4.8520), "zuidoost": (52.3130, 4.9610),
        "ijburg": (52.3550, 4.9960), "amstelveen": (52.3090, 4.8620), "bos en lommer": (52.3790, 4.8470),
    },
    "prague": {
        "vinohrady": (50.0750, 14.4500), "zizkov": (50.0850, 14.4570), "smichov": (50.0710, 14.4030),
        "karlin": (50.0920, 14.4510), "holesovice": (50.1020, 14.4470), "dejvice": (50.1010, 14.3920),
        "stodulky": (50.0470, 14.3070), "prosek": (50.1190, 14.4990), "chodov": (50.0310, 14.4910),
    },
    "vienna": {
        "innere stadt": (48.2085, 16.3731), "leopoldstadt": (48.2170, 16.4040), "landstrasse": (48.1980, 16.3970),
        "wieden": (48.1920, 16.3690), "neubau": (48.2020, 16.3480), "josefstadt": (48.2110, 16.3470),
        "favoriten": (48.1740, 16.3740), "ottakring": (48.2130, 16.3100), "donaustadt": (48.2340, 16.4630),
    },
    "london": {
        "camden": (51.5390, -0.1426), "shoreditch": (51.5245, -0.0780), "hackney": (51.5450, -0.0553),
        "islington": (51.5362, -0.1030), "kensington": (51.4991, -0.1938), "hammersmith": (51.4927, -0.2236),
        "greenwich": (51.4826, 0.0077), "stratford": (51.5416, -0.0033), "canary wharf": (51.5054, -0.0235),
        "brixton": (51.4613, -0.1156), "clapham": (51.4618, -0.1384), "paddington": (51.5154, -0.1755),
    },
}


def _norm_geo_token(s: str) -> str:
    txt = str(s or "").lower()
    for src, dst in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss"), ("á", "a"), ("à", "a"), ("é", "e"), ("è", "e"), ("í", "i"), ("ó", "o"), ("ú", "u"), ("ñ", "n"), ("ç", "c"), ("ů", "u"), ("ž", "z"), ("š", "s"), ("č", "c"), ("ř", "r")):
        txt = txt.replace(src, dst)
    return re.sub(r"\s+", " ", txt).strip()


def _resolve_district_coords(
    city_id: str,
    district: str,
    address: str,
    fallback_lat: float,
    fallback_lng: float,
    seed_str: str,
) -> Tuple[float, float]:
    """Place pins in their real neighborhood centroid when portals omit exact GPS."""
    cid = (city_id or "").lower().strip()
    dmap = _CITY_DISTRICT_COORDS.get(cid)
    if dmap:
        hay = f"{_norm_geo_token(district)} {_norm_geo_token(address)}"
        for key, (dlat, dlng) in dmap.items():
            if key in hay:
                return _jitter_coords(dlat, dlng, seed_str)
    # No district matched: spread across realistic ~0.7–3.5km city radius instead of piling on one pixel
    import math
    h = 2166136261
    for ch in str(seed_str or ""):
        h = ((h ^ ord(ch)) * 16777619) & 0xFFFFFFFF
    angle = (h % 360) * 0.017453292519943295
    dist = 0.006 + ((h >> 8) % 100) * 0.00026
    return round(float(fallback_lat) + math.sin(angle) * dist, 6), round(float(fallback_lng) + math.cos(angle) * dist * 1.4, 6)


# ---------------------------------------------------------------------------
# Internal Parsing, Classification & Sanity Helpers
# ---------------------------------------------------------------------------
def _extract_next_data(page_html: str) -> Optional[Dict[str, Any]]:
    m = _NEXT_DATA_RX.search(page_html or "")
    if not m:
        return None
    try:
        obj = json.loads(m.group(1))
        return obj if isinstance(obj, dict) else None
    except Exception:
        return None


def _parse_eu_price(raw: str) -> float:
    """Parse European formatted numbers like '1.825 €', '1 250,50 €', '€1,500', '249 000 Ft'."""
    s = html_lib.unescape(str(raw or "")).replace("\xa0", " ").strip()
    m = re.search(r"\d[\d\s.,]*", s)
    if not m:
        return 0.0
    num = re.sub(r"\s+", "", m.group(0))
    if not num:
        return 0.0
    if "." in num and "," in num:
        if num.rfind(",") > num.rfind("."):
            num = num.replace(".", "").replace(",", ".")
        else:
            num = num.replace(",", "")
    elif "." in num:
        parts = num.split(".")
        if len(parts[-1]) == 3:
            num = "".join(parts)
    elif "," in num:
        parts = num.split(",")
        if len(parts[-1]) == 3:
            num = "".join(parts)
        else:
            num = num.replace(",", ".")
    try:
        return float(num)
    except Exception:
        return 0.0


def _price_bucket(max_eur: float) -> int:
    m = float(max_eur or 0.0)
    if m <= 0:
        return 0
    return int(((m + 249) // 250) * 250)


def _de_date_to_iso(text: str) -> str:
    """Extract German date 'frei ab 01.03.2027' -> ISO YYYY-MM-DD."""
    m = re.search(r"\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b", str(text or ""))
    if m:
        dd, mm, yyyy = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 1 <= mm <= 12 and 1 <= dd <= 31:
            return f"{yyyy:04d}-{mm:02d}-{dd:02d}"
    return _normalize_iso_date(text)


def _classify_national_pt(
    title: str,
    desc: str = "",
    *,
    rooms: int = 0,
    area_m2: int = 0,
    bedrooms: Optional[int] = None,
    raw_type: str = "",
) -> str:
    """Strictly classify a listing into 'privateRoom', 'studio', or 'entire'."""
    t_str = str(title or "")
    t_low = t_str.lower()
    combined = f"{t_str} {str(desc or '')[:500]} {str(raw_type or '')}"
    c_low = combined.lower()

    if _SHARED_ROOM_RX.search(combined):
        return "privateRoom"
    if "coliving" in c_low and ("shared" in c_low or "partag" in c_low or "room" in t_low or "chambre" in t_low):
        return "privateRoom"

    if _STUDIO_RX.search(t_str) or _STUDIO_RX.search(str(raw_type or "")):
        return "studio"
    if bedrooms is not None and bedrooms == 0:
        return "studio"
    if re.search(r"\b(?:studio|estudio|monolocale|kawalerka|garconniere)\b", str(desc or "")[:120], re.I) and rooms <= 1:
        return "studio"
    if re.search(r"\b(?:loft|estudio|studio)\b", t_low) and rooms <= 1:
        return "studio"
    if rooms == 1 and 0 < area_m2 <= 36 and not re.search(r"\b(?:hab|dorm|chambre|camera|bed|szoba|bedroom)\b", t_low):
        return "studio"
    return "entire"


def _is_physically_sane(rooms: int, area_m2: int, pt: str) -> bool:
    """Reject physically impossible layouts like '20 m² · 5 rooms' or '40 rooms'."""
    if pt == "privateRoom":
        return True
    if rooms > 12:
        return False
    if rooms >= 2 and area_m2 > 0 and area_m2 < rooms * 12:
        return False
    return True


def _filter_national_pool(
    pool: List[Dict[str, Any]],
    max_eur: float,
    min_rooms: int,
    max_items: int,
    id_start: int,
    property_type: str = "entire",
    check_in: str = "",
    flex_days: int = 0,
) -> List[Dict[str, Any]]:
    """Strict V10 filter: separates entire vs studio vs privateRoom/residence and checks sanity."""
    out: List[Dict[str, Any]] = []
    max_eur_f = float(max_eur) if max_eur and max_eur > 0 else 0.0
    pt_req = _normalize_property_type(property_type)
    rm_req = max(1, int(min_rooms or 1)) if pt_req == "entire" else 1

    for f in pool:
        if not isinstance(f, dict):
            continue
        item_pt = _normalize_property_type(str(f.get("property_type") or "entire"))
        if pt_req == "residence":
            if item_pt not in ("residence", "privateRoom", "studio"):
                continue
        elif pt_req != "all" and item_pt != pt_req:
            continue
        rooms = max(1, _parse_int_safe(f.get("rooms"), 1))
        area_m2 = _parse_int_safe(f.get("area_m2"), 0)
        if not _is_physically_sane(rooms, area_m2, item_pt):
            continue
        if rooms < rm_req:
            continue
        if not _is_available_for_dates(str(f.get("available_from") or ""), check_in, flex_days):
            continue
        tot_eur = _parse_float_safe(f.get("total_eur"), 0.0)
        if tot_eur <= 0:
            tot_eur = _parse_float_safe(f.get("total_pln"), 0.0) * EUR_RATE
        if max_eur_f > 0 and tot_eur > max_eur_f * 1.15:
            continue
        item = dict(f)
        item["id"] = id_start + len(out)
        out.append(item)
        if len(out) >= max_items:
            break
    return out


def _local_flat(
    *,
    flat_id: int,
    city_id: str,
    provider: str,
    title: str,
    url: str,
    lat: float,
    lng: float,
    district: str,
    address: str,
    rooms: int,
    area_m2: int,
    rent_eur: float,
    bills_eur: float = 0.0,
    deposit_eur: float = 0.0,
    cc: str,
    photos: List[str],
    description: str,
    dishwasher: bool = False,
    washer: bool = False,
    furnished: bool = True,
    property_type: str = "entire",
    fee_label: str = "0,00 € (Portal local)",
    available_from: str = "",
) -> Optional[Dict[str, Any]]:
    rm_clean = max(1, int(rooms or 1))
    area_clean = int(round(area_m2)) if area_m2 and area_m2 > 0 else 0
    if not _is_physically_sane(rm_clean, area_clean, property_type):
        return None
    flat = _normalize_flat(
        flat_id=flat_id,
        city_id=city_id,
        provider=provider,
        title=title,
        url=url,
        lat=lat,
        lng=lng,
        district=district,
        address=address,
        rooms=rm_clean,
        area_m2=area_clean,
        rent_eur=round(rent_eur, 2),
        bills_eur=round(max(0.0, bills_eur), 2),
        deposit_eur=round(deposit_eur if deposit_eur > 0 else rent_eur, 2),
        cc=cc,
        photos=photos,
        description=description,
        dishwasher=dishwasher,
        washer=washer,
        furnished=furnished,
        property_type=property_type,
        fee_label=fee_label,
        available_from=available_from,
    )
    # Never blindly set has_salon just because rooms >= 4
    low_t = f"{title} {description}".lower()
    flat["has_salon"] = bool(
        property_type == "entire"
        and flat.get("area_m2", 0) >= 50
        and any(w in low_t for w in ("salón", "salon", "living room", "séjour", "soggiorno", "wohnzimmer", "pokój dzienny", "sala de estar"))
    )
    return flat


# ---------------------------------------------------------------------------
# 1. Habitaclia (Spain - ES)
# ---------------------------------------------------------------------------
def fetch_habitaclia_es(
    city_id: str,
    max_eur: float = 1800.0,
    min_rooms: int = 1,
    property_type: str = "entire",
    max_items: int = 30,
    id_start: int = 11000,
    check_in: str = "",
    flex_days: int = 0,
) -> List[Dict[str, Any]]:
    """Fetch public Habitaclia rental listings (ES, search pages 1-2, 0% platform fee)."""
    cid = (city_id or "").lower().strip()
    pt_norm = _normalize_property_type(property_type)
    info = get_city_info(cid)
    if not info or info["cc"] != "ES" or pt_norm == "privateRoom":
        return []

    rm_req = max(1, int(min_rooms or 1))
    pb = _price_bucket(max_eur)
    pool_key = f"habitaclia:v9:{cid}:{rm_req}:{pb}"
    cached = cache_get(pool_key)
    if isinstance(cached, list) and cached:
        return _filter_national_pool(
            cached, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )

    if is_circuit_open("https://www.habitaclia.com/"):
        return []

    slug = _HABITACLIA_SLUGS.get(cid) or re.sub(r"[^a-z0-9]+", "_", info["name"].lower()).strip("_")
    qs_parts = []
    if max_eur and max_eur > 0:
        qs_parts.append(f"pmax={int(max_eur)}")
    if rm_req >= 2:
        qs_parts.append(f"h={rm_req}")
    qs = f"?{'&'.join(qs_parts)}" if qs_parts else ""
    page_urls = [
        f"https://www.habitaclia.com/alquiler-{slug}.htm{qs}",
        f"https://www.habitaclia.com/alquiler-{slug}-2.htm{qs}",
    ]

    pool: List[Dict[str, Any]] = []
    seen_urls = set()

    for p_url in page_urls:
        status, _, html_txt = polite_fetch_text(
            p_url, timeout=10, headers={"Accept-Language": "es-ES,es;q=0.9"}
        )
        if status != 200 or not html_txt:
            break

        ld_by_url: Dict[str, Dict[str, Any]] = {}
        for ld_raw in _LD_JSON_RX.findall(html_txt):
            try:
                ld = json.loads(ld_raw)
            except Exception:
                continue
            nodes = ld if isinstance(ld, list) else (
                ld.get("itemListElement") if isinstance(ld, dict) and isinstance(ld.get("itemListElement"), list) else [ld]
            )
            for node in nodes:
                if not isinstance(node, dict):
                    continue
                item = node.get("item") if isinstance(node.get("item"), dict) else node
                u = str(item.get("url") or "").strip()
                if u:
                    ld_by_url[u.split("?")[0].rstrip("/")] = item

        articles = list(re.finditer(r"<article\b[^>]*class=\"[^\"]*list-item[^\"]*\"[^>]*>", html_txt, re.I))
        for idx, am in enumerate(articles):
            end = articles[idx + 1].start() if idx + 1 < len(articles) else am.start() + 5000
            block = html_txt[am.start():min(end, am.start() + 6000)]

            href_m = re.search(r'data-href="([^"]+)"', block) or re.search(r'href="(https?://www\.habitaclia\.com/alquiler-[^"]+)"', block)
            if not href_m:
                continue
            raw_href = html_lib.unescape(href_m.group(1)).strip()
            full_url = f"https://www.habitaclia.com{raw_href}" if raw_href.startswith("/") else raw_href
            url_key = full_url.split("?")[0].rstrip("/")
            if url_key in seen_urls:
                continue

            price_m = re.search(r'itemprop="price"[^>]*>([^<]+)', block) or re.search(r'class="[^"]*font-2[^"]*"[^>]*>([^<]*€[^<]*)', block)
            rent_eur = _parse_eu_price(price_m.group(1)) if price_m else 0.0
            if rent_eur < 250:
                continue

            ld = ld_by_url.get(url_key, {})
            title_m = re.search(r'class="list-item-title"[^>]*>.*?<a[^>]*>(.*?)</a>', block, re.S)
            title = _strip_html(title_m.group(1) if title_m else str(ld.get("name") or ""))
            if not title:
                continue

            loc_m = re.search(r'class="list-item-location"[^>]*>(.*?)</', block, re.S)
            district = _strip_html(loc_m.group(1)) if loc_m else info["name"]
            desc_m = re.search(r'class="list-item-description"[^>]*>(.*?)</', block, re.S)
            desc = _strip_html(desc_m.group(1) if desc_m else str(ld.get("description") or title))

            feat_m = re.search(r'class="list-item-feature"[^>]*>(.*?)</p>', block, re.S)
            feat_txt = _strip_html(feat_m.group(1)) if feat_m else ""
            rm_m = re.search(r"(\d+)\s*(?:hab|dorm)", f"{feat_txt} {title}", re.I)
            ar_m = re.search(r"(\d{2,4})\s*m", feat_txt, re.I)
            rooms = int(rm_m.group(1)) if rm_m else _parse_int_safe(ld.get("numberOfRooms"), 0)
            if rooms <= 0:
                rooms = 1
            area_m2 = int(ar_m.group(1)) if ar_m else 0

            imgs: List[str] = []
            ld_img = ld.get("image")
            if isinstance(ld_img, str) and ld_img.startswith("http"):
                imgs.append(ld_img)
            elif isinstance(ld_img, list):
                imgs.extend(str(u) for u in ld_img if str(u).startswith("http"))
            for im_u in re.findall(r'https://images\.habimg\.com/[^\s"\'<>]+\.(?:jpg|jpeg|webp)', block, re.I):
                if im_u not in imgs:
                    imgs.append(im_u)
            if not imgs:
                continue

            geo = ld.get("geo") if isinstance(ld.get("geo"), dict) else {}
            lat = _parse_float_safe(geo.get("latitude"), 0.0)
            lng = _parse_float_safe(geo.get("longitude"), 0.0)
            if not lat or not lng:
                lat, lng = _jitter_coords(info["lat"], info["lng"], url_key)

            pt = _classify_national_pt(title, desc, rooms=rooms, area_m2=area_m2)
            flat = _local_flat(
                flat_id=id_start + len(pool),
                city_id=cid,
                provider="Habitaclia",
                title=title,
                url=full_url,
                lat=lat,
                lng=lng,
                district=district,
                address=district,
                rooms=rooms,
                area_m2=area_m2,
                rent_eur=rent_eur,
                cc="ES",
                photos=imgs[:10],
                description=desc,
                dishwasher="lavavajillas" in desc.lower(),
                washer="lavadora" in desc.lower(),
                furnished=True,
                property_type=pt,
            )
            if flat:
                seen_urls.add(url_key)
                pool.append(flat)

        if len(pool) >= max_items:
            break

    if pool:
        cache_set(pool_key, pool)
        return _filter_national_pool(
            pool, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )
    return []


# ---------------------------------------------------------------------------
# 2. Bien'ici (France - FR) — Native JSON REST API
# ---------------------------------------------------------------------------
def _resolve_bienici_zone_id(city_id: str, city_name: str) -> Optional[str]:
    if city_id in _BIENICI_ZONE_IDS:
        return _BIENICI_ZONE_IDS[city_id]
    ck = f"bienici:zone:{city_id}"
    cached = cache_get(ck, ttl=86400)
    if isinstance(cached, str) and cached:
        return cached
    data = polite_fetch_json(
        f"https://res.bienici.com/suggest.json?q={urllib.parse.quote(city_name)}",
        timeout=8,
        headers={"Accept-Language": "fr-FR,fr;q=0.9"},
    )
    if isinstance(data, list) and data and isinstance(data[0], dict):
        zids = data[0].get("zoneIds") or []
        if zids and isinstance(zids[0], str):
            cache_set(ck, zids[0], ttl=86400)
            return zids[0]
    return None


def fetch_bienici_fr(
    city_id: str,
    max_eur: float = 1800.0,
    min_rooms: int = 1,
    property_type: str = "entire",
    max_items: int = 80,
    id_start: int = 11500,
    check_in: str = "",
    flex_days: int = 0,
) -> List[Dict[str, Any]]:
    """Fetch public Bien'ici rental flats via native JSON REST API (FR, up to 2 pages)."""
    cid = (city_id or "").lower().strip()
    pt_norm = _normalize_property_type(property_type)
    info = get_city_info(cid)
    if not info or info["cc"] != "FR" or pt_norm == "privateRoom":
        return []

    rm_req = max(1, int(min_rooms or 1))
    pb = _price_bucket(max_eur)
    pool_key = f"bienici:v10:{cid}:{rm_req}:{pb}"
    cached = cache_get(pool_key)
    if isinstance(cached, list) and cached:
        return _filter_national_pool(
            cached, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )

    if is_circuit_open("https://www.bienici.com/"):
        return []

    zone_id = _resolve_bienici_zone_id(cid, info["name"])
    ads: List[Dict[str, Any]] = []
    for pg in (1, 2):
        filters: Dict[str, Any] = {
            "size": 60,
            "from": (pg - 1) * 60,
            "filterType": "rent",
            "propertyType": ["flat"],
            "minRooms": rm_req,
            "newProperty": False,
            "page": pg,
            "sortBy": "relevance",
            "sortOrder": "desc",
            "onTheMarket": [True],
        }
        if max_eur and max_eur > 0:
            filters["maxPrice"] = int(round(max_eur * 1.15))
        if zone_id:
            filters["zoneIdsByTypes"] = {"zoneIds": [zone_id]}
        else:
            filters["northEast"] = {"lat": info["lat"] + 0.08, "lng": info["lng"] + 0.12}
            filters["southWest"] = {"lat": info["lat"] - 0.08, "lng": info["lng"] - 0.12}

        url = "https://www.bienici.com/realEstateAds.json?filters=" + urllib.parse.quote(json.dumps(filters, separators=(",", ":")))
        data = polite_fetch_json(url, timeout=12, headers={"Accept-Language": "fr-FR,fr;q=0.9"})
        if not isinstance(data, dict):
            break
        batch = data.get("realEstateAds") or []
        if not isinstance(batch, list) or not batch:
            break
        ads.extend(batch)
        if len(batch) < 45:
            break
    if not ads:
        return []

    pool: List[Dict[str, Any]] = []
    for ad in ads:
        if not isinstance(ad, dict):
            continue
        ad_id = str(ad.get("id") or "").strip()
        if not ad_id:
            continue
        total_price = _parse_float_safe(ad.get("price"), 0.0)
        if total_price < 200:
            continue
        charges = _parse_float_safe(ad.get("charges"), 0.0)
        rent_no_ch = _parse_float_safe(ad.get("rentWithoutCharges"), 0.0)
        if rent_no_ch > 0 and charges >= 0:
            rent_eur = rent_no_ch
            bills_eur = charges
        elif 0 < charges < total_price:
            rent_eur = total_price - charges
            bills_eur = charges
        else:
            rent_eur = total_price
            bills_eur = 0.0

        photos: List[str] = []
        for p in (ad.get("photos") or []):
            if isinstance(p, dict):
                pu = str(p.get("url") or p.get("url_photo") or "").strip()
                if pu.startswith("http"):
                    photos.append(pu)
        if not photos:
            continue

        rooms = _parse_int_safe(ad.get("roomsQuantity"), _parse_int_safe(ad.get("bedroomsQuantity"), 0))
        if rooms <= 0:
            rooms = 1
        area_m2 = _parse_int_safe(ad.get("surfaceArea"), 0)

        blur_pos = ((ad.get("blurInfo") or {}).get("position")) or {}
        lat = _parse_float_safe(blur_pos.get("lat"), 0.0)
        lng = _parse_float_safe(blur_pos.get("lon") or blur_pos.get("lng"), 0.0)
        if not lat or not lng:
            lat, lng = _jitter_coords(info["lat"], info["lng"], ad_id)

        dist_obj = ad.get("district") or {}
        district = str((dist_obj.get("libelle") or dist_obj.get("name")) if isinstance(dist_obj, dict) else "").strip() or str(ad.get("city") or info["name"])
        city_lbl = str(ad.get("city") or info["name"]).strip()
        postal = str(ad.get("postalCode") or "").strip()
        address = ", ".join(x for x in (district, city_lbl, postal) if x and x != city_lbl) or city_lbl

        desc = _strip_html(str(ad.get("description") or ""))
        title = _strip_html(str(ad.get("title") or f"Appartement {rooms} pièce(s) · {district}"))
        desc_low = f"{title} {desc}".lower()
        bedrooms = ad.get("bedroomsQuantity")
        bd_int = _parse_int_safe(bedrooms, 1) if bedrooms is not None else None

        # Strict French coliving / shared-room guard (never entire)
        pt = _classify_national_pt(title, desc, bedrooms=bd_int, rooms=rooms, area_m2=area_m2)
        if pt == "entire" and (
            "lit double" in desc_low and any(w in desc_low for w in ("partag", "chambre", "coloc"))
            or ("chambre" in title.lower() and any(w in desc_low for w in ("partag", "privative", "coloc", "étage :")))
        ):
            pt = "privateRoom"

        deposit = _parse_float_safe(ad.get("deposit"), rent_eur)
        flat = _local_flat(
            flat_id=id_start + len(pool),
            city_id=cid,
            provider="Bien'ici",
            title=title,
            url=f"https://www.bienici.com/annonce/{urllib.parse.quote(ad_id)}",
            lat=lat,
            lng=lng,
            district=district,
            address=address,
            rooms=rooms,
            area_m2=area_m2,
            rent_eur=rent_eur,
            bills_eur=bills_eur,
            deposit_eur=deposit,
            cc="FR",
            photos=photos[:12],
            description=desc[:700] or title,
            dishwasher="lave-vaisselle" in desc_low or "lave vaisselle" in desc_low,
            washer="lave-linge" in desc_low or "lave linge" in desc_low or "machine à laver" in desc_low,
            furnished=("meubl" in desc_low and "non meubl" not in desc_low),
            property_type=pt,
        )
        if flat:
            pool.append(flat)

    if pool:
        cache_set(pool_key, pool)
        return _filter_national_pool(
            pool, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )
    return []


# ---------------------------------------------------------------------------
# 3. Imovirtual (Portugal - PT) — __NEXT_DATA__ (OlxGroup schema)
# ---------------------------------------------------------------------------
def _imovirtual_rooms_param(min_rooms: int) -> Optional[str]:
    rm = max(1, int(min_rooms or 1))
    if rm <= 1:
        return None
    words = ["ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX"]
    chosen = words[min(rm - 1, len(words) - 1):]
    return "[" + ",".join(chosen) + "]"


def fetch_imovirtual_pt(
    city_id: str,
    max_eur: float = 1800.0,
    min_rooms: int = 1,
    property_type: str = "entire",
    max_items: int = 60,
    id_start: int = 12000,
    check_in: str = "",
    flex_days: int = 0,
) -> List[Dict[str, Any]]:
    """Fetch public Imovirtual rental apartments via __NEXT_DATA__ (PT, pages 1-2)."""
    cid = (city_id or "").lower().strip()
    pt_norm = _normalize_property_type(property_type)
    info = get_city_info(cid)
    if not info or info["cc"] != "PT" or pt_norm == "privateRoom":
        return []

    rm_req = max(1, int(min_rooms or 1))
    pb = _price_bucket(max_eur)
    pool_key = f"imovirtual:v10:{cid}:{rm_req}:{pb}"
    cached = cache_get(pool_key)
    if isinstance(cached, list) and cached:
        return _filter_national_pool(
            cached, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )

    if is_circuit_open("https://www.imovirtual.com/"):
        return []

    loc_slug = _IMOVIRTUAL_SLUGS.get(cid)
    if not loc_slug:
        s = re.sub(r"[^a-z0-9]+", "-", info["name"].lower()).strip("-")
        loc_slug = f"{s}/{s}"

    items: List[Dict[str, Any]] = []
    for pg in (1, 2):
        params: Dict[str, Any] = {}
        if max_eur and max_eur > 0:
            params["priceMax"] = int(round(max_eur * 1.15))
        rn = _imovirtual_rooms_param(rm_req)
        if rn:
            params["roomsNumber"] = rn
        if pg > 1:
            params["page"] = pg
        qs = f"?{urllib.parse.urlencode(params)}" if params else ""
        url = f"https://www.imovirtual.com/pt/resultados/arrendar/apartamento/{loc_slug}{qs}"

        status, _, html_txt = polite_fetch_text(
            url, timeout=12, headers={"Accept-Language": "pt-PT,pt;q=0.9"}
        )
        if status != 200 or not html_txt:
            break
        nd = _extract_next_data(html_txt)
        batch = (
            (((nd or {}).get("props") or {}).get("pageProps") or {})
            .get("data", {})
            .get("searchAds", {})
            .get("items")
        )
        if not isinstance(batch, list) or not batch:
            break
        items.extend(batch)
        if len(batch) < 20:
            break
    if not items:
        return []

    pool: List[Dict[str, Any]] = []
    for it in items:
        if not isinstance(it, dict):
            continue
        ad_id = str(it.get("id") or "")
        tp = it.get("totalPrice") or {}
        rent_eur = _parse_float_safe(tp.get("value"), 0.0) if isinstance(tp, dict) else 0.0
        if rent_eur < 200:
            continue
        rp = it.get("rentPrice") or {}
        bills_eur = _parse_float_safe(rp.get("value"), 0.0) if isinstance(rp, dict) else 0.0

        imgs: List[str] = []
        for im in (it.get("images") or []):
            if isinstance(im, dict):
                iu = str(im.get("large") or im.get("medium") or im.get("url") or "").strip()
                if iu.startswith("http"):
                    imgs.append(iu)
        if not imgs:
            continue

        title = _strip_html(str(it.get("title") or f"Apartamento em {info['name']}"))
        desc = _strip_html(str(it.get("shortDescription") or title))

        rm_raw = str(it.get("roomsNumber") or "").upper()
        rooms = _IMOVIRTUAL_ROOM_WORDS.get(rm_raw, _parse_int_safe(rm_raw, 0))
        if rooms <= 0:
            tm = re.search(r"\bT(\d)\b", title, re.I)
            rooms = (int(tm.group(1)) + 1) if tm else 1

        area_m2 = _parse_int_safe(it.get("areaInSquareMeters"), 0)

        loc = it.get("location") or {}
        rev_locs = ((loc.get("reverseGeocoding") or {}).get("locations")) or []
        district = info["name"]
        for rl in reversed(rev_locs):
            if isinstance(rl, dict) and rl.get("name"):
                district = str(rl["name"])
                break
        street_obj = ((loc.get("address") or {}).get("street")) or {}
        street = str(street_obj.get("name") or "").strip() if isinstance(street_obj, dict) else ""
        address = ", ".join(x for x in (street, district, info["name"]) if x)

        lat, lng = _resolve_district_coords(cid, district, address, info["lat"], info["lng"], ad_id or title)
        slug = str(it.get("slug") or "").strip()
        full_url = f"https://www.imovirtual.com/pt/anuncio/{slug}" if slug else f"https://www.imovirtual.com/pt/anuncio/{ad_id}"

        pt = _classify_national_pt(title, desc, rooms=rooms, area_m2=area_m2)

        flat = _local_flat(
            flat_id=id_start + len(pool),
            city_id=cid,
            provider="Imovirtual",
            title=title,
            url=full_url,
            lat=lat,
            lng=lng,
            district=district,
            address=address,
            rooms=rooms,
            area_m2=area_m2,
            rent_eur=rent_eur,
            bills_eur=bills_eur,
            cc="PT",
            photos=imgs[:12],
            description=desc[:700] or title,
            dishwasher="máquina de lavar loiça" in desc.lower() or "dishwasher" in desc.lower(),
            washer="máquina de lavar roupa" in desc.lower() or "washing" in desc.lower(),
            furnished=("mobilado" in desc.lower() or "furnished" in desc.lower()),
            property_type=pt,
        )
        if flat:
            pool.append(flat)

    if pool:
        cache_set(pool_key, pool)
        return _filter_national_pool(
            pool, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )
    return []


# ---------------------------------------------------------------------------
# 4. Willhaben (Austria - AT) — __NEXT_DATA__
# ---------------------------------------------------------------------------
def _willhaben_rooms_buckets(min_rooms: int) -> List[str]:
    rm = max(1, int(min_rooms or 1))
    if rm <= 1:
        return []
    return [f"{n}X{n}" for n in range(rm, 6)] + ["6X9"]


def fetch_willhaben_at(
    city_id: str,
    max_eur: float = 1800.0,
    min_rooms: int = 1,
    property_type: str = "entire",
    max_items: int = 60,
    id_start: int = 12500,
    check_in: str = "",
    flex_days: int = 0,
) -> List[Dict[str, Any]]:
    """Fetch public Willhaben rental apartments via __NEXT_DATA__ (AT, 1 request)."""
    cid = (city_id or "").lower().strip()
    pt_norm = _normalize_property_type(property_type)
    info = get_city_info(cid)
    if not info or info["cc"] != "AT" or pt_norm == "privateRoom":
        return []

    rm_req = max(1, int(min_rooms or 1))
    pb = _price_bucket(max_eur)
    pool_key = f"willhaben:v9:{cid}:{rm_req}:{pb}"
    cached = cache_get(pool_key)
    if isinstance(cached, list) and cached:
        return _filter_national_pool(
            cached, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )

    if is_circuit_open("https://www.willhaben.at/"):
        return []

    q_pairs: List[Tuple[str, str]] = [("rows", str(max(60, min(80, int(max_items)))))]
    if max_eur and max_eur > 0:
        q_pairs.append(("PRICE_TO", str(int(round(max_eur * 1.15)))))
    for b in _willhaben_rooms_buckets(rm_req):
        q_pairs.append(("NO_OF_ROOMS_BUCKET", b))

    if cid == "vienna":
        base = "https://www.willhaben.at/iad/immobilien/mietwohnungen/wien"
    else:
        q_pairs.append(("keyword", info["name"]))
        base = "https://www.willhaben.at/iad/immobilien/mietwohnungen/mietwohnung-angebote"
    url = f"{base}?{urllib.parse.urlencode(q_pairs)}"

    status, _, html_txt = polite_fetch_text(
        url, timeout=12, headers={"Accept-Language": "de-AT,de;q=0.9"}
    )
    if status != 200 or not html_txt:
        return []

    nd = _extract_next_data(html_txt)
    summaries = (
        (((nd or {}).get("props") or {}).get("pageProps") or {})
        .get("searchResult", {})
        .get("advertSummaryList", {})
        .get("advertSummary")
    )
    if not isinstance(summaries, list):
        return []

    pool: List[Dict[str, Any]] = []
    for ad in summaries:
        if not isinstance(ad, dict):
            continue
        ad_id = str(ad.get("id") or "").strip()
        if not ad_id:
            continue
        attr_list = ((ad.get("attributes") or {}).get("attribute")) or []
        attrs: Dict[str, List[str]] = {}
        for a in attr_list:
            if isinstance(a, dict) and a.get("name"):
                attrs[str(a["name"])] = [str(v) for v in (a.get("values") or []) if v is not None]

        def _attr(k: str) -> str:
            vals = attrs.get(k) or []
            return vals[0].strip() if vals else ""

        rent_eur = _parse_float_safe(_attr("PRICE"), 0.0)
        if rent_eur < 200:
            continue

        imgs: List[str] = []
        img_objs = ((ad.get("advertImageList") or {}).get("advertImage")) or []
        for im in img_objs:
            if isinstance(im, dict):
                iu = str(im.get("mainImageUrl") or im.get("referenceImageUrl") or "").strip()
                if iu.startswith("http") and iu not in imgs:
                    imgs.append(iu)
        if not imgs:
            for part in _attr("ALL_IMAGE_URLS").split(";"):
                part = part.strip()
                if part and not part.startswith("http"):
                    part = f"https://cache.willhaben.at/mmo/{part}"
                if part.startswith("http") and part not in imgs:
                    imgs.append(part)
        if not imgs:
            continue

        rooms_f = _parse_float_safe(_attr("NUMBER_OF_ROOMS"), 0.0)
        rooms = max(1, int(round(rooms_f))) if rooms_f > 0 else 1
        area_m2 = _parse_int_safe(_attr("ESTATE_SIZE/LIVING_AREA"), 0)

        lat, lng = 0.0, 0.0
        coords_raw = _attr("COORDINATES")
        if "," in coords_raw:
            parts = coords_raw.split(",", 1)
            lat = _parse_float_safe(parts[0], 0.0)
            lng = _parse_float_safe(parts[1], 0.0)
        if not lat or not lng:
            lat, lng = _jitter_coords(info["lat"], info["lng"], ad_id)

        title = _strip_html(_attr("HEADING") or str(ad.get("description") or f"Wohnung in {info['name']}"))
        district = _strip_html(_attr("DISTRICT") or _attr("LOCATION") or info["name"])
        address = _strip_html(_attr("ADDRESS") or district)
        seo = _attr("SEO_URL") or str(ad.get("seoUrl") or "").strip()
        full_url = f"https://www.willhaben.at/iad/{seo.lstrip('/')}" if seo and not seo.startswith("http") else (seo or f"https://www.willhaben.at/iad/object?adId={ad_id}")

        avail = _de_date_to_iso(title)
        pt = _classify_national_pt(title, district, rooms=rooms, area_m2=area_m2)

        flat = _local_flat(
            flat_id=id_start + len(pool),
            city_id=cid,
            provider="Willhaben",
            title=title,
            url=full_url,
            lat=lat,
            lng=lng,
            district=district,
            address=address,
            rooms=rooms,
            area_m2=area_m2,
            rent_eur=rent_eur,
            cc="AT",
            photos=imgs[:12],
            description=title,
            dishwasher="geschirrspüler" in title.lower(),
            washer="waschmaschine" in title.lower(),
            furnished=("möbliert" in title.lower() and "unmöbliert" not in title.lower()),
            property_type=pt,
            available_from=avail,
        )
        if flat:
            pool.append(flat)

    if pool:
        cache_set(pool_key, pool)
        return _filter_national_pool(
            pool, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )
    return []


# ---------------------------------------------------------------------------
# 5. Rightmove (United Kingdom - GB) — __NEXT_DATA__, GBP -> EUR
# ---------------------------------------------------------------------------
def fetch_rightmove_uk(
    city_id: str,
    max_eur: float = 2200.0,
    min_rooms: int = 1,
    property_type: str = "entire",
    max_items: int = 50,
    id_start: int = 13000,
    check_in: str = "",
    flex_days: int = 0,
) -> List[Dict[str, Any]]:
    """Fetch public Rightmove rental listings via __NEXT_DATA__ (GB, GBP -> EUR, pages 1-2)."""
    cid = (city_id or "").lower().strip()
    pt_norm = _normalize_property_type(property_type)
    info = get_city_info(cid)
    if not info or info["cc"] != "GB" or pt_norm == "privateRoom":
        return []

    region_id = _RIGHTMOVE_REGIONS.get(cid)
    if not region_id:
        return []

    rm_req = max(1, int(min_rooms or 1))
    pb = _price_bucket(max_eur)
    pool_key = f"rightmove:v10:{cid}:{rm_req}:{pb}"
    cached = cache_get(pool_key)
    if isinstance(cached, list) and cached:
        return _filter_national_pool(
            cached, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )

    if is_circuit_open("https://www.rightmove.co.uk/"):
        return []

    props: List[Dict[str, Any]] = []
    for idx_off in (0, 24):
        params: Dict[str, Any] = {
            "locationIdentifier": region_id,
            "minBedrooms": rm_req if pt_norm != "studio" else 0,
            "propertyTypes": "flat",
            "includeLetAgreed": "false",
        }
        if max_eur and max_eur > 0:
            params["maxPrice"] = int(round((max_eur * 1.15) / GBP_TO_EUR))
        if idx_off > 0:
            params["index"] = idx_off

        url = f"https://www.rightmove.co.uk/property-to-rent/find.html?{urllib.parse.urlencode(params)}"
        status, _, html_txt = polite_fetch_text(
            url, timeout=12, headers={"Accept-Language": "en-GB,en;q=0.9"}
        )
        if status != 200 or not html_txt:
            break
        nd = _extract_next_data(html_txt)
        batch = (
            (((nd or {}).get("props") or {}).get("pageProps") or {})
            .get("searchResults", {})
            .get("properties")
        )
        if not isinstance(batch, list) or not batch:
            break
        props.extend(batch)
        if len(batch) < 20:
            break
    if not props:
        return []

    pool: List[Dict[str, Any]] = []
    for p in props:
        if not isinstance(p, dict):
            continue
        p_id = str(p.get("id") or "")
        price_obj = p.get("price") or {}
        amt = _parse_float_safe(price_obj.get("amount"), 0.0) if isinstance(price_obj, dict) else 0.0
        freq = str(price_obj.get("frequency") or "monthly").lower() if isinstance(price_obj, dict) else "monthly"
        if amt <= 0:
            continue
        monthly_gbp = amt * (52.0 / 12.0) if freq == "weekly" else amt
        rent_eur = round(monthly_gbp * GBP_TO_EUR, 2)
        if rent_eur < 300:
            continue

        imgs_obj = p.get("propertyImages") or {}
        imgs_raw = imgs_obj.get("images") if isinstance(imgs_obj, dict) else (p.get("images") or [])
        photos: List[str] = []
        for im in (imgs_raw or []):
            if isinstance(im, dict):
                su = str(im.get("srcUrl") or "").strip()
                if su.startswith("http"):
                    photos.append(su)
        if not photos:
            main_src = str(imgs_obj.get("mainImageSrc") or "").strip() if isinstance(imgs_obj, dict) else ""
            if main_src.startswith("http"):
                photos.append(main_src)
        if not photos:
            continue

        bedrooms_raw = p.get("bedrooms")
        if bedrooms_raw is None:
            continue
        bedrooms = _parse_int_safe(bedrooms_raw, 0)
        sub_type = str(p.get("propertySubType") or "Flat")
        summary = _strip_html(str(p.get("summary") or ""))
        display_addr = _strip_html(str(p.get("displayAddress") or info["name"]))
        rooms = max(1, bedrooms)
        title = f"{bedrooms}-bed {sub_type} · {display_addr}" if bedrooms > 0 else f"Studio {sub_type} · {display_addr}"

        disp_size = str(p.get("displaySize") or "")
        size_num = _parse_eu_price(disp_size) if disp_size else 0.0
        if size_num > 0 and re.search(r"sq\.?\s*f(?:t|eet)", disp_size, re.I):
            area_m2 = int(round(size_num * 0.0929))
        else:
            area_m2 = int(round(size_num))
        if area_m2 < 16 or area_m2 > 600:
            area_m2 = 0

        pt = _classify_national_pt(title, summary, bedrooms=bedrooms, rooms=rooms, area_m2=area_m2, raw_type=sub_type)
        if pt == "privateRoom":
            continue

        loc = p.get("location") or {}
        lat = _parse_float_safe(loc.get("latitude"), 0.0)
        lng = _parse_float_safe(loc.get("longitude"), 0.0)
        if not lat or not lng:
            lat, lng = _jitter_coords(info["lat"], info["lng"], p_id)

        rel_url = str(p.get("propertyUrl") or f"/properties/{p_id}#/?channel=RES_LET").split("#")[0]
        full_url = f"https://www.rightmove.co.uk{rel_url}" if rel_url.startswith("/") else rel_url

        district = display_addr.split(",")[0].strip() if "," in display_addr else display_addr
        low_s = summary.lower()
        flat = _local_flat(
            flat_id=id_start + len(pool),
            city_id=cid,
            provider="Rightmove",
            title=title,
            url=full_url,
            lat=lat,
            lng=lng,
            district=district,
            address=display_addr,
            rooms=rooms,
            area_m2=area_m2,
            rent_eur=rent_eur,
            cc="GB",
            photos=photos[:12],
            description=summary[:700] or title,
            dishwasher="dishwasher" in low_s,
            washer="washing machine" in low_s or "washer" in low_s,
            furnished=("furnished" in low_s and "unfurnished" not in low_s),
            property_type=pt,
            fee_label="0,00 € (Portal local · GBP→EUR)",
        )
        if flat:
            pool.append(flat)

    if pool:
        cache_set(pool_key, pool)
        return _filter_national_pool(
            pool, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )
    return []


# ---------------------------------------------------------------------------
# 6. Immoweb (Belgium - BE) — :results='[...]' embedded JSON
# ---------------------------------------------------------------------------
def fetch_immoweb_be(
    city_id: str,
    max_eur: float = 1800.0,
    min_rooms: int = 1,
    property_type: str = "entire",
    max_items: int = 60,
    id_start: int = 13500,
    check_in: str = "",
    flex_days: int = 0,
) -> List[Dict[str, Any]]:
    """Fetch public Immoweb rental apartments via embedded :results JSON (BE, pages 1-2)."""
    cid = (city_id or "").lower().strip()
    pt_norm = _normalize_property_type(property_type)
    info = get_city_info(cid)
    if not info or info["cc"] != "BE" or pt_norm == "privateRoom":
        return []

    rm_req = max(1, int(min_rooms or 1))
    pb = _price_bucket(max_eur)
    pool_key = f"immoweb:v10:{cid}:{rm_req}:{pb}"
    cached = cache_get(pool_key)
    if isinstance(cached, list) and cached:
        return _filter_national_pool(
            cached, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )

    if is_circuit_open("https://www.immoweb.be/"):
        return []

    slug = _IMMOWEB_SLUGS.get(cid) or f"{re.sub(r'[^a-z0-9]+', '-', info['name'].lower()).strip('-')}/district"
    items: List[Dict[str, Any]] = []
    for pg in (1, 2):
        params: Dict[str, Any] = {"minBedroomCount": rm_req if pt_norm != "studio" else 0}
        if max_eur and max_eur > 0:
            params["maxPrice"] = int(round(max_eur * 1.15))
        if pg > 1:
            params["page"] = pg

        url = f"https://www.immoweb.be/en/search/apartment/for-rent/{slug}?{urllib.parse.urlencode(params)}"
        status, _, html_txt = polite_fetch_text(
            url, timeout=12, headers={"Accept-Language": "en-US,en;q=0.9"}
        )
        if status != 200 or not html_txt:
            break
        m = re.search(r":results='(\[.*?\])'", html_txt, re.S) or re.search(r':results="(\[.*?\])"', html_txt, re.S)
        if not m:
            break
        try:
            batch = json.loads(html_lib.unescape(m.group(1)))
        except Exception:
            break
        if not isinstance(batch, list) or not batch:
            break
        items.extend(batch)
        if len(batch) < 20:
            break
    if not items:
        return []

    pool: List[Dict[str, Any]] = []
    for it in items:
        if not isinstance(it, dict):
            continue
        ad_id = str(it.get("id") or "").strip()
        if not ad_id:
            continue

        tx = (it.get("transaction") or {}).get("rental") or {}
        price_obj = it.get("price") or {}
        rent_eur = _parse_float_safe(tx.get("monthlyRentalPrice") or price_obj.get("mainValue"), 0.0)
        bills_eur = _parse_float_safe(tx.get("monthlyRentalCosts") or price_obj.get("additionalValue"), 0.0)
        if rent_eur < 250:
            continue

        photos: List[str] = []
        for pc in (((it.get("media") or {}).get("pictures")) or []):
            if isinstance(pc, dict):
                pu = str(pc.get("largeUrl") or pc.get("mediumUrl") or pc.get("extralargeUrl") or "").strip()
                if pu.startswith("http"):
                    photos.append(pu)
        if not photos:
            continue

        prop = it.get("property") or {}
        loc = prop.get("location") or {}
        bedrooms = prop.get("bedroomCount")
        rc = prop.get("roomCount")
        rooms = _parse_int_safe(bedrooms if bedrooms is not None else rc, 0)
        if rooms <= 0:
            rooms = 1
        area_m2 = _parse_int_safe(prop.get("netHabitableSurface"), 0)

        lat = _parse_float_safe(loc.get("latitude"), 0.0)
        lng = _parse_float_safe(loc.get("longitude"), 0.0)
        if not lat or not lng:
            lat, lng = _jitter_coords(info["lat"], info["lng"], ad_id)

        locality = str(loc.get("locality") or info["name"]).strip()
        street = " ".join(x for x in (str(loc.get("street") or "").strip(), str(loc.get("number") or "").strip()) if x)
        address = ", ".join(x for x in (street, locality) if x)
        title = _strip_html(str(prop.get("title") or f"{rooms}-bedroom flat in {locality}"))
        subtype = str(prop.get("subtype") or "")
        desc = _strip_html(str(prop.get("salesPitch") or title))
        pt = _classify_national_pt(title, desc, bedrooms=bedrooms, rooms=rooms, area_m2=area_m2, raw_type=subtype)

        flat = _local_flat(
            flat_id=id_start + len(pool),
            city_id=cid,
            provider="Immoweb",
            title=title,
            url=f"https://www.immoweb.be/en/classified/{ad_id}",
            lat=lat,
            lng=lng,
            district=locality,
            address=address or locality,
            rooms=rooms,
            area_m2=area_m2,
            rent_eur=rent_eur,
            bills_eur=bills_eur,
            cc="BE",
            photos=photos[:12],
            description=desc,
            furnished=True,
            property_type=pt,
        )
        if flat:
            pool.append(flat)

    if pool:
        cache_set(pool_key, pool)
        return _filter_national_pool(
            pool, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )
    return []


# ---------------------------------------------------------------------------
# 7. Bezrealitky (Czechia - CZ) — __NEXT_DATA__ apolloCache, direct owners
# ---------------------------------------------------------------------------
def _bezrealitky_rooms_from_disp(disp: str) -> int:
    m = re.search(r"DISP_(\d+)", str(disp or "").upper())
    return max(1, int(m.group(1))) if m else 1


def fetch_bezrealitky_cz(
    city_id: str,
    max_eur: float = 1600.0,
    min_rooms: int = 1,
    property_type: str = "entire",
    max_items: int = 55,
    id_start: int = 14000,
    check_in: str = "",
    flex_days: int = 0,
) -> List[Dict[str, Any]]:
    """Fetch direct-owner Bezrealitky rentals via __NEXT_DATA__ apolloCache (CZ, CZK -> EUR, pages 1-2)."""
    cid = (city_id or "").lower().strip()
    pt_norm = _normalize_property_type(property_type)
    info = get_city_info(cid)
    if not info or info["cc"] != "CZ" or pt_norm == "privateRoom":
        return []

    rm_req = max(1, int(min_rooms or 1))
    pb = _price_bucket(max_eur)
    pool_key = f"bezrealitky:v10:{cid}:{rm_req}:{pb}"
    cached = cache_get(pool_key)
    if isinstance(cached, list) and cached:
        return _filter_national_pool(
            cached, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )

    if is_circuit_open("https://www.bezrealitky.cz/"):
        return []

    slug = _BEZREALITKY_SLUGS.get(cid) or re.sub(r"[^a-z0-9]+", "-", info["name"].lower()).strip("-")
    cache_obj: Dict[str, Any] = {}
    url = f"https://www.bezrealitky.cz/vypis/nabidka-pronajem/byt/{slug}"
    for pg in (1, 2):
        q_pairs: List[Tuple[str, str]] = []
        if max_eur and max_eur > 0:
            q_pairs.append(("priceTo", str(int(round((max_eur * 1.15) / CZK_TO_EUR)))))
        if rm_req >= 2:
            for n in range(rm_req, 6):
                q_pairs.append(("disposition", f"DISP_{n}_KK"))
                q_pairs.append(("disposition", f"DISP_{n}_1"))
        if pg > 1:
            q_pairs.append(("page", str(pg)))
        qs = f"?{urllib.parse.urlencode(q_pairs)}" if q_pairs else ""
        pg_url = f"https://www.bezrealitky.cz/vypis/nabidka-pronajem/byt/{slug}{qs}"
        status, _, html_txt = polite_fetch_text(
            pg_url, timeout=12, headers={"Accept-Language": "cs-CZ,cs;q=0.9"}
        )
        if status != 200 or not html_txt:
            break
        nd = _extract_next_data(html_txt)
        pg_cache = (((nd or {}).get("props") or {}).get("pageProps") or {}).get("apolloCache")
        if not isinstance(pg_cache, dict) or not pg_cache:
            break
        ads_in_pg = sum(1 for k in pg_cache if k.startswith("Advert:"))
        cache_obj.update(pg_cache)
        if ads_in_pg < 12:
            break
    if not cache_obj:
        return []

    def _resolve_img_url(ref_obj: Any) -> str:
        if not isinstance(ref_obj, dict):
            return ""
        ref = ref_obj.get("__ref")
        node = cache_obj.get(ref) if isinstance(ref, str) else ref_obj
        if not isinstance(node, dict):
            return ""
        for k, v in node.items():
            if k.startswith("url(") and isinstance(v, str) and v.startswith("http"):
                return v.split("%3Fid%3D")[0]
        raw_u = str(node.get("url") or "")
        return raw_u.split("%3Fid%3D")[0] if raw_u.startswith("http") else ""

    pool: List[Dict[str, Any]] = []
    for key, ad in cache_obj.items():
        if not key.startswith("Advert:") or not isinstance(ad, dict):
            continue
        if ad.get("reserved") or ad.get("roommate"):
            continue
        if str(ad.get("estateType") or "BYT").upper() != "BYT":
            continue
        curr = str(ad.get("currency") or "CZK").upper()
        raw_price = _parse_float_safe(ad.get("price"), 0.0)
        raw_charges = _parse_float_safe(ad.get("charges"), 0.0)
        if raw_price <= 0:
            continue
        mult = 1.0 if curr == "EUR" else CZK_TO_EUR
        rent_eur = round(raw_price * mult, 2)
        bills_eur = round(raw_charges * mult, 2)
        if rent_eur < 200:
            continue

        photos: List[str] = []
        main_img = _resolve_img_url(ad.get("mainImage"))
        if main_img:
            photos.append(main_img)
        for k, v in ad.items():
            if k.startswith("publicImages") and isinstance(v, list):
                for item in v:
                    u = _resolve_img_url(item)
                    if u and u not in photos:
                        photos.append(u)
        if not photos:
            continue

        disp = str(ad.get("disposition") or "")
        rooms = _bezrealitky_rooms_from_disp(disp)
        area_m2 = _parse_int_safe(ad.get("surface"), 0)

        addr, title, tags = "", "", []
        for k, v in ad.items():
            if k.startswith("address(") and isinstance(v, str):
                addr = v.strip()
            elif k.startswith("imageAltText(") and isinstance(v, str):
                title = v.strip()
            elif k.startswith("tags(") and isinstance(v, list):
                tags = [str(t) for t in v if t]

        if not title:
            disp_lbl = disp.replace("DISP_", "").replace("_", "+").lower()
            title = f"Byt {disp_lbl} · {addr or info['name']}"
        district = addr.split("-")[-1].split(",")[0].strip() if "-" in addr else (addr or info["name"])

        gps = ad.get("gps") or {}
        lat = _parse_float_safe(gps.get("lat"), 0.0)
        lng = _parse_float_safe(gps.get("lng"), 0.0)
        if not lat or not lng:
            lat, lng = _jitter_coords(info["lat"], info["lng"], key)

        uri = str(ad.get("uri") or "").strip().lstrip("/")
        full_url = f"https://www.bezrealitky.cz/nemovitosti-byty-domy/{uri}" if uri else url
        pt = _classify_national_pt(title, " ".join(tags), rooms=rooms, area_m2=area_m2, raw_type=disp)

        tags_str = " · ".join(tags)
        flat = _local_flat(
            flat_id=id_start + len(pool),
            city_id=cid,
            provider="Bezrealitky",
            title=title,
            url=full_url,
            lat=lat,
            lng=lng,
            district=district,
            address=addr or info["name"],
            rooms=rooms,
            area_m2=area_m2,
            rent_eur=rent_eur,
            bills_eur=bills_eur,
            cc="CZ",
            photos=photos[:10],
            description=tags_str or title,
            furnished=("Vybaveno" in tags_str or "Částečně vybaveno" in tags_str),
            property_type=pt,
            fee_label="0,00 € (Propietario directo · CZK→EUR)",
        )
        if flat:
            pool.append(flat)

    if pool:
        cache_set(pool_key, pool)
        return _filter_national_pool(
            pool, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )
    return []


# ---------------------------------------------------------------------------
# 8. Immowelt (Germany - DE) — SSR classified-serp cards (pages 1-3)
# ---------------------------------------------------------------------------
def fetch_immowelt_de(
    city_id: str,
    max_eur: float = 1800.0,
    min_rooms: int = 1,
    property_type: str = "entire",
    max_items: int = 75,
    id_start: int = 14500,
    check_in: str = "",
    flex_days: int = 0,
) -> List[Dict[str, Any]]:
    """Fetch public Immowelt rental apartments via SSR serp cards (DE, pages 1-3)."""
    cid = (city_id or "").lower().strip()
    pt_norm = _normalize_property_type(property_type)
    info = get_city_info(cid)
    if not info or info["cc"] != "DE" or pt_norm == "privateRoom":
        return []

    rm_req = max(1, int(min_rooms or 1))
    pb = _price_bucket(max_eur)
    pool_key = f"immowelt:v10:{cid}:{rm_req}:{pb}"
    cached = cache_get(pool_key)
    if isinstance(cached, list) and cached:
        return _filter_national_pool(
            cached, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )

    if is_circuit_open("https://www.immowelt.de/"):
        return []

    slug = _IMMOWELT_SLUGS.get(cid) or re.sub(
        r"[^a-z0-9]+", "-",
        _norm_geo_token(info["name"]),
    ).strip("-")

    pool: List[Dict[str, Any]] = []
    seen_urls = set()
    for pg in (1, 2, 3):
        params: Dict[str, Any] = {}
        if max_eur and max_eur > 0:
            params["priceMax"] = int(round(max_eur * 1.15))
        if rm_req >= 2:
            params["roomsMin"] = rm_req
        if pg > 1:
            params["page"] = pg
        qs = f"?{urllib.parse.urlencode(params)}" if params else ""
        url = f"https://www.immowelt.de/liste/{slug}/wohnungen/mieten{qs}"

        status, _, html_txt = polite_fetch_text(
            url, timeout=12, headers={"Accept-Language": "de-DE,de;q=0.9"}
        )
        if status != 200 or not html_txt:
            break

        cards = html_txt.split('data-testid="serp-core-classified-card-testid"')[1:]
        if not cards:
            break
        added_pg = 0

        for c in cards:
            href_m = re.search(r'href="(https://www\.immowelt\.de/(?:projekte/)?expose/[^"]+)"', c)
            if not href_m:
                continue
            full_url = html_lib.unescape(href_m.group(1)).split("?")[0]
            if full_url in seen_urls:
                continue

            price_m = re.search(r'data-testid="cardmfe-price-testid"[^>]*>(.*?)</', c, re.S)
            rent_eur = _parse_eu_price(_strip_html(price_m.group(1))) if price_m else 0.0
            if rent_eur < 200:
                continue

            photos: List[str] = []
            for u in re.findall(r'https://mms\.immowelt\.de/[^\s"\'<>?]+\.(?:jpg|jpeg|webp)(?:\?[^\s"\'<>]*)?', c, re.I):
                uc = html_lib.unescape(u)
                if "h=50" in uc or "w=50" in uc:
                    continue
                if uc not in photos:
                    photos.append(uc)
            if not photos:
                continue

            title_m = re.search(r'title="([^"]+)"', c)
            raw_title = _strip_html(title_m.group(1)) if title_m else ""
            addr_m = re.search(r'data-testid="cardmfe-description-box-address"[^>]*>(.*?)</', c, re.S)
            address = _strip_html(addr_m.group(1)) if addr_m else info["name"]
            district = address.split(",")[1].strip() if "," in address else (address.split(",")[0].strip() or info["name"])

            km_m = re.search(r'data-testid="cardmfe-description-box-text-test-id"[^>]*>(.*?)data-testid="cardmfe-description-box-address"', c, re.S)
            meta_txt = f"{raw_title} {_strip_html(km_m.group(1)) if km_m else ''}"
            rm_m = re.search(r"(\d+(?:,\d+)?)\s*Zimmer", meta_txt, re.I)
            ar_m = re.search(r"(\d+(?:,\d+)?)\s*m²", meta_txt, re.I)
            rooms = max(1, int(round(float(rm_m.group(1).replace(",", "."))))) if rm_m else 1
            if rooms > 12:
                rooms = 1
            area_m2 = int(round(float(ar_m.group(1).replace(",", ".")))) if ar_m else 0

            avail = _de_date_to_iso(raw_title)
            title = f"{rooms}-Zimmer-Wohnung · {district}" if not raw_title else raw_title.split(" - ")[0].strip()
            if title.lower() in ("wohnung zur miete", ""):
                title = f"{rooms}-Zimmer-Wohnung · {district}"

            lat, lng = _resolve_district_coords(cid, district, address, info["lat"], info["lng"], full_url)
            pt = _classify_national_pt(raw_title, address, rooms=rooms, area_m2=area_m2)

            flat = _local_flat(
                flat_id=id_start + len(pool),
                city_id=cid,
                provider="Immowelt",
                title=title,
                url=full_url,
                lat=lat,
                lng=lng,
                district=district,
                address=address,
                rooms=rooms,
                area_m2=area_m2,
                rent_eur=rent_eur,
                cc="DE",
                photos=photos[:10],
                description=raw_title or title,
                dishwasher="geschirrspüler" in raw_title.lower(),
                washer="waschmaschine" in raw_title.lower(),
                furnished=("möbliert" in raw_title.lower() and "unmöbliert" not in raw_title.lower()),
                property_type=pt,
                available_from=avail,
            )
            if flat:
                seen_urls.add(full_url)
                pool.append(flat)
                added_pg += 1
        if added_pg == 0 or len(pool) >= max_items:
            break

    if pool:
        cache_set(pool_key, pool)
        return _filter_national_pool(
            pool, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )
    return []


# ---------------------------------------------------------------------------
# 9. Huurwoningen (Netherlands - NL) — SSR listing-search-item cards
# ---------------------------------------------------------------------------
def fetch_huurwoningen_nl(
    city_id: str,
    max_eur: float = 2200.0,
    min_rooms: int = 1,
    property_type: str = "entire",
    max_items: int = 25,
    id_start: int = 15000,
    check_in: str = "",
    flex_days: int = 0,
) -> List[Dict[str, Any]]:
    """Fetch public Huurwoningen rental listings via SSR listing-search-item cards (NL)."""
    cid = (city_id or "").lower().strip()
    pt_norm = _normalize_property_type(property_type)
    info = get_city_info(cid)
    if not info or info["cc"] != "NL" or pt_norm == "privateRoom":
        return []

    rm_req = max(1, int(min_rooms or 1))
    pb = _price_bucket(max_eur)
    pool_key = f"huurwoningen:v9:{cid}:{rm_req}:{pb}"
    cached = cache_get(pool_key)
    if isinstance(cached, list) and cached:
        return _filter_national_pool(
            cached, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )

    if is_circuit_open("https://www.huurwoningen.nl/"):
        return []

    slug = re.sub(r"[^a-z0-9]+", "-", info["name"].lower()).strip("-")
    params: Dict[str, Any] = {}
    if max_eur and max_eur > 0:
        params["price"] = f"0-{int(round(max_eur * 1.15))}"
    if rm_req >= 2:
        params["number_of_rooms"] = rm_req
    qs = f"?{urllib.parse.urlencode(params)}" if params else ""
    url = f"https://www.huurwoningen.nl/in/{slug}/{qs}"

    status, _, html_txt = polite_fetch_text(
        url, timeout=10, headers={"Accept-Language": "nl-NL,nl;q=0.9"}
    )
    if status != 200 or not html_txt:
        return []

    cards = list(re.finditer(r'<section[^>]*class="[^"]*listing-search-item[^"]*"[^>]*>', html_txt, re.I))
    pool: List[Dict[str, Any]] = []
    seen_urls = set()

    for idx, cm in enumerate(cards):
        end = cards[idx + 1].start() if idx + 1 < len(cards) else cm.start() + 5000
        block = html_txt[cm.start():min(end, cm.start() + 6000)]

        link_m = re.search(r'class="[^"]*listing-search-item__link[^"]*"[^>]*href="([^"]+)"', block) or re.search(r'href="([^"]+/huren/[^"]+)"', block)
        if not link_m:
            continue
        href = html_lib.unescape(link_m.group(1)).strip()
        full_url = f"https://www.huurwoningen.nl{href}" if href.startswith("/") else href
        if full_url in seen_urls:
            continue

        price_m = re.search(r'class="[^"]*listing-search-item__price[^"]*"[^>]*>(.*?)</', block, re.S)
        rent_eur = _parse_eu_price(_strip_html(price_m.group(1))) if price_m else 0.0
        if rent_eur < 300:
            continue

        title_m = re.search(r'class="[^"]*listing-search-item__title[^"]*"[^>]*>(.*?)</', block, re.S)
        sub_m = re.search(r'class="[^"]*listing-search-item__sub-title[^"]*"[^>]*>(.*?)</', block, re.S)
        title = _strip_html(title_m.group(1)) if title_m else f"Apartment in {info['name']}"
        address = _strip_html(sub_m.group(1)) if sub_m else info["name"]
        district = address.split("(")[-1].rstrip(")").strip() if "(" in address else info["name"]

        img_m = re.search(r'<(?:img|source)[^>]*(?:data-src|src|srcset)="([^"]+\.(?:jpg|jpeg|webp)[^"]*)"', block, re.I)
        if not img_m:
            continue
        img_u = html_lib.unescape(img_m.group(1)).split()[0]
        if not img_u.startswith("http"):
            continue

        ar_m = re.search(r'surface-area[^>]*>(.*?)</li>', block, re.S)
        rm_m = re.search(r'number-of-rooms[^>]*>(.*?)</li>', block, re.S)
        area_m2 = _parse_int_safe(_strip_html(ar_m.group(1)) if ar_m else "", 0)
        rooms = max(1, _parse_int_safe(_strip_html(rm_m.group(1)) if rm_m else "", 0))

        lat, lng = _jitter_coords(info["lat"], info["lng"], full_url)
        pt = _classify_national_pt(title, address, rooms=rooms, area_m2=area_m2)

        flat = _local_flat(
            flat_id=id_start + len(pool),
            city_id=cid,
            provider="Huurwoningen",
            title=title,
            url=full_url,
            lat=lat,
            lng=lng,
            district=district,
            address=address,
            rooms=rooms,
            area_m2=area_m2,
            rent_eur=rent_eur,
            cc="NL",
            photos=[img_u],
            description=f"{title} · {address}",
            furnished=("gemeubileerd" in block.lower() or "furnished" in block.lower()),
            property_type=pt,
        )
        if flat:
            seen_urls.add(full_url)
            pool.append(flat)

    if pool:
        cache_set(pool_key, pool)
        return _filter_national_pool(
            pool, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )
    return []


# ---------------------------------------------------------------------------
# 10. Tecnocasa (Italy - IT) — :estates='[...]' embedded JSON (affitto)
# ---------------------------------------------------------------------------
def fetch_tecnocasa_it(
    city_id: str,
    max_eur: float = 2000.0,
    min_rooms: int = 1,
    property_type: str = "entire",
    max_items: int = 60,
    id_start: int = 15500,
    check_in: str = "",
    flex_days: int = 0,
) -> List[Dict[str, Any]]:
    """Fetch public Tecnocasa rental apartments via embedded :estates JSON (IT, pages 1-3, 0% fee)."""
    cid = (city_id or "").lower().strip()
    pt_norm = _normalize_property_type(property_type)
    info = get_city_info(cid)
    if not info or info["cc"] != "IT" or pt_norm == "privateRoom":
        return []

    path = _TECNOCASA_PATHS.get(cid)
    if not path:
        return []

    rm_req = max(1, int(min_rooms or 1))
    pb = _price_bucket(max_eur)
    pool_key = f"tecnocasa:v10:{cid}:{rm_req}:{pb}"
    cached = cache_get(pool_key)
    if isinstance(cached, list) and cached:
        return _filter_national_pool(
            cached, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )

    if is_circuit_open("https://www.tecnocasa.it/"):
        return []

    estates: List[Dict[str, Any]] = []
    seen_det = set()
    for pg in (1, 2, 3):
        url = f"https://www.tecnocasa.it/affitto/appartamenti/{path}.html" + (f"?page={pg}" if pg > 1 else "")
        status, _, html_txt = polite_fetch_text(
            url, timeout=14, headers={"Accept-Language": "it-IT,it;q=0.9"}
        )
        if status != 200 or not html_txt:
            break
        m = re.search(r':estates="(\[.*?\])"', html_txt, re.S) or re.search(r":estates='(\[.*?\])'", html_txt, re.S)
        if not m:
            break
        try:
            batch = json.loads(html_lib.unescape(m.group(1)))
        except Exception:
            break
        if not isinstance(batch, list) or not batch:
            break
        added_pg = 0
        for e in batch:
            du = str((e or {}).get("detail_url") or "")
            if du and du not in seen_det:
                seen_det.add(du)
                estates.append(e)
                added_pg += 1
        if added_pg == 0 or len(batch) < 10:
            break
    if not estates:
        return []

    pool: List[Dict[str, Any]] = []
    for e in estates:
        if not isinstance(e, dict):
            continue
        detail_url = str(e.get("detail_url") or "").strip()
        if not detail_url or "/vendita/" in detail_url:
            continue
        rent_eur = _parse_eu_price(str(e.get("price") or ""))
        if rent_eur < 250 or rent_eur > 15000:
            continue

        photos: List[str] = []
        for im in (e.get("images") or []):
            if isinstance(im, dict):
                uo = im.get("url") or {}
                if isinstance(uo, dict):
                    pu = str(uo.get("gallery") or uo.get("detail") or uo.get("card") or "").strip()
                    if pu.startswith("http") and pu not in photos:
                        photos.append(pu)
        if not photos:
            continue

        rooms_raw = str(e.get("rooms") or e.get("rooms_short") or "")
        rm_m = re.search(r"(\d+)", rooms_raw)
        rooms = max(1, int(rm_m.group(1))) if rm_m else 1
        area_m2 = _parse_int_safe(e.get("surface"), 0)

        title = _strip_html(str(e.get("title") or f"Appartamento in {info['name']}"))
        subtitle = _strip_html(str(e.get("subtitle") or info["name"]))
        district = subtitle.split("-")[-1].strip() if "-" in subtitle else subtitle
        desc = f"{title} · {subtitle}"
        if e.get("bathrooms"):
            desc += f" · {e['bathrooms']}"

        lat, lng = _resolve_district_coords(cid, district, subtitle, info["lat"], info["lng"], str(e.get("id") or detail_url))
        pt = _classify_national_pt(title, desc, rooms=rooms, area_m2=area_m2)

        flat = _local_flat(
            flat_id=id_start + len(pool),
            city_id=cid,
            provider="Tecnocasa",
            title=title,
            url=detail_url,
            lat=lat,
            lng=lng,
            district=district,
            address=subtitle,
            rooms=rooms,
            area_m2=area_m2,
            rent_eur=rent_eur,
            cc="IT",
            photos=photos[:10],
            description=desc,
            furnished="arredat" in desc.lower(),
            property_type=pt,
        )
        if flat:
            pool.append(flat)

    if pool:
        cache_set(pool_key, pool)
        return _filter_national_pool(
            pool, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )
    return []


# ---------------------------------------------------------------------------
# 11. Wunderflats (Pan-EU: DE, AT, CH, ES, FR, IT, BE, PT, LU) — data-hydrant JSON
# ---------------------------------------------------------------------------
def fetch_wunderflats_eu(
    city_id: str,
    max_eur: float = 2200.0,
    min_rooms: int = 1,
    property_type: str = "entire",
    max_items: int = 75,
    id_start: int = 16000,
    check_in: str = "",
    flex_days: int = 0,
) -> List[Dict[str, Any]]:
    """Fetch furnished Wunderflats apartments via data-hydrant JSON (pages 1-3, 0% tenant fee)."""
    cid = (city_id or "").lower().strip()
    pt_norm = _normalize_property_type(property_type)
    info = get_city_info(cid)
    slug = _WUNDERFLATS_SLUGS.get(cid)
    if not info or not slug or pt_norm == "privateRoom":
        return []

    rm_req = max(1, int(min_rooms or 1))
    pb = _price_bucket(max_eur)
    pool_key = f"wunderflats:v10:{cid}:{rm_req}:{pb}"
    cached = cache_get(pool_key)
    if isinstance(cached, list) and cached:
        return _filter_national_pool(
            cached, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )

    if is_circuit_open("https://wunderflats.com/"):
        return []

    pool: List[Dict[str, Any]] = []
    seen_ids = set()

    for pg in (1, 2, 3):
        params: Dict[str, Any] = {}
        if max_eur and max_eur > 0:
            params["maxPrice"] = int(round(max_eur * 1.15))
        if rm_req >= 2:
            params["minRooms"] = rm_req
        if pg > 1:
            params["page"] = pg
        qs = f"?{urllib.parse.urlencode(params)}" if params else ""
        url = f"https://wunderflats.com/en/furnished-apartments/{slug}{qs}"

        status, _, html_txt = polite_fetch_text(url, timeout=10)
        if status != 200 or not html_txt:
            break

        # Map listing _id -> canonical full slug path from page anchors
        href_map: Dict[str, str] = {}
        for rel_p, oid_m in re.findall(r'href="(/en/furnished-apartment/[^"?#]+/([0-9a-f]{24}))', html_txt):
            href_map[oid_m] = f"https://wunderflats.com{rel_p}"

        added_pg = 0
        m_hyd = re.search(r'<script[^>]*id="data-hydrant"[^>]*>(.*?)</script>', html_txt, re.S)
        if m_hyd:
            try:
                hyd = json.loads(m_hyd.group(1))
                items = (((hyd.get("pageData") or {}).get("listingResults") or {}).get("items")) or []
            except Exception:
                items = []
            for it in items:
                if not isinstance(it, dict):
                    continue
                oid = str(it.get("_id") or it.get("id") or "").strip()
                if not oid or oid in seen_ids:
                    continue
                raw_p = _parse_float_safe(it.get("price"), 0.0)
                if raw_p <= 0:
                    continue
                rent_eur = round(raw_p / 100.0 if raw_p >= 15000 else raw_p, 2)
                if rent_eur < 250 or rent_eur > 15000:
                    continue
                photos: List[str] = []
                for im in (it.get("images") or []):
                    if isinstance(im, dict):
                        uo = im.get("urls") or {}
                        if isinstance(uo, dict):
                            pu = str(uo.get("original") or uo.get("large") or uo.get("thumbnail") or "").strip()
                            if pu.startswith("http") and pu not in photos:
                                photos.append(pu)
                if not photos:
                    continue
                title_raw = it.get("title")
                if isinstance(title_raw, dict):
                    title = _strip_html(str(title_raw.get("en") or title_raw.get("de") or next(iter(title_raw.values()), "")))
                else:
                    title = _strip_html(str(title_raw or ""))
                if not title:
                    title = f"Furnished apartment in {info['name']}"
                rooms = max(1, int(round(_parse_float_safe(it.get("rooms"), 1.0))))
                if rooms > 12:
                    rooms = 1
                area_m2 = int(round(_parse_float_safe(it.get("area"), 0.0)))
                addr_obj = it.get("address") or {}
                street = str(addr_obj.get("street") or "").strip() if isinstance(addr_obj, dict) else ""
                district = str(addr_obj.get("district") or street or info["name"]).strip() if isinstance(addr_obj, dict) else info["name"]
                address = ", ".join(x for x in (street, district if district != street else "", info["name"]) if x)
                coords = ((addr_obj.get("location") or {}).get("coordinates")) if isinstance(addr_obj, dict) else None
                if isinstance(coords, list) and len(coords) >= 2:
                    lng, lat = _parse_float_safe(coords[0], 0.0), _parse_float_safe(coords[1], 0.0)
                else:
                    lat, lng = 0.0, 0.0
                if not lat or not lng:
                    lat, lng = _resolve_district_coords(cid, district, address, info["lat"], info["lng"], oid)
                avail = _normalize_iso_date(it.get("availableFrom"))
                amen = it.get("amenities") if isinstance(it.get("amenities"), dict) else {}
                full_url = href_map.get(oid) or f"https://wunderflats.com/en/furnished-apartment/{oid}"
                desc = f"{title} · {address}"
                pt = _classify_national_pt(title, desc, rooms=rooms, area_m2=area_m2)
                flat = _local_flat(
                    flat_id=id_start + len(pool),
                    city_id=cid,
                    provider="Wunderflats",
                    title=title,
                    url=full_url,
                    lat=lat,
                    lng=lng,
                    district=district,
                    address=address,
                    rooms=rooms,
                    area_m2=area_m2,
                    rent_eur=rent_eur,
                    cc=info["cc"],
                    photos=photos[:12],
                    description=desc[:700],
                    dishwasher=bool(amen.get("dishwasher")),
                    washer=bool(amen.get("washingMachine") or amen.get("washer")),
                    furnished=True,
                    property_type=pt,
                    fee_label="0,00 € (Sin tasa inquilino)",
                    available_from=avail,
                )
                if flat:
                    seen_ids.add(oid)
                    pool.append(flat)
                    added_pg += 1
        else:
            # Fallback JSON-LD parser
            for ld_raw in _LD_JSON_RX.findall(html_txt):
                try:
                    ld = json.loads(ld_raw)
                except Exception:
                    continue
                nodes = ld if isinstance(ld, list) else (
                    ld.get("itemListElement") if isinstance(ld, dict) and isinstance(ld.get("itemListElement"), list) else [ld]
                )
                for node in nodes:
                    if not isinstance(node, dict):
                        continue
                    item = node.get("item") if isinstance(node.get("item"), dict) else node
                    u = str(item.get("url") or "").strip()
                    if not u or "/furnished-apartment/" not in u or u in seen_ids:
                        continue
                    offers = item.get("offers") if isinstance(item.get("offers"), dict) else {}
                    rent_eur = _parse_float_safe(offers.get("price") or item.get("price"), 0.0)
                    if rent_eur < 300:
                        continue
                    img_raw = item.get("image")
                    photos = [img_raw] if isinstance(img_raw, str) and img_raw.startswith("http") else (
                        [str(x) for x in img_raw if str(x).startswith("http")] if isinstance(img_raw, list) else []
                    )
                    if not photos:
                        continue
                    title = _strip_html(str(item.get("name") or f"Furnished apartment in {info['name']}"))
                    desc = _strip_html(str(item.get("description") or title))
                    rooms = max(1, _parse_int_safe(item.get("numberOfRooms"), 1))
                    fs = item.get("floorSize") if isinstance(item.get("floorSize"), dict) else {}
                    area_m2 = _parse_int_safe(fs.get("value"), 0)
                    geo = item.get("geo") if isinstance(item.get("geo"), dict) else {}
                    lat = _parse_float_safe(geo.get("latitude"), 0.0)
                    lng = _parse_float_safe(geo.get("longitude"), 0.0)
                    if not lat or not lng:
                        lat, lng = _resolve_district_coords(cid, info["name"], title, info["lat"], info["lng"], u)
                    pt = _classify_national_pt(title, desc, rooms=rooms, area_m2=area_m2)
                    flat = _local_flat(
                        flat_id=id_start + len(pool),
                        city_id=cid,
                        provider="Wunderflats",
                        title=title,
                        url=u,
                        lat=lat,
                        lng=lng,
                        district=info["name"],
                        address=title,
                        rooms=rooms,
                        area_m2=area_m2,
                        rent_eur=rent_eur,
                        cc=info["cc"],
                        photos=photos[:10],
                        description=desc[:700],
                        furnished=True,
                        property_type=pt,
                        fee_label="0,00 € (Sin tasa inquilino)",
                    )
                    if flat:
                        seen_ids.add(u)
                        pool.append(flat)
                        added_pg += 1

        if added_pg < 18 or len(pool) >= max_items:
            break

    if pool:
        cache_set(pool_key, pool)
        return _filter_national_pool(
            pool, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )
    return []


# ---------------------------------------------------------------------------
# 12. Kleinanzeigen (Germany - DE) — Multi-page, room+price filtered, WG support
# ---------------------------------------------------------------------------
def fetch_kleinanzeigen_de(
    city_id: str,
    max_eur: float = 1800.0,
    min_rooms: int = 1,
    property_type: str = "entire",
    max_items: int = 75,
    id_start: int = 16500,
    check_in: str = "",
    flex_days: int = 0,
) -> List[Dict[str, Any]]:
    """Fetch public Kleinanzeigen rental apartments & WGs via SSR cards + JSON-LD (DE, 0% fee)."""
    cid = (city_id or "").lower().strip()
    pt_norm = _normalize_property_type(property_type)
    info = get_city_info(cid)
    if not info or info["cc"] != "DE":
        return []

    loc_path = _KLEINANZEIGEN_LOCS.get(cid)
    if not loc_path or "/" not in loc_path:
        return []

    rm_req = max(1, int(min_rooms or 1))
    pb = _price_bucket(max_eur)
    pool_key = f"kleinanzeigen:v10:{cid}:{pt_norm}:{rm_req}:{pb}"
    cached = cache_get(pool_key)
    if isinstance(cached, list) and cached:
        return _filter_national_pool(
            cached, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )

    if is_circuit_open("https://www.kleinanzeigen.de/"):
        return []

    city_slug, code = loc_path.split("/", 1)
    l_code = code[code.index("l"):] if "l" in code else code
    p_seg = f"preis::{int(round(max_eur * 1.15))}/" if max_eur and max_eur > 0 else ""

    page_urls: List[str] = []
    if pt_norm in ("privateRoom", "residence"):
        page_urls = [
            f"https://www.kleinanzeigen.de/s-auf-zeit-wg/{city_slug}/c199{l_code}",
            f"https://www.kleinanzeigen.de/s-auf-zeit-wg/{city_slug}/seite:2/c199{l_code}",
        ]
    else:
        if 2 <= rm_req <= 4 and pt_norm == "entire":
            page_urls.append(f"https://www.kleinanzeigen.de/s-wohnung-mieten/{city_slug}/{rm_req}-zimmer-wohnung/k0{code}")
            if rm_req <= 3:
                page_urls.append(f"https://www.kleinanzeigen.de/s-wohnung-mieten/{city_slug}/{rm_req + 1}-zimmer-wohnung/k0{code}")
        for pg in (1, 2, 3):
            pg_seg = "" if pg == 1 else f"seite:{pg}/"
            page_urls.append(f"https://www.kleinanzeigen.de/s-wohnung-mieten/{city_slug}/{p_seg}{pg_seg}{code}")
    page_urls = page_urls[:4]

    pool: List[Dict[str, Any]] = []
    seen_urls = set()

    for url in page_urls:
        status, _, html_txt = polite_fetch_text(
            url, timeout=12, headers={"Accept-Language": "de-DE,de;q=0.9"}
        )
        if status != 200 or not html_txt:
            continue

        ld_desc_by_img: Dict[str, str] = {}
        for ld_raw in _LD_JSON_RX.findall(html_txt):
            try:
                ld = json.loads(ld_raw)
            except Exception:
                continue
            if isinstance(ld, dict) and ld.get("contentUrl") and ld.get("description"):
                ld_desc_by_img[str(ld["contentUrl"])] = _strip_html(str(ld["description"]))

        cards = html_txt.split("data-adid=")[1:]
        for c in cards:
            href_m = re.search(r'data-href="(/s-anzeige/[^"]+)"', c) or re.search(r'href="(/s-anzeige/[^"]+)"', c)
            if not href_m:
                continue
            full_url = f"https://www.kleinanzeigen.de{html_lib.unescape(href_m.group(1)).split('?')[0]}"
            if full_url in seen_urls:
                continue

            imgs: List[str] = []
            for u in re.findall(r'https://img\.kleinanzeigen\.de/[^\s"\'<>]+', c):
                uc = html_lib.unescape(u)
                if uc not in imgs:
                    imgs.append(uc)
            if not imgs:
                continue

            c_clean = re.sub(r"<(?:script|svg)\b.*?</(?:script|svg)>", " ", c, flags=re.S | re.I)
            txt = re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<[^>]+>", " | ", c_clean)))
            parts = [p.strip() for p in txt.split("|") if p.strip()]

            price_m = re.search(r"(\d[\d.]*)\s*€", txt)
            rent_eur = _parse_eu_price(price_m.group(1)) if price_m else 0.0
            if rent_eur < 200 or rent_eur > 12000:
                continue

            ar_m = re.search(r"(\d+(?:,\d+)?)\s*m²", txt)
            rm_m = re.search(r"(\d+(?:,\d+)?)\s*(?:Zi\.?|Zimmer)", txt, re.I)
            area_m2 = int(round(float(ar_m.group(1).replace(",", ".")))) if ar_m else 0
            rooms = max(1, int(round(float(rm_m.group(1).replace(",", "."))))) if rm_m else 1
            if rooms > 12:
                rooms = 1

            loc_m = re.search(r"\b(\d{5})\s+([A-Za-zÄÖÜäöüß\- ]{2,35})", txt)
            district = loc_m.group(2).strip() if loc_m else info["name"]
            address = f"{loc_m.group(1)} {district}, {info['name']}" if loc_m else info["name"]

            title = ""
            for p in parts:
                if len(p) >= 12 and not p.startswith('"') and "€" not in p and "m²" not in p and not re.match(r"^\d{5}\s", p) and p not in ("TOP",):
                    title = p
                    break
            if not title:
                title = f"{rooms}-Zimmer-Wohnung · {district}"

            desc = ld_desc_by_img.get(imgs[0], title)
            lat, lng = _resolve_district_coords(cid, district, address, info["lat"], info["lng"], full_url)
            pt = "privateRoom" if pt_norm in ("privateRoom", "residence") else _classify_national_pt(title, desc, rooms=rooms, area_m2=area_m2)

            flat = _local_flat(
                flat_id=id_start + len(pool),
                city_id=cid,
                provider="Kleinanzeigen",
                title=title,
                url=full_url,
                lat=lat,
                lng=lng,
                district=district,
                address=address,
                rooms=1 if pt == "privateRoom" else rooms,
                area_m2=area_m2,
                rent_eur=rent_eur,
                cc="DE",
                photos=imgs[:6],
                description=desc[:700],
                dishwasher="geschirrspüler" in desc.lower(),
                washer="waschmaschine" in desc.lower(),
                furnished=("möbliert" in desc.lower() and "unmöbliert" not in desc.lower()),
                property_type=pt,
            )
            if flat:
                seen_urls.add(full_url)
                pool.append(flat)
        if len(pool) >= max_items:
            break

    if pool:
        cache_set(pool_key, pool)
        return _filter_national_pool(
            pool, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )
    return []


# ---------------------------------------------------------------------------
# 13. BoligPortal (Denmark - DK) — JSON-LD / SSR cards (DKK -> EUR)
# ---------------------------------------------------------------------------
def fetch_boligportal_dk(
    city_id: str,
    max_eur: float = 2400.0,
    min_rooms: int = 1,
    property_type: str = "entire",
    max_items: int = 25,
    id_start: int = 17000,
    check_in: str = "",
    flex_days: int = 0,
) -> List[Dict[str, Any]]:
    """Fetch public BoligPortal rental apartments (DK, DKK -> EUR). Skips gracefully on 403."""
    cid = (city_id or "").lower().strip()
    pt_norm = _normalize_property_type(property_type)
    info = get_city_info(cid)
    if not info or info["cc"] != "DK" or pt_norm == "privateRoom":
        return []

    rm_req = max(1, int(min_rooms or 1))
    pb = _price_bucket(max_eur)
    pool_key = f"boligportal:v9:{cid}:{rm_req}:{pb}"
    cached = cache_get(pool_key)
    if isinstance(cached, list) and cached:
        return _filter_national_pool(
            cached, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )

    if is_circuit_open("https://www.boligportal.dk/"):
        return []

    url = "https://www.boligportal.dk/en/rental-apartments/k%C3%B8benhavn/"
    if max_eur and max_eur > 0:
        url += f"?max_monthly_rent={int(round((max_eur * 1.15) / DKK_TO_EUR))}"
        if rm_req >= 2:
            url += f"&min_rooms={rm_req}"

    status, _, html_txt = polite_fetch_text(
        url, timeout=10, headers={"Accept-Language": "en-US,en;q=0.9"}
    )
    if status != 200 or not html_txt:
        return []

    pool: List[Dict[str, Any]] = []
    seen_urls = set()

    for ld_raw in _LD_JSON_RX.findall(html_txt):
        try:
            ld = json.loads(ld_raw)
        except Exception:
            continue
        nodes = ld if isinstance(ld, list) else (
            ld.get("itemListElement") if isinstance(ld, dict) and isinstance(ld.get("itemListElement"), list) else [ld]
        )
        for node in nodes:
            if not isinstance(node, dict):
                continue
            item = node.get("item") if isinstance(node.get("item"), dict) else node
            u = str(item.get("url") or "").strip()
            if not u or u in seen_urls or "boligportal.dk" not in u:
                continue
            offers = item.get("offers") if isinstance(item.get("offers"), dict) else {}
            raw_p = _parse_float_safe(offers.get("price") or item.get("price"), 0.0)
            curr = str(offers.get("priceCurrency") or "DKK").upper()
            rent_eur = round(raw_p if curr == "EUR" else raw_p * DKK_TO_EUR, 2)
            if rent_eur < 300:
                continue
            img_raw = item.get("image")
            photos = [img_raw] if isinstance(img_raw, str) and img_raw.startswith("http") else (
                [str(x) for x in img_raw if str(x).startswith("http")] if isinstance(img_raw, list) else []
            )
            if not photos:
                continue
            title = _strip_html(str(item.get("name") or f"Apartment in {info['name']}"))
            desc = _strip_html(str(item.get("description") or title))
            rooms = max(1, _parse_int_safe(item.get("numberOfRooms"), 0))
            fs = item.get("floorSize") if isinstance(item.get("floorSize"), dict) else {}
            area_m2 = _parse_int_safe(fs.get("value"), 0)
            lat, lng = _jitter_coords(info["lat"], info["lng"], u)
            pt = _classify_national_pt(title, desc, rooms=rooms, area_m2=area_m2)
            flat = _local_flat(
                flat_id=id_start + len(pool),
                city_id=cid,
                provider="BoligPortal",
                title=title,
                url=u,
                lat=lat,
                lng=lng,
                district=info["name"],
                address=title,
                rooms=rooms,
                area_m2=area_m2,
                rent_eur=rent_eur,
                cc="DK",
                photos=photos[:8],
                description=desc[:700],
                property_type=pt,
                fee_label="0,00 € (Portal local · DKK→EUR)",
            )
            if flat:
                seen_urls.add(u)
                pool.append(flat)

    if pool:
        cache_set(pool_key, pool)
        return _filter_national_pool(
            pool, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )
    return []


# ---------------------------------------------------------------------------
# 14. Alberlet.hu (Hungary - HU) — SSR .advert cards (HUF -> EUR)
# ---------------------------------------------------------------------------
def fetch_alberlet_hu(
    city_id: str,
    max_eur: float = 1400.0,
    min_rooms: int = 1,
    property_type: str = "entire",
    max_items: int = 50,
    id_start: int = 17500,
    check_in: str = "",
    flex_days: int = 0,
) -> List[Dict[str, Any]]:
    """Fetch public Alberlet.hu Budapest rental apartments via SSR .advert cards (HUF -> EUR)."""
    cid = (city_id or "").lower().strip()
    pt_norm = _normalize_property_type(property_type)
    info = get_city_info(cid)
    if not info or info["cc"] != "HU" or pt_norm == "privateRoom":
        return []

    rm_req = max(1, int(min_rooms or 1))
    pb = _price_bucket(max_eur)
    pool_key = f"alberlet:v9:{cid}:{rm_req}:{pb}"
    cached = cache_get(pool_key)
    if isinstance(cached, list) and cached:
        return _filter_national_pool(
            cached, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )

    if is_circuit_open("https://en.alberlet.hu/"):
        return []

    url = "https://en.alberlet.hu/kiado-alberlet?ingatlan-tipus=lakas&limit=60"
    status, _, html_txt = polite_fetch_text(url, timeout=12)
    if status != 200 or not html_txt:
        return []

    parts = html_txt.split('class="advert"')[1:]
    pool: List[Dict[str, Any]] = []
    seen_urls = set()

    for b in parts:
        block = b[:6000]
        href_m = re.search(r'href="(/kiado-alberlet/[^"]+)"', block)
        if not href_m:
            continue
        full_url = f"https://en.alberlet.hu{html_lib.unescape(href_m.group(1)).split('?')[0]}"
        if full_url in seen_urls:
            continue

        photos: List[str] = []
        for iu in re.findall(r'(?:src|data-src)="([^"]+\.(?:jpg|jpeg|webp)[^"]*)"', block, re.I):
            u = html_lib.unescape(iu).strip()
            if u.startswith("/"):
                u = f"https://en.alberlet.hu{u}"
            if u.startswith("http") and "logo" not in u.lower() and u not in photos:
                photos.append(u)
        if not photos:
            continue

        txt = re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<[^>]+>", " | ", block)))
        rent_eur = 0.0
        eur_m = re.search(r"(\d[\d\s.,]*)[\s|]*(?:EUR|€)\s*/\s*month", txt, re.I)
        huf_m = re.search(r"(\d[\d\s]*)[\s|]*(?:Ft|HUF)\s*/\s*month", txt, re.I)
        if eur_m:
            rent_eur = _parse_eu_price(eur_m.group(1))
        elif huf_m:
            rent_huf = _parse_eu_price(huf_m.group(1))
            rent_eur = round(rent_huf * HUF_TO_EUR, 2)
        if rent_eur < 200 or rent_eur > 8000:
            continue

        ar_m = re.search(r"(\d{2,4})\s*m[\s|]*(?:2|²)", txt, re.I)
        rm_m = re.search(r"(\d+)[\s|]*room", txt, re.I)
        area_m2 = int(ar_m.group(1)) if ar_m else 0
        rooms = max(1, int(rm_m.group(1))) if rm_m else 1

        seg_list = [s.strip() for s in txt.split("|") if s.strip()]
        street = ""
        district = info["name"]
        for s in seg_list:
            if "Budapest," in s:
                district = s.replace("Budapest,", "").strip()
            elif any(k in s.lower() for k in ("utca", "út", "tér", "körút", "köz")) and len(s) < 60:
                street = s

        title = f"{rooms}-room flat · {street or district}"
        address = ", ".join(x for x in (street, district, info["name"]) if x)
        lat, lng = _jitter_coords(info["lat"], info["lng"], full_url)
        pt = _classify_national_pt(title, address, rooms=rooms, area_m2=area_m2)

        flat = _local_flat(
            flat_id=id_start + len(pool),
            city_id=cid,
            provider="Alberlet.hu",
            title=title,
            url=full_url,
            lat=lat,
            lng=lng,
            district=district,
            address=address,
            rooms=rooms,
            area_m2=area_m2,
            rent_eur=rent_eur,
            cc="HU",
            photos=photos[:6],
            description=f"{title} ({address})",
            property_type=pt,
            fee_label="0,00 € (Portal local · HUF→EUR)",
        )
        if flat:
            seen_urls.add(full_url)
            pool.append(flat)

    if pool:
        cache_set(pool_key, pool)
        return _filter_national_pool(
            pool, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )
    return []


# ---------------------------------------------------------------------------
# 15. Casa Sapo (Portugal - PT) — SSR .property-info-content cards
# ---------------------------------------------------------------------------
def fetch_casasapo_pt(
    city_id: str,
    max_eur: float = 2200.0,
    min_rooms: int = 1,
    property_type: str = "entire",
    max_items: int = 50,
    id_start: int = 18000,
    check_in: str = "",
    flex_days: int = 0,
) -> List[Dict[str, Any]]:
    """Fetch public Casa Sapo rental apartments via SSR cards (PT, pages 1-2, 0% fee)."""
    cid = (city_id or "").lower().strip()
    pt_norm = _normalize_property_type(property_type)
    info = get_city_info(cid)
    if not info or info["cc"] != "PT" or pt_norm == "privateRoom":
        return []

    slug = _CASASAPO_SLUGS.get(cid)
    if not slug:
        return []

    rm_req = max(1, int(min_rooms or 1))
    pb = _price_bucket(max_eur)
    pool_key = f"casasapo:v10:{cid}:{rm_req}:{pb}"
    cached = cache_get(pool_key)
    if isinstance(cached, list) and cached:
        return _filter_national_pool(
            cached, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )

    if is_circuit_open("https://casa.sapo.pt/"):
        return []

    pool: List[Dict[str, Any]] = []
    seen_urls = set()
    for pg in (1, 2):
        url = f"https://casa.sapo.pt/alugar-apartamentos/{slug}/" + (f"?pn={pg}" if pg > 1 else "")
        status, _, html_txt = polite_fetch_text(
            url, timeout=12, headers={"Accept-Language": "pt-PT,pt;q=0.9"}
        )
        if status != 200 or not html_txt:
            break

        parts = html_txt.split('class="property-info-content"')
        if len(parts) <= 1:
            break
        for idx in range(1, len(parts)):
            prev_block = parts[idx - 1][-1800:]
            cur_block = parts[idx][:2600]

            link_m = re.search(r"l=(https://casa\.sapo\.pt/[^\"&<>]+)", cur_block)
            if not link_m:
                continue
            full_url = html_lib.unescape(urllib.parse.unquote(link_m.group(1))).split("?")[0]
            if full_url in seen_urls:
                continue

            imgs = [
                html_lib.unescape(u)
                for u in re.findall(r'https://media\.casasapo\.pt/[^\s"\'<>]+\.(?:jpg|jpeg|webp)', prev_block, re.I)
            ]
            if not imgs:
                continue

            txt = re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<[^>]+>", " | ", cur_block)))
            price_m = re.search(r"alugar\s*\|\s*(\d[\d.]*)\s*€", txt, re.I) or re.search(r"(\d[\d.]*)\s*€", txt)
            rent_eur = _parse_eu_price(price_m.group(1)) if price_m else 0.0
            if rent_eur < 250 or rent_eur > 15000:
                continue

            t_m = re.search(r"\bT(\d)\b", txt, re.I)
            bedrooms = int(t_m.group(1)) if t_m else -1
            rooms = (bedrooms + 1) if bedrooms >= 0 else 1
            ar_m = re.search(r"(\d{2,4})\s*m(?:²|2)", txt, re.I)
            area_m2 = int(ar_m.group(1)) if ar_m else 0

            segs = [s.strip() for s in txt.split("|") if s.strip() and not s.strip().startswith(">")]
            title = segs[0] if segs else f"Apartamento em {info['name']}"
            address = segs[1] if len(segs) > 1 and "€" not in segs[1] else info["name"]
            district = address.split(",")[0].strip() if "," in address else address
            desc = " · ".join(segs[:4])

            lat, lng = _resolve_district_coords(cid, district, address, info["lat"], info["lng"], full_url)
            pt = _classify_national_pt(title, desc, bedrooms=bedrooms if bedrooms >= 0 else None, rooms=rooms, area_m2=area_m2)

            flat = _local_flat(
                flat_id=id_start + len(pool),
                city_id=cid,
                provider="Casa Sapo",
                title=f"{title} · {district}",
                url=full_url,
                lat=lat,
                lng=lng,
                district=district,
                address=address,
                rooms=rooms,
                area_m2=area_m2,
                rent_eur=rent_eur,
                cc="PT",
                photos=list(dict.fromkeys(imgs))[:6],
                description=desc,
                property_type=pt,
            )
            if flat:
                seen_urls.add(full_url)
                pool.append(flat)
        if len(pool) >= max_items:
            break

    if pool:
        cache_set(pool_key, pool)
        return _filter_national_pool(
            pool, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )
    return []


# ---------------------------------------------------------------------------
# 16. Kamernet (Netherlands - NL) — __NEXT_DATA__ findListingsResponse
# ---------------------------------------------------------------------------
def fetch_kamernet_nl(
    city_id: str,
    max_eur: float = 2500.0,
    min_rooms: int = 1,
    property_type: str = "entire",
    max_items: int = 50,
    id_start: int = 18500,
    check_in: str = "",
    flex_days: int = 0,
) -> List[Dict[str, Any]]:
    """Fetch public Kamernet listings via __NEXT_DATA__ (NL, all property types, pages 1-2)."""
    cid = (city_id or "").lower().strip()
    pt_norm = _normalize_property_type(property_type)
    info = get_city_info(cid)
    if not info or info["cc"] != "NL":
        return []

    rm_req = max(1, int(min_rooms or 1))
    pb = _price_bucket(max_eur)
    pool_key = f"kamernet:v10:{cid}:{pt_norm}:{rm_req}:{pb}"
    cached = cache_get(pool_key)
    if isinstance(cached, list) and cached:
        return _filter_national_pool(
            cached, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )

    if is_circuit_open("https://kamernet.nl/"):
        return []

    slug = re.sub(r"[^a-z0-9]+", "-", _norm_geo_token(info["name"])).strip("-")
    cat = {"entire": "properties", "studio": "studios", "privateRoom": "rooms", "residence": "rooms"}.get(pt_norm, "properties")
    pool: List[Dict[str, Any]] = []
    seen_ids = set()

    for pg in (1, 2):
        url = f"https://kamernet.nl/en/for-rent/{cat}-{slug}" + (f"?pageNo={pg}" if pg > 1 else "")
        status, _, html_txt = polite_fetch_text(
            url, timeout=12, headers={"Accept-Language": "en-US,en;q=0.9"}
        )
        if status != 200 or not html_txt:
            break
        nd = _extract_next_data(html_txt)
        tpp = (((nd or {}).get("props") or {}).get("pageProps") or {}).get("targetPageProps") or {}
        flr = tpp.get("findListingsResponse") or {}
        batch = list(flr.get("listings") or []) + list(flr.get("topAdListings") or [])
        if not batch:
            break
        for it in batch:
            if not isinstance(it, dict):
                continue
            lid = str(it.get("listingId") or "").strip()
            if not lid or lid in seen_ids:
                continue
            rent_eur = _parse_float_safe(it.get("totalRentalPrice"), 0.0)
            if rent_eur < 250 or rent_eur > 12000:
                continue
            img = str(it.get("fullPreviewImageUrl") or it.get("thumbnailUrl") or "").strip()
            if not img.startswith("http"):
                continue
            lt = _parse_int_safe(it.get("listingType"), 1)
            if lt == 2:
                item_pt, url_type, label = "entire", "apartment", "Apartment"
            elif lt == 4:
                item_pt, url_type, label = "studio", "studio", "Studio"
            else:
                item_pt, url_type, label = "privateRoom", "room", "Room"
            if pt_norm == "entire" and item_pt == "privateRoom" and lt == 1:
                # Kamernet properties-* mixes rooms & apartments; respect user filter cleanly
                pass
            street = str(it.get("street") or "").strip()
            street_slug = str(it.get("streetSlug") or "street").strip()
            city_slug = str(it.get("citySlug") or slug).strip()
            city_lbl = str(it.get("city") or info["name"]).strip()
            area_m2 = _parse_int_safe(it.get("surfaceArea"), 0)
            rooms = 1 if item_pt in ("privateRoom", "studio") else max(1, min(4, (area_m2 // 28) if area_m2 >= 56 else 1))
            avail = _normalize_iso_date(it.get("availabilityStartDate"))
            utils_inc = bool(it.get("utilitiesIncluded", False))
            full_url = f"https://kamernet.nl/en/for-rent/{url_type}-{city_slug}/{street_slug}/{url_type}-{lid}"
            title = f"{label} · {street or city_lbl}"
            address = f"{street}, {city_lbl}" if street else city_lbl
            lat, lng = _resolve_district_coords(cid, street, address, info["lat"], info["lng"], lid)
            flat = _local_flat(
                flat_id=id_start + len(pool),
                city_id=cid,
                provider="Kamernet",
                title=title,
                url=full_url,
                lat=lat,
                lng=lng,
                district=street or city_lbl,
                address=address,
                rooms=rooms,
                area_m2=area_m2,
                rent_eur=rent_eur,
                bills_eur=0.0 if utils_inc else round(min(180.0, max(50.0, rent_eur * 0.10)), 2),
                cc="NL",
                photos=[img],
                description=f"{label} in {address} via Kamernet ({'utilities included' if utils_inc else 'utilities extra'}).",
                furnished=_parse_int_safe(it.get("furnishingId"), 0) >= 2,
                property_type=item_pt,
                fee_label="0,00 € (Portal local)",
                available_from=avail,
            )
            if flat:
                seen_ids.add(lid)
                pool.append(flat)
        if len(batch) < 12 or len(pool) >= max_items:
            break

    if pool:
        cache_set(pool_key, pool)
        return _filter_national_pool(
            pool, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )
    return []


# ---------------------------------------------------------------------------
# 17. Daft.ie (Ireland - IE) — __NEXT_DATA__ props.pageProps.listings
# ---------------------------------------------------------------------------
def fetch_daft_ie(
    city_id: str,
    max_eur: float = 3500.0,
    min_rooms: int = 1,
    property_type: str = "entire",
    max_items: int = 45,
    id_start: int = 19000,
    check_in: str = "",
    flex_days: int = 0,
) -> List[Dict[str, Any]]:
    """Fetch public Daft.ie rental listings via __NEXT_DATA__ (IE, exact GPS, pages 1-2)."""
    cid = (city_id or "").lower().strip()
    pt_norm = _normalize_property_type(property_type)
    info = get_city_info(cid)
    if not info or info["cc"] != "IE":
        return []

    slug = _DAFT_SLUGS.get(cid)
    if not slug:
        slug = f"{re.sub(r'[^a-z0-9]+', '-', _norm_geo_token(info['name'])).strip('-')}-city"

    rm_req = max(1, int(min_rooms or 1))
    pb = _price_bucket(max_eur)
    pool_key = f"daft:v10:{cid}:{pt_norm}:{rm_req}:{pb}"
    cached = cache_get(pool_key)
    if isinstance(cached, list) and cached:
        return _filter_national_pool(
            cached, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )

    if is_circuit_open("https://www.daft.ie/"):
        return []

    base_path = "sharing" if pt_norm in ("privateRoom", "residence") else "property-for-rent"
    pool: List[Dict[str, Any]] = []
    seen_ids = set()

    for off in (0, 20):
        params: Dict[str, Any] = {}
        if off > 0:
            params["from"] = off
            params["pageSize"] = 20
        if max_eur and max_eur > 0:
            params["rentalPrice_to"] = int(round(max_eur * 1.15))
        if pt_norm == "entire" and rm_req >= 2:
            params["numBeds_from"] = rm_req
        qs = f"?{urllib.parse.urlencode(params)}" if params else ""
        url = f"https://www.daft.ie/{base_path}/{slug}{qs}"

        status, _, html_txt = polite_fetch_text(
            url, timeout=12, headers={"Accept-Language": "en-IE,en;q=0.9"}
        )
        if status != 200 or not html_txt:
            break
        nd = _extract_next_data(html_txt)
        listings = (((nd or {}).get("props") or {}).get("pageProps") or {}).get("listings") or []
        if not listings:
            break
        for wrap in listings:
            it = (wrap or {}).get("listing") if isinstance(wrap, dict) else None
            if not isinstance(it, dict):
                continue
            lid = str(it.get("id") or "").strip()
            if not lid or lid in seen_ids:
                continue
            price_str = str(it.get("price") or "")
            rent_eur = _parse_eu_price(price_str)
            if rent_eur <= 0:
                continue
            if "week" in price_str.lower():
                rent_eur = round(rent_eur * (52.0 / 12.0), 2)
            if rent_eur < 300 or rent_eur > 15000:
                continue
            imgs_raw = ((it.get("media") or {}).get("images")) or []
            photos: List[str] = []
            for im in imgs_raw:
                if isinstance(im, dict):
                    pu = str(im.get("size720x480") or im.get("size600x600") or im.get("size400x300") or "").strip()
                    if pu.startswith("http") and pu not in photos:
                        photos.append(pu)
            if not photos:
                continue
            title = _strip_html(str(it.get("title") or info["name"]))
            beds_raw = str(it.get("numBedrooms") or "")
            bm = re.search(r"(\d+)", beds_raw)
            rooms = max(1, int(bm.group(1))) if bm else 1
            if rooms > 12:
                rooms = 1
            coords = ((it.get("point") or {}).get("coordinates")) or []
            if isinstance(coords, list) and len(coords) >= 2:
                lng, lat = _parse_float_safe(coords[0], 0.0), _parse_float_safe(coords[1], 0.0)
            else:
                lat, lng = 0.0, 0.0
            if not lat or not lng:
                lat, lng = _resolve_district_coords(cid, title, title, info["lat"], info["lng"], lid)
            seo_p = str(it.get("seoFriendlyPath") or f"/for-rent/{lid}")
            full_url = f"https://www.daft.ie{seo_p}" if seo_p.startswith("/") else seo_p
            district = title.split(",")[-1].strip() if "," in title else info["name"]
            raw_pt = str(it.get("propertyType") or "")
            item_pt = "privateRoom" if pt_norm in ("privateRoom", "residence") else _classify_national_pt(title, raw_pt, rooms=rooms, raw_type=raw_pt)
            flat = _local_flat(
                flat_id=id_start + len(pool),
                city_id=cid,
                provider="Daft.ie",
                title=title,
                url=full_url,
                lat=lat,
                lng=lng,
                district=district,
                address=title,
                rooms=1 if item_pt == "privateRoom" else rooms,
                area_m2=0,
                rent_eur=rent_eur,
                cc="IE",
                photos=photos[:10],
                description=f"{raw_pt or 'Rental'} · {title}",
                property_type=item_pt,
                fee_label="0,00 € (Portal local)",
            )
            if flat:
                seen_ids.add(lid)
                pool.append(flat)
        if len(listings) < 15 or len(pool) >= max_items:
            break

    if pool:
        cache_set(pool_key, pool)
        return _filter_national_pool(
            pool, max_eur, rm_req, max_items, id_start,
            property_type=pt_norm, check_in=check_in, flex_days=flex_days,
        )
    return []


# ---------------------------------------------------------------------------
# Single Orchestrator Entry Point for europe_providers.py
# ---------------------------------------------------------------------------
def get_national_tasks(
    city_id: str,
    max_eur: float,
    min_rooms: int,
    property_type: str = "entire",
    check_in: str = "",
    flex_days: int = 0,
) -> Dict[str, Callable[[], List[Dict[str, Any]]]]:
    """Return ``{provider_name: callable}`` for all national portals serving ``city_id``."""
    cid = (city_id or "").lower().strip()
    pt_norm = _normalize_property_type(property_type)
    info = get_city_info(cid)
    if not info:
        return {}

    cc = info["cc"]
    is_room = pt_norm in ("privateRoom", "residence")
    tasks: Dict[str, Callable[[], List[Dict[str, Any]]]] = {}

    if cc == "DE" and cid in _KLEINANZEIGEN_LOCS:
        tasks["Kleinanzeigen"] = lambda: fetch_kleinanzeigen_de(
            cid, max_eur=max_eur, min_rooms=min_rooms, property_type=pt_norm,
            check_in=check_in, flex_days=flex_days,
        )
    if cc == "NL":
        tasks["Kamernet"] = lambda: fetch_kamernet_nl(
            cid, max_eur=max_eur, min_rooms=min_rooms, property_type=pt_norm,
            check_in=check_in, flex_days=flex_days,
        )
    if cc == "IE":
        tasks["Daft.ie"] = lambda: fetch_daft_ie(
            cid, max_eur=max_eur, min_rooms=min_rooms, property_type=pt_norm,
            check_in=check_in, flex_days=flex_days,
        )

    if is_room:
        return tasks

    if cc == "ES":
        tasks["Habitaclia"] = lambda: fetch_habitaclia_es(
            cid, max_eur=max_eur, min_rooms=min_rooms, property_type=pt_norm,
            check_in=check_in, flex_days=flex_days,
        )
    if cc == "FR":
        tasks["Bien'ici"] = lambda: fetch_bienici_fr(
            cid, max_eur=max_eur, min_rooms=min_rooms, property_type=pt_norm,
            check_in=check_in, flex_days=flex_days,
        )
    if cc == "PT":
        tasks["Imovirtual"] = lambda: fetch_imovirtual_pt(
            cid, max_eur=max_eur, min_rooms=min_rooms, property_type=pt_norm,
            check_in=check_in, flex_days=flex_days,
        )
        if cid in _CASASAPO_SLUGS:
            tasks["Casa Sapo"] = lambda: fetch_casasapo_pt(
                cid, max_eur=max_eur, min_rooms=min_rooms, property_type=pt_norm,
                check_in=check_in, flex_days=flex_days,
            )
    if cc == "AT":
        tasks["Willhaben"] = lambda: fetch_willhaben_at(
            cid, max_eur=max_eur, min_rooms=min_rooms, property_type=pt_norm,
            check_in=check_in, flex_days=flex_days,
        )
    if cc == "GB" and cid in _RIGHTMOVE_REGIONS:
        tasks["Rightmove"] = lambda: fetch_rightmove_uk(
            cid, max_eur=max_eur, min_rooms=min_rooms, property_type=pt_norm,
            check_in=check_in, flex_days=flex_days,
        )
    if cc == "BE":
        tasks["Immoweb"] = lambda: fetch_immoweb_be(
            cid, max_eur=max_eur, min_rooms=min_rooms, property_type=pt_norm,
            check_in=check_in, flex_days=flex_days,
        )
    if cc == "CZ":
        tasks["Bezrealitky"] = lambda: fetch_bezrealitky_cz(
            cid, max_eur=max_eur, min_rooms=min_rooms, property_type=pt_norm,
            check_in=check_in, flex_days=flex_days,
        )
    if cc == "DE":
        tasks["Immowelt"] = lambda: fetch_immowelt_de(
            cid, max_eur=max_eur, min_rooms=min_rooms, property_type=pt_norm,
            check_in=check_in, flex_days=flex_days,
        )
    if cc == "NL":
        tasks["Huurwoningen"] = lambda: fetch_huurwoningen_nl(
            cid, max_eur=max_eur, min_rooms=min_rooms, property_type=pt_norm,
            check_in=check_in, flex_days=flex_days,
        )
    if cc == "IT" and cid in _TECNOCASA_PATHS:
        tasks["Tecnocasa"] = lambda: fetch_tecnocasa_it(
            cid, max_eur=max_eur, min_rooms=min_rooms, property_type=pt_norm,
            check_in=check_in, flex_days=flex_days,
        )
    if cc == "DK":
        tasks["BoligPortal"] = lambda: fetch_boligportal_dk(
            cid, max_eur=max_eur, min_rooms=min_rooms, property_type=pt_norm,
            check_in=check_in, flex_days=flex_days,
        )
    if cc == "HU":
        tasks["Alberlet.hu"] = lambda: fetch_alberlet_hu(
            cid, max_eur=max_eur, min_rooms=min_rooms, property_type=pt_norm,
            check_in=check_in, flex_days=flex_days,
        )
    if cid in _WUNDERFLATS_SLUGS:
        tasks["Wunderflats"] = lambda: fetch_wunderflats_eu(
            cid, max_eur=max_eur, min_rooms=min_rooms, property_type=pt_norm,
            check_in=check_in, flex_days=flex_days,
        )

    return tasks
