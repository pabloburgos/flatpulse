"""FlatEU Pan-European Housing Aggregation Layer (polite, cache-backed, official-API-ready).

Provides:
- 2-tier TTL cache (in-memory dict + persistent JSON disk cache at data/search_cache.json, TTL 1800s)
- Per-domain polite rate limiter (min 0.35s between requests) & 10-minute circuit breaker on HTTP 403/429/503
- Optional official partner/affiliate API hooks (HOUSINGANYWHERE_API_KEY, SPOTAHOME_FEED_URL, UNIPLACES_API_KEY)
- Public SSR connectors for HousingAnywhere and Pepe Housing with transparent fee/commission math
- Pan-European city registry (EUROPE_CITY_SLUGS: 80 cities across 32 countries) + partner deep-link builder

No CAPTCHA or anti-bot bypassing is ever performed.
"""
from __future__ import annotations

import gzip
import html as html_lib
import json
import os
import re
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Dict, List, Optional, Tuple

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(APP_DIR, "data")
CACHE_PATH = os.path.join(DATA_DIR, "search_cache.json")

EUR_RATE = 0.2267  # 1 PLN -> EUR (kept in sync with build_data.py / app.js)
CACHE_TTL_SEC = 1800
SITEMAP_TTL_SEC = 21600  # 6 hours for sitemap index cache
MIN_DOMAIN_GAP_SEC = 0.55
CIRCUIT_BREAKER_SEC = 600  # 10 minutes
CIRCUIT_BREAKER_CODES = {403, 429, 503}

POLITE_USER_AGENT = "FlatEUComparator/1.0 (polite housing aggregator; +https://pabloburgos.github.io/flatpulse/)"
SSL_CTX = ssl.create_default_context()

# Optional official B2B / affiliate feed environment variables (also loaded dynamically from partner_keys.json)
HOUSINGANYWHERE_API_KEY = os.environ.get("HOUSINGANYWHERE_API_KEY", "").strip()
SPOTAHOME_FEED_URL = os.environ.get("SPOTAHOME_FEED_URL", "").strip()
UNIPLACES_API_KEY = os.environ.get("UNIPLACES_API_KEY", "").strip()
IDEALISTA_API_KEY = os.environ.get("IDEALISTA_API_KEY", "").strip()
IDEALISTA_API_SECRET = os.environ.get("IDEALISTA_API_SECRET", "").strip()


def _get_partner_keys() -> Dict[str, str]:
    """Read partner API keys dynamically from cache_db (env + partner_keys.json)."""
    try:
        import cache_db
        keys = cache_db.load_partner_keys()
        if isinstance(keys, dict):
            return {k: str(v or "").strip() for k, v in keys.items()}
    except Exception:
        pass
    return {
        "HOUSINGANYWHERE_API_KEY": os.environ.get("HOUSINGANYWHERE_API_KEY", "").strip() or HOUSINGANYWHERE_API_KEY,
        "SPOTAHOME_FEED_URL": os.environ.get("SPOTAHOME_FEED_URL", "").strip() or SPOTAHOME_FEED_URL,
        "UNIPLACES_API_KEY": os.environ.get("UNIPLACES_API_KEY", "").strip() or UNIPLACES_API_KEY,
        "IDEALISTA_API_KEY": os.environ.get("IDEALISTA_API_KEY", "").strip() or IDEALISTA_API_KEY,
        "IDEALISTA_API_SECRET": os.environ.get("IDEALISTA_API_SECRET", "").strip() or IDEALISTA_API_SECRET,
    }


# ---------------------------------------------------------------------------
# 2-Tier TTL Cache (in-memory + persistent JSON disk cache)
# ---------------------------------------------------------------------------
_CACHE_LOCK = threading.Lock()
_MEM_CACHE: Dict[str, Dict[str, Any]] = {}
_DISK_LOADED = False


def _load_disk_cache_locked() -> None:
    global _DISK_LOADED
    if _DISK_LOADED:
        return
    _DISK_LOADED = True
    try:
        if os.path.exists(CACHE_PATH):
            with open(CACHE_PATH, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if isinstance(raw, dict):
                now = time.time()
                for k, entry in raw.items():
                    if isinstance(entry, dict) and "ts" in entry and "data" in entry:
                        ttl = float(entry.get("ttl", CACHE_TTL_SEC))
                        if (now - float(entry["ts"])) < ttl:
                            _MEM_CACHE[k] = entry
    except Exception:
        # Ignore corrupted or unreadable cache file gracefully
        pass


def _save_disk_cache_locked() -> None:
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        now = time.time()
        fresh = {
            k: v for k, v in _MEM_CACHE.items()
            if isinstance(v, dict) and (now - float(v.get("ts", 0))) < float(v.get("ttl", CACHE_TTL_SEC))
        }
        tmp_path = f"{CACHE_PATH}.tmp.{os.getpid()}.{threading.get_ident()}"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(fresh, f, ensure_ascii=False)
        os.replace(tmp_path, CACHE_PATH)
    except Exception:
        pass


def cache_get(key: str, ttl: int = CACHE_TTL_SEC) -> Optional[Any]:
    """Read an entry from memory cache, falling back to persisted disk cache loaded on demand."""
    with _CACHE_LOCK:
        _load_disk_cache_locked()
        entry = _MEM_CACHE.get(key)
        if not entry:
            return None
        entry_ttl = min(ttl, int(entry.get("ttl", CACHE_TTL_SEC)))
        if (time.time() - float(entry.get("ts", 0))) >= entry_ttl:
            _MEM_CACHE.pop(key, None)
            return None
        return entry.get("data")


def cache_set(key: str, data: Any, ttl: int = CACHE_TTL_SEC) -> None:
    """Write an entry to both memory and persistent JSON disk cache."""
    with _CACHE_LOCK:
        _load_disk_cache_locked()
        _MEM_CACHE[key] = {"ts": time.time(), "ttl": ttl, "data": data}
        _save_disk_cache_locked()


def cache_entry_count() -> int:
    """Return number of live (non-expired) cache entries across both tiers."""
    with _CACHE_LOCK:
        _load_disk_cache_locked()
        now = time.time()
        expired = [
            k for k, v in _MEM_CACHE.items()
            if not isinstance(v, dict) or (now - float(v.get("ts", 0))) >= float(v.get("ttl", CACHE_TTL_SEC))
        ]
        for k in expired:
            _MEM_CACHE.pop(k, None)
        return len(_MEM_CACHE)


# ---------------------------------------------------------------------------
# Per-Domain Polite Rate Limiter & 10-Minute Circuit Breaker
# ---------------------------------------------------------------------------
_HOST_LOCK = threading.Lock()
_HOST_LAST_TS: Dict[str, float] = {}
_HOST_OPEN_UNTIL: Dict[str, float] = {}


def _extract_host(url: str) -> str:
    try:
        return (urllib.parse.urlparse(url).hostname or "").lower()
    except Exception:
        return ""


def is_circuit_open(url: str) -> bool:
    host = _extract_host(url)
    if not host:
        return False
    with _HOST_LOCK:
        open_until = _HOST_OPEN_UNTIL.get(host, 0.0)
        if open_until > time.time():
            return True
        if open_until:
            _HOST_OPEN_UNTIL.pop(host, None)
        return False


def trip_circuit(url: str, status_code: Optional[int] = None) -> None:
    host = _extract_host(url)
    if not host:
        return
    with _HOST_LOCK:
        _HOST_OPEN_UNTIL[host] = time.time() + CIRCUIT_BREAKER_SEC
    if status_code:
        print(f"[europe_providers] Circuit breaker OPEN for {host} (HTTP {status_code}, cooldown {CIRCUIT_BREAKER_SEC}s)")


def get_circuit_status() -> Dict[str, int]:
    """Return hosts currently in circuit-breaker cooldown and remaining seconds."""
    now = time.time()
    with _HOST_LOCK:
        return {
            host: int(round(until - now))
            for host, until in _HOST_OPEN_UNTIL.items()
            if until > now
        }


def _wait_for_domain_slot(host: str, min_gap: float = MIN_DOMAIN_GAP_SEC) -> None:
    while True:
        with _HOST_LOCK:
            now = time.time()
            last = _HOST_LAST_TS.get(host, 0.0)
            wait = min_gap - (now - last)
            if wait <= 0:
                _HOST_LAST_TS[host] = now
                return
        time.sleep(min(wait, min_gap))


def polite_fetch_text(
    url: str,
    timeout: int = 10,
    headers: Optional[Dict[str, str]] = None,
    accept: str = "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
) -> Tuple[Optional[int], str, str]:
    """Perform a polite HTTP GET respecting per-host rate limiting and circuit breaker.

    Returns (status_code_or_None, final_url, decoded_text). Never raises.
    """
    host = _extract_host(url)
    if not host or is_circuit_open(url):
        return None, url, ""

    _wait_for_domain_slot(host)

    hdrs = {
        "User-Agent": POLITE_USER_AGENT,
        "Accept": accept,
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate",
    }
    if headers:
        hdrs.update(headers)

    try:
        req = urllib.request.Request(url, headers=hdrs)
        with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as resp:
            status = getattr(resp, "status", resp.getcode())
            final_url = resp.geturl()
            raw = resp.read()
            if (resp.info().get("Content-Encoding") or "").lower() == "gzip":
                raw = gzip.decompress(raw)
            return int(status), final_url, raw.decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        if e.code in CIRCUIT_BREAKER_CODES:
            trip_circuit(url, e.code)
        return int(e.code), url, ""
    except Exception:
        return None, url, ""


def polite_fetch_json(
    url: str,
    timeout: int = 10,
    headers: Optional[Dict[str, str]] = None,
) -> Optional[Any]:
    """Fetch and decode JSON politely; returns None on block, timeout, or invalid JSON."""
    status, _, txt = polite_fetch_text(
        url,
        timeout=timeout,
        headers=headers,
        accept="application/json,text/plain;q=0.8,*/*;q=0.5",
    )
    if status != 200 or not txt:
        return None
    try:
        return json.loads(txt)
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Transparent Commission & Booking Fee Math
# ---------------------------------------------------------------------------
def compute_booking_fee(provider: str, monthly_eur: float, cc: str = "PL") -> Tuple[float, int]:
    """Compute transparent platform booking/protection fee in (EUR, PLN).

    - HousingAnywhere: 30.00 EUR in NL, else max(175.00, 25% of monthly rent EUR)
    - Pepe Housing: 28% of monthly rent EUR
    - Flatio: ~10% of monthly rent EUR (service fee)
    - Spotahome: 25% of monthly rent EUR (booking fee)
    - Uniplaces: 25% of monthly rent EUR (booking fee)
    - Pisos.com / Flatfox: 0.00 EUR (local portal, no platform booking fee)
    """
    m_eur = max(0.0, float(monthly_eur or 0.0))
    cc_u = (cc or "").upper()
    if provider == "HousingAnywhere":
        fee_eur = 30.0 if cc_u == "NL" else max(175.0, round(m_eur * 0.25, 2))
    elif provider == "Pepe Housing":
        fee_eur = round(m_eur * 0.28, 2)
    elif provider == "Flatio":
        fee_eur = round(m_eur * 0.10, 2)
    elif provider in ("Spotahome", "Uniplaces"):
        fee_eur = round(m_eur * 0.25, 2)
    else:
        fee_eur = 0.0
    fee_pln = int(round(fee_eur / EUR_RATE)) if fee_eur > 0 else 0
    return fee_eur, fee_pln


CHF_TO_EUR = 1.06


def _normalize_property_type(pt: Optional[str]) -> str:
    raw = str(pt or "entire").strip()
    low = raw.lower()
    if low in ("privateroom", "private_room", "room", "bedroom"):
        return "privateRoom"
    if low in ("studio", "estudio"):
        return "studio"
    if low in ("residence", "residencia", "student_residence"):
        return "residence"
    if low == "all":
        return "all"
    return "entire"


def _jitter_coords(lat: float, lng: float, seed_str: str) -> Tuple[float, float]:
    """Small deterministic offset (~150-900m) when a portal omits exact GPS coords."""
    h = 2166136261
    for ch in str(seed_str or ""):
        h = ((h ^ ord(ch)) * 16777619) & 0xFFFFFFFF
    angle = (h % 360) * 0.017453292519943295
    dist = 0.002 + ((h >> 8) % 100) * 0.00012
    import math
    return round(float(lat) + math.sin(angle) * dist, 6), round(float(lng) + math.cos(angle) * dist * 1.35, 6)


_PRIVATE_ROOM_RX = re.compile(
    r"(?:\bprivate\s+room\b|\bshared\s+(?:flat|apartment|house|room|bathroom|kitchen)\b|"
    r"\bdouble\s+in\s+double\s+bedroom\b|\bbedroom\b.{0,45}\bin\b.{0,20}\b\d+[-\s]?bedroom\b|"
    r"\broom\s+in\s+(?:a\s+)?(?:\d+[-\s]?bed|\d+[-\s]?bedroom|shared|flat|apartment)\b|"
    r"\bsingle\s+room\s+in\b|\bdouble\s+(?:room|bedroom)\s+in\b|\bbed\s+in\s+(?:a\s+)?shared\b|"
    r"\bhabitaci[oó]n\s+(?:privada|en\s+piso\s+compartido|doble\s+en|individual\s+en|suelta)\b|"
    r"\bchambre\s+(?:privative|priv[eé]e|en\s+colocation)\b|\bsalle\s+de\s+bain\s+partag|\bcolocation\b|"
    r"\bstanza\s+(?:singola|doppia|privata)\b|\bposto\s+letto\b|\bwg[-\s]?zimmer\b|"
    r"\bpok[oó]j\s+(?:dla|do\s+wynaj|w\s+mieszkaniu)\b|wynajm[a-ząćęłńóśźż]*\s+poko[ij]|"
    r"\bquarto\s+(?:privado|em\s+apartamento)\b)",
    re.I,
)

# High-precision regex for multi-room ads that actually rent EACH ROOM SEPARATELY
# (checked unconditionally even when rooms >= 2 and area_m2 >= 35).
_SEPARATE_ROOM_RENTAL_RX = re.compile(
    r"(?:"
    r"ka[żz]dy\s+pok[oó]j\s+(?:jest\s+)?(?:wynajmowany|do\s+wynaj[ęe]cia|wynaj[ęe]ty)(?:\s+jest)?\s+osobno|"
    r"op[łl]aty\s+za\s+pok[oó]j|"
    r"\b\d[\d\s.,]*\s*(?:z[łl]|pln|eur|€)\s*(?:/\s*mies[^\n]{0,24}|miesi[ęe]cznie|al\s+mes)?\s*za\s+(?:1\s+|jeden\s+)?pok[oó]j\b|"
    r"cena\s+za\s+(?:1\s+|jeden\s+)?pok[oó]j|"
    r"wynajm[a-ząćęłńóśźż]*\s+(?:na\s+pokoje|pokoje\s+osobno|pokoje\s+w\s+mieszkaniu)|"
    r"wynajem\s+na\s+pokoje|"
    r"pokoje\s+(?:na\s+wynajem|do\s+wynaj[ęe]cia\s+osobno)|"
    r"wynajm[a-ząćęłńóśźż]*\s+(?:niezale[żz]ny|jednoosobow\w*|dwuosobow\w*|ma[łl]y|du[żz]y|jasny|umeblowany)\s+pok[oó]j|"
    r"zamykan[yaeę]\s+na\s+klucz|"
    r"pok[oó]j\s*[:\-]\s*(?:[-–•]\s*)?\d{1,2}\s*m[2²]?\s*,?\s*jednoosobow|"
    r"pok[oó]j\s+z\s+balkonem\s+jest\s+ju[żz]\s+wynaj[ęe]ty|"
    r"wsp[oó]lny\s+salon\s+i\s+kuchni|"
    r"wsp[oó]lna\s+kuchnia\s+i\s+[łl]azienk|"
    r"do\s+wsp[oó]lnego\s+u[żz]ytku|"
    r"each\s+room\s+(?:is\s+)?rented\s+separately|"
    r"rooms?\s+rented\s+(?:separately|individually)|"
    r"per\s+room\s*(?:/\s*month|per\s+month|monthly)|"
    r"shared\s+(?:living\s+room|kitchen|bathroom|laundry|washing\s+machine)|"
    r"pro\s+zimmer|zimmer\s+(?:einzeln|separat)\s+vermiet|"
    r"por\s+habitaci[oó]n|"
    r"cada\s+habitaci[oó]n\s+se\s+alquila\s+por\s+separado|"
    r"habitaciones?\s+(?:por\s+separado|individuales)\s+en\s+piso\s+compartido|"
    r"chambre\s+individuelle|"
    r"a\s+stanza|stanza\s+singola\s+in\s+appartamento\s+condiviso"
    r")",
    re.I,
)

_STUDIO_RX = re.compile(
    r"\b(?:peque[nñ]o\s+estudio|estudio|studio|loft\s+di[aá]fano|kawalerka|monolocale|bedsit)\b",
    re.I,
)

_SALON_RX = re.compile(
    r"\b(?:sal[oó]n|salon|living\s+room|pok[oó]j\s+dzienny|soggiorno|wohnzimmer)\b",
    re.I,
)


def _is_physically_sane(rooms: int, area_m2: int, property_type: str) -> bool:
    """Reject physically impossible layouts (e.g. 20 m² · 5 hab. or 40 rooms building count)."""
    pt = _normalize_property_type(property_type)
    rm = int(rooms or 0)
    if pt != "privateRoom" and rm > 12:
        return False
    if pt == "entire":
        if rm >= 2 and int(area_m2 or 0) > 0 and int(area_m2) < rm * 12:
            return False
    return True


def _matches_property_type(item_pt: str, requested_pt: str) -> bool:
    req = _normalize_property_type(requested_pt)
    if req == "all":
        return True
    cur = _normalize_property_type(item_pt)
    if req == "entire":
        return cur == "entire"
    if req == "privateRoom":
        return cur == "privateRoom"
    if req == "studio":
        return cur == "studio"
    if req == "residence":
        return cur in ("residence", "privateRoom", "studio")
    return True


LIVING_ROOM_COUNTED_CCS = {
    "PL", "DE", "AT", "CH", "FR", "CZ", "SK", "HU",
    "NL", "BE", "SE", "DK", "NO", "FI", "RO", "BG", "HR", "SI", "RS",
}

_NUM_WORD_MAP = {
    "1": 1, "one": 1, "jeden": 1, "jedna": 1, "jednej": 1, "jednego": 1, "un": 1, "una": 1, "ein": 1, "eine": 1, "uno": 1, "jeden_cs": 1,
    "2": 2, "two": 2, "dwa": 2, "dwie": 2, "dwóch": 2, "dwoch": 2, "dwu": 2, "deux": 2, "zwei": 2, "dos": 2, "due": 2,
    "3": 3, "three": 3, "trzy": 3, "trzech": 3, "trois": 3, "drei": 3, "tres": 3, "tre": 3,
    "4": 4, "four": 4, "cztery": 4, "czterech": 4, "quatre": 4, "vier": 4, "cuatro": 4, "quattro": 4,
    "5": 5, "five": 5, "pięć": 5, "piec": 5, "pięciu": 5, "pieciu": 5, "cinq": 5, "fünf": 5, "funf": 5, "cinco": 5, "cinque": 5,
    "6": 6, "six": 6, "sześć": 6, "szesc": 6, "sześciu": 6, "sechs": 6, "seis": 6, "sei": 6,
}
_NUM_PAT = r"(\d|one|two|three|four|five|six|jeden|jedna|jednej|jednego|dwa|dwie|dw[oó]ch|trzy|trzech|cztery|czterech|pi[ęe][ćc]|pi[ęe]ciu|sze[śs][ćc]|un|una|deux|trois|quatre|cinq|ein|eine|zwei|drei|vier|dos|tres|cuatro|cinco|due|tre|quattro)"

_TITLE_2ROOM_RX = re.compile(
    r"(?:\bdwa\s+pokoje\b|\bdwupokojow|\b2[-\s]?pokojow|\b2\s*pok(?:\.|\b)|\b2[-\s]?zimmer\b|\b2\s*zi\b|\bt2\b|\b2\s*pi[èe]ces\b)",
    re.I,
)
_TITLE_3ROOM_RX = re.compile(
    r"(?:\btrzy\s+pokoje\b|\btrzypokojow|\b3[-\s]?pokojow|\b3\s*pok(?:\.|\b)|\b3[-\s]?zimmer\b|\bt3\b|\b3\s*pi[èe]ces\b)",
    re.I,
)
_PL_SYPIALNIA_RX = re.compile(
    rf"\b{_NUM_PAT}\s+(?:(?:niezale[żz]n\w*|osobn\w*|nieprzechodni\w*|oddzieln\w*|zamykan\w*|przestronn\w*|umeblowan\w*|jasn\w*|du[żz]\w*|ma[łl]\w*|przytuln\w*|pe[łl]nowymiarow\w*)\s*,?\s*){{0,4}}(?:sypialn\w*|pok[oó]j\w*\s+sypialnian\w*)",
    re.I,
)
_PL_IND_ROOMS_RX = re.compile(
    rf"\b{_NUM_PAT}\s+(?:niezale[żz]n\w*|osobn\w*|nieprzechodni\w*|oddzieln\w*|zamykan\w*)\s+(?:niezale[żz]n\w*|nieprzechodni\w*|osobn\w*|oddzieln\w*\s*,?\s*){{0,2}}pok[oó]j\w*",
    re.I,
)
_SALON_PLUS_BED_RX = re.compile(
    rf"(?:salon\w*(?:\s+z\s+aneksem(?:\s+kuchennym)?)?|living\s*room|wohnzimmer|s[ée]jour)\s*(?:\+|i|and|oraz|und|et|con)\s*{_NUM_PAT}\s*(?:(?:niezale[żz]n\w*|osobn\w*|oddzieln\w*|nieprzechodni\w*|separate|private)\s*,?\s*){{0,2}}(?:sypialn\w*|pok[oó]j\w*|bedrooms?|schlafzimmer|chambres?|dormitorios?)",
    re.I,
)
_BED_PLUS_SALON_RX = re.compile(
    rf"\b{_NUM_PAT}\s*(?:(?:niezale[żz]n\w*|osobn\w*|oddzieln\w*|nieprzechodni\w*|separate|private)\s*,?\s*){{0,2}}(?:sypialn\w*|pok[oó]j\w*|bedrooms?|schlafzimmer|chambres?|dormitorios?)\s*(?:\+|i|and|oraz|und|et|con)\s*(?:salon\w*|living\s*room|wohnzimmer|s[ée]jour|pok[oó]j\s+dzienny)",
    re.I,
)
_ENUM_BED_ORD_RX = {
    1: re.compile(r"\b(?:pierwsz\w*\s+sypialn\w*|sypialni[aiąe]\s*(?:nr\.?\s*)?1\b|bedroom\s*(?:#|no\.?\s*)?1\b|first\s+bedroom\b|schlafzimmer\s*1\b|chambre\s*1\b|dormitorio\s*1\b)", re.I),
    2: re.compile(r"\b(?:drug\w*\s+sypialn\w*|sypialni[aiąe]\s*(?:nr\.?\s*)?2\b|bedroom\s*(?:#|no\.?\s*)?2\b|second\s+bedroom\b|schlafzimmer\s*2\b|chambre\s*2\b|dormitorio\s*2\b)", re.I),
    3: re.compile(r"\b(?:trzeci\w*\s+sypialn\w*|sypialni[aiąe]\s*(?:nr\.?\s*)?3\b|bedroom\s*(?:#|no\.?\s*)?3\b|third\s+bedroom\b|schlafzimmer\s*3\b|chambre\s*3\b|dormitorio\s*3\b)", re.I),
    4: re.compile(r"\b(?:czwart\w*\s+sypialn\w*|sypialni[aiąe]\s*(?:nr\.?\s*)?4\b|bedroom\s*(?:#|no\.?\s*)?4\b|fourth\s+bedroom\b|schlafzimmer\s*4\b|chambre\s*4\b|dormitorio\s*4\b)", re.I),
}
_BULLET_BED_LINE_RX = re.compile(
    r"^\s*(?:[-•*–—]|\d+[.)])\s*(?:sypialni\w*|bedroom\b|dormitorio\b|schlafzimmer\b|chambre\b)",
    re.I,
)
_EN_BEDROOM_RX = re.compile(rf"\b{_NUM_PAT}\s+(?:(?:separate|independent|private|spacious|furnished|bright)\s*,?\s*){{0,2}}bedrooms?\b", re.I)
_DE_BEDROOM_RX = re.compile(rf"\b{_NUM_PAT}\s+schlafzimmer\b", re.I)
_FR_BEDROOM_RX = re.compile(rf"\b{_NUM_PAT}\s+chambres?(?:\s+[àa]\s+coucher)?\b", re.I)
_ES_BEDROOM_RX = re.compile(rf"\b{_NUM_PAT}\s+dormitorios?\b", re.I)
_IT_BEDROOM_RX = re.compile(rf"\b{_NUM_PAT}\s+camere?\s+da\s+letto\b", re.I)
_CZ_KK_RX = re.compile(r"\b(\d)\s*\+\s*(?:kk|1)\b", re.I)
_CZ_LOZNICE_RX = re.compile(r"\b(\d)\s+lo[žz]nic", re.I)
_SALON_CUE_RX = re.compile(
    r"(?:\bsalon\w*\b|\bpok[oó]j\s+dzienny\b|\baneks\w*\s+kuchenn|\bliving\s*room\b|\bwohnzimmer\b|\bs[ée]jour\b|\bob[ýy]vac|\bwoonkamer\b|\bvardagsrum\b|\bnappali\b|\bsoggiorno\b)",
    re.I,
)


def _word_to_int(tok: str) -> int:
    return _NUM_WORD_MAP.get(str(tok or "").lower().strip(), 0)


def extract_real_bedrooms(
    title: str,
    desc: str = "",
    rooms: int = 1,
    cc: str = "PL",
    has_salon: bool = False,
) -> Dict[str, Any]:
    """Infer real sleeping bedrooms across European conventions (PL/DE/FR/CZ count living room)."""
    t = str(title or "")
    d = str(desc or "")
    full = f"{t}\n{d}"
    cc_u = str(cc or "PL").upper().strip()
    rm = max(1, int(rooms or 1))

    # Step A: Fix wrong badge counts when title explicitly states fewer rooms
    if rm == 3 and _TITLE_2ROOM_RX.search(t) and not _TITLE_3ROOM_RX.search(t):
        if not re.search(r"\b(?:3|trzy|trzech)\s*(?:sypialn|pokoj|niezale[żz]n)", d, re.I):
            rm = 2

    salon_negated = bool(re.search(r"\b(?:bez\s+salonu|no\s+living\s*room|sin\s+sal[oó]n|ohne\s+wohnzimmer|sans\s+s[ée]jour)\b", full, re.I))
    salon_detected = (not salon_negated) and (bool(has_salon) or bool(_SALON_CUE_RX.search(full)))
    explicit_beds = 0
    verified = False

    # Step B: High-confidence explicit bedroom phrases
    m_cz_kk = _CZ_KK_RX.search(full)
    if m_cz_kk and cc_u in ("CZ", "SK"):
        tot_kk = int(m_cz_kk.group(1))
        if tot_kk >= 2:
            explicit_beds = max(1, tot_kk - 1)
            salon_detected = True
            verified = True

    if not explicit_beds:
        m_sp = _SALON_PLUS_BED_RX.search(full) or _BED_PLUS_SALON_RX.search(full)
        if m_sp:
            n_b = _word_to_int(m_sp.group(1))
            if 1 <= n_b <= 8:
                explicit_beds = n_b
                salon_detected = True
                verified = True

    if not explicit_beds:
        for rx in (_PL_SYPIALNIA_RX, _EN_BEDROOM_RX, _DE_BEDROOM_RX, _FR_BEDROOM_RX, _ES_BEDROOM_RX, _IT_BEDROOM_RX, _CZ_LOZNICE_RX):
            m = rx.search(full)
            if m:
                n_b = _word_to_int(m.group(1))
                if 1 <= n_b <= 8:
                    explicit_beds = n_b
                    verified = True
                    break

    if not explicit_beds:
        # Check enumerated bedrooms: "pierwsza sypialnia ... druga sypialnia ... trzecia sypialnia", "sypialnia 1 / 2 / 3"
        enum_hits = sum(1 for rx in _ENUM_BED_ORD_RX.values() if rx.search(full))
        if enum_hits >= 2:
            explicit_beds = min(enum_hits, 6)
            verified = True
        else:
            # Check distinct bullet/numbered lines describing separate bedrooms
            bullet_hits = sum(1 for ln in full.splitlines() if _BULLET_BED_LINE_RX.search(ln))
            if bullet_hits >= 2:
                explicit_beds = min(bullet_hits, 6)
                verified = True

    if not explicit_beds and cc_u == "PL":
        m_ind = _PL_IND_ROOMS_RX.search(full)
        if m_ind:
            n_i = _word_to_int(m_ind.group(1))
            if 1 <= n_i <= 8:
                # If salon is also explicitly mentioned alongside "N niezależne pokoje", treat N as bedrooms only if N < rm
                if not salon_detected or n_i < rm:
                    explicit_beds = n_i
                    verified = True
                elif salon_negated:
                    explicit_beds = n_i
                    verified = True

    if explicit_beds > 0:
        beds = explicit_beds
        verified = True
        if beds < rm:
            salon_detected = True
        if salon_detected:
            label = f"{beds} dorm. + salón"
        else:
            label = f"{beds} dorm."
    elif cc_u in LIVING_ROOM_COUNTED_CCS:
        if rm >= 4:
            beds = rm - 1
            salon_detected = True
            verified = True
            label = f"{beds} dorm. + salón"
        elif rm >= 2:
            beds = max(1, rm - 1)
            salon_detected = True
            verified = False
            label = f"{rm} hab. · est. {beds} dorm."
        else:
            beds = 1
            verified = True
            label = "1 dorm."
    else:
        beds = rm
        verified = True
        label = f"{beds} dorm."

    return {
        "rooms": rm,
        "bedrooms": beds,
        "bedrooms_verified": bool(verified),
        "has_salon": bool(salon_detected),
        "room_layout_label": label,
    }


_CLASSIFIEDS_PLATFORMS = (
    "otodom", "olx", "adresowo", "gratka", "morizon", "gethome",
    "idealista", "fotocasa", "pisos", "kleinanzeigen", "immowelt",
    "immobiliare", "seloger", "sreality", "funda",
)
_BOOKING_PLATFORMS = ("housinganywhere", "spotahome", "uniplaces", "flatio")

_FIN_NUM_BEFORE_BILLS_RX = re.compile(
    r"(?:\+|plus|oraz|i)\s*(\d[\d\s.,]{1,6})\s*(z[łl]|pln|eur|€)\s*(?:[-–:/]|\s){0,3}"
    r"(?:czynsz\w*\s*(?:administracyjn\w*|do\s+wsp[óo]lnot\w*|do\s+sp[óo][łl]dzieln\w*)?|"
    r"op[łl]at\w*\s*administracyjn\w*|alquiler\s+administrativo|gastos\s+de\s+comunidad|"
    r"comunidad|nebenkosten|betriebskosten|charges\b)",
    re.I,
)
_FIN_LABEL_BEFORE_BILLS_RX = re.compile(
    r"(?:czynsz\s*administracyjn\w*|op[łl]at\w*\s*administracyjn\w*|"
    r"czynsz\s*(?:do\s*)?wsp[óo]lnot\w*|czynsz\s*(?:do\s*)?sp[óo][łl]dzieln\w*|"
    r"dodatkowo\s+czynsz|alquiler\s+administrativo|gastos\s+de\s+comunidad|"
    r"comunidad|nebenkosten|betriebskosten|charges\s+comprises?|"
    r"czynsz\s*(?:wynosi|ok\.?|oko[łl]o|:))"
    r"\D{0,28}?(\d[\d\s.,]{1,6})\s*(z[łl]|pln|eur|€)",
    re.I,
)
_FIN_BILLS_INCLUDED_RX = re.compile(
    r"(?:czynsz\s+administracyjny\s+(?:w\s+cenie|wliczony)|w\s+cenie\s+(?:najmu\s+)?zawart\w*\s+(?:jest\s+)?czynsz|"
    r"brak\s+czynszu|gastos\s+(?:de\s+comunidad\s+)?incluidos|all\s+bills\s+included)",
    re.I,
)
_FIN_PARKING_BEFORE_RX = re.compile(
    r"(?:\+|plus|oraz)\s*(\d[\d\s.,]{1,4})\s*(z[łl]|pln|eur|€)\s*(?:[-–:/]|\s){0,3}(?:za\s+)?"
    r"(?:miejsce\s+(?:postojow\w*|parkingow\w*)|gara[żz]\w*|parking\w*|plaza\s+de\s+(?:aparcamiento|garaje))",
    re.I,
)
_FIN_PARKING_AFTER_RX = re.compile(
    r"(?:miejsce\s+(?:postojow\w*|parkingow\w*)|gara[żz]\w*|parking\w*|plaza\s+de\s+(?:aparcamiento|garaje))"
    r"\D{0,20}?(\d[\d\s.,]{1,4})\s*(z[łl]|pln|eur|€)",
    re.I,
)
_FIN_DEPOSIT_RX = re.compile(
    r"(?:kaucj[aęi]|dep[óo]sito|fianza|kaution|security\s+deposit|deposit)"
    r"\D{0,26}?(\d[\d\s.,]{1,7})\s*(z[łl]|pln|eur|€)",
    re.I,
)
_FIN_DEPOSIT_MULT_RX = re.compile(
    r"(?:kaucj[aęi]|fianza|kaution|deposit)\D{0,24}?(\d(?:[.,]\d)?)\s*[-\s]?"
    r"(?:miesi[ęe]czn|miesi[ęe]c|meses?|months?|monat)",
    re.I,
)
_FIN_ELEC_EXTRA_RX = re.compile(
    r"(?:pr[ąa]d\s*(?:wg|wed[łl]ug|dodatkowo|p[łl]atny|osobno|licznik)|"
    r"energia\s+elektryczn\w*\s*(?:wg|wed[łl]ug|dodatkowo|p[łl]atn)|"
    r"dodatkowo\s+(?:p[łl]atny\s+)?pr[ąa]d|"
    r"electricidad\s*(?:adicional|aparte|seg[úu]n\s+consumo)|"
    r"electricity\s*(?:extra|not\s+included|by\s+consumption)|zzgl\.\s*strom)",
    re.I,
)
_FIN_UTILS_EXTRA_RX = re.compile(
    r"(?:media\s*(?:wg|wed[łl]ug)\s*(?:zu[żz]ycia|licznik)|op[łl]aty\s+licznikowe|"
    r"dodatkowo\s+(?:p[łl]atne\s+)?media|suministros\s+(?:aparte|seg[úu]n\s+consumo)|"
    r"utilities\s+(?:extra|not\s+included)|nebenkosten\s+extra)",
    re.I,
)
_FIN_NO_COMM_RX = re.compile(
    r"\b(?:bez\s+prowizji|0%\s+prowizji|brak\s+prowizji|bezpo[śs]rednio\s+od\s+w[łl]a[śs]ciciela|"
    r"oferta\s+prywatna|sin\s+comisi[óo]n|no\s+commission|zero\s+commission)\b",
    re.I,
)
_FIN_COMM_PCT_RX = re.compile(r"prowizj\w*\D{0,20}?(\d{2,3})\s*%", re.I)
_FIN_COMM_1M_RX = re.compile(
    r"(?:prowizj\w*|wynagrodzenie\s+(?:biura|po[śs]rednika))\D{0,24}?"
    r"(?:1\s*mies|jednomiesi[ęe]czn|jeden\s+miesi[ąa]c|wysoko[śs]ci\s+(?:1\s+)?czynszu)",
    re.I,
)
_FIN_COMM_AMT_RX = re.compile(
    r"prowizj\w*\D{0,20}?(\d[\d\s.,]{2,5})\s*(z[łl]|pln|eur|€)",
    re.I,
)
_FIN_AGENCY_CUE_RX = re.compile(
    r"(?:umow[aęy]\s+po[śs]rednictwa|contrato\s+de\s+agencia|biuro\s+nieruchomo[śs]ci|"
    r"agencja\s+nieruchomo[śs]ci|tylko\s+u\s+nas|wy[łl][ąa]cznie\s+u\s+nas|"
    r"solo\s+con\s+nosotros|agency\s+agreement)",
    re.I,
)


def _parse_money_to_pln(num_str: str, unit_str: str) -> int:
    s = str(num_str or "").replace("\xa0", " ").replace(" ", "").strip()
    if not s:
        return 0
    # Treat dot/comma followed by 3 digits as thousands separator (e.g. 5.700 -> 5700)
    if re.match(r"^\d{1,3}[.,]\d{3}$", s):
        s = re.sub(r"[.,]", "", s)
    elif "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".")
    else:
        s = s.replace(",", ".")
    try:
        val = float(s)
    except Exception:
        return 0
    u = str(unit_str or "pln").lower()
    if "eur" in u or "€" in u:
        return int(round(val / EUR_RATE))
    return int(round(val))


def extract_financial_details(
    title: str,
    desc: str = "",
    *,
    base_pln: int = 0,
    existing_bills_pln: int = 0,
    existing_deposit_pln: int = 0,
    existing_agency_fee_pln: int = 0,
    existing_fee_label: str = "",
    platform_key: str = "",
    no_commission: bool = False,
    struct_bills_pln: Optional[int] = None,
    struct_deposit_pln: Optional[int] = None,
    advertiser_type: str = "",
) -> Dict[str, Any]:
    """Parse real admin fee (czynsz), deposit (kaucja), parking, extra utilities, and honest commission."""
    t = str(title or "")
    d = str(desc or "").replace("\xa0", " ")
    full = f"{t}\n{d}"
    base = max(0, int(round(float(base_pln or 0))))
    plat = str(platform_key or "").lower().strip()
    adv = str(advertiser_type or "").lower().strip()
    is_classifieds = any(p in plat for p in _CLASSIFIEDS_PLATFORMS)
    is_booking = any(p in plat for p in _BOOKING_PLATFORMS)

    # 1. Real bills / admin fee (czynsz administracyjny / comunidad)
    bills_pln = 0
    bills_verified = False
    bills_missing = False

    if struct_bills_pln is not None and int(struct_bills_pln) > 0:
        sb = int(round(float(struct_bills_pln)))
        if 100 <= sb <= 4500 and sb != base:
            bills_pln = sb
            bills_verified = True

    if not bills_verified:
        for rx in (_FIN_NUM_BEFORE_BILLS_RX, _FIN_LABEL_BEFORE_BILLS_RX):
            for m in rx.finditer(full):
                v = _parse_money_to_pln(m.group(1), m.group(2))
                if 100 <= v <= 4500 and v != base:
                    bills_pln = v
                    bills_verified = True
                    break
            if bills_verified:
                break

    if not bills_verified and _FIN_BILLS_INCLUDED_RX.search(full):
        bills_pln = 0
        bills_verified = True

    if not bills_verified:
        ex_b = int(round(float(existing_bills_pln or 0)))
        if is_classifieds and ex_b == 450 and "450" not in full:
            bills_pln = 0
            bills_verified = False
            bills_missing = True
        elif ex_b > 0:
            bills_pln = ex_b
            bills_verified = True
        else:
            bills_pln = 0
            bills_verified = False
            bills_missing = True

    # 2. Optional parking extra
    parking_extra_pln = 0
    for rx in (_FIN_PARKING_BEFORE_RX, _FIN_PARKING_AFTER_RX):
        m = rx.search(full)
        if m:
            pv = _parse_money_to_pln(m.group(1), m.group(2))
            if 50 <= pv <= 1200:
                parking_extra_pln = pv
                break

    # 3. Real deposit (kaucja / depósito / fianza)
    deposit_pln = 0
    deposit_verified = False
    if struct_deposit_pln is not None and int(struct_deposit_pln) > 0:
        sd = int(round(float(struct_deposit_pln)))
        if base <= 0 or (base * 0.4 <= sd <= base * 6):
            deposit_pln = sd
            deposit_verified = True

    if not deposit_verified:
        m_dep = _FIN_DEPOSIT_RX.search(full)
        if m_dep:
            dv = _parse_money_to_pln(m_dep.group(1), m_dep.group(2))
            if dv > 0 and (base <= 0 or (base * 0.4 <= dv <= base * 6)):
                deposit_pln = dv
                deposit_verified = True

    if not deposit_verified and base > 0:
        m_dm = _FIN_DEPOSIT_MULT_RX.search(full)
        if m_dm:
            try:
                mult = float(m_dm.group(1).replace(",", "."))
                if 0.5 <= mult <= 6.0:
                    deposit_pln = int(round(mult * base))
                    deposit_verified = True
            except Exception:
                pass

    if not deposit_verified:
        ex_d = int(round(float(existing_deposit_pln or 0)))
        if ex_d > 0 and (base <= 0 or ex_d != base):
            deposit_pln = ex_d
            deposit_verified = True
        else:
            deposit_pln = 0
            deposit_verified = False

    # 4. Extra metered utilities
    utilities_extra = []
    if _FIN_ELEC_EXTRA_RX.search(full):
        utilities_extra.append("electricidad")
    if _FIN_UTILS_EXTRA_RX.search(full) and "suministros según consumo" not in utilities_extra:
        if not utilities_extra or re.search(r"media|op[łl]aty\s+licznikowe|suministros|utilities", full, re.I):
            utilities_extra.append("suministros según consumo")

    # 5. Honest portal vs agency commission
    if is_booking:
        fee_pln = max(0, int(round(float(existing_agency_fee_pln or 0))))
        comm_eur = round(fee_pln * EUR_RATE, 2) if fee_pln > 0 else 0.0
        no_comm_out = (fee_pln <= 0)
        comm_status = "none" if no_comm_out else "booking_fee"
        fee_lbl = existing_fee_label or ("Sin comisión" if no_comm_out else "Comisión portal")
    elif is_classifieds:
        fee_pln = 0
        comm_eur = 0.0
        explicit_no_comm = bool(_FIN_NO_COMM_RX.search(full)) or adv == "private" or "adresowo" in plat
        if explicit_no_comm and not _FIN_COMM_AMT_RX.search(full) and not _FIN_COMM_PCT_RX.search(full):
            no_comm_out = True
            comm_status = "none"
            fee_lbl = "Sin comisión"
        else:
            m_pct = _FIN_COMM_PCT_RX.search(full)
            m_amt = _FIN_COMM_AMT_RX.search(full)
            m_1m = _FIN_COMM_1M_RX.search(full)
            if m_pct and base > 0:
                pct = int(m_pct.group(1))
                if 10 <= pct <= 150:
                    fee_pln = int(round(base * pct / 100.0))
            elif m_amt:
                av = _parse_money_to_pln(m_amt.group(1), m_amt.group(2))
                if 100 <= av <= max(15000, base * 2):
                    fee_pln = av
            elif m_1m and base > 0:
                fee_pln = base
            if fee_pln > 0:
                comm_eur = round(fee_pln * EUR_RATE, 2)
                no_comm_out = False
                comm_status = "explicit"
                fee_lbl = "Comisión agencia"
            elif (
                adv == "agency"
                or _FIN_AGENCY_CUE_RX.search(full)
                or ("agencia" in str(existing_fee_label or "").lower() and "est." not in str(existing_fee_label or "").lower())
                or ("agencia" in str(existing_fee_label or "").lower())
            ) and not explicit_no_comm:
                no_comm_out = False
                comm_status = "agency_unknown"
                fee_lbl = "Sin comisión portal (agencia: consultar)"
            else:
                no_comm_out = True
                comm_status = "none"
                fee_lbl = "Sin comisión"
    else:
        fee_pln = max(0, int(round(float(existing_agency_fee_pln or 0))))
        comm_eur = round(fee_pln * EUR_RATE, 2) if fee_pln > 0 else 0.0
        no_comm_out = bool(no_commission) if fee_pln == 0 else False
        comm_status = "none" if (fee_pln == 0 and no_comm_out) else ("explicit" if fee_pln > 0 else "agency_unknown")
        fee_lbl = existing_fee_label or ("Sin comisión" if no_comm_out else "Comisión agencia")

    total_pln = int(round(base + bills_pln)) if base > 0 else int(round(bills_pln))

    return {
        "bills_pln": int(bills_pln),
        "bills_verified": bool(bills_verified),
        "bills_missing": bool(bills_missing),
        "parking_extra_pln": int(parking_extra_pln),
        "deposit_pln": int(deposit_pln),
        "deposit_verified": bool(deposit_verified),
        "utilities_extra": utilities_extra,
        "agency_fee_pln": int(fee_pln),
        "commission_eur": float(comm_eur),
        "no_commission": bool(no_comm_out),
        "commission_status": comm_status,
        "fee_label": fee_lbl,
        "total_pln": int(total_pln),
    }


_UNFURNISHED_RX = re.compile(
    r"(?:\bnieumeblowan\w*|\bbez\s+mebli\b|\bpuste\s+mieszkanie\b|"
    r"wymagane\s+w[łl]asne\s+meble|\bw[łl]asne\s+meble\b|"
    r"do\s+w[łl]asnej\s+aran[żz]acji|\blokal\s+(?:nieumeblowany|biurowy)\b|"
    r"\bsin\s+amueblar\b|\bno\s+amueblado\b|\bunfurnished\b|"
    r"\bunm[öo]bliert\b|\bnon\s+meubl[ée]e?\b|\bnon\s+arredat[oa]\b)",
    re.I,
)
_OFFICE_ONLY_RX = re.compile(
    r"(?:siedzib[aę]\s+firmy|kancelari[aę]\s+prawn\w*|\bna\s+biuro\b|"
    r"niezale[żz]n\w*\s+gabinet\w*|\bdziałalno[śs][ćc]\s+gospodarcz\w*)",
    re.I,
)
_FURNISHED_RX = re.compile(
    r"(?:w\s+pe[łl]ni\s+umeblowan\w*|\bumeblowan\w*|\bz\s+meblami\b|"
    r"gotow\w*\s+do\s+(?:zamieszkania|wprowadzenia)|"
    r"\btotalmente\s+amueblad\w*|\bcompletamente\s+amueblad\w*|\bamueblad\w*|"
    r"\bfully\s+furnished\b|\bfurnished\b|\bvoll\s+m[öo]bliert\b|\bm[öo]bliert\b|"
    r"\bmeubl[ée]e?s?\b|\barredat[oaie]\b)",
    re.I,
)
_BEDS_RX = re.compile(
    r"(?:[łl][óo][żz]k\w*|\bwersalk\w*|kanap\w*\s+rozk[łl]adan\w*|"
    r"sof[aęy]\s+rozk[łl]adan\w*|\btapczan\w*|\bmaterac\w*|"
    r"\bcamas?\b|\bbeds?\b|\bbetten?\b|\blits?\b|\bletti?\b)",
    re.I,
)


def extract_furnishing_details(
    title: str,
    desc: str = "",
    *,
    platform_key: str = "",
    attrs_text: str = "",
) -> Dict[str, Any]:
    """Detect whether a flat is verified furnished (and mentions beds) vs unfurnished / office-only."""
    full = f"{title or ''}\n{desc or ''}\n{attrs_text or ''}"
    plat = str(platform_key or "").lower().strip()
    is_booking = any(p in plat for p in _BOOKING_PLATFORMS)

    has_beds = bool(_BEDS_RX.search(full))
    # Avoid matching negated "nieumeblowane" inside \bumeblowan\w*
    has_unfurn = bool(_UNFURNISHED_RX.search(full))
    has_fully_furn = bool(re.search(r"w\s+pe[łl]ni\s+umeblowan\w*|fully\s+furnished|totalmente\s+amueblad\w*|completamente\s+amueblad\w*", full, re.I))
    cleaned_for_furn = re.sub(r"\bnieumeblowan\w*|\bunfurnished\b|\bunm[öo]bliert\b|\bno\s+amueblado\b|\bsin\s+amueblar\b", " ", full, flags=re.I)
    has_furn = bool(_FURNISHED_RX.search(cleaned_for_furn))
    is_office_only = bool(_OFFICE_ONLY_RX.search(full)) and not has_beds and not has_fully_furn

    if (has_unfurn and not has_fully_furn) or is_office_only:
        return {
            "furnished": False,
            "furnished_verified": False,
            "beds_mentioned": False,
            "furnishing_status": "unfurnished",
            "furnishing_label": "Sin amueblar",
        }
    if has_furn or is_booking:
        lbl = "Amueblado con camas ✓" if has_beds else "Amueblado ✓"
        return {
            "furnished": True,
            "furnished_verified": True,
            "beds_mentioned": bool(has_beds),
            "furnishing_status": "furnished",
            "furnishing_label": lbl,
        }
    if has_beds:
        return {
            "furnished": True,
            "furnished_verified": True,
            "beds_mentioned": True,
            "furnishing_status": "furnished",
            "furnishing_label": "Amueblado con camas ✓",
        }
    return {
        "furnished": True,
        "furnished_verified": False,
        "beds_mentioned": False,
        "furnishing_status": "unknown",
        "furnishing_label": "Mobiliario sin confirmar",
    }


def _classify_property_type(
    title: str,
    desc: str = "",
    *,
    ha_ent: Optional[Dict[str, Any]] = None,
    ha_fac: Optional[Dict[str, Any]] = None,
    category: str = "",
    rent_by: str = "",
    bedrooms: Optional[int] = None,
    rooms: Optional[int] = None,
    area_m2: int = 0,
) -> str:
    """Strictly classify a listing into 'entire', 'studio', or 'privateRoom'."""
    text = f"{title} {desc[:500]}"
    full_text = f"{title}\n{desc}"
    cat_low = str(category or "").lower()
    rb_low = str(rent_by or "").lower()

    if rb_low == "unit":
        return "privateRoom"

    if _SEPARATE_ROOM_RENTAL_RX.search(full_text):
        return "privateRoom"

    if ha_ent is not None:
        fac = ha_fac or {}
        kind = ha_ent.get("kind")
        ut_type = str(ha_ent.get("unitTypeType") or ha_ent.get("category") or "").lower()
        lr = str(fac.get("living_room") or "").lower()
        kit = str(fac.get("kitchen") or "").lower()
        bath = str(fac.get("bathroom") or "").lower()
        if ut_type in ("room", "private_room", "shared_room", "bedroom"):
            return "privateRoom"
        if any(v == "shared" for v in (lr, kit, bath)):
            return "privateRoom"
        if _PRIVATE_ROOM_RX.search(text):
            return "privateRoom"
        if kind == 0 and ut_type not in ("apartment", "studio", "house", "loft"):
            return "privateRoom"
        if kind == 2 or ut_type == "studio" or (bedrooms is not None and bedrooms == 0):
            return "studio"
        if _STUDIO_RX.search(title) or _STUDIO_RX.search(desc[:120]):
            return "studio"
        if kind == 1 or ut_type in ("apartment", "house", "loft"):
            return "entire"

    if any(k in cat_low for k in ("private room", "shared", "bedroom", "room")) and "apartment" not in cat_low:
        return "privateRoom"
    if _PRIVATE_ROOM_RX.search(text):
        return "privateRoom"
    if "studio" in cat_low or _STUDIO_RX.search(title) or _STUDIO_RX.search(desc[:140]) or (bedrooms is not None and bedrooms == 0):
        return "studio"
    eff_rm = rooms if rooms is not None else bedrooms
    if eff_rm is not None and eff_rm == 0:
        return "studio"
    if eff_rm == 1 and 0 < int(area_m2 or 0) <= 36 and "hab" not in title.lower():
        return "studio"
    return "entire"


# ---------------------------------------------------------------------------
# Pan-European City Registry (80 cities across 32 countries)
# ---------------------------------------------------------------------------
def _c(
    cc: str,
    country: str,
    name: str,
    lat: float,
    lng: float,
    ha: str,
    *,
    pepe: str = "",
    spota: str = "",
    uni: str = "",
    flatio: str = "",
    erasm: str = "",
    local: Optional[List[Tuple[str, str]]] = None,
) -> Dict[str, Any]:
    slug_low = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return {
        "cc": cc,
        "country": country,
        "name": name,
        "lat": lat,
        "lng": lng,
        "ha": ha,
        "pepe": pepe,
        "spotahome": spota or slug_low,
        "uniplaces": uni or slug_low,
        "flatio": flatio or slug_low,
        "erasmusu": erasm or slug_low,
        "local_links": local or [],
    }


def _pl_links(slug: str, voiv: str) -> List[Tuple[str, str]]:
    return [
        ("Otodom", f"https://www.otodom.pl/pl/wyniki/wynajem/mieszkanie/{voiv}/{slug}"),
        ("OLX", f"https://www.olx.pl/nieruchomosci/mieszkania/wynajem/{slug}/"),
        ("Adresowo", f"https://adresowo.pl/mieszkania/{slug}/"),
        ("Morizon", f"https://www.morizon.pl/do-wynajecia/mieszkania/{slug}/"),
        ("Gratka", f"https://gratka.pl/nieruchomosci/mieszkania/{slug}/wynajem"),
        ("Gethome", f"https://gethome.pl/mieszkania/do-wynajecia/{slug}/"),
    ]


def _es_links(slug: str, fc_slug: str = "") -> List[Tuple[str, str]]:
    fc = fc_slug or f"{slug}-capital"
    return [
        ("Idealista", f"https://www.idealista.com/alquiler-viviendas/{slug}-{slug}/"),
        ("Fotocasa", f"https://www.fotocasa.es/es/alquiler/viviendas/{fc}/todas-las-zonas/l"),
    ]


def _it_links(slug: str) -> List[Tuple[str, str]]:
    return [
        ("Idealista IT", f"https://www.idealista.it/affitto-case/{slug}-{slug}/"),
        ("Immobiliare.it", f"https://www.immobiliare.it/affitto-case/{slug}/"),
        ("Subito", f"https://www.subito.it/annunci-italia/affitto/appartamenti/{slug}/"),
    ]


def _de_links(wg_city: str, is_slug: str) -> List[Tuple[str, str]]:
    return [
        ("WG-Gesucht", f"https://www.wg-gesucht.de/wohnungen-in-{wg_city}.html"),
        ("ImmoScout24", f"https://www.immobilienscout24.de/Suche/de/{is_slug}/wohnung-mieten"),
    ]


def _fr_links(slug: str) -> List[Tuple[str, str]]:
    return [
        ("Leboncoin", f"https://www.leboncoin.fr/recherche?category=10&locations={urllib.parse.quote(slug)}"),
        ("SeLoger", f"https://www.seloger.com/list.htm?projects=1&types=1&places=[{{cp:{urllib.parse.quote(slug)}}}]"),
    ]


def _pt_links(slug: str) -> List[Tuple[str, str]]:
    return [
        ("Idealista PT", f"https://www.idealista.pt/arrendar-casas/{slug}/"),
    ]


def _nl_links(slug: str) -> List[Tuple[str, str]]:
    return [
        ("Funda", f"https://www.funda.nl/en/zoeken/huur?selected_area=[%22{slug}%22]"),
        ("Pararius", f"https://www.pararius.com/apartments/{slug}"),
        ("Kamernet", f"https://kamernet.nl/en/for-rent/apartments-{slug}"),
    ]


def _be_links(slug: str) -> List[Tuple[str, str]]:
    return [
        ("Immoweb", f"https://www.immoweb.be/en/search/apartment/for-rent/{slug}/"),
    ]


def _cz_links(sr_slug: str, br_slug: str) -> List[Tuple[str, str]]:
    return [
        ("Sreality", f"https://www.sreality.cz/en/search/for-rent/apartments/{sr_slug}"),
        ("Bezrealitky", f"https://www.bezrealitky.com/search?offerType=PRONAJEM&estateType=BYT&location=osm_value&q={br_slug}"),
    ]


def _gb_links(slug: str) -> List[Tuple[str, str]]:
    return [
        ("Rightmove", f"https://www.rightmove.co.uk/property-to-rent/{slug}.html"),
        ("SpareRoom", f"https://www.spareroom.co.uk/flatshare/{slug}"),
    ]


def _ch_links(slug: str) -> List[Tuple[str, str]]:
    return [
        ("Flatfox", f"https://flatfox.ch/en/search/?query={urllib.parse.quote(slug)}&offer_type=RENT"),
    ]


def _gr_links(slug: str) -> List[Tuple[str, str]]:
    return [
        ("Spitogatos", f"https://www.spitogatos.gr/en/to_rent-homes/{slug}"),
        ("Spiti24", "https://www.spiti24.gr/en/property-to-rent"),
    ]


def _tr_links(slug: str) -> List[Tuple[str, str]]:
    return [
        ("Sahibinden", f"https://www.sahibinden.com/kiralik-daire/{slug}"),
        ("Hepsiemlak", f"https://www.hepsiemlak.com/{slug}-kiralik"),
    ]


def _ua_links(slug: str) -> List[Tuple[str, str]]:
    return [
        ("OLX UA", f"https://www.olx.ua/uk/nedvizhimost/kvartiry/dolgosrochnaya-arenda-kvartir/{slug}/"),
    ]


def _ro_links(slug: str) -> List[Tuple[str, str]]:
    return [
        ("Imobiliare.ro", f"https://www.imobiliare.ro/inchirieri-apartamente/{slug}"),
    ]


def _hr_links(slug: str) -> List[Tuple[str, str]]:
    return [
        ("Njuskalo", f"https://www.njuskalo.hr/iznajmljivanje-stanova/{slug}"),
    ]


EUROPE_CITY_SLUGS: Dict[str, Dict[str, Any]] = {
    # Poland (6)
    "warsaw": _c("PL", "Poland", "Warsaw", 52.2297, 21.0122, "Warsaw--Poland", pepe="warszawa", spota="warsaw", uni="warsaw", local=_pl_links("warszawa", "mazowieckie")),
    "krakow": _c("PL", "Poland", "Krakow", 50.0647, 19.9450, "Krakow--Poland", pepe="krakow", spota="krakow", uni="krakow", local=_pl_links("krakow", "malopolskie")),
    "wroclaw": _c("PL", "Poland", "Wroclaw", 51.1079, 17.0385, "Wroclaw--Poland", pepe="wroclaw", spota="wroclaw", uni="wroclaw", local=_pl_links("wroclaw", "dolnoslaskie")),
    "gdansk": _c("PL", "Poland", "Gdansk", 54.3520, 18.6466, "Gdansk--Poland", pepe="gdansk", spota="gdansk", uni="gdansk", local=_pl_links("gdansk", "pomorskie")),
    "poznan": _c("PL", "Poland", "Poznan", 52.4064, 16.9252, "Poznan--Poland", pepe="poznan", spota="poznan", uni="poznan", local=_pl_links("poznan", "wielkopolskie")),
    "lodz": _c("PL", "Poland", "Lodz", 51.7592, 19.4560, "Lodz--Poland", pepe="lodz", spota="lodz", uni="lodz", local=_pl_links("lodz", "lodzkie")),
    # Spain (9)
    "madrid": _c("ES", "Spain", "Madrid", 40.4168, -3.7038, "Madrid--Spain", pepe="madrid", spota="madrid", uni="madrid", local=_es_links("madrid")),
    "barcelona": _c("ES", "Spain", "Barcelona", 41.3874, 2.1686, "Barcelona--Spain", pepe="barcelona", spota="barcelona", uni="barcelona", local=_es_links("barcelona")),
    "valencia": _c("ES", "Spain", "Valencia", 39.4699, -0.3763, "Valencia--Spain", spota="valencia", uni="valencia", local=_es_links("valencia")),
    "sevilla": _c("ES", "Spain", "Seville", 37.3891, -5.9845, "Seville--Spain", pepe="sevilla", spota="seville", uni="seville", erasm="sevilla", local=_es_links("sevilla")),
    "granada": _c("ES", "Spain", "Granada", 37.1773, -3.5986, "Granada--Spain", spota="granada", uni="granada", local=_es_links("granada")),
    "malaga": _c("ES", "Spain", "Malaga", 36.7213, -4.4214, "Malaga--Spain", spota="malaga", uni="malaga", local=_es_links("malaga")),
    "bilbao": _c("ES", "Spain", "Bilbao", 43.2630, -2.9350, "Bilbao--Spain", spota="bilbao", uni="bilbao", local=_es_links("bilbao", "bilbao")),
    "salamanca": _c("ES", "Spain", "Salamanca", 40.9701, -5.6635, "Salamanca--Spain", spota="salamanca", uni="salamanca", local=_es_links("salamanca")),
    "zaragoza": _c("ES", "Spain", "Zaragoza", 41.6488, -0.8891, "Zaragoza--Spain", spota="zaragoza", uni="zaragoza", local=_es_links("zaragoza")),
    # Italy (9)
    "milan": _c("IT", "Italy", "Milan", 45.4642, 9.1900, "Milan--Italy", spota="milan", uni="milan", local=_it_links("milano")),
    "rome": _c("IT", "Italy", "Rome", 41.9028, 12.4964, "Rome--Italy", spota="rome", uni="rome", local=_it_links("roma")),
    "bologna": _c("IT", "Italy", "Bologna", 44.4949, 11.3426, "Bologna--Italy", spota="bologna", uni="bologna", local=_it_links("bologna")),
    "florence": _c("IT", "Italy", "Florence", 43.7696, 11.2558, "Florence--Italy", spota="florence", uni="florence", local=_it_links("firenze")),
    "turin": _c("IT", "Italy", "Turin", 45.0703, 7.6869, "Turin--Italy", spota="turin", uni="turin", local=_it_links("torino")),
    "naples": _c("IT", "Italy", "Naples", 40.8518, 14.2681, "Naples--Italy", spota="naples", uni="naples", local=_it_links("napoli")),
    "padua": _c("IT", "Italy", "Padua", 45.4064, 11.8768, "Padua--Italy", spota="padua", uni="padua", local=_it_links("padova")),
    "venice": _c("IT", "Italy", "Venice", 45.4408, 12.3155, "Venice--Italy", spota="venice", uni="venice", local=_it_links("venezia")),
    "pisa": _c("IT", "Italy", "Pisa", 43.7228, 10.4017, "Pisa--Italy", spota="pisa", uni="pisa", local=_it_links("pisa")),
    # Germany (8)
    "berlin": _c("DE", "Germany", "Berlin", 52.5200, 13.4050, "Berlin--Germany", local=_de_links("Berlin.8", "berlin/berlin")),
    "munich": _c("DE", "Germany", "Munich", 48.1351, 11.5820, "Munich--Germany", local=_de_links("Muenchen.90", "bayern/muenchen")),
    "cologne": _c("DE", "Germany", "Cologne", 50.9375, 6.9603, "Cologne--Germany", local=_de_links("Koeln.73", "nordrhein-westfalen/koeln")),
    "hamburg": _c("DE", "Germany", "Hamburg", 53.5511, 9.9937, "Hamburg--Germany", local=_de_links("Hamburg.55", "hamburg/hamburg")),
    "frankfurt": _c("DE", "Germany", "Frankfurt", 50.1109, 8.6821, "Frankfurt--Germany", local=_de_links("Frankfurt-am-Main.41", "hessen/frankfurt-am-main")),
    "heidelberg": _c("DE", "Germany", "Heidelberg", 49.3988, 8.6724, "Heidelberg--Germany", local=_de_links("Heidelberg.59", "baden-wuerttemberg/heidelberg")),
    "leipzig": _c("DE", "Germany", "Leipzig", 51.3397, 12.3731, "Leipzig--Germany", local=_de_links("Leipzig.77", "sachsen/leipzig")),
    "stuttgart": _c("DE", "Germany", "Stuttgart", 48.7758, 9.1829, "Stuttgart--Germany", local=_de_links("Stuttgart.124", "baden-wuerttemberg/stuttgart")),
    # France (7)
    "paris": _c("FR", "France", "Paris", 48.8566, 2.3522, "Paris--France", local=_fr_links("Paris")),
    "lyon": _c("FR", "France", "Lyon", 45.7640, 4.8357, "Lyon--France", local=_fr_links("Lyon")),
    "toulouse": _c("FR", "France", "Toulouse", 43.6047, 1.4442, "Toulouse--France", local=_fr_links("Toulouse")),
    "bordeaux": _c("FR", "France", "Bordeaux", 44.8378, -0.5792, "Bordeaux--France", local=_fr_links("Bordeaux")),
    "marseille": _c("FR", "France", "Marseille", 43.2965, 5.3698, "Marseille--France", local=_fr_links("Marseille")),
    "lille": _c("FR", "France", "Lille", 50.6292, 3.0573, "Lille--France", local=_fr_links("Lille")),
    "montpellier": _c("FR", "France", "Montpellier", 43.6108, 3.8767, "Montpellier--France", local=_fr_links("Montpellier")),
    # Portugal (3)
    "lisbon": _c("PT", "Portugal", "Lisbon", 38.7223, -9.1393, "Lisbon--Portugal", local=_pt_links("lisboa")),
    "porto": _c("PT", "Portugal", "Porto", 41.1579, -8.6291, "Porto--Portugal", local=_pt_links("porto")),
    "coimbra": _c("PT", "Portugal", "Coimbra", 40.2033, -8.4103, "Coimbra--Portugal", local=_pt_links("coimbra")),
    # Czechia (2)
    "prague": _c("CZ", "Czech-Republic", "Prague", 50.0755, 14.4378, "Prague--Czech-Republic", local=_cz_links("praha", "Praha")),
    "brno": _c("CZ", "Czech-Republic", "Brno", 49.1951, 16.6068, "Brno--Czech-Republic", local=_cz_links("brno", "Brno")),
    # Netherlands (3)
    "amsterdam": _c("NL", "Netherlands", "Amsterdam", 52.3676, 4.9041, "Amsterdam--Netherlands", local=_nl_links("amsterdam")),
    "utrecht": _c("NL", "Netherlands", "Utrecht", 52.0907, 5.1214, "Utrecht--Netherlands", local=_nl_links("utrecht")),
    "groningen": _c("NL", "Netherlands", "Groningen", 53.2194, 6.5665, "Groningen--Netherlands", local=_nl_links("groningen")),
    # Belgium (3)
    "brussels": _c("BE", "Belgium", "Brussels", 50.8503, 4.3517, "Brussels--Belgium", local=_be_links("brussels")),
    "ghent": _c("BE", "Belgium", "Ghent", 51.0543, 3.7174, "Ghent--Belgium", local=_be_links("ghent")),
    "leuven": _c("BE", "Belgium", "Leuven", 50.8798, 4.7005, "Leuven--Belgium", local=_be_links("leuven")),
    # Austria (1)
    "vienna": _c("AT", "Austria", "Vienna", 48.2082, 16.3738, "Vienna--Austria", local=[("Willhaben", "https://www.willhaben.at/iad/immobilien/mietwohnungen/wien")]),
    # Hungary (1)
    "budapest": _c("HU", "Hungary", "Budapest", 47.4979, 19.0402, "Budapest--Hungary", pepe="budapest", local=[("Ingatlan.com", "https://ingatlan.com/lista/kiado+lakas+budapest")]),
    # Ireland (1)
    "dublin": _c("IE", "Ireland", "Dublin", 53.3498, -6.2603, "Dublin--Ireland", local=[("Daft.ie", "https://www.daft.ie/property-for-rent/dublin")]),
    # Sweden (1)
    "stockholm": _c("SE", "Sweden", "Stockholm", 59.3293, 18.0686, "Stockholm--Sweden", local=[("Blocket Bostad", "https://bostad.blocket.se/p2/sv/find-home/?homeTypes=apartment&searchAreas=Stockholm")]),
    # Denmark (1)
    "copenhagen": _c("DK", "Denmark", "Copenhagen", 55.6761, 12.5683, "Copenhagen--Denmark", local=[("BoligPortal", "https://www.boligportal.dk/en/apartments/copenhagen/")]),
    # Greece (2)
    "athens": _c("GR", "Greece", "Athens", 37.9838, 23.7275, "Athens--Greece", local=_gr_links("athens-center")),
    "thessaloniki": _c("GR", "Greece", "Thessaloniki", 40.6401, 22.9444, "Thessaloniki--Greece", local=_gr_links("thessaloniki-municipality")),
    # Switzerland (3)
    "zurich": _c("CH", "Switzerland", "Zurich", 47.3769, 8.5417, "Zurich--Switzerland", local=_ch_links("Zurich")),
    "geneva": _c("CH", "Switzerland", "Geneva", 46.2044, 6.1432, "Geneva--Switzerland", local=_ch_links("Geneva")),
    "basel": _c("CH", "Switzerland", "Basel", 47.5596, 7.5886, "Basel--Switzerland", local=_ch_links("Basel")),
    # Slovenia (1)
    "ljubljana": _c("SI", "Slovenia", "Ljubljana", 46.0569, 14.5058, "Ljubljana--Slovenia", local=[("Nepremicnine.net", "https://www.nepremicnine.net/oglasi-oddaja/ljubljana-mesto/stanovanje/")]),
    # Baltics (3)
    "tallinn": _c("EE", "Estonia", "Tallinn", 59.4370, 24.7536, "Tallinn--Estonia", local=[("KV.ee", "https://www.kv.ee/?act=search.simple&deal_type=2&county=1&parish=1061")]),
    "vilnius": _c("LT", "Lithuania", "Vilnius", 54.6872, 25.2797, "Vilnius--Lithuania", local=[("Aruodas.lt", "https://en.aruodas.lt/butu-nuoma/vilniuje/")]),
    "riga": _c("LV", "Latvia", "Riga", 56.9496, 24.1052, "Riga--Latvia", pepe="riga", local=[("SS.lv", "https://www.ss.lv/en/real-estate/flats/riga/hand_over/")]),
    # United Kingdom (3)
    "london": _c("GB", "United-Kingdom", "London", 51.5072, -0.1276, "London--United-Kingdom", local=_gb_links("London")),
    "edinburgh": _c("GB", "United-Kingdom", "Edinburgh", 55.9533, -3.1883, "Edinburgh--United-Kingdom", local=_gb_links("Edinburgh")),
    "manchester": _c("GB", "United-Kingdom", "Manchester", 53.4808, -2.2426, "Manchester--United-Kingdom", local=_gb_links("Manchester")),
    # Nordics (2)
    "oslo": _c("NO", "Norway", "Oslo", 59.9139, 10.7522, "Oslo--Norway", local=[("Finn.no", "https://www.finn.no/realestate/lettings/search.html?location=0.20061")]),
    "helsinki": _c("FI", "Finland", "Helsinki", 60.1699, 24.9384, "Helsinki--Finland", local=[("Oikotie", "https://asunnot.oikotie.fi/vuokra-asunnot?locations=%5B%5B64,6,%22Helsinki%22%5D%5D")]),
    # Central & Eastern Europe (6)
    "bratislava": _c("SK", "Slovakia", "Bratislava", 48.1486, 17.1077, "Bratislava--Slovakia", local=[("Nehnutelnosti.sk", "https://www.nehnutelnosti.sk/bratislava/byty/prenajom/")]),
    "bucharest": _c("RO", "Romania", "Bucharest", 44.4268, 26.1025, "Bucharest--Romania", local=_ro_links("bucuresti")),
    "cluj": _c("RO", "Romania", "Cluj-Napoca", 46.7712, 23.6236, "Cluj-Napoca--Romania", local=_ro_links("cluj-napoca")),
    "sofia": _c("BG", "Bulgaria", "Sofia", 42.6977, 23.3219, "Sofia--Bulgaria", local=[("Imot.bg", "https://www.imot.bg/pcgi/imot.cgi?act=3&slink=sofia")]),
    "zagreb": _c("HR", "Croatia", "Zagreb", 45.8150, 15.9819, "Zagreb--Croatia", local=_hr_links("zagreb")),
    "split": _c("HR", "Croatia", "Split", 43.5081, 16.4402, "Split--Croatia", local=_hr_links("split")),
    # Microstates, Islands & Balkans (5)
    "luxembourg": _c("LU", "Luxembourg", "Luxembourg", 49.6116, 6.1319, "Luxembourg--Luxembourg", local=[("Athome.lu", "https://www.athome.lu/en/rent/apartment/luxembourg")]),
    "valletta": _c("MT", "Malta", "Valletta", 35.8989, 14.5146, "Valletta--Malta", local=[("MaltaProperty", "https://www.propertymarket.com.mt/to-let/valletta/")]),
    "nicosia": _c("CY", "Cyprus", "Nicosia", 35.1856, 33.3823, "Nicosia--Cyprus", local=[("Bazaraki", "https://www.bazaraki.com/real-estate-to-rent/apartments-flats/nicosia-district-nicosia/")]),
    "reykjavik": _c("IS", "Iceland", "Reykjavik", 64.1466, -21.9426, "Reykjavik--Iceland", local=[("Mbl.is", "https://www.mbl.is/fasteignir/leiga/")]),
    "belgrade": _c("RS", "Serbia", "Belgrade", 44.7866, 20.4489, "Belgrade--Serbia", local=[("HaloOglasi", "https://www.halooglasi.com/nekretnine/izdavanje-stanova/beograd")]),
    # --- Expanded Erasmus+ Europe Destinations ---
    "crete": _c("GR", "Greece", "Crete", 35.2401, 24.8093, "Crete--Greece", spota="crete", uni="crete", erasm="crete", local=_gr_links("crete")),
    "heraklion": _c("GR", "Greece", "Heraklion", 35.3387, 25.1442, "Heraklion--Greece", spota="heraklion", uni="heraklion", erasm="heraklion", local=_gr_links("heraclion-cretes")),
    "chania": _c("GR", "Greece", "Chania", 35.5138, 24.018, "Chania--Greece", spota="chania", uni="chania", erasm="chania", local=_gr_links("chania")),
    "rethymno": _c("GR", "Greece", "Rethymno", 35.3693, 24.4738, "Rethymno--Greece", spota="rethymno", uni="rethymno", erasm="rethymno", local=_gr_links("rethymno")),
    "patras": _c("GR", "Greece", "Patras", 38.2466, 21.7346, "Patras--Greece", spota="patras", uni="patras", erasm="patras", local=_gr_links("patra")),
    "ioannina": _c("GR", "Greece", "Ioannina", 39.665, 20.8537, "Ioannina--Greece", spota="ioannina", uni="ioannina", erasm="ioannina", local=_gr_links("ioannina")),
    "volos": _c("GR", "Greece", "Volos", 39.3622, 22.9422, "Volos--Greece", spota="volos", uni="volos", erasm="volos", local=_gr_links("volos")),
    "corfu": _c("GR", "Greece", "Corfu", 39.6243, 19.9217, "Corfu--Greece", spota="corfu", uni="corfu", erasm="corfu", local=_gr_links("corfu")),
    "rhodes": _c("GR", "Greece", "Rhodes", 36.4341, 28.2176, "Rhodes--Greece", spota="rhodes", uni="rhodes", erasm="rhodes", local=_gr_links("rhodes")),
    "alicante": _c("ES", "Spain", "Alicante", 38.3452, -0.481, "Alicante--Spain", spota="alicante", uni="alicante", erasm="alicante", local=_es_links("alicante")),
    "murcia": _c("ES", "Spain", "Murcia", 37.9922, -1.1307, "Murcia--Spain", spota="murcia", uni="murcia", erasm="murcia", local=_es_links("murcia")),
    "cordoba": _c("ES", "Spain", "Cordoba", 37.8882, -4.7794, "Cordoba--Spain", spota="cordoba", uni="cordoba", erasm="cordoba", local=_es_links("cordoba")),
    "santiago": _c("ES", "Spain", "Santiago de Compostela", 42.8782, -8.5448, "Santiago-de-Compostela--Spain", spota="santiago", uni="santiago", erasm="santiago", local=_es_links("santiago-de-compostela", "santiago-de-compostela")),
    "vigo": _c("ES", "Spain", "Vigo", 42.2406, -8.7207, "Vigo--Spain", spota="vigo", uni="vigo", erasm="vigo", local=_es_links("vigo", "vigo")),
    "pamplona": _c("ES", "Spain", "Pamplona", 42.8125, -1.6458, "Pamplona--Spain", spota="pamplona", uni="pamplona", erasm="pamplona", local=_es_links("pamplona")),
    "valladolid": _c("ES", "Spain", "Valladolid", 41.6523, -4.7245, "Valladolid--Spain", spota="valladolid", uni="valladolid", erasm="valladolid", local=_es_links("valladolid")),
    "cadiz": _c("ES", "Spain", "Cadiz", 36.5271, -6.2886, "Cadiz--Spain", spota="cadiz", uni="cadiz", erasm="cadiz", local=_es_links("cadiz")),
    "san-sebastian": _c("ES", "Spain", "San Sebastian", 43.3183, -1.9812, "San-Sebastian--Spain", spota="san-sebastian", uni="san-sebastian", erasm="san-sebastian", local=_es_links("donostia-san-sebastian", "donostia-san-sebastian")),
    "tenerife": _c("ES", "Spain", "La Laguna", 28.4853, -16.3201, "La-Laguna--Spain", spota="tenerife", uni="tenerife", erasm="tenerife", local=_es_links("san-cristobal-de-la-laguna", "san-cristobal-de-la-laguna")),
    "palma": _c("ES", "Spain", "Palma de Mallorca", 39.5696, 2.6502, "Palma-de-Mallorca--Spain", spota="palma", uni="palma", erasm="palma", local=_es_links("palma-de-mallorca", "palma-de-mallorca")),
    "braga": _c("PT", "Portugal", "Braga", 41.5454, -8.4265, "Braga--Portugal", spota="braga", uni="braga", erasm="braga", local=_pt_links("braga")),
    "aveiro": _c("PT", "Portugal", "Aveiro", 40.6405, -8.6538, "Aveiro--Portugal", spota="aveiro", uni="aveiro", erasm="aveiro", local=_pt_links("aveiro")),
    "faro": _c("PT", "Portugal", "Faro", 37.0194, -7.9304, "Faro--Portugal", spota="faro", uni="faro", erasm="faro", local=_pt_links("faro")),
    "evora": _c("PT", "Portugal", "Evora", 38.5667, -7.9, "Evora--Portugal", spota="evora", uni="evora", erasm="evora", local=_pt_links("evora")),
    "trieste": _c("IT", "Italy", "Trieste", 45.6495, 13.7768, "Trieste--Italy", spota="trieste", uni="trieste", erasm="trieste", local=_it_links("trieste")),
    "genoa": _c("IT", "Italy", "Genoa", 44.4056, 8.9463, "Genoa--Italy", spota="genoa", uni="genoa", erasm="genoa", local=_it_links("genova")),
    "palermo": _c("IT", "Italy", "Palermo", 38.1157, 13.3615, "Palermo--Italy", spota="palermo", uni="palermo", erasm="palermo", local=_it_links("palermo")),
    "catania": _c("IT", "Italy", "Catania", 37.5079, 15.083, "Catania--Italy", spota="catania", uni="catania", erasm="catania", local=_it_links("catania")),
    "bari": _c("IT", "Italy", "Bari", 41.1171, 16.8719, "Bari--Italy", spota="bari", uni="bari", erasm="bari", local=_it_links("bari")),
    "verona": _c("IT", "Italy", "Verona", 45.4384, 10.9916, "Verona--Italy", spota="verona", uni="verona", erasm="verona", local=_it_links("verona")),
    "trento": _c("IT", "Italy", "Trento", 46.0748, 11.1217, "Trento--Italy", spota="trento", uni="trento", erasm="trento", local=_it_links("trento")),
    "perugia": _c("IT", "Italy", "Perugia", 43.1107, 12.3908, "Perugia--Italy", spota="perugia", uni="perugia", erasm="perugia", local=_it_links("perugia")),
    "siena": _c("IT", "Italy", "Siena", 43.3188, 11.3308, "Siena--Italy", spota="siena", uni="siena", erasm="siena", local=_it_links("siena")),
    "cagliari": _c("IT", "Italy", "Cagliari", 39.2238, 9.1217, "Cagliari--Italy", spota="cagliari", uni="cagliari", erasm="cagliari", local=_it_links("cagliari")),
    "strasbourg": _c("FR", "France", "Strasbourg", 48.5734, 7.7521, "Strasbourg--France", spota="strasbourg", uni="strasbourg", erasm="strasbourg", local=_fr_links("Strasbourg")),
    "nantes": _c("FR", "France", "Nantes", 47.2184, -1.5536, "Nantes--France", spota="nantes", uni="nantes", erasm="nantes", local=_fr_links("Nantes")),
    "rennes": _c("FR", "France", "Rennes", 48.1173, -1.6778, "Rennes--France", spota="rennes", uni="rennes", erasm="rennes", local=_fr_links("Rennes")),
    "grenoble": _c("FR", "France", "Grenoble", 45.1885, 5.7245, "Grenoble--France", spota="grenoble", uni="grenoble", erasm="grenoble", local=_fr_links("Grenoble")),
    "nice": _c("FR", "France", "Nice", 43.7102, 7.262, "Nice--France", spota="nice", uni="nice", erasm="nice", local=_fr_links("Nice")),
    "tours": _c("FR", "France", "Tours", 47.3941, 0.6848, "Tours--France", spota="tours", uni="tours", erasm="tours", local=_fr_links("Tours")),
    "angers": _c("FR", "France", "Angers", 47.4784, -0.5632, "Angers--France", spota="angers", uni="angers", erasm="angers", local=_fr_links("Angers")),
    "poitiers": _c("FR", "France", "Poitiers", 46.5802, 0.3404, "Poitiers--France", spota="poitiers", uni="poitiers", erasm="poitiers", local=_fr_links("Poitiers")),
    "dresden": _c("DE", "Germany", "Dresden", 51.0504, 13.7373, "Dresden--Germany", spota="dresden", uni="dresden", erasm="dresden", local=_de_links("Dresden.27", "sachsen/dresden")),
    "bonn": _c("DE", "Germany", "Bonn", 50.7374, 7.0982, "Bonn--Germany", spota="bonn", uni="bonn", erasm="bonn", local=_de_links("Bonn.13", "nordrhein-westfalen/bonn")),
    "freiburg": _c("DE", "Germany", "Freiburg", 47.999, 7.8421, "Freiburg--Germany", spota="freiburg", uni="freiburg", erasm="freiburg", local=_de_links("Freiburg.43", "baden-wuerttemberg/freiburg-im-breisgau")),
    "tubingen": _c("DE", "Germany", "Tubingen", 48.5216, 9.0576, "Tubingen--Germany", spota="tubingen", uni="tubingen", erasm="tubingen", local=_de_links("Tuebingen.127", "baden-wuerttemberg/tuebingen")),
    "aachen": _c("DE", "Germany", "Aachen", 50.7753, 6.0839, "Aachen--Germany", spota="aachen", uni="aachen", erasm="aachen", local=_de_links("Aachen.1", "nordrhein-westfalen/aachen")),
    "munster": _c("DE", "Germany", "Munster", 51.9607, 7.6261, "Munster--Germany", spota="munster", uni="munster", erasm="munster", local=_de_links("Muenster.91", "nordrhein-westfalen/muenster")),
    "dusseldorf": _c("DE", "Germany", "Dusseldorf", 51.2277, 6.7735, "Dusseldorf--Germany", spota="dusseldorf", uni="dusseldorf", erasm="dusseldorf", local=_de_links("Duesseldorf.30", "nordrhein-westfalen/duesseldorf")),
    "bremen": _c("DE", "Germany", "Bremen", 53.0793, 8.8017, "Bremen--Germany", spota="bremen", uni="bremen", erasm="bremen", local=_de_links("Bremen.17", "bremen/bremen")),
    "hannover": _c("DE", "Germany", "Hannover", 52.3759, 9.732, "Hannover--Germany", spota="hannover", uni="hannover", erasm="hannover", local=_de_links("Hannover.57", "niedersachsen/hannover")),
    "karlsruhe": _c("DE", "Germany", "Karlsruhe", 49.0069, 8.4037, "Karlsruhe--Germany", spota="karlsruhe", uni="karlsruhe", erasm="karlsruhe", local=_de_links("Karlsruhe.68", "baden-wuerttemberg/karlsruhe")),
    "nuremberg": _c("DE", "Germany", "Nuremberg", 49.4521, 11.0767, "Nuremberg--Germany", spota="nuremberg", uni="nuremberg", erasm="nuremberg", local=_de_links("Nuernberg.96", "bayern/nuernberg")),
    "lublin": _c("PL", "Poland", "Lublin", 51.2465, 22.5684, "Lublin--Poland", spota="lublin", uni="lublin", erasm="lublin", local=_pl_links("lublin", "lubelskie")),
    "torun": _c("PL", "Poland", "Torun", 53.0138, 18.5984, "Torun--Poland", spota="torun", uni="torun", erasm="torun", local=_pl_links("torun", "kujawsko-pomorskie")),
    "katowice": _c("PL", "Poland", "Katowice", 50.2649, 19.0238, "Katowice--Poland", spota="katowice", uni="katowice", erasm="katowice", local=_pl_links("katowice", "slaskie")),
    "bialystok": _c("PL", "Poland", "Bialystok", 53.1325, 23.1688, "Bialystok--Poland", spota="bialystok", uni="bialystok", erasm="bialystok", local=_pl_links("bialystok", "podlaskie")),
    "szczecin": _c("PL", "Poland", "Szczecin", 53.4285, 14.5528, "Szczecin--Poland", spota="szczecin", uni="szczecin", erasm="szczecin", local=_pl_links("szczecin", "zachodniopomorskie")),
    "bydgoszcz": _c("PL", "Poland", "Bydgoszcz", 53.1235, 18.0084, "Bydgoszcz--Poland", spota="bydgoszcz", uni="bydgoszcz", erasm="bydgoszcz", local=_pl_links("bydgoszcz", "kujawsko-pomorskie")),
    "rotterdam": _c("NL", "Netherlands", "Rotterdam", 51.9244, 4.4777, "Rotterdam--Netherlands", spota="rotterdam", uni="rotterdam", erasm="rotterdam", local=_nl_links("rotterdam")),
    "leiden": _c("NL", "Netherlands", "Leiden", 52.1601, 4.497, "Leiden--Netherlands", spota="leiden", uni="leiden", erasm="leiden", local=_nl_links("leiden")),
    "delft": _c("NL", "Netherlands", "Delft", 52.0116, 4.3571, "Delft--Netherlands", spota="delft", uni="delft", erasm="delft", local=_nl_links("delft")),
    "eindhoven": _c("NL", "Netherlands", "Eindhoven", 51.4416, 5.4697, "Eindhoven--Netherlands", spota="eindhoven", uni="eindhoven", erasm="eindhoven", local=_nl_links("eindhoven")),
    "maastricht": _c("NL", "Netherlands", "Maastricht", 50.8514, 5.691, "Maastricht--Netherlands", spota="maastricht", uni="maastricht", erasm="maastricht", local=_nl_links("maastricht")),
    "nijmegen": _c("NL", "Netherlands", "Nijmegen", 51.8126, 5.8372, "Nijmegen--Netherlands", spota="nijmegen", uni="nijmegen", erasm="nijmegen", local=_nl_links("nijmegen")),
    "antwerp": _c("BE", "Belgium", "Antwerp", 51.2194, 4.4025, "Antwerp--Belgium", spota="antwerp", uni="antwerp", erasm="antwerp", local=_be_links("antwerp")),
    "liege": _c("BE", "Belgium", "Liege", 50.6326, 5.5797, "Liege--Belgium", spota="liege", uni="liege", erasm="liege", local=_be_links("liege")),
    "graz": _c("AT", "Austria", "Graz", 47.0707, 15.4395, "Graz--Austria", spota="graz", uni="graz", erasm="graz", local=[("Willhaben", "https://www.willhaben.at/iad/immobilien/mietwohnungen/steiermark/graz")]),
    "innsbruck": _c("AT", "Austria", "Innsbruck", 47.2692, 11.4041, "Innsbruck--Austria", spota="innsbruck", uni="innsbruck", erasm="innsbruck", local=[("Willhaben", "https://www.willhaben.at/iad/immobilien/mietwohnungen/tirol/innsbruck")]),
    "salzburg": _c("AT", "Austria", "Salzburg", 47.8095, 13.055, "Salzburg--Austria", spota="salzburg", uni="salzburg", erasm="salzburg", local=[("Willhaben", "https://www.willhaben.at/iad/immobilien/mietwohnungen/salzburg/salzburg-stadt")]),
    "olomouc": _c("CZ", "Czech-Republic", "Olomouc", 49.5938, 17.2509, "Olomouc--Czech-Republic", spota="olomouc", uni="olomouc", erasm="olomouc", local=_cz_links("olomouc", "Olomouc")),
    "plzen": _c("CZ", "Czech-Republic", "Plzen", 49.7384, 13.3736, "Plzen--Czech-Republic", spota="plzen", uni="plzen", erasm="plzen", local=_cz_links("plzen", "Plzen")),
    "debrecen": _c("HU", "Hungary", "Debrecen", 47.5316, 21.6273, "Debrecen--Hungary", spota="debrecen", uni="debrecen", erasm="debrecen", local=[("Ingatlan.com", "https://ingatlan.com/lista/kiado+lakas+debrecen")]),
    "szeged": _c("HU", "Hungary", "Szeged", 46.253, 20.1414, "Szeged--Hungary", spota="szeged", uni="szeged", erasm="szeged", local=[("Ingatlan.com", "https://ingatlan.com/lista/kiado+lakas+szeged")]),
    "pecs": _c("HU", "Hungary", "Pecs", 46.0727, 18.2323, "Pecs--Hungary", spota="pecs", uni="pecs", erasm="pecs", local=[("Ingatlan.com", "https://ingatlan.com/lista/kiado+lakas+pecs")]),
    "iasi": _c("RO", "Romania", "Iasi", 47.1585, 27.6014, "Iasi--Romania", spota="iasi", uni="iasi", erasm="iasi", local=_ro_links("iasi")),
    "timisoara": _c("RO", "Romania", "Timisoara", 45.7489, 21.2087, "Timisoara--Romania", spota="timisoara", uni="timisoara", erasm="timisoara", local=_ro_links("timisoara")),
    "brasov": _c("RO", "Romania", "Brasov", 45.6427, 25.5887, "Brasov--Romania", spota="brasov", uni="brasov", erasm="brasov", local=_ro_links("brasov")),
    "rijeka": _c("HR", "Croatia", "Rijeka", 45.3271, 14.4422, "Rijeka--Croatia", spota="rijeka", uni="rijeka", erasm="rijeka", local=_hr_links("rijeka")),
    "zadar": _c("HR", "Croatia", "Zadar", 44.1194, 15.2314, "Zadar--Croatia", spota="zadar", uni="zadar", erasm="zadar", local=_hr_links("zadar")),
    "kosice": _c("SK", "Slovakia", "Kosice", 48.7164, 21.2611, "Kosice--Slovakia", spota="kosice", uni="kosice", erasm="kosice", local=[("Nehnutelnosti.sk", "https://www.nehnutelnosti.sk/kosice/byty/prenajom/")]),
    "maribor": _c("SI", "Slovenia", "Maribor", 46.5547, 15.6459, "Maribor--Slovenia", spota="maribor", uni="maribor", erasm="maribor", local=[("Nepremicnine.net", "https://www.nepremicnine.net/oglasi-oddaja/podravska/maribor/stanovanje/")]),
    "plovdiv": _c("BG", "Bulgaria", "Plovdiv", 42.1354, 24.7453, "Plovdiv--Bulgaria", spota="plovdiv", uni="plovdiv", erasm="plovdiv", local=[("Imot.bg", "https://www.imot.bg/pcgi/imot.cgi?act=3&slink=plovdiv")]),
    "varna": _c("BG", "Bulgaria", "Varna", 43.2141, 27.9147, "Varna--Bulgaria", spota="varna", uni="varna", erasm="varna", local=[("Imot.bg", "https://www.imot.bg/pcgi/imot.cgi?act=3&slink=varna")]),
    "limassol": _c("CY", "Cyprus", "Limassol", 34.7071, 33.0226, "Limassol--Cyprus", spota="limassol", uni="limassol", erasm="limassol", local=[("Bazaraki", "https://www.bazaraki.com/real-estate-to-rent/apartments-flats/limassol-district-limassol/")]),
    "msida": _c("MT", "Malta", "Msida", 35.8978, 14.4894, "Msida--Malta", spota="msida", uni="msida", erasm="msida", local=[("MaltaProperty", "https://www.propertymarket.com.mt/to-let/msida/")]),
    "lund": _c("SE", "Sweden", "Lund", 55.7047, 13.191, "Lund--Sweden", spota="lund", uni="lund", erasm="lund", local=[("Blocket Bostad", "https://bostad.blocket.se/p2/sv/find-home/?homeTypes=apartment&searchAreas=Lund")]),
    "uppsala": _c("SE", "Sweden", "Uppsala", 59.8586, 17.6389, "Uppsala--Sweden", spota="uppsala", uni="uppsala", erasm="uppsala", local=[("Blocket Bostad", "https://bostad.blocket.se/p2/sv/find-home/?homeTypes=apartment&searchAreas=Uppsala")]),
    "gothenburg": _c("SE", "Sweden", "Gothenburg", 57.7089, 11.9746, "Gothenburg--Sweden", spota="gothenburg", uni="gothenburg", erasm="gothenburg", local=[("Blocket Bostad", "https://bostad.blocket.se/p2/sv/find-home/?homeTypes=apartment&searchAreas=G%C3%B6teborg")]),
    "bergen": _c("NO", "Norway", "Bergen", 60.3913, 5.3221, "Bergen--Norway", spota="bergen", uni="bergen", erasm="bergen", local=[("Finn.no", "https://www.finn.no/realestate/lettings/search.html?location=0.20220")]),
    "trondheim": _c("NO", "Norway", "Trondheim", 63.4305, 10.3951, "Trondheim--Norway", spota="trondheim", uni="trondheim", erasm="trondheim", local=[("Finn.no", "https://www.finn.no/realestate/lettings/search.html?location=0.20318")]),
    "aarhus": _c("DK", "Denmark", "Aarhus", 56.1629, 10.2039, "Aarhus--Denmark", spota="aarhus", uni="aarhus", erasm="aarhus", local=[("BoligPortal", "https://www.boligportal.dk/en/apartments/aarhus/")]),
    "turku": _c("FI", "Finland", "Turku", 60.4518, 22.2666, "Turku--Finland", spota="turku", uni="turku", erasm="turku", local=[("Oikotie", "https://asunnot.oikotie.fi/vuokra-asunnot?locations=%5B%5B853,6,%22Turku%22%5D%5D")]),
    "tampere": _c("FI", "Finland", "Tampere", 61.4978, 23.761, "Tampere--Finland", spota="tampere", uni="tampere", erasm="tampere", local=[("Oikotie", "https://asunnot.oikotie.fi/vuokra-asunnot?locations=%5B%5B837,6,%22Tampere%22%5D%5D")]),
    "cork": _c("IE", "Ireland", "Cork", 51.8985, -8.4756, "Cork--Ireland", spota="cork", uni="cork", erasm="cork", local=[("Daft.ie", "https://www.daft.ie/property-for-rent/cork-city")]),
    "galway": _c("IE", "Ireland", "Galway", 53.2707, -9.0568, "Galway--Ireland", spota="galway", uni="galway", erasm="galway", local=[("Daft.ie", "https://www.daft.ie/property-for-rent/galway-city")]),
    "glasgow": _c("GB", "United-Kingdom", "Glasgow", 55.8642, -4.2518, "Glasgow--United-Kingdom", spota="glasgow", uni="glasgow", erasm="glasgow", local=_gb_links("Glasgow")),
    "bristol": _c("GB", "United-Kingdom", "Bristol", 51.4545, -2.5879, "Bristol--United-Kingdom", spota="bristol", uni="bristol", erasm="bristol", local=_gb_links("Bristol")),
    "oxford": _c("GB", "United-Kingdom", "Oxford", 51.752, -1.2577, "Oxford--United-Kingdom", spota="oxford", uni="oxford", erasm="oxford", local=_gb_links("Oxford")),
    "cambridge": _c("GB", "United-Kingdom", "Cambridge", 52.2053, 0.1218, "Cambridge--United-Kingdom", spota="cambridge", uni="cambridge", erasm="cambridge", local=_gb_links("Cambridge")),
    "lausanne": _c("CH", "Switzerland", "Lausanne", 46.5197, 6.6323, "Lausanne--Switzerland", spota="lausanne", uni="lausanne", erasm="lausanne", local=_ch_links("Lausanne")),
    "bern": _c("CH", "Switzerland", "Bern", 46.948, 7.4474, "Bern--Switzerland", spota="bern", uni="bern", erasm="bern", local=_ch_links("Bern")),
    "tartu": _c("EE", "Estonia", "Tartu", 58.378, 26.729, "Tartu--Estonia", spota="tartu", uni="tartu", erasm="tartu", local=[("KV.ee", "https://www.kv.ee/?act=search.simple&deal_type=2&county=12&parish=1063")]),
    "kaunas": _c("LT", "Lithuania", "Kaunas", 54.8985, 23.9036, "Kaunas--Lithuania", spota="kaunas", uni="kaunas", erasm="kaunas", local=[("Aruodas.lt", "https://en.aruodas.lt/butu-nuoma/kaune/")]),
    "istanbul": _c("TR", "Turkey", "Istanbul", 41.0082, 28.9784, "Istanbul--Turkey", spota="istanbul", uni="istanbul", erasm="istanbul", local=_tr_links("istanbul")),
    "ankara": _c("TR", "Turkey", "Ankara", 39.9334, 32.8597, "Ankara--Turkey", spota="ankara", uni="ankara", erasm="ankara", local=_tr_links("ankara")),
    "izmir": _c("TR", "Turkey", "Izmir", 38.4237, 27.1428, "Izmir--Turkey", spota="izmir", uni="izmir", erasm="izmir", local=_tr_links("izmir")),
    "novi-sad": _c("RS", "Serbia", "Novi Sad", 45.2671, 19.8335, "Novi-Sad--Serbia", spota="novi-sad", uni="novi-sad", erasm="novi-sad", local=[("HaloOglasi", "https://www.halooglasi.com/nekretnine/izdavanje-stanova/novi-sad")]),
    "skopje": _c("MK", "North-Macedonia", "Skopje", 41.9981, 21.4254, "Skopje--North-Macedonia", spota="skopje", uni="skopje", erasm="skopje", local=[("Pazar3", "https://www.pazar3.mk/ads/real-estate/apartments/rent/skopje")]),
    "tirana": _c("AL", "Albania", "Tirana", 41.3275, 19.8187, "Tirana--Albania", spota="tirana", uni="tirana", erasm="tirana", local=[("MerrJep", "https://www.merrjep.al/njoftime/pasuri-te-paluajtshme/banesa-me-qira/tirane/")]),
    "sarajevo": _c("BA", "Bosnia-Herzegovina", "Sarajevo", 43.8563, 18.4131, "Sarajevo--Bosnia-Herzegovina", spota="sarajevo", uni="sarajevo", erasm="sarajevo", local=[("OLX.ba", "https://olx.ba/pretraga?category_id=23&canton=9")]),
    "podgorica": _c("ME", "Montenegro", "Podgorica", 42.4304, 19.2594, "Podgorica--Montenegro", spota="podgorica", uni="podgorica", erasm="podgorica", local=[("RealEstate.me", "https://www.realitica.com/stanovi-podgorica-izdavanje/")]),
    "kyiv": _c("UA", "Ukraine", "Kyiv", 50.4501, 30.5234, "Kyiv--Ukraine", spota="kyiv", uni="kyiv", erasm="kyiv", local=_ua_links("kiev")),
    "lviv": _c("UA", "Ukraine", "Lviv", 49.8397, 24.0297, "Lviv--Ukraine", spota="lviv", uni="lviv", erasm="lviv", local=_ua_links("lvov")),
}

# Comprehensive pan-European city expansion (all Spanish provinces, university & major cities across 45+ countries)
_COUNTRY_META: Dict[str, Tuple[str, str]] = {
    "ES": ("Spain", "es"), "IT": ("Italy", "it"), "FR": ("France", "fr"), "DE": ("Germany", "de"),
    "GB": ("United-Kingdom", "gb"), "PT": ("Portugal", "pt"), "PL": ("Poland", "pl"), "NL": ("Netherlands", "nl"),
    "BE": ("Belgium", "be"), "AT": ("Austria", "at"), "CH": ("Switzerland", "ch"), "CZ": ("Czech-Republic", "cz"),
    "SK": ("Slovakia", "sk"), "HU": ("Hungary", "hu"), "RO": ("Romania", "ro"), "BG": ("Bulgaria", "bg"),
    "GR": ("Greece", "gr"), "HR": ("Croatia", "hr"), "SI": ("Slovenia", "si"), "SE": ("Sweden", "se"),
    "NO": ("Norway", "no"), "DK": ("Denmark", "dk"), "FI": ("Finland", "fi"), "IS": ("Iceland", "is"),
    "EE": ("Estonia", "ee"), "LV": ("Latvia", "lv"), "LT": ("Lithuania", "lt"), "IE": ("Ireland", "ie"),
    "RS": ("Serbia", "rs"), "BA": ("Bosnia-Herzegovina", "ba"), "MK": ("North-Macedonia", "mk"),
    "AL": ("Albania", "al"), "ME": ("Montenegro", "me"), "XK": ("Kosovo", "xk"), "MD": ("Moldova", "md"),
    "UA": ("Ukraine", "ua"), "GE": ("Georgia", "ge"), "AM": ("Armenia", "am"), "TR": ("Turkey", "tr"),
    "CY": ("Cyprus", "cy"), "AD": ("Andorra", "ad"), "MC": ("Monaco", "mc"), "SM": ("San-Marino", "sm"),
    "LI": ("Liechtenstein", "li"), "GI": ("Gibraltar", "gi"), "FO": ("Faroe-Islands", "fo"),
}

_EXTRA_EU_CITIES: List[Tuple[str, str, str, float, float]] = [
    # Spain (all provincial capitals & university cities)
    ("burgos", "ES", "Burgos", 42.3439, -3.6969),
    ("leon", "ES", "Leon", 42.5987, -5.5671),
    ("oviedo", "ES", "Oviedo", 43.3614, -5.8593),
    ("gijon", "ES", "Gijon", 43.5322, -5.6611),
    ("santander", "ES", "Santander", 43.4623, -3.8099),
    ("logrono", "ES", "Logrono", 42.4627, -2.4450),
    ("vitoria", "ES", "Vitoria-Gasteiz", 42.8467, -2.6716),
    ("lleida", "ES", "Lleida", 41.6176, 0.6200),
    ("girona", "ES", "Girona", 41.9794, 2.8214),
    ("tarragona", "ES", "Tarragona", 41.1189, 1.2445),
    ("castellon", "ES", "Castellon de la Plana", 39.9864, -0.0513),
    ("albacete", "ES", "Albacete", 38.9943, -1.8585),
    ("toledo", "ES", "Toledo", 39.8628, -4.0273),
    ("ciudad-real", "ES", "Ciudad Real", 38.9848, -3.9274),
    ("cuenca", "ES", "Cuenca", 40.0704, -2.1374),
    ("guadalajara", "ES", "Guadalajara", 40.6332, -3.1669),
    ("segovia", "ES", "Segovia", 40.9429, -4.1088),
    ("avila", "ES", "Avila", 40.6567, -4.6812),
    ("palencia", "ES", "Palencia", 42.0096, -4.5288),
    ("zamora", "ES", "Zamora", 41.5035, -5.7468),
    ("soria", "ES", "Soria", 41.7666, -2.4790),
    ("badajoz", "ES", "Badajoz", 38.8794, -6.9707),
    ("caceres", "ES", "Caceres", 39.4753, -6.3724),
    ("huelva", "ES", "Huelva", 37.2614, -6.9447),
    ("jaen", "ES", "Jaen", 37.7796, -3.7849),
    ("almeria", "ES", "Almeria", 36.8340, -2.4637),
    ("elche", "ES", "Elche", 38.2699, -0.7126),
    ("cartagena", "ES", "Cartagena", 37.6257, -0.9966),
    ("a-coruna", "ES", "A Coruna", 43.3623, -8.4115),
    ("ourense", "ES", "Ourense", 42.3358, -7.8639),
    ("lugo", "ES", "Lugo", 43.0097, -7.5568),
    ("pontevedra", "ES", "Pontevedra", 42.4310, -8.6444),
    ("las-palmas", "ES", "Las Palmas de Gran Canaria", 28.1235, -15.4363),
    ("huesca", "ES", "Huesca", 42.1401, -0.4089),
    ("teruel", "ES", "Teruel", 40.3457, -1.1065),
    ("alcala-de-henares", "ES", "Alcala de Henares", 40.4819, -3.3635),
    ("getafe", "ES", "Getafe", 40.3083, -3.7327),
    ("leganes", "ES", "Leganes", 40.3272, -3.7635),
    ("sabadell", "ES", "Sabadell", 41.5433, 2.1094),
    ("terrassa", "ES", "Terrassa", 41.5632, 2.0089),
    ("badalona", "ES", "Badalona", 41.4500, 2.2474),
    ("marbella", "ES", "Marbella", 36.5101, -4.8824),
    ("jerez", "ES", "Jerez de la Frontera", 36.6850, -6.1261),
    ("ceuta", "ES", "Ceuta", 35.8894, -5.3213),
    ("melilla", "ES", "Melilla", 35.2923, -2.9381),
    # Italy
    ("parma", "IT", "Parma", 44.8015, 10.3279),
    ("modena", "IT", "Modena", 44.6471, 10.9252),
    ("ferrara", "IT", "Ferrara", 44.8381, 11.6198),
    ("bergamo", "IT", "Bergamo", 45.6983, 9.6773),
    ("brescia", "IT", "Brescia", 45.5416, 10.2118),
    ("lecce", "IT", "Lecce", 40.3515, 18.1750),
    ("salerno", "IT", "Salerno", 40.6824, 14.7681),
    ("messina", "IT", "Messina", 38.1938, 15.5540),
    ("reggio-calabria", "IT", "Reggio Calabria", 38.1113, 15.6473),
    ("ancona", "IT", "Ancona", 43.6158, 13.5189),
    ("urbino", "IT", "Urbino", 43.7263, 12.6363),
    ("udine", "IT", "Udine", 46.0711, 13.2346),
    ("bolzano", "IT", "Bolzano", 46.4983, 11.3548),
    ("sassari", "IT", "Sassari", 40.7259, 8.5557),
    ("pavia", "IT", "Pavia", 45.1847, 9.1582),
    ("como", "IT", "Como", 45.8081, 9.0852),
    ("lucca", "IT", "Lucca", 43.8429, 10.5027),
    ("rimini", "IT", "Rimini", 44.0678, 12.5695),
    ("pescara", "IT", "Pescara", 42.4618, 14.2161),
    ("foggia", "IT", "Foggia", 41.4622, 15.5446),
    ("cosenza", "IT", "Cosenza", 39.2983, 16.2537),
    ("laquila", "IT", "L'Aquila", 42.3498, 13.3995),
    ("camerino", "IT", "Camerino", 43.1361, 13.0686),
    ("macerata", "IT", "Macerata", 43.2988, 13.4533),
    ("viterbo", "IT", "Viterbo", 42.4207, 12.1077),
    # France
    ("dijon", "FR", "Dijon", 47.3220, 5.0415),
    ("clermont-ferrand", "FR", "Clermont-Ferrand", 45.7772, 3.0870),
    ("reims", "FR", "Reims", 49.2583, 4.0317),
    ("rouen", "FR", "Rouen", 49.4432, 1.0999),
    ("caen", "FR", "Caen", 49.1829, -0.3707),
    ("orleans", "FR", "Orleans", 47.9029, 1.9093),
    ("metz", "FR", "Metz", 49.1193, 6.1757),
    ("nancy", "FR", "Nancy", 48.6921, 6.1844),
    ("besancon", "FR", "Besancon", 47.2378, 6.0241),
    ("limoges", "FR", "Limoges", 45.8336, 1.2611),
    ("pau", "FR", "Pau", 43.2951, -0.3708),
    ("perpignan", "FR", "Perpignan", 42.6887, 2.8948),
    ("avignon", "FR", "Avignon", 43.9493, 4.8055),
    ("aix-en-provence", "FR", "Aix-en-Provence", 43.5297, 5.4474),
    ("toulon", "FR", "Toulon", 43.1242, 5.9280),
    ("brest", "FR", "Brest", 48.3904, -4.4861),
    ("le-havre", "FR", "Le Havre", 49.4944, 0.1079),
    ("amiens", "FR", "Amiens", 49.8941, 2.2958),
    ("saint-etienne", "FR", "Saint-Etienne", 45.4397, 4.3872),
    ("mulhouse", "FR", "Mulhouse", 47.7508, 7.3359),
    ("annecy", "FR", "Annecy", 45.8992, 6.1294),
    ("chambery", "FR", "Chambery", 45.5646, 5.9178),
    ("la-rochelle", "FR", "La Rochelle", 46.1603, -1.1511),
    ("nimes", "FR", "Nimes", 43.8367, 4.3601),
    ("bayonne", "FR", "Bayonne", 43.4929, -1.4748),
    # Germany
    ("bochum", "DE", "Bochum", 51.4818, 7.2162),
    ("dortmund", "DE", "Dortmund", 51.5136, 7.4653),
    ("essen", "DE", "Essen", 51.4556, 7.0116),
    ("duisburg", "DE", "Duisburg", 51.4344, 6.7623),
    ("kiel", "DE", "Kiel", 54.3233, 10.1228),
    ("rostock", "DE", "Rostock", 54.0924, 12.0991),
    ("greifswald", "DE", "Greifswald", 54.0865, 13.3923),
    ("lubeck", "DE", "Lubeck", 53.8655, 10.6866),
    ("oldenburg", "DE", "Oldenburg", 53.1435, 8.2146),
    ("osnabruck", "DE", "Osnabruck", 52.2799, 8.0472),
    ("gottingen", "DE", "Gottingen", 51.5413, 9.9158),
    ("braunschweig", "DE", "Braunschweig", 52.2689, 10.5268),
    ("magdeburg", "DE", "Magdeburg", 52.1205, 11.6276),
    ("halle", "DE", "Halle", 51.4828, 11.9700),
    ("jena", "DE", "Jena", 50.9271, 11.5892),
    ("weimar", "DE", "Weimar", 50.9795, 11.3235),
    ("erfurt", "DE", "Erfurt", 50.9848, 11.0299),
    ("potsdam", "DE", "Potsdam", 52.3906, 13.0645),
    ("wurzburg", "DE", "Wurzburg", 49.7913, 9.9534),
    ("erlangen", "DE", "Erlangen", 49.5897, 11.0120),
    ("regensburg", "DE", "Regensburg", 49.0134, 12.1016),
    ("passau", "DE", "Passau", 48.5667, 13.4319),
    ("augsburg", "DE", "Augsburg", 48.3705, 10.8978),
    ("ulm", "DE", "Ulm", 48.4011, 9.9876),
    ("konstanz", "DE", "Konstanz", 47.6779, 9.1732),
    ("mannheim", "DE", "Mannheim", 49.4875, 8.4660),
    ("mainz", "DE", "Mainz", 49.9929, 8.2473),
    ("wiesbaden", "DE", "Wiesbaden", 50.0782, 8.2398),
    ("darmstadt", "DE", "Darmstadt", 49.8728, 8.6512),
    ("marburg", "DE", "Marburg", 50.8022, 8.7668),
    ("giessen", "DE", "Giessen", 50.5841, 8.6784),
    ("trier", "DE", "Trier", 49.7499, 6.6371),
    ("saarbrucken", "DE", "Saarbrucken", 49.2402, 6.9969),
    ("bielefeld", "DE", "Bielefeld", 52.0302, 8.5325),
    ("paderborn", "DE", "Paderborn", 51.7189, 8.7575),
    ("siegen", "DE", "Siegen", 50.8748, 8.0243),
    ("kassel", "DE", "Kassel", 51.3127, 9.4797),
    ("chemnitz", "DE", "Chemnitz", 50.8278, 12.9214),
    ("bayreuth", "DE", "Bayreuth", 49.9456, 11.5713),
    ("bamberg", "DE", "Bamberg", 49.8988, 10.9028),
    # United Kingdom
    ("birmingham", "GB", "Birmingham", 52.4862, -1.8904),
    ("leeds", "GB", "Leeds", 53.8008, -1.5491),
    ("liverpool", "GB", "Liverpool", 53.4084, -2.9916),
    ("sheffield", "GB", "Sheffield", 53.3811, -1.4701),
    ("newcastle", "GB", "Newcastle upon Tyne", 54.9783, -1.6178),
    ("nottingham", "GB", "Nottingham", 52.9548, -1.1581),
    ("leicester", "GB", "Leicester", 52.6369, -1.1398),
    ("coventry", "GB", "Coventry", 52.4068, -1.5197),
    ("southampton", "GB", "Southampton", 50.9097, -1.4044),
    ("portsmouth", "GB", "Portsmouth", 50.8198, -1.0880),
    ("brighton", "GB", "Brighton", 50.8225, -0.1372),
    ("reading", "GB", "Reading", 51.4543, -0.9781),
    ("exeter", "GB", "Exeter", 50.7184, -3.5339),
    ("york", "GB", "York", 53.9600, -1.0873),
    ("bath", "GB", "Bath", 51.3758, -2.3599),
    ("durham", "GB", "Durham", 54.7753, -1.5849),
    ("lancaster", "GB", "Lancaster", 54.0466, -2.8007),
    ("aberdeen", "GB", "Aberdeen", 57.1497, -2.0943),
    ("dundee", "GB", "Dundee", 56.4620, -2.9707),
    ("st-andrews", "GB", "St Andrews", 56.3398, -2.7967),
    ("cardiff", "GB", "Cardiff", 51.4816, -3.1791),
    ("swansea", "GB", "Swansea", 51.6214, -3.9436),
    ("belfast", "GB", "Belfast", 54.5973, -5.9301),
    ("norwich", "GB", "Norwich", 52.6309, 1.2974),
    ("plymouth", "GB", "Plymouth", 50.3755, -4.1427),
    # Portugal
    ("setubal", "PT", "Setubal", 38.5244, -8.8882),
    ("leiria", "PT", "Leiria", 39.7436, -8.8071),
    ("viseu", "PT", "Viseu", 40.6566, -7.9125),
    ("guimaraes", "PT", "Guimaraes", 41.4425, -8.2918),
    ("covilha", "PT", "Covilha", 40.2804, -7.5046),
    ("vila-real", "PT", "Vila Real", 41.3006, -7.7441),
    ("funchal", "PT", "Funchal", 32.6669, -16.9241),
    ("ponta-delgada", "PT", "Ponta Delgada", 37.7412, -25.6756),
    ("portimao", "PT", "Portimao", 37.1362, -8.5377),
    ("santarem", "PT", "Santarem", 39.2362, -8.6860),
    ("castelo-branco", "PT", "Castelo Branco", 39.8222, -7.4909),
    ("braganca", "PT", "Braganca", 41.8061, -6.7567),
    # Poland
    ("gdynia", "PL", "Gdynia", 54.5189, 18.5305),
    ("sopot", "PL", "Sopot", 54.4416, 18.5601),
    ("olsztyn", "PL", "Olsztyn", 53.7784, 20.4801),
    ("rzeszow", "PL", "Rzeszow", 50.0412, 21.9991),
    ("kielce", "PL", "Kielce", 50.8661, 20.6286),
    ("opole", "PL", "Opole", 50.6751, 17.9213),
    ("zielona-gora", "PL", "Zielona Gora", 51.9356, 15.5062),
    ("czestochowa", "PL", "Czestochowa", 50.8118, 19.1203),
    ("radom", "PL", "Radom", 51.4027, 21.1471),
    ("gliwice", "PL", "Gliwice", 50.2945, 18.6714),
    ("zabrze", "PL", "Zabrze", 50.3249, 18.7857),
    ("bytom", "PL", "Bytom", 50.3484, 18.9157),
    ("bielsko-biala", "PL", "Bielsko-Biala", 49.8224, 19.0584),
    ("koszalin", "PL", "Koszalin", 54.1944, 16.1715),
    ("slupsk", "PL", "Slupsk", 54.4641, 17.0285),
    # Netherlands
    ("the-hague", "NL", "The Hague", 52.0705, 4.3007),
    ("tilburg", "NL", "Tilburg", 51.5606, 5.0919),
    ("breda", "NL", "Breda", 51.5719, 4.7683),
    ("enschede", "NL", "Enschede", 52.2215, 6.8937),
    ("wageningen", "NL", "Wageningen", 51.9692, 5.6654),
    ("arnhem", "NL", "Arnhem", 51.9851, 5.8987),
    ("zwolle", "NL", "Zwolle", 52.5168, 6.0830),
    ("leeuwarden", "NL", "Leeuwarden", 53.2012, 5.7999),
    ("haarlem", "NL", "Haarlem", 52.3874, 4.6462),
    # Belgium
    ("bruges", "BE", "Bruges", 51.2093, 3.2247),
    ("namur", "BE", "Namur", 50.4674, 4.8719),
    ("mons", "BE", "Mons", 50.4542, 3.9523),
    ("hasselt", "BE", "Hasselt", 50.9307, 5.3325),
    ("kortrijk", "BE", "Kortrijk", 50.8279, 3.2649),
    ("louvain-la-neuve", "BE", "Louvain-la-Neuve", 50.6681, 4.6118),
    ("charleroi", "BE", "Charleroi", 50.4108, 4.4446),
    # Austria
    ("linz", "AT", "Linz", 48.3069, 14.2858),
    ("klagenfurt", "AT", "Klagenfurt", 46.6365, 14.3122),
    ("leoben", "AT", "Leoben", 47.3765, 15.0914),
    ("krems", "AT", "Krems", 48.4092, 15.6142),
    ("st-polten", "AT", "St. Polten", 48.2047, 15.6256),
    # Switzerland
    ("lugano", "CH", "Lugano", 46.0037, 8.9511),
    ("st-gallen", "CH", "St. Gallen", 47.4245, 9.3767),
    ("fribourg", "CH", "Fribourg", 46.8065, 7.1620),
    ("neuchatel", "CH", "Neuchatel", 46.9900, 6.9293),
    ("winterthur", "CH", "Winterthur", 47.4988, 8.7237),
    ("lucerne", "CH", "Lucerne", 47.0502, 8.3093),
    # Czechia
    ("ostrava", "CZ", "Ostrava", 49.8209, 18.2625),
    ("liberec", "CZ", "Liberec", 50.7663, 15.0543),
    ("ceske-budejovice", "CZ", "Ceske Budejovice", 48.9745, 14.4743),
    ("hradec-kralove", "CZ", "Hradec Kralove", 50.2104, 15.8252),
    ("pardubice", "CZ", "Pardubice", 50.0343, 15.7812),
    ("zlin", "CZ", "Zlin", 49.2244, 17.6628),
    # Slovakia
    ("zilina", "SK", "Zilina", 49.2231, 18.7394),
    ("nitra", "SK", "Nitra", 48.3061, 18.0764),
    ("banska-bystrica", "SK", "Banska Bystrica", 48.7363, 19.1462),
    ("trnava", "SK", "Trnava", 48.3774, 17.5872),
    ("presov", "SK", "Presov", 48.9984, 21.2339),
    # Hungary
    ("gyor", "HU", "Gyor", 47.6875, 17.6504),
    ("miskolc", "HU", "Miskolc", 48.1035, 20.7784),
    ("veszprem", "HU", "Veszprem", 47.0933, 17.9115),
    ("sopron", "HU", "Sopron", 47.6817, 16.5845),
    ("eger", "HU", "Eger", 47.9025, 20.3772),
    ("godollo", "HU", "Godollo", 47.5966, 19.3552),
    # Romania
    ("constanta", "RO", "Constanta", 44.1598, 28.6348),
    ("craiova", "RO", "Craiova", 44.3302, 23.7949),
    ("galati", "RO", "Galati", 45.4353, 28.0080),
    ("oradea", "RO", "Oradea", 47.0465, 21.9189),
    ("sibiu", "RO", "Sibiu", 45.7983, 24.1256),
    ("arad", "RO", "Arad", 46.1866, 21.3123),
    ("ploiesti", "RO", "Ploiesti", 44.9462, 26.0254),
    ("suceava", "RO", "Suceava", 47.6635, 26.2732),
    ("targu-mures", "RO", "Targu Mures", 46.5386, 24.5575),
    # Bulgaria
    ("burgas", "BG", "Burgas", 42.5048, 27.4626),
    ("ruse", "BG", "Ruse", 43.8356, 25.9657),
    ("stara-zagora", "BG", "Stara Zagora", 42.4258, 25.6345),
    ("veliko-tarnovo", "BG", "Veliko Tarnovo", 43.0757, 25.6172),
    ("blagoevgrad", "BG", "Blagoevgrad", 42.0209, 23.0943),
    # Greece
    ("larissa", "GR", "Larissa", 39.6390, 22.4191),
    ("kavala", "GR", "Kavala", 40.9396, 24.4069),
    ("komotini", "GR", "Komotini", 41.1224, 25.4066),
    ("xanthi", "GR", "Xanthi", 41.1349, 24.8880),
    ("kalamata", "GR", "Kalamata", 37.0389, 22.1142),
    ("alexandroupoli", "GR", "Alexandroupoli", 40.8457, 25.8739),
    ("mytilene", "GR", "Mytilene", 39.1067, 26.5547),
    ("syros", "GR", "Syros", 37.4446, 24.9429),
    ("chios", "GR", "Chios", 38.3682, 26.1358),
    ("samos", "GR", "Samos", 37.7548, 26.9765),
    ("agrinio", "GR", "Agrinio", 38.6214, 21.4078),
    ("trikala", "GR", "Trikala", 39.5557, 21.7679),
    # Croatia
    ("osijek", "HR", "Osijek", 45.5550, 18.6955),
    ("pula", "HR", "Pula", 44.8666, 13.8496),
    ("dubrovnik", "HR", "Dubrovnik", 42.6507, 18.0944),
    ("varazdin", "HR", "Varazdin", 46.3057, 16.3366),
    ("sibenik", "HR", "Sibenik", 43.7350, 15.8952),
    # Slovenia
    ("koper", "SI", "Koper", 45.5481, 13.7302),
    ("nova-gorica", "SI", "Nova Gorica", 45.9560, 13.6484),
    ("celje", "SI", "Celje", 46.2397, 15.2677),
    # Nordic countries
    ("malmo", "SE", "Malmo", 55.6050, 13.0038),
    ("linkoping", "SE", "Linkoping", 58.4108, 15.6214),
    ("umea", "SE", "Umea", 63.8258, 20.2630),
    ("orebro", "SE", "Orebro", 59.2753, 15.2134),
    ("karlstad", "SE", "Karlstad", 59.4022, 13.5115),
    ("vaxjo", "SE", "Vaxjo", 56.8790, 14.8059),
    ("jonkoping", "SE", "Jonkoping", 57.7826, 14.1618),
    ("lulea", "SE", "Lulea", 65.5848, 22.1567),
    ("stavanger", "NO", "Stavanger", 58.9700, 5.7331),
    ("tromso", "NO", "Tromso", 69.6492, 18.9553),
    ("kristiansand", "NO", "Kristiansand", 58.1467, 7.9956),
    ("as-norway", "NO", "As", 59.6625, 10.7905),
    ("bodo", "NO", "Bodo", 67.2804, 14.4049),
    ("odense", "DK", "Odense", 55.4038, 10.4024),
    ("aalborg", "DK", "Aalborg", 57.0488, 9.9217),
    ("roskilde", "DK", "Roskilde", 55.6415, 12.0803),
    ("esbjerg", "DK", "Esbjerg", 55.4765, 8.4594),
    ("kolding", "DK", "Kolding", 55.4904, 9.4722),
    ("oulu", "FI", "Oulu", 65.0121, 25.4651),
    ("jyvaskyla", "FI", "Jyvaskyla", 62.2426, 25.7473),
    ("vaasa", "FI", "Vaasa", 63.0951, 21.6165),
    ("kuopio", "FI", "Kuopio", 62.8924, 27.6770),
    ("joensuu", "FI", "Joensuu", 62.6010, 29.7636),
    ("lappeenranta", "FI", "Lappeenranta", 61.0587, 28.1887),
    ("rovaniemi", "FI", "Rovaniemi", 66.5039, 25.7294),
    ("akureyri", "IS", "Akureyri", 65.6885, -18.1262),
    # Baltics
    ("parnu", "EE", "Parnu", 58.3859, 24.4971),
    ("narva", "EE", "Narva", 59.3797, 28.1791),
    ("liepaja", "LV", "Liepaja", 56.5047, 21.0108),
    ("daugavpils", "LV", "Daugavpils", 55.8747, 26.5362),
    ("jelgava", "LV", "Jelgava", 56.6511, 23.7213),
    ("valmiera", "LV", "Valmiera", 57.5385, 25.4242),
    ("klaipeda", "LT", "Klaipeda", 55.7033, 21.1443),
    ("siauliai", "LT", "Siauliai", 55.9349, 23.3137),
    ("panevezys", "LT", "Panevezys", 55.7348, 24.3575),
    # Ireland
    ("limerick", "IE", "Limerick", 52.6638, -8.6267),
    ("waterford", "IE", "Waterford", 52.2593, -7.1101),
    ("maynooth", "IE", "Maynooth", 53.3813, -6.5918),
    ("sligo", "IE", "Sligo", 54.2766, -8.4761),
    ("athlone", "IE", "Athlone", 53.4239, -7.9407),
    # Balkans & Eastern Europe
    ("nis", "RS", "Nis", 43.3209, 21.8958),
    ("kragujevac", "RS", "Kragujevac", 44.0128, 20.9114),
    ("subotica", "RS", "Subotica", 46.1005, 19.6656),
    ("banja-luka", "BA", "Banja Luka", 44.7722, 17.1910),
    ("mostar", "BA", "Mostar", 43.3438, 17.8078),
    ("tuzla", "BA", "Tuzla", 44.5384, 18.6671),
    ("bitola", "MK", "Bitola", 41.0297, 21.3292),
    ("ohrid", "MK", "Ohrid", 41.1231, 20.8016),
    ("stip", "MK", "Stip", 41.7458, 22.1958),
    ("durres", "AL", "Durres", 41.3246, 19.4565),
    ("shkoder", "AL", "Shkoder", 42.0693, 19.5033),
    ("vlore", "AL", "Vlore", 40.4661, 19.4914),
    ("elbasan", "AL", "Elbasan", 41.1125, 20.0822),
    ("niksic", "ME", "Niksic", 42.7731, 18.9445),
    ("kotor", "ME", "Kotor", 42.4247, 18.7712),
    ("budva", "ME", "Budva", 42.2911, 18.8403),
    ("pristina", "XK", "Pristina", 42.6629, 21.1655),
    ("chisinau", "MD", "Chisinau", 47.0105, 28.8638),
    ("odesa", "UA", "Odesa", 46.4825, 30.7233),
    ("kharkiv", "UA", "Kharkiv", 49.9935, 36.2304),
    ("dnipro", "UA", "Dnipro", 48.4647, 35.0462),
    ("chernivtsi", "UA", "Chernivtsi", 48.2921, 25.9358),
    ("ivano-frankivsk", "UA", "Ivano-Frankivsk", 48.9226, 24.7111),
    ("vinnytsia", "UA", "Vinnytsia", 49.2331, 28.4682),
    ("tbilisi", "GE", "Tbilisi", 41.7151, 44.8271),
    ("batumi", "GE", "Batumi", 41.6168, 41.6367),
    ("yerevan", "AM", "Yerevan", 40.1792, 44.4991),
    # Turkey
    ("antalya", "TR", "Antalya", 36.8969, 30.7133),
    ("bursa", "TR", "Bursa", 40.1885, 29.0610),
    ("eskisehir", "TR", "Eskisehir", 39.7767, 30.5206),
    ("adana", "TR", "Adana", 37.0000, 35.3213),
    ("konya", "TR", "Konya", 37.8746, 32.4932),
    ("trabzon", "TR", "Trabzon", 41.0027, 39.7168),
    ("gaziantep", "TR", "Gaziantep", 37.0662, 37.3833),
    ("canakkale", "TR", "Canakkale", 40.1553, 26.4142),
    ("sakarya", "TR", "Sakarya", 40.7569, 30.3783),
    ("kocaeli", "TR", "Kocaeli", 40.8533, 29.8815),
    # Cyprus
    ("larnaca", "CY", "Larnaca", 34.9003, 33.6232),
    ("paphos", "CY", "Paphos", 34.7754, 32.4218),
    ("famagusta", "CY", "Famagusta", 35.1250, 33.9417),
    # Microstates & territories
    ("andorra-la-vella", "AD", "Andorra la Vella", 42.5063, 1.5218),
    ("monaco", "MC", "Monaco", 43.7384, 7.4246),
    ("san-marino", "SM", "San Marino", 43.9424, 12.4578),
    ("vaduz", "LI", "Vaduz", 47.1410, 9.5209),
    ("gibraltar", "GI", "Gibraltar", 36.1408, -5.3536),
    ("torshavn", "FO", "Torshavn", 62.0079, -6.7910),
]


def _auto_local_links(cc: str, name: str, slug: str) -> List[Tuple[str, str]]:
    s = re.sub(r"[^a-z0-9]+", "-", slug.lower()).strip("-")
    if cc == "ES":
        return _es_links(s)
    if cc == "IT":
        return _it_links(s)
    if cc == "FR":
        return _fr_links(name)
    if cc == "DE":
        return [("WG-Gesucht", f"https://www.wg-gesucht.de/wohnungen-in-{urllib.parse.quote(name)}.html"), ("ImmoScout24", f"https://www.immobilienscout24.de/Suche/de/{s}/wohnung-mieten")]
    if cc == "PT":
        return _pt_links(s)
    if cc == "PL":
        return [("Otodom", f"https://www.otodom.pl/pl/wyniki/wynajem/mieszkanie/{s}"), ("OLX", f"https://www.olx.pl/nieruchomosci/mieszkania/wynajem/{s}/"), ("Adresowo", f"https://adresowo.pl/mieszkania/{s}/")]
    if cc == "NL":
        return _nl_links(s)
    if cc == "BE":
        return _be_links(s)
    if cc == "CZ":
        return _cz_links(s, name)
    if cc == "GB":
        return _gb_links(name.replace(" ", "-"))
    if cc == "CH":
        return _ch_links(name)
    if cc == "GR":
        return _gr_links(s)
    if cc == "TR":
        return _tr_links(s)
    if cc == "UA":
        return _ua_links(s)
    if cc == "RO":
        return _ro_links(s)
    if cc == "HR":
        return _hr_links(s)
    if cc == "AT":
        return [("Willhaben", f"https://www.willhaben.at/iad/immobilien/mietwohnungen/mietwohnung-angebote?keyword={urllib.parse.quote(name)}")]
    if cc == "IE":
        return [("Daft.ie", f"https://www.daft.ie/property-for-rent/{s}")]
    if cc == "SE":
        return [("Blocket Bostad", f"https://bostad.blocket.se/p2/sv/find-home/?homeTypes=apartment&searchAreas={urllib.parse.quote(name)}")]
    if cc == "DK":
        return [("BoligPortal", f"https://www.boligportal.dk/en/apartments/{s}/")]
    if cc == "NO":
        return [("Finn.no", f"https://www.finn.no/realestate/lettings/search.html?q={urllib.parse.quote(name)}")]
    if cc == "FI":
        return [("Oikotie", f"https://asunnot.oikotie.fi/vuokra-asunnot?locations=%5B{urllib.parse.quote(name)}%5D")]
    if cc == "HU":
        return [("Ingatlan.com", f"https://ingatlan.com/lista/kiado+lakas+{s}")]
    if cc == "SK":
        return [("Nehnutelnosti.sk", f"https://www.nehnutelnosti.sk/{s}/byty/prenajom/")]
    if cc == "SI":
        return [("Nepremicnine.net", f"https://www.nepremicnine.net/oglasi-oddaja/{s}/")]
    if cc == "BG":
        return [("Imot.bg", f"https://www.imot.bg/pcgi/imot.cgi?act=3&slink={s}")]
    return []


for _cid, _cc, _cname, _clat, _clng in _EXTRA_EU_CITIES:
    if _cid in EUROPE_CITY_SLUGS:
        continue
    _country_name, _ = _COUNTRY_META.get(_cc, ("Europe", _cc.lower()))
    _ha_city = re.sub(r"[^A-Za-z0-9]+", "-", _cname).strip("-")
    _slug = re.sub(r"[^a-z0-9]+", "-", _cname.lower()).strip("-")
    EUROPE_CITY_SLUGS[_cid] = _c(
        _cc, _country_name, _cname, _clat, _clng,
        f"{_ha_city}--{_country_name}",
        spota=_slug, uni=_slug, flatio=_slug, erasm=_slug,
        local=_auto_local_links(_cc, _cname, _slug),
    )


def get_city_info(city_id: str) -> Optional[Dict[str, Any]]:
    return EUROPE_CITY_SLUGS.get((city_id or "").lower().strip())


def _normalize_iso_date(val: Any) -> str:
    s = str(val or "").strip()
    m = re.search(r"(\d{4}-\d{2}-\d{2})", s)
    return m.group(1) if m else ""


def _is_available_for_dates(available_from: str, check_in: str, flex_days: int = 0) -> bool:
    """Return False only if available_from is strictly after check_in + flex_days."""
    af = _normalize_iso_date(available_from)
    ci = _normalize_iso_date(check_in)
    if not af or not ci:
        return True
    try:
        from datetime import date, timedelta
        af_dt = date.fromisoformat(af)
        ci_dt = date.fromisoformat(ci)
        return af_dt <= (ci_dt + timedelta(days=max(0, int(flex_days or 0))))
    except Exception:
        return True


def get_partner_links(city_id: str, max_eur: Optional[int] = None, min_rooms: int = 1) -> List[Dict[str, str]]:
    """Build structured deep-link search URLs for pan-European and local portals."""
    cid = (city_id or "").lower().strip()
    info = EUROPE_CITY_SLUGS.get(cid)
    links: List[Dict[str, str]] = []
    rm = max(1, int(min_rooms or 1))

    if info:
        ha_url = f"https://housinganywhere.com/s/{info['ha']}/apartment-for-rent"
        if max_eur and max_eur > 0:
            ha_url += f"?priceMax={int(max_eur)}"
        links.append({"name": "HousingAnywhere", "url": ha_url})

        if info.get("pepe"):
            links.append({"name": "Pepe Housing", "url": f"https://pepehousing.com/{info['pepe']}"})

        links.append({"name": "Spotahome", "url": f"https://www.spotahome.com/s/{info['spotahome']}/for-rent:apartments"})
        links.append({"name": "Uniplaces", "url": f"https://www.uniplaces.com/accommodation/{info['uniplaces']}"})
        links.append({"name": "Flatio", "url": f"https://www.flatio.com/rent/apartments-{info['flatio']}"})
        links.append({"name": "Erasmusu", "url": f"https://erasmusu.com/en/erasmus-{info['erasmusu']}/student-housing"})

        for name, url in info.get("local_links", []):
            out_url = url
            if name.startswith("Idealista"):
                params = []
                if max_eur and max_eur > 0:
                    params.append(f"maxPrecio={int(max_eur)}" if name == "Idealista" else f"prezzo-massimo={int(max_eur)}" if name == "Idealista IT" else f"preco-maximo={int(max_eur)}")
                if name == "Idealista" and rm >= 3:
                    room_seg = "con-cuatro-o-cinco-habitaciones-o-mas" if rm >= 4 else "con-tres-dormitorios,cuatro-o-cinco-habitaciones-o-mas"
                    out_url = out_url.rstrip("/") + "/" + room_seg + "/"
                if params:
                    sep = "&" if "?" in out_url else "?"
                    out_url = f"{out_url}{sep}{'&'.join(params)}"
            elif name == "Fotocasa":
                f_params = []
                if rm >= 2:
                    f_params.append(f"minRooms={rm}")
                if max_eur and max_eur > 0:
                    f_params.append(f"maxPrice={int(max_eur)}")
                if f_params:
                    sep = "&" if "?" in out_url else "?"
                    out_url = f"{out_url}{sep}{'&'.join(f_params)}"
            links.append({"name": name, "url": out_url})
    else:
        slug = re.sub(r"[^a-z0-9-]+", "-", cid).strip("-") or "europe"
        links.append({"name": "HousingAnywhere", "url": f"https://housinganywhere.com/s/{slug.title()}"})
        links.append({"name": "Spotahome", "url": f"https://www.spotahome.com/s/{slug}/for-rent:apartments"})
        links.append({"name": "Uniplaces", "url": f"https://www.uniplaces.com/accommodation/{slug}"})
        links.append({"name": "Flatio", "url": f"https://www.flatio.com/rent/apartments-{slug}"})
        links.append({"name": "Erasmusu", "url": f"https://erasmusu.com/en/erasmus-{slug}/student-housing"})

    return links


# ---------------------------------------------------------------------------
# Normalization Helpers
# ---------------------------------------------------------------------------
def _strip_html(s: str) -> str:
    txt = re.sub(r"<[^>]+>", " ", str(s or ""))
    return re.sub(r"\s{2,}", " ", html_lib.unescape(txt)).strip()


def _parse_int_safe(val: Any, default: int = 0) -> int:
    if val is None or val == "":
        return default
    if isinstance(val, (int, float)):
        return int(round(val))
    m = re.search(r"\d+", str(val))
    return int(m.group(0)) if m else default


def _parse_float_safe(val: Any, default: float = 0.0) -> float:
    if val is None or val == "":
        return default
    if isinstance(val, (int, float)):
        return float(val)
    m = re.search(r"\d+(?:[.,]\d+)?", str(val).replace("\xa0", " ").replace(" ", ""))
    return float(m.group(0).replace(",", ".")) if m else default


def _upgrade_ha_photo(url: str) -> str:
    if not url:
        return ""
    u = str(url).replace("\\u002F", "/")
    if "imgix.net" in u:
        u = re.sub(r"h=\d+", "h=800", u)
        u = re.sub(r"w=\d+", "w=1200", u)
    return u


def _normalize_flat(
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
    bills_eur: float,
    deposit_eur: float,
    cc: str,
    photos: List[str],
    description: str,
    dishwasher: bool = False,
    washer: bool = False,
    furnished: bool = True,
    property_type: str = "entire",
    fee_label: Optional[str] = None,
    available_from: str = "",
) -> Dict[str, Any]:
    booking_fee_eur, agency_fee_pln = compute_booking_fee(provider, rent_eur, cc=cc)
    pt_norm = _normalize_property_type(property_type)
    total_eur = rent_eur + bills_eur
    rent_pln = int(round(rent_eur / EUR_RATE))
    bills_pln = int(round(bills_eur / EUR_RATE))
    total_pln = rent_pln + bills_pln
    deposit_pln = int(round(deposit_eur / EUR_RATE)) if deposit_eur > 0 else rent_pln
    area_clean = max(10 if pt_norm == "privateRoom" else 12, int(round(area_m2 or (16 if pt_norm == "privateRoom" else 40))))
    clean_photos = [p for p in photos if p and str(p).startswith("http")][:15]
    sub_label = district or address or city_id.title()
    plat_suffix = "Portal local" if booking_fee_eur <= 0.0 else "Reserva protegida"
    lbl = fee_label or ("Tasa plataforma incluida" if booking_fee_eur > 0 else "0,00 € (Portal local)")
    return {
        "id": flat_id,
        "city_id": city_id,
        "property_type": pt_norm,
        "available_from": _normalize_iso_date(available_from),
        "name": title,
        "raw_title": title,
        "display_title": title,
        "sub": sub_label,
        "address": address or sub_label,
        "district": district or sub_label,
        "platform": f"{provider} / {plat_suffix}",
        "platform_key": provider,
        "url": url,
        "lat": float(lat),
        "lng": float(lng),
        "metro_station": "",
        "metro_line": "",
        "metro_walk_min": 0,
        "area_m2": area_clean,
        "rooms": 1 if pt_norm in ("privateRoom", "studio") else max(1, int(rooms or 1)),
        "has_salon": bool(pt_norm == "entire" and area_clean >= 50 and _SALON_RX.search(f"{title} {description}")),
        "bed_type": "mixed",
        "dishwasher": bool(dishwasher),
        "washer": bool(washer),
        "furnished": bool(furnished),
        "total_pln": total_pln,
        "rent_pln": rent_pln,
        "bills_pln": bills_pln,
        "total_eur": round(total_eur, 2),
        "deposit_pln": deposit_pln,
        "no_commission": booking_fee_eur <= 0.0,
        "commission_eur": round(booking_fee_eur, 2),
        "agency_fee_pln": agency_fee_pln,
        "fee_label": lbl,
        "price_per_m2_pln": round(total_pln / max(area_clean, 1), 1),
        "is_new": True,
        "description": _strip_html(description)[:700],
        "cover": clean_photos[0] if clean_photos else "",
        "gallery": clean_photos,
        "gallery_labels": [],
    }


def _extract_ha_preloaded_state(page_html: str) -> Optional[Dict[str, Any]]:
    idx = page_html.find("window.__PRELOADED_STATE__=")
    if idx == -1:
        return None
    paren = page_html.find("(", idx)
    if paren == -1:
        return None
    raw = re.sub(r"\bundefined\b", "null", page_html[paren + 1:])
    try:
        state, _ = json.JSONDecoder().raw_decode(raw)
        return state if isinstance(state, dict) else None
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Official Partner / Affiliate API Adapter Hooks
# ---------------------------------------------------------------------------
def fetch_housinganywhere_partner_api(
    city_id: str,
    max_eur: float,
    min_rooms: int = 1,
    id_start: int = 9000,
) -> List[Dict[str, Any]]:
    """Optional official HousingAnywhere Partner API hook (activated via HOUSINGANYWHERE_API_KEY)."""
    api_key = _get_partner_keys().get("HOUSINGANYWHERE_API_KEY", "")
    if not api_key:
        return []
    info = get_city_info(city_id)
    if not info:
        return []
    params = urllib.parse.urlencode({
        "city": info["name"],
        "country": info["cc"],
        "maxPrice": int(max_eur),
        "minBedrooms": max(0, min_rooms - 1),
    })
    url = f"https://api.housinganywhere.com/v1/listings?{params}"
    data = polite_fetch_json(url, timeout=10, headers={"Authorization": f"Bearer {api_key}"})
    if not data:
        return []
    items = data if isinstance(data, list) else (data.get("listings") or data.get("data") or [])
    out: List[Dict[str, Any]] = []
    for idx, it in enumerate(items[:20]):
        if not isinstance(it, dict):
            continue
        rent_eur = _parse_float_safe(it.get("monthlyPriceEur") or it.get("price"))
        if rent_eur <= 0 or rent_eur > max_eur:
            continue
        lat = _parse_float_safe(it.get("latitude"), info["lat"])
        lng = _parse_float_safe(it.get("longitude"), info["lng"])
        rooms = max(1, _parse_int_safe(it.get("rooms") or it.get("bedroomCount"), 1))
        if rooms < min_rooms:
            continue
        photos = it.get("photos") or it.get("images") or []
        if isinstance(photos, list):
            photos = [p.get("url", "") if isinstance(p, dict) else str(p) for p in photos]
        else:
            photos = []
        if not photos:
            continue
        out.append(_normalize_flat(
            flat_id=id_start + idx,
            city_id=city_id,
            provider="HousingAnywhere",
            title=str(it.get("title") or f"Piso en {info['name']}"),
            url=str(it.get("url") or f"https://housinganywhere.com/s/{info['ha']}"),
            lat=lat,
            lng=lng,
            district=str(it.get("neighborhood") or info["name"]),
            address=str(it.get("address") or it.get("street") or info["name"]),
            rooms=rooms,
            area_m2=_parse_int_safe(it.get("area") or it.get("size"), 45),
            rent_eur=rent_eur,
            bills_eur=_parse_float_safe(it.get("billsEur"), 0.0),
            deposit_eur=_parse_float_safe(it.get("depositEur"), rent_eur),
            cc=info["cc"],
            photos=photos,
            description=str(it.get("description") or ""),
            dishwasher=bool(it.get("dishwasher")),
            washer=bool(it.get("washer")),
            furnished=bool(it.get("furnished", True)),
        ))
    return out


def fetch_spotahome_partner_feed(
    city_id: str,
    max_eur: float,
    min_rooms: int = 1,
    id_start: int = 9400,
) -> List[Dict[str, Any]]:
    """Optional official Spotahome affiliate/partner JSON feed hook (SPOTAHOME_FEED_URL)."""
    feed_url = _get_partner_keys().get("SPOTAHOME_FEED_URL", "")
    if not feed_url:
        return []
    info = get_city_info(city_id)
    if not info:
        return []
    sep = "&" if "?" in feed_url else "?"
    url = f"{feed_url}{sep}{urllib.parse.urlencode({'city': city_id, 'max_price': int(max_eur)})}"
    data = polite_fetch_json(url, timeout=10)
    if not data:
        return []
    items = data if isinstance(data, list) else (data.get("listings") or data.get("offers") or data.get("data") or [])
    out: List[Dict[str, Any]] = []
    for idx, it in enumerate(items[:20]):
        if not isinstance(it, dict):
            continue
        rent_eur = _parse_float_safe(it.get("price") or it.get("monthlyRent"))
        if rent_eur <= 0 or rent_eur > max_eur:
            continue
        rooms = max(1, _parse_int_safe(it.get("rooms") or it.get("bedrooms"), 1))
        if rooms < min_rooms:
            continue
        photos = it.get("photos") or ([it["photo"]] if it.get("photo") else [])
        if not photos:
            continue
        out.append(_normalize_flat(
            flat_id=id_start + idx,
            city_id=city_id,
            provider="Spotahome",
            title=str(it.get("title") or f"Piso verificado en {info['name']}"),
            url=str(it.get("url") or f"https://www.spotahome.com/s/{info['spotahome']}"),
            lat=_parse_float_safe(it.get("lat") or it.get("latitude"), info["lat"]),
            lng=_parse_float_safe(it.get("lng") or it.get("longitude"), info["lng"]),
            district=str(it.get("neighborhood") or info["name"]),
            address=str(it.get("address") or info["name"]),
            rooms=rooms,
            area_m2=_parse_int_safe(it.get("area") or it.get("squareMeters"), 45),
            rent_eur=rent_eur,
            bills_eur=_parse_float_safe(it.get("bills"), 0.0),
            deposit_eur=_parse_float_safe(it.get("deposit"), rent_eur),
            cc=info["cc"],
            photos=[str(p) for p in photos],
            description=str(it.get("description") or ""),
            dishwasher=bool(it.get("dishwasher")),
            washer=bool(it.get("washer")),
            furnished=True,
        ))
    return out


def fetch_uniplaces_partner_api(
    city_id: str,
    max_eur: float,
    min_rooms: int = 1,
    id_start: int = 9700,
) -> List[Dict[str, Any]]:
    """Optional official Uniplaces Partner API hook (activated via UNIPLACES_API_KEY)."""
    api_key = _get_partner_keys().get("UNIPLACES_API_KEY", "")
    if not api_key:
        return []
    info = get_city_info(city_id)
    if not info:
        return []
    url = f"https://api.uniplaces.com/v1/offers?{urllib.parse.urlencode({'city': info['uniplaces'], 'max_price': int(max_eur)})}"
    data = polite_fetch_json(url, timeout=10, headers={"Authorization": f"Bearer {api_key}"})
    if not data:
        return []
    items = data if isinstance(data, list) else (data.get("data") or data.get("offers") or [])
    out: List[Dict[str, Any]] = []
    for idx, it in enumerate(items[:20]):
        if not isinstance(it, dict):
            continue
        rent_eur = _parse_float_safe(it.get("price") or it.get("rent_eur"))
        if rent_eur <= 0 or rent_eur > max_eur:
            continue
        rooms = max(1, _parse_int_safe(it.get("rooms"), 1))
        if rooms < min_rooms:
            continue
        photos = it.get("photos") or []
        if not photos:
            continue
        out.append(_normalize_flat(
            flat_id=id_start + idx,
            city_id=city_id,
            provider="Uniplaces",
            title=str(it.get("title") or f"Alojamiento en {info['name']}"),
            url=str(it.get("url") or f"https://www.uniplaces.com/accommodation/{info['uniplaces']}"),
            lat=_parse_float_safe(it.get("latitude"), info["lat"]),
            lng=_parse_float_safe(it.get("longitude"), info["lng"]),
            district=str(it.get("neighborhood") or info["name"]),
            address=str(it.get("address") or info["name"]),
            rooms=rooms,
            area_m2=_parse_int_safe(it.get("area"), 45),
            rent_eur=rent_eur,
            bills_eur=_parse_float_safe(it.get("bills"), 0.0),
            deposit_eur=_parse_float_safe(it.get("deposit"), rent_eur),
            cc=info["cc"],
            photos=[str(p) for p in photos],
            description=str(it.get("description") or ""),
        ))
    return out


# ---------------------------------------------------------------------------
# Public SSR Connector: HousingAnywhere
# ---------------------------------------------------------------------------
def _parse_ha_room_page(
    url: str,
    city_id: str,
    cc: str,
    fallback_lat: float,
    fallback_lng: float,
    currency_rates: Dict[str, float],
    max_eur: float,
    min_rooms: int,
) -> Optional[Dict[str, Any]]:
    status, final_url, html_txt = polite_fetch_text(url, timeout=10)
    if status != 200 or not html_txt:
        return None

    st = _extract_ha_preloaded_state(html_txt)
    ent = ((st or {}).get("listing") or {}).get("entity") if isinstance(st, dict) else None

    if isinstance(ent, dict) and ent.get("id"):
        if ent.get("isDeleted") or ent.get("isHidden"):
            return None
        curr = str(ent.get("currency") or "EUR").upper()
        # HA stores prices in minor units (cents)
        raw_price_cents = _parse_float_safe(ent.get("price"), 0.0)
        if raw_price_cents <= 0:
            pv = ent.get("pricingValues") or {}
            raw_price_cents = _parse_float_safe(pv.get("flat"), 0.0)
        if raw_price_cents <= 0:
            return None
        price_native = raw_price_cents / 100.0
        rate = _parse_float_safe(currency_rates.get(curr), 1.0)
        if curr == "EUR":
            rent_eur = price_native
        elif rate > 0:
            rent_eur = price_native / rate
        else:
            rent_eur = price_native

        # Estimate monthly non-included bills if present in costs dict
        bills_eur = 0.0
        deposit_eur = 0.0
        costs_map = ((ent.get("costs") or {}).get("costs") or {})
        if isinstance(costs_map, dict):
            for ck, cv in costs_map.items():
                if not isinstance(cv, dict):
                    continue
                if cv.get("payableBy") == "tenant" and cv.get("required"):
                    c_val = _parse_float_safe(cv.get("value"), 0.0) / 100.0
                    c_eur = c_val if curr == "EUR" else (c_val / rate if rate > 0 else c_val)
                    if "deposit" in ck:
                        deposit_eur = max(deposit_eur, c_eur)
                    elif cv.get("payableAt") == "monthly":
                        bills_eur += c_eur

        utilities_flag = str(ent.get("utilities") or "").upper()
        if utilities_flag != "I" and bills_eur == 0.0:
            bills_eur = round(min(220.0, max(60.0, rent_eur * 0.12)), 2)

        if max_eur > 0 and (rent_eur + bills_eur) > max_eur * 1.15:
            return None

        fac = ent.get("facilities") or {}
        if not isinstance(fac, dict):
            fac = {}
        bed_raw = fac.get("bedroom_count")
        bedrooms = _parse_int_safe(bed_raw, 0)
        desc_s = str(ent.get("description") or "")
        raw_title = str(ent.get("publicTitle") or "").strip()
        prop_type = _classify_property_type(
            raw_title,
            desc_s,
            ha_ent=ent,
            ha_fac=fac,
            bedrooms=bedrooms,
        )
        rooms = 1 if prop_type == "privateRoom" else max(1, bedrooms)
        if min_rooms > 1 and rooms < min_rooms:
            return None

        area_m2 = _parse_int_safe(fac.get("total_size") or fac.get("bedroom_size"), 0)
        if area_m2 <= 0:
            am = re.search(r"\b(\d{2,3})\s*(?:m2|m²|sqm|sq\.?\s*m)\b", desc_s, re.I)
            area_m2 = int(am.group(1)) if am else (16 if prop_type == "privateRoom" else max(28, rooms * 20))

        lat = _parse_float_safe(ent.get("latitude"), fallback_lat)
        lng = _parse_float_safe(ent.get("longitude"), fallback_lng)
        if abs(lat - fallback_lat) > 0.35 or abs(lng - fallback_lng) > 0.45:
            return None

        raw_photos = ent.get("photoURLList") or []
        photos = []
        for p in raw_photos:
            pu = p.get("url") if isinstance(p, dict) else (str(p) if isinstance(p, str) else "")
            if pu:
                photos.append(_upgrade_ha_photo(pu))
        if not photos:
            return None

        street = str(ent.get("street") or "").strip()
        neigh = str(ent.get("neighborhood") or "").strip()
        city_name = str(ent.get("cityLocalized") or ent.get("city") or city_id.title()).strip()
        loc_lbl = street or neigh or city_name
        if prop_type == "privateRoom":
            title = f"Habitación privada · {loc_lbl}"
        elif raw_title:
            title = raw_title
        elif prop_type == "studio":
            title = f"Estudio · {loc_lbl}"
        else:
            title = f"Piso {rooms} hab. · {loc_lbl}"

        has_dw = str(fac.get("dishwasher") or "").lower() in ("yes", "private", "shared", "true")
        has_w = str(fac.get("washing_machine") or "").lower() in ("yes", "private", "shared", "true")
        furn = str(fac.get("bedroom_furnished") or "yes").lower() != "no"
        listing_cc = str(ent.get("countryCode") or cc).upper()
        avail = _normalize_iso_date(ent.get("firstBookableDate") or ent.get("startDate") or ent.get("firstDate"))

        return {
            "provider": "HousingAnywhere",
            "property_type": prop_type,
            "available_from": avail,
            "title": title,
            "url": final_url.split("?")[0],
            "lat": lat,
            "lng": lng,
            "district": neigh or city_name,
            "address": ", ".join(x for x in (street, neigh) if x) or city_name,
            "rooms": rooms,
            "area_m2": area_m2,
            "rent_eur": round(rent_eur, 2),
            "bills_eur": round(bills_eur, 2),
            "deposit_eur": round(deposit_eur if deposit_eur > 0 else rent_eur, 2),
            "cc": listing_cc,
            "photos": photos,
            "description": desc_s,
            "dishwasher": has_dw,
            "washer": has_w,
            "furnished": furn,
        }

    # Fallback: schema.org JSON-LD Accommodation block
    for ld_raw in re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', html_txt, re.S):
        try:
            ld = json.loads(ld_raw)
        except Exception:
            continue
        if isinstance(ld, dict) and ld.get("@type") in ("Accommodation", "Apartment"):
            desc = str(ld.get("description") or "")
            pm = re.search(r"€\s*(\d[\d,.\s]*)", desc)
            if not pm:
                continue
            rent_eur = _parse_float_safe(pm.group(1), 0.0)
            if rent_eur <= 0 or (max_eur > 0 and rent_eur > max_eur * 1.15):
                continue
            rooms = max(1, _parse_int_safe(ld.get("numberOfRooms"), 1))
            if min_rooms > 1 and rooms < min_rooms:
                continue
            geo = ld.get("geo") or {}
            lat = _parse_float_safe(geo.get("latitude"), fallback_lat)
            lng = _parse_float_safe(geo.get("longitude"), fallback_lng)
            photo = _upgrade_ha_photo(str(ld.get("photo") or ""))
            if not photo:
                continue
            ld_title = str(ld.get("name") or f"Piso en {city_id.title()}")
            ld_pt = _classify_property_type(ld_title, desc, rooms=rooms)
            return {
                "provider": "HousingAnywhere",
                "property_type": ld_pt,
                "title": f"Habitación privada · {city_id.title()}" if ld_pt == "privateRoom" else ld_title,
                "url": final_url.split("?")[0],
                "lat": lat,
                "lng": lng,
                "district": city_id.title(),
                "address": ld_title,
                "rooms": 1 if ld_pt == "privateRoom" else rooms,
                "area_m2": 16 if ld_pt == "privateRoom" else max(28, rooms * 20),
                "rent_eur": round(rent_eur, 2),
                "bills_eur": 0.0,
                "deposit_eur": round(rent_eur, 2),
                "cc": cc,
                "photos": [photo],
                "description": desc,
                "dishwasher": "dishwasher" in desc.lower(),
                "washer": "washing" in desc.lower(),
                "furnished": "furnished" in desc.lower(),
            }
    return None


def _filter_listing_pool(
    pool: List[Dict[str, Any]],
    max_eur: float,
    min_rooms: int,
    max_items: int,
    id_start: int,
    property_type: str = "entire",
    check_in: str = "",
    flex_days: int = 0,
) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    max_eur_f = float(max_eur) if max_eur and max_eur > 0 else 0.0
    pt_req = _normalize_property_type(property_type)
    for f in pool:
        if not isinstance(f, dict):
            continue
        item_pt = str(f.get("property_type") or "entire")
        if not _matches_property_type(item_pt, pt_req):
            continue
        if int(f.get("rooms", 1)) < int(min_rooms):
            continue
        if not _is_physically_sane(int(f.get("rooms", 1)), int(f.get("area_m2", 0)), item_pt):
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


def _filter_ha_pool(
    pool: List[Dict[str, Any]],
    max_eur: float,
    min_rooms: int,
    max_items: int,
    id_start: int,
    property_type: str = "entire",
    check_in: str = "",
    flex_days: int = 0,
) -> List[Dict[str, Any]]:
    return _filter_listing_pool(pool, max_eur, min_rooms, max_items, id_start, property_type=property_type, check_in=check_in, flex_days=flex_days)


def fetch_housinganywhere(
    city_id: str,
    max_eur: float = 1800.0,
    min_rooms: int = 1,
    max_items: int = 16,
    id_start: int = 8000,
    property_type: str = "entire",
    check_in: str = "",
    check_out: str = "",
    flex_days: int = 0,
) -> List[Dict[str, Any]]:
    """Fetch public HousingAnywhere listings politely (or via official API key if configured).

    Caches unfiltered pools by ``ha:pool:{city_id}:{property_type}`` so budget/room changes
    serve instantaneously from cache and entire searches never mix in private rooms.
    """
    cid = (city_id or "").lower().strip()
    pt_norm = _normalize_property_type(property_type)
    info = get_city_info(cid)
    if not info:
        return []

    pool_key = f"ha:pool:{cid}:{pt_norm}"
    cached_pool = cache_get(pool_key)
    if isinstance(cached_pool, list) and cached_pool:
        return _filter_listing_pool(cached_pool, max_eur, min_rooms, max_items, id_start, property_type=pt_norm, check_in=check_in, flex_days=flex_days)

    # Prefer official B2B API if user supplied HOUSINGANYWHERE_API_KEY
    api_flats = fetch_housinganywhere_partner_api(cid, max(max_eur, 5000.0), min_rooms=1, id_start=id_start)
    if api_flats:
        cache_set(pool_key, api_flats)
        return _filter_listing_pool(api_flats, max_eur, min_rooms, max_items, id_start, property_type=pt_norm, check_in=check_in, flex_days=flex_days)

    if is_circuit_open("https://housinganywhere.com/"):
        return []

    ha_slug = info["ha"]
    cat_map = {
        "entire": "apartment-for-rent",
        "privateRoom": "private-rooms",
        "studio": "studios",
        "all": "apartment-for-rent",
    }
    ha_cat = cat_map.get(pt_norm, "apartment-for-rent")
    date_qs = ""
    if _normalize_iso_date(check_in):
        date_qs += f"&moveIn={_normalize_iso_date(check_in)}"
    if _normalize_iso_date(check_out):
        date_qs += f"&moveOut={_normalize_iso_date(check_out)}"
    path_qs = ("?" + date_qs.lstrip("&")) if date_qs else ""
    search_urls = [
        f"https://housinganywhere.com/s/{ha_slug}/{ha_cat}{path_qs}",
        f"https://housinganywhere.com/s/{ha_slug}?categories={ha_cat}{date_qs}",
    ]
    room_urls: List[str] = []
    seen_room = set()
    currency_rates: Dict[str, float] = {"EUR": 1.0, "PLN": round(1.0 / EUR_RATE, 4)}

    for su in search_urls:
        status, _, s_html = polite_fetch_text(su, timeout=10)
        if status != 200 or not s_html:
            continue
        if len(currency_rates) <= 2:
            st = _extract_ha_preloaded_state(s_html)
            cr = ((st or {}).get("search") or {}).get("currencyRates")
            if isinstance(cr, dict):
                currency_rates.update({k.upper(): _parse_float_safe(v, 1.0) for k, v in cr.items() if v})
        for rel in re.findall(r'/room/ut\d+/[a-z]{2}/[^"?#<>\s\\]+', s_html):
            full_u = f"https://housinganywhere.com{rel}"
            if full_u not in seen_room:
                seen_room.add(full_u)
                room_urls.append(full_u)
        if len(room_urls) >= 18:
            break

    candidates = room_urls[:18]
    parsed: List[Dict[str, Any]] = []
    if candidates and not is_circuit_open("https://housinganywhere.com/"):
        with ThreadPoolExecutor(max_workers=2) as ex:
            futs = [
                ex.submit(
                    _parse_ha_room_page,
                    ru, cid, info["cc"], info["lat"], info["lng"],
                    currency_rates, 0.0, 1,
                )
                for ru in candidates
            ]
            for fut in as_completed(futs):
                try:
                    item = fut.result()
                    if item:
                        parsed.append(item)
                except Exception:
                    continue

    pool_flats: List[Dict[str, Any]] = []
    for idx, p in enumerate(parsed):
        pool_flats.append(_normalize_flat(
            flat_id=id_start + idx,
            city_id=cid,
            provider="HousingAnywhere",
            title=p["title"],
            url=p["url"],
            lat=p["lat"],
            lng=p["lng"],
            district=p["district"],
            address=p["address"],
            rooms=p["rooms"],
            area_m2=p["area_m2"],
            rent_eur=p["rent_eur"],
            bills_eur=p["bills_eur"],
            deposit_eur=p["deposit_eur"],
            cc=p["cc"],
            photos=p["photos"],
            description=p["description"],
            dishwasher=p["dishwasher"],
            washer=p["washer"],
            furnished=p["furnished"],
            property_type=p.get("property_type", "entire"),
            available_from=p.get("available_from", ""),
        ))

    if pool_flats:
        cache_set(pool_key, pool_flats)
        return _filter_listing_pool(pool_flats, max_eur, min_rooms, max_items, id_start, property_type=pt_norm, check_in=check_in, flex_days=flex_days)
    return []


# ---------------------------------------------------------------------------
# Public Connector: Pepe Housing (sitemap-based, polite, transparent fee math)
# ---------------------------------------------------------------------------
def _get_pepe_city_urls(pepe_slug: str, limit: int = 10) -> List[str]:
    sm_key = "pepe:sitemap_index"
    city_map = cache_get(sm_key, ttl=SITEMAP_TTL_SEC)
    if not isinstance(city_map, dict):
        status, _, xml_txt = polite_fetch_text("https://pepehousing.com/sitemap.xml", timeout=12)
        if status != 200 or not xml_txt:
            return []
        city_map = {}
        pat = re.compile(r"<loc>(https://pepehousing\.com/([a-z-]+)/rooms/[^<]+)</loc>")
        for full_u, cslug in pat.findall(xml_txt):
            lst = city_map.setdefault(cslug, [])
            if len(lst) < 30:
                lst.append(html_lib.unescape(full_u))
        if city_map:
            cache_set(sm_key, city_map, ttl=SITEMAP_TTL_SEC)
    return (city_map.get(pepe_slug) or [])[:limit]


def _parse_pepe_room_page(
    url: str,
    city_id: str,
    cc: str,
    fallback_lat: float,
    fallback_lng: float,
    max_eur: float,
    min_rooms: int,
) -> Optional[Dict[str, Any]]:
    status, final_url, html_txt = polite_fetch_text(url, timeout=10)
    if status != 200 or not html_txt:
        return None

    def _meta(prop: str) -> str:
        m = re.search(rf'<meta[^>]+(?:property|name)="{re.escape(prop)}"[^>]+content="([^"]*)"', html_txt, re.I)
        return html_lib.unescape(m.group(1)).strip() if m else ""

    title = _meta("og:title")
    desc = _meta("og:description")
    img = _meta("og:image")
    if not title or not img:
        return None

    # Only include Pepe Housing listings where a real numeric price is present in the page
    price_eur = 0.0
    pm_eur = re.search(r"(\d[\d\s,.]{1,6})\s*(?:€|EUR)\b", html_txt)
    pm_pln = re.search(r"(\d[\d\s,.]{2,6})\s*(?:PLN|zł)\b", html_txt, re.I)
    if pm_eur:
        price_eur = _parse_float_safe(pm_eur.group(1), 0.0)
    elif pm_pln:
        price_eur = _parse_float_safe(pm_pln.group(1), 0.0) * EUR_RATE

    if price_eur < 150 or price_eur > max_eur * 1.15:
        return None

    rooms = 1
    rm = re.search(r"\b(\d)\s*(?:bedroom|room|pokój|pokoje|sypialn)", (title + " " + desc), re.I)
    if rm:
        rooms = max(1, int(rm.group(1)))
    if rooms < min_rooms:
        return None

    am = re.search(r"\b(\d{2,3})\s*(?:m2|m²|sqm)\b", (title + " " + desc), re.I)
    area_m2 = int(am.group(1)) if am else max(22, rooms * 18)

    return {
        "provider": "Pepe Housing",
        "title": title,
        "url": final_url.split("?")[0],
        "lat": fallback_lat,
        "lng": fallback_lng,
        "district": city_id.title(),
        "address": city_id.title(),
        "rooms": rooms,
        "area_m2": area_m2,
        "rent_eur": round(price_eur, 2),
        "bills_eur": 0.0,
        "deposit_eur": round(price_eur, 2),
        "cc": cc,
        "photos": [img],
        "description": desc,
        "dishwasher": "dishwasher" in desc.lower(),
        "washer": "washing" in desc.lower(),
        "furnished": True,
    }


def fetch_pepehousing(
    city_id: str,
    max_eur: float = 1800.0,
    min_rooms: int = 1,
    max_items: int = 8,
    id_start: int = 8500,
) -> List[Dict[str, Any]]:
    """Fetch public Pepe Housing listings politely via open sitemap (zero anti-bot bypass)."""
    cid = (city_id or "").lower().strip()
    info = get_city_info(cid)
    if not info or not info.get("pepe"):
        return []

    cache_key = f"pepe:{cid}:{int(max_eur)}:{min_rooms}"
    cached = cache_get(cache_key)
    if cached is not None:
        return cached

    if is_circuit_open("https://pepehousing.com/"):
        return []

    urls = _get_pepe_city_urls(info["pepe"], limit=max_items + 4)
    if not urls:
        return []

    # Probe the first 2 pages before scanning more (Pepe Housing often renders prices client-side in Vue SPA)
    parsed: List[Dict[str, Any]] = []
    probe_urls = urls[:2]
    rest_urls = urls[2:]
    for u in probe_urls:
        try:
            item = _parse_pepe_room_page(
                u, cid, info["cc"], info["lat"], info["lng"],
                float(max_eur), int(min_rooms),
            )
            if item:
                parsed.append(item)
        except Exception:
            continue

    if not parsed:
        return []

    with ThreadPoolExecutor(max_workers=2) as ex:
        futs = [
            ex.submit(
                _parse_pepe_room_page,
                u, cid, info["cc"], info["lat"], info["lng"],
                float(max_eur), int(min_rooms),
            )
            for u in rest_urls
        ]
        for fut in as_completed(futs):
            try:
                item = fut.result()
                if item:
                    parsed.append(item)
            except Exception:
                continue

    flats: List[Dict[str, Any]] = []
    for idx, p in enumerate(parsed[:max_items]):
        flats.append(_normalize_flat(
            flat_id=id_start + idx,
            city_id=cid,
            provider="Pepe Housing",
            title=p["title"],
            url=p["url"],
            lat=p["lat"],
            lng=p["lng"],
            district=p["district"],
            address=p["address"],
            rooms=p["rooms"],
            area_m2=p["area_m2"],
            rent_eur=p["rent_eur"],
            bills_eur=p["bills_eur"],
            deposit_eur=p["deposit_eur"],
            cc=p["cc"],
            photos=p["photos"],
            description=p["description"],
            dishwasher=p["dishwasher"],
            washer=p["washer"],
            furnished=p["furnished"],
        ))

    if flats:
        cache_set(cache_key, flats)
    return flats


# ---------------------------------------------------------------------------
# Public Multi-Platform European Connectors (Flatio, Spotahome, Uniplaces, Pisos.com, Flatfox)
# ---------------------------------------------------------------------------
def fetch_flatio(
    city_id: str,
    max_eur: float = 1800.0,
    min_rooms: int = 1,
    property_type: str = "entire",
    max_items: int = 35,
    id_start: int = 8600,
    check_in: str = "",
    check_out: str = "",
    flex_days: int = 0,
) -> List[Dict[str, Any]]:
    """Fetch public Flatio listings from schema.org ItemList JSON-LD (pages 1-2)."""
    cid = (city_id or "").lower().strip()
    info = get_city_info(cid)
    if not info:
        return []

    ci = _normalize_iso_date(check_in)
    co = _normalize_iso_date(check_out)
    pool_key = f"flatio:v10:{cid}:{ci}:{co}" if (ci or co) else f"flatio:v10:{cid}"
    cached_pool = cache_get(pool_key)
    if isinstance(cached_pool, list) and cached_pool:
        return _filter_listing_pool(cached_pool, max_eur, min_rooms, max_items, id_start, property_type=property_type, check_in=ci, flex_days=flex_days)

    base_url = f"https://www.flatio.com/s/{info['flatio']}"
    q_parts = []
    if ci:
        q_parts.append(f"from={ci}")
    if co:
        q_parts.append(f"to={co}")
    page_urls = [base_url + ("?" + "&".join(q_parts) if q_parts else "")]
    q_p2 = q_parts + ["page=2"]
    page_urls.append(base_url + "?" + "&".join(q_p2))

    pool: List[Dict[str, Any]] = []
    seen_urls = set()
    for pg_idx, url in enumerate(page_urls):
        status, _, html_txt = polite_fetch_text(url, timeout=10)
        if status != 200 or not html_txt:
            break
        before = len(pool)
        for ld_raw in re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', html_txt, re.S):
            if "ItemList" not in ld_raw:
                continue
            try:
                ld = json.loads(ld_raw)
            except Exception:
                continue
            graph = ld.get("@graph") if isinstance(ld, dict) else None
            nodes = graph if isinstance(graph, list) else ([ld] if isinstance(ld, dict) else [])
            for node in nodes:
                if not isinstance(node, dict) or node.get("@type") != "ItemList":
                    continue
                for el in (node.get("itemListElement") or []):
                    it = el.get("item") if isinstance(el, dict) else None
                    if not isinstance(it, dict):
                        continue
                    item_url = str(it.get("url") or "").strip()
                    title = _strip_html(str(it.get("name") or ""))
                    img = str(it.get("image") or "").strip()
                    offers = it.get("offers") or {}
                    if not item_url or item_url in seen_urls or not title or not img or not isinstance(offers, dict):
                        continue
                    rent_val = _parse_float_safe(offers.get("price"), 0.0)
                    if rent_val <= 0:
                        continue
                    curr = str(offers.get("priceCurrency") or "EUR").upper()
                    rent_eur = rent_val * EUR_RATE if curr == "PLN" else (rent_val * CHF_TO_EUR if curr == "CHF" else rent_val)
                    cat = str(it.get("accommodationCategory") or "")
                    bedrooms = _parse_int_safe(it.get("numberOfBedrooms"), _parse_int_safe(it.get("numberOfRooms"), 0))
                    rooms = _parse_int_safe(it.get("numberOfRooms"), bedrooms)
                    if rooms <= 1:
                        tm_rm = re.search(r"\b(\d+)[-\s]?(?:bed(?:room)?|room|zimmer|hab(?:itaci[oó]n(?:es)?)?|pi[eè]ces?|locali|pok[oó]j\w*)\b", title, re.I)
                        tm_cz = re.search(r"\b(\d)\+(?:kk|1)\b", title, re.I)
                        if tm_rm and 1 <= int(tm_rm.group(1)) <= 8:
                            rooms = max(rooms, int(tm_rm.group(1)))
                        elif tm_cz and 1 <= int(tm_cz.group(1)) <= 8:
                            rooms = max(rooms, int(tm_cz.group(1)))
                    rooms = max(1, min(10, rooms))
                    pt = _classify_property_type(title, "", category=cat, bedrooms=bedrooms if bedrooms > 0 else None, rooms=rooms)
                    fs = it.get("floorSize") or {}
                    area_m2 = _parse_int_safe(fs.get("value") if isinstance(fs, dict) else fs, 40)
                    props_list = offers.get("additionalProperty") or []
                    utils_inc = True
                    deposit_eur = 0.0
                    for pv in props_list if isinstance(props_list, list) else []:
                        if not isinstance(pv, dict):
                            continue
                        pid = pv.get("propertyID")
                        if pid == "utilitiesIncluded":
                            utils_inc = bool(pv.get("value", True))
                        elif pid == "securityDeposit":
                            deposit_eur = _parse_float_safe(pv.get("value"), 0.0)
                    bills_eur = 0.0 if utils_inc else round(min(200.0, max(60.0, rent_eur * 0.12)), 2)
                    amen_txt = json.dumps(it.get("amenityFeature") or [], ensure_ascii=False).lower()
                    geo = it.get("geo") or {}
                    if isinstance(geo, dict) and geo.get("latitude") and geo.get("longitude"):
                        lat, lng = _parse_float_safe(geo["latitude"], info["lat"]), _parse_float_safe(geo["longitude"], info["lng"])
                    else:
                        lat, lng = _jitter_coords(info["lat"], info["lng"], item_url)
                    addr_obj = it.get("address") or {}
                    loc = str(addr_obj.get("addressLocality") or info["name"]) if isinstance(addr_obj, dict) else info["name"]
                    avail = _normalize_iso_date(offers.get("availabilityStarts"))
                    seen_urls.add(item_url)
                    pool.append(_normalize_flat(
                        flat_id=id_start + len(pool),
                        city_id=cid,
                        provider="Flatio",
                        title=f"Habitación privada · {title}" if pt == "privateRoom" else title,
                        url=item_url,
                        lat=lat,
                        lng=lng,
                        district=loc,
                        address=title,
                        rooms=rooms,
                        area_m2=area_m2,
                        rent_eur=round(rent_eur, 2),
                        bills_eur=bills_eur,
                        deposit_eur=deposit_eur if deposit_eur > 0 else round(rent_eur, 2),
                        cc=info["cc"],
                        photos=[img],
                        description=f"{cat or 'Apartment'} en {loc} via Flatio ({'gastos incluidos' if utils_inc else 'gastos aparte'}).",
                        dishwasher="dishwasher" in amen_txt,
                        washer="wash" in amen_txt or "laundry" in amen_txt,
                        furnished=True,
                        property_type=pt,
                        available_from=avail,
                    ))
        if pg_idx == 0 and (len(pool) - before) < 12:
            break

    if pool:
        cache_set(pool_key, pool)
        return _filter_listing_pool(pool, max_eur, min_rooms, max_items, id_start, property_type=property_type, check_in=ci, flex_days=flex_days)
    return []


def _parse_spotahome_detail(
    url: str,
    city_id: str,
    info: Dict[str, Any],
    default_pt: str,
) -> Optional[Dict[str, Any]]:
    status, final_url, html_txt = polite_fetch_text(url, timeout=10)
    if status != 200 or not html_txt:
        return None
    for ld_raw in re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', html_txt, re.S):
        try:
            ld = json.loads(ld_raw)
        except Exception:
            continue
        graph = ld.get("@graph") if isinstance(ld, dict) else None
        nodes = graph if isinstance(graph, list) else ([ld] if isinstance(ld, dict) else [])
        for node in nodes:
            if not isinstance(node, dict):
                continue
            nt = node.get("@type")
            types = nt if isinstance(nt, list) else [nt]
            if not any(t in ("Apartment", "Product", "Accommodation", "Room") for t in types):
                continue
            title = _strip_html(str(node.get("name") or ""))
            desc = _strip_html(str(node.get("description") or ""))
            offers = node.get("offers") or {}
            price_eur = _parse_float_safe(offers.get("price") if isinstance(offers, dict) else None, 0.0)
            if price_eur <= 0:
                pm = re.search(r"(\d[\d,.\s]{1,6})\s*€|€\s*(\d[\d,.\s]{1,6})", html_txt)
                price_eur = _parse_float_safe((pm.group(1) or pm.group(2)) if pm else 0.0, 0.0)
            if not title or price_eur < 150:
                continue
            imgs_raw = node.get("image") or []
            photos = [imgs_raw] if isinstance(imgs_raw, str) else ([str(x) for x in imgs_raw if x] if isinstance(imgs_raw, list) else [])
            if not photos:
                pm_img = re.findall(r'https://photos\.spotahome\.com/[^\s"\'<>]+\.(?:webp|jpg|jpeg)', html_txt)
                photos = list(dict.fromkeys(pm_img))[:8]
            if not photos:
                continue
            geo = node.get("geo") or {}
            if isinstance(geo, dict) and geo.get("latitude") and geo.get("longitude"):
                lat, lng = _parse_float_safe(geo["latitude"], info["lat"]), _parse_float_safe(geo["longitude"], info["lng"])
            else:
                lat, lng = _jitter_coords(info["lat"], info["lng"], final_url)
            rooms = _parse_int_safe(node.get("numberOfRooms"), 0)
            if rooms <= 0:
                rm = re.search(r"(\d+)[-\s]?bedroom", title, re.I)
                rooms = int(rm.group(1)) if rm else 1
            cat_str = "room" if "Room" in types else default_pt
            pt = _classify_property_type(title, desc, category=cat_str, rooms=rooms)
            addr_obj = node.get("address") or {}
            district = str(addr_obj.get("addressLocality") or info["name"]) if isinstance(addr_obj, dict) else info["name"]
            return {
                "title": f"Habitación privada · {title}" if pt == "privateRoom" and not title.lower().startswith("habitaci") else title,
                "url": final_url.split("?")[0],
                "lat": lat,
                "lng": lng,
                "district": district,
                "address": title,
                "rooms": 1 if pt == "privateRoom" else max(1, rooms),
                "area_m2": 16 if pt == "privateRoom" else max(30, rooms * 22),
                "rent_eur": round(price_eur, 2),
                "photos": photos[:10],
                "description": desc,
                "dishwasher": "dishwasher" in desc.lower(),
                "washer": "washing" in desc.lower(),
                "property_type": pt,
            }
    return None


def fetch_spotahome(
    city_id: str,
    max_eur: float = 1800.0,
    min_rooms: int = 1,
    property_type: str = "entire",
    max_items: int = 25,
    id_start: int = 8700,
    check_in: str = "",
    check_out: str = "",
    flex_days: int = 0,
) -> List[Dict[str, Any]]:
    """Fetch public Spotahome listings politely (search HTML + JSON-LD detail cards)."""
    cid = (city_id or "").lower().strip()
    pt_norm = _normalize_property_type(property_type)
    info = get_city_info(cid)
    if not info:
        return []

    ci = _normalize_iso_date(check_in)
    co = _normalize_iso_date(check_out)

    # Optional official partner feed hook
    if SPOTAHOME_FEED_URL:
        feed_rows = fetch_spotahome_partner_feed(cid, max_eur, min_rooms=min_rooms, id_start=id_start)
        if feed_rows:
            return _filter_listing_pool(feed_rows, max_eur, min_rooms, max_items, id_start, property_type=pt_norm, check_in=ci, flex_days=flex_days)

    pool_key = f"spota:pool:{cid}:{pt_norm}:{ci}" if ci else f"spota:pool:{cid}:{pt_norm}"
    cached_pool = cache_get(pool_key)
    if isinstance(cached_pool, list) and cached_pool:
        return _filter_listing_pool(cached_pool, max_eur, min_rooms, max_items, id_start, property_type=pt_norm, check_in=ci, flex_days=flex_days)

    if is_circuit_open("https://www.spotahome.com/"):
        return []

    sp_cat = {"entire": "for-rent:apartments", "privateRoom": "for-rent:rooms", "studio": "for-rent:studios"}.get(pt_norm, "for-rent:apartments")
    slug = info["spotahome"]
    search_url = f"https://www.spotahome.com/s/{slug}/{sp_cat}"
    if ci:
        search_url += f"/move-in:{ci}"
    if co:
        search_url += f"/move-out:{co}"
    status, _, s_html = polite_fetch_text(search_url, timeout=10)
    if status != 200 or not s_html:
        return []

    rel_pat = re.compile(rf'/{re.escape(slug)}/{re.escape(sp_cat)}/(\d+)')
    seen_ids = []
    seen_set = set()
    for lid in rel_pat.findall(s_html):
        if lid not in seen_set:
            seen_set.add(lid)
            seen_ids.append(lid)
        if len(seen_ids) >= 18:
            break

    if not seen_ids:
        return []

    detail_urls = [f"https://www.spotahome.com/{slug}/{sp_cat}/{lid}" for lid in seen_ids]
    parsed: List[Dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=2) as ex:
        futs = [ex.submit(_parse_spotahome_detail, u, cid, info, pt_norm) for u in detail_urls]
        for fut in as_completed(futs):
            try:
                it = fut.result()
                if it:
                    parsed.append(it)
            except Exception:
                continue

    pool: List[Dict[str, Any]] = []
    for idx, p in enumerate(parsed):
        pool.append(_normalize_flat(
            flat_id=id_start + idx,
            city_id=cid,
            provider="Spotahome",
            title=p["title"],
            url=p["url"],
            lat=p["lat"],
            lng=p["lng"],
            district=p["district"],
            address=p["address"],
            rooms=p["rooms"],
            area_m2=p["area_m2"],
            rent_eur=p["rent_eur"],
            bills_eur=0.0,
            deposit_eur=p["rent_eur"],
            cc=info["cc"],
            photos=p["photos"],
            description=p["description"],
            dishwasher=p["dishwasher"],
            washer=p["washer"],
            furnished=True,
            property_type=p["property_type"],
        ))

    if pool:
        cache_set(pool_key, pool)
        return _filter_listing_pool(pool, max_eur, min_rooms, max_items, id_start, property_type=pt_norm, check_in=ci, flex_days=flex_days)
    return []


def fetch_uniplaces(
    city_id: str,
    max_eur: float = 1800.0,
    min_rooms: int = 1,
    property_type: str = "entire",
    max_items: int = 40,
    id_start: int = 8800,
    check_in: str = "",
    check_out: str = "",
    flex_days: int = 0,
) -> List[Dict[str, Any]]:
    """Fetch public Uniplaces listings from __NEXT_DATA__ (pages 1-2)."""
    cid = (city_id or "").lower().strip()
    pt_norm = _normalize_property_type(property_type)
    info = get_city_info(cid)
    if not info:
        return []

    ci = _normalize_iso_date(check_in)
    co = _normalize_iso_date(check_out)

    if UNIPLACES_API_KEY:
        api_rows = fetch_uniplaces_partner_api(cid, max_eur, min_rooms=min_rooms, id_start=id_start)
        if api_rows:
            return _filter_listing_pool(api_rows, max_eur, min_rooms, max_items, id_start, property_type=pt_norm, check_in=ci, flex_days=flex_days)

    pool_key = f"uni:v10:{cid}:{pt_norm}:{ci}:{co}" if (ci or co) else f"uni:v10:{cid}:{pt_norm}"
    cached_pool = cache_get(pool_key)
    if isinstance(cached_pool, list) and cached_pool:
        return _filter_listing_pool(cached_pool, max_eur, min_rooms, max_items, id_start, property_type=pt_norm, check_in=ci, flex_days=flex_days)

    if is_circuit_open("https://www.uniplaces.com/"):
        return []

    uni_pt = {"entire": "entire-property", "privateRoom": "bedroom", "studio": "studio", "residence": "residence"}.get(pt_norm, "entire-property")
    slug = info["uniplaces"]
    base_url = f"https://www.uniplaces.com/accommodation/{slug}?property-types={uni_pt}"
    if ci:
        base_url += f"&move-in={ci}"
    if co:
        base_url += f"&move-out={co}"

    pool: List[Dict[str, Any]] = []
    seen_oids = set()
    for pg in (1, 2, 3, 4):
        url = base_url if pg == 1 else f"{base_url}&page={pg}"
        status, _, html_txt = polite_fetch_text(url, timeout=10)
        if status != 200 or not html_txt:
            break

        nd = re.search(r'<script[^>]*id="__NEXT_DATA__"[^>]*>(.*?)</script>', html_txt, re.S)
        if not nd:
            break
        try:
            data = json.loads(nd.group(1))
            offers = (((data.get("props") or {}).get("pageProps") or {}).get("offers") or {}).get("data") or []
        except Exception:
            break

        for o in offers:
            if not isinstance(o, dict):
                continue
            oid = str(o.get("id") or "")
            if oid and oid in seen_oids:
                continue
            attrs = o.get("attributes") or {}
            ao = attrs.get("accommodation_offer") or {}
            prop = attrs.get("property") or {}
            price_obj = ao.get("price") or {}
            raw_cents = _parse_float_safe(price_obj.get("amount"), 0.0)
            if raw_cents <= 0:
                continue
            curr = str(price_obj.get("currency_code") or "EUR").upper()
            val = raw_cents / 100.0
            rent_eur = val * EUR_RATE if curr == "PLN" else (val * CHF_TO_EUR if curr == "CHF" else val)
            title = _strip_html(str(ao.get("title") or f"Piso en {info['name']}"))
            desc = _strip_html(str(ao.get("description") or ""))
            rent_by = str(prop.get("rent_by") or "")
            prop_type_raw = str(prop.get("type") or "")
            raw_rooms = _parse_int_safe(prop.get("number_of_rooms"), 1)
            # Fix Uniplaces building-level room counts (e.g. rooms=40 on student residences!)
            is_residence_kw = bool(re.search(r"\b(?:residence|residencia|student\s+housing|dorm|hostel|hall\s+of\s+residence)\b", f"{prop_type_raw} {title} {desc[:200]}", re.I))
            if raw_rooms > 10:
                tm_bed = re.search(r"\b(\d+)[-\s]?bed(?:room)?\b", title, re.I)
                rooms = int(tm_bed.group(1)) if (tm_bed and 1 <= int(tm_bed.group(1)) <= 8) else 1
                if is_residence_kw or rooms == 1:
                    prop_type_raw = "residence"
            else:
                rooms = max(1, raw_rooms)
            pt = "residence" if (is_residence_kw and raw_rooms > 10) else _classify_property_type(title, desc, category=prop_type_raw, rent_by=rent_by, rooms=rooms)
            coords = prop.get("coordinates") or []
            if isinstance(coords, list) and len(coords) >= 2:
                lat, lng = _parse_float_safe(coords[0], info["lat"]), _parse_float_safe(coords[1], info["lng"])
            else:
                lat, lng = _jitter_coords(info["lat"], info["lng"], oid or title)
            photos_raw = attrs.get("photos") or []
            photos = [
                f"https://cdn-static-new.uniplaces.com/property-photos/{ph['hash']}/large.jpg"
                for ph in photos_raw if isinstance(ph, dict) and ph.get("hash") and not ph.get("placeholder")
            ][:10]
            if not photos:
                continue
            neigh_obj = prop.get("neighbourhood") or {}
            neigh = str(neigh_obj.get("name") or info["name"]) if isinstance(neigh_obj, dict) else info["name"]
            bills_inc = bool(ao.get("all_bills_included", False))
            bills_eur = 0.0 if bills_inc else round(min(200.0, max(50.0, rent_eur * 0.12)), 2)
            offer_url = f"https://www.uniplaces.com/accommodation/{slug}/{oid}" if oid else url
            avail = _normalize_iso_date(ao.get("available_from"))
            if oid:
                seen_oids.add(oid)
            pool.append(_normalize_flat(
                flat_id=id_start + len(pool),
                city_id=cid,
                provider="Uniplaces",
                title=f"Habitación privada · {neigh}" if pt == "privateRoom" and "bedroom" not in title.lower() else title,
                url=offer_url,
                lat=lat,
                lng=lng,
                district=neigh,
                address=f"{neigh}, {info['name']}",
                rooms=1 if pt in ("privateRoom", "residence") else rooms,
                area_m2=16 if pt in ("privateRoom", "residence") else max(30, rooms * 22),
                rent_eur=round(rent_eur, 2),
                bills_eur=bills_eur,
                deposit_eur=round(rent_eur, 2),
                cc=info["cc"],
                photos=photos,
                description=desc or f"{title} ({'gastos incluidos' if bills_inc else 'gastos aparte'}).",
                dishwasher=False,
                washer=False,
                furnished=True,
                property_type=pt,
                available_from=avail,
            ))
        if pg == 1 and len(offers) < 15:
            break

    if pool:
        cache_set(pool_key, pool)
        return _filter_listing_pool(pool, max_eur, min_rooms, max_items, id_start, property_type=pt_norm, check_in=ci, flex_days=flex_days)
    return []


def fetch_pisos_es(
    city_id: str,
    max_eur: float = 1800.0,
    min_rooms: int = 1,
    property_type: str = "entire",
    max_items: int = 80,
    id_start: int = 8900,
    check_in: str = "",
    flex_days: int = 0,
) -> List[Dict[str, Any]]:
    """Fetch public Pisos.com entire-flat listings (pages 1-3, room-filtered, 0% platform fee)."""
    cid = (city_id or "").lower().strip()
    pt_norm = _normalize_property_type(property_type)
    info = get_city_info(cid)
    if not info or info["cc"] != "ES" or pt_norm == "privateRoom":
        return []

    rm_bucket = int(min_rooms) if int(min_rooms) >= 2 else 1
    pool_key = f"pisos:pool:{cid}:{rm_bucket}"
    cached_pool = cache_get(pool_key)
    if isinstance(cached_pool, list) and cached_pool:
        return _filter_listing_pool(cached_pool, max_eur, min_rooms, max_items, id_start, property_type=pt_norm, check_in=check_in, flex_days=flex_days)

    if is_circuit_open("https://www.pisos.com/"):
        return []

    slug = re.sub(r"[^a-z0-9]+", "_", info["name"].lower()).strip("_")
    if cid == "sevilla":
        slug = "sevilla"
    elif cid == "barcelona":
        slug = "barcelona_capital"
    elif cid == "madrid":
        slug = "madrid_capital"
    base_url = f"https://www.pisos.com/alquiler/pisos-{slug}/{rm_bucket}-habitaciones/" if rm_bucket >= 2 else f"https://www.pisos.com/alquiler/pisos-{slug}/"
    page_urls = [base_url, f"{base_url}2/", f"{base_url}3/"]

    pool: List[Dict[str, Any]] = []
    seen_ids = set()
    for p_url in page_urls:
        status, _, html_txt = polite_fetch_text(p_url, timeout=10, headers={"Accept-Language": "es-ES,es;q=0.9"})
        if status != 200 or not html_txt:
            continue

        ld_map: Dict[str, Dict[str, Any]] = {}
        for ld_raw in re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', html_txt, re.S):
            try:
                ld = json.loads(ld_raw)
            except Exception:
                continue
            if isinstance(ld, dict) and ld.get("@id") and ld.get("url"):
                ld_map[str(ld["@id"])] = ld

        card_starts = list(re.finditer(r'<div\s+id="([\d.]+)"\s+class="ad-preview\b[^"]*"[^>]*data-lnk-href="([^"]+)"', html_txt))
        for idx, cm in enumerate(card_starts):
            ad_id, href = cm.group(1), cm.group(2)
            if ad_id in seen_ids:
                continue
            seen_ids.add(ad_id)
            end_pos = card_starts[idx + 1].start() if idx + 1 < len(card_starts) else cm.start() + 5000
            block = html_txt[cm.start():min(end_pos, cm.start() + 6000)]

            price_m = re.search(r'class="ad-preview__price"[^>]*>([^<]+)', block)
            if not price_m:
                continue
            rent_str = price_m.group(1).replace(".", "").replace(",", ".")
            rent_eur = _parse_float_safe(rent_str, 0.0)
            if rent_eur < 250:
                continue

            ld_info = ld_map.get(ad_id, {})
            title_m = re.search(r'class="ad-preview__title"[^>]*>([^<]+)', block)
            title = _strip_html(title_m.group(1) if title_m else ld_info.get("name") or f"Piso en {info['name']}")
            if not title:
                continue
            desc_m = re.search(r'class="ad-preview__description"[^>]*>([^<]+)', block)
            desc = _strip_html(desc_m.group(1) if desc_m else ld_info.get("description") or title)

            img = str(ld_info.get("image") or "").strip()
            if not img:
                im = re.search(r'https://fotos\.imghs\.net/[^\s"\'<>]+\.(?:jpg|jpeg|webp)', block)
                img = im.group(0) if im else ""
            if not img:
                continue

            chars = re.findall(r'class="ad-preview__char[^"]*"[^>]*>([^<]+)', block)
            rooms = 0
            area_m2 = 0
            for ch in chars:
                cht = _strip_html(ch).lower()
                rm = re.search(r"(\d+)\s*(?:hab|dorm)", cht)
                am = re.search(r"(\d{2,3})\s*m", cht)
                if rm:
                    rooms = max(1, int(rm.group(1)))
                elif am:
                    area_m2 = max(12, int(am.group(1)))

            if rooms == 0:
                rm_td = re.search(r"\b(\d+)\s*(?:hab|habitaciones|dormitorios?)\b", f"{title} {desc}", re.I)
                if rm_td:
                    rooms = max(1, int(rm_td.group(1)))

            full_url = f"https://www.pisos.com{href}" if href.startswith("/") else href
            lat, lng = _jitter_coords(info["lat"], info["lng"], ad_id)
            is_studio_kw = bool(re.search(r"\b(?:estudio|loft)\b", f"{title} {desc[:180]}", re.I))
            if is_studio_kw and rooms <= 1:
                pt = "studio"
                rooms = 1
            else:
                if rooms == 0:
                    rooms = 1
                pt = _classify_property_type(title, desc, rooms=rooms, area_m2=area_m2)

            if area_m2 == 0:
                area_m2 = 28 if pt == "studio" else max(30, rooms * 20)
            if not _is_physically_sane(rooms, area_m2, pt):
                continue

            pool.append(_normalize_flat(
                flat_id=id_start + len(pool),
                city_id=cid,
                provider="Pisos.com",
                title=title,
                url=full_url,
                lat=lat,
                lng=lng,
                district=info["name"],
                address=title,
                rooms=rooms,
                area_m2=area_m2,
                rent_eur=round(rent_eur, 2),
                bills_eur=0.0,
                deposit_eur=round(rent_eur, 2),
                cc="ES",
                photos=[img],
                description=desc,
                dishwasher="lavavajillas" in desc.lower(),
                washer="lavadora" in desc.lower(),
                furnished=True,
                property_type=pt,
                fee_label="0,00 € (Portal local)",
                available_from="",
            ))

    if pool:
        cache_set(pool_key, pool)
        return _filter_listing_pool(pool, max_eur, min_rooms, max_items, id_start, property_type=pt_norm, check_in=check_in, flex_days=flex_days)
    return []


def fetch_fotocasa_es(
    city_id: str,
    max_eur: float = 1800.0,
    min_rooms: int = 1,
    property_type: str = "entire",
    max_items: int = 80,
    id_start: int = 9100,
    check_in: str = "",
    flex_days: int = 0,
) -> List[Dict[str, Any]]:
    """Fetch public Fotocasa listings (pages 1-3) from __initial_props__ JSON (ES, 0% fee)."""
    cid = (city_id or "").lower().strip()
    pt_norm = _normalize_property_type(property_type)
    info = get_city_info(cid)
    if not info or info["cc"] != "ES" or pt_norm == "privateRoom":
        return []

    rm_bucket = int(min_rooms) if int(min_rooms) >= 2 else 1
    pool_key = f"fotocasa:pool:{cid}:{rm_bucket}"
    cached_pool = cache_get(pool_key)
    if isinstance(cached_pool, list) and cached_pool:
        return _filter_listing_pool(cached_pool, max_eur, min_rooms, max_items, id_start, property_type=pt_norm, check_in=check_in, flex_days=flex_days)

    if is_circuit_open("https://www.fotocasa.es/"):
        return []

    fc_slug = ""
    for lname, lurl in info.get("local_links", []):
        if lname == "Fotocasa":
            m_fc = re.search(r"/viviendas/([^/]+)/", lurl)
            if m_fc:
                fc_slug = m_fc.group(1)
    if not fc_slug:
        fc_slug = f"{re.sub(r'[^a-z0-9]+', '-', info['name'].lower()).strip('-')}-capital"

    base_path = f"https://www.fotocasa.es/es/alquiler/viviendas/{fc_slug}/todas-las-zonas/l"
    qs = f"?minRooms={rm_bucket}" if rm_bucket >= 2 else ""
    page_urls = [f"{base_path}{qs}", f"{base_path}/2{qs}", f"{base_path}/3{qs}"]

    pool: List[Dict[str, Any]] = []
    seen_ids = set()
    for p_url in page_urls:
        status, _, html_txt = polite_fetch_text(p_url, timeout=12, headers={"Accept-Language": "es-ES,es;q=0.9"})
        if status != 200 or not html_txt:
            continue
        m = re.search(r'<script[^>]*id="__initial_props__"[^>]*>(.*?)</script>', html_txt, re.S)
        if not m:
            continue
        try:
            props = json.loads(m.group(1))
            real_estates = (((props.get("initialSearch") or {}).get("result") or {}).get("realEstates")) or []
        except Exception:
            continue

        for idx, r in enumerate(real_estates):
            if not isinstance(r, dict):
                continue
            rid = str(r.get("id") or "")
            if rid and rid in seen_ids:
                continue
            if rid:
                seen_ids.add(rid)
            raw_price = _parse_float_safe(r.get("rawPrice"), 0.0)
            if raw_price < 250:
                continue
            feats = {str(ft.get("key") or ""): ft.get("value") for ft in (r.get("features") or []) if isinstance(ft, dict)}
            rooms = _parse_int_safe(feats.get("rooms"), 0)
            area_m2 = _parse_int_safe(feats.get("surface"), 0)
            has_dw = "dishwasher" in feats
            has_w = "washing_machine" in feats
            furnished = "not_furnished" not in feats
            media = r.get("multimedia") or []
            photos = [
                str(mm.get("src")) for mm in media
                if isinstance(mm, dict) and mm.get("type") == "image" and str(mm.get("src") or "").startswith("http")
            ][:12]
            if not photos:
                continue
            coords = r.get("coordinates") or {}
            lat = _parse_float_safe(coords.get("latitude"), 0.0)
            lng = _parse_float_safe(coords.get("longitude"), 0.0)
            if not lat or not lng:
                lat, lng = _jitter_coords(info["lat"], info["lng"], rid or str(idx))
            addr = r.get("address") or {}
            district = str(addr.get("neighborhood") or addr.get("district") or info["name"])
            detail_rel = ""
            det = r.get("detail")
            if isinstance(det, dict):
                detail_rel = str(det.get("es-ES") or next(iter(det.values()), ""))
            full_url = f"https://www.fotocasa.es{detail_rel}" if detail_rel.startswith("/") else (detail_rel or p_url)
            desc = _strip_html(str(r.get("description") or ""))
            is_studio_kw = bool(re.search(r"\b(?:estudio|loft)\b", desc[:120], re.I))
            if rooms == 0:
                if is_studio_kw:
                    pt = "studio"
                    rooms = 1
                else:
                    rooms = 1
                    pt = _classify_property_type("", desc, rooms=1, area_m2=area_m2)
            else:
                pt = _classify_property_type(f"Piso {rooms} hab. {district}", desc, rooms=rooms, area_m2=area_m2)
            if area_m2 == 0:
                area_m2 = 28 if pt == "studio" else max(30, rooms * 20)
            if not _is_physically_sane(rooms, area_m2, pt):
                continue
            title = f"Estudio · {district}" if pt == "studio" else (f"Habitación privada · {district}" if pt == "privateRoom" else f"Piso {rooms} hab. · {district}")
            pool.append(_normalize_flat(
                flat_id=id_start + len(pool),
                city_id=cid,
                provider="Fotocasa",
                title=title,
                url=full_url,
                lat=lat,
                lng=lng,
                district=district,
                address=", ".join(x for x in (addr.get("neighborhood"), addr.get("district"), info["name"]) if x),
                rooms=rooms,
                area_m2=area_m2,
                rent_eur=round(raw_price, 2),
                bills_eur=0.0,
                deposit_eur=round(raw_price, 2),
                cc="ES",
                photos=photos,
                description=desc[:700] or title,
                dishwasher=has_dw,
                washer=has_w,
                furnished=furnished,
                property_type=pt,
                fee_label="0,00 € (Portal local)",
            ))

    if pool:
        cache_set(pool_key, pool)
        return _filter_listing_pool(pool, max_eur, min_rooms, max_items, id_start, property_type=pt_norm, check_in=check_in, flex_days=flex_days)
    return []


def fetch_idealista_partner_api(
    city_id: str,
    max_eur: float = 1800.0,
    min_rooms: int = 1,
    property_type: str = "entire",
    max_items: int = 20,
    id_start: int = 9300,
) -> List[Dict[str, Any]]:
    """Official Idealista Partner OAuth2 API hook (requires IDEALISTA_API_KEY + IDEALISTA_API_SECRET).

    Reads keys dynamically from cache_db.load_partner_keys() so saving in Settings activates immediately.
    Never attempts to bypass DataDome/CAPTCHA; returns [] immediately when unset.
    """
    pkeys = _get_partner_keys()
    id_key = pkeys.get("IDEALISTA_API_KEY", "")
    id_secret = pkeys.get("IDEALISTA_API_SECRET", "")
    if not id_key or not id_secret:
        return []
    cid = (city_id or "").lower().strip()
    info = get_city_info(cid)
    if not info or info["cc"] not in ("ES", "IT", "PT"):
        return []
    country = info["cc"].lower()
    import base64
    token_key = f"idealista:oauth_token:{id_key[:6]}"
    token = cache_get(token_key, ttl=3000)
    if not token:
        creds = base64.b64encode(f"{id_key}:{id_secret}".encode("utf-8")).decode("ascii")
        try:
            req = urllib.request.Request(
                "https://api.idealista.com/oauth/token",
                data=b"grant_type=client_credentials&scope=read",
                headers={"Authorization": f"Basic {creds}", "Content-Type": "application/x-www-form-urlencoded"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=8, context=SSL_CTX) as resp:
                td = json.loads(resp.read().decode("utf-8"))
                token = td.get("access_token")
                if token:
                    cache_set(token_key, token, ttl=3000)
        except Exception:
            return []
    if not token:
        return []
    search_url = f"https://api.idealista.com/3.5/{country}/search"
    body = urllib.parse.urlencode({
        "center": f"{info['lat']},{info['lng']}",
        "distance": 8000,
        "operation": "rent",
        "propertyType": "homes" if property_type != "privateRoom" else "bedrooms",
        "maxPrice": int(max_eur),
        "maxItems": max_items,
    }).encode("utf-8")
    try:
        req = urllib.request.Request(
            search_url,
            data=body,
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/x-www-form-urlencoded"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10, context=SSL_CTX) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return []
    out: List[Dict[str, Any]] = []
    for idx, it in enumerate((data.get("elementList") or [])[:max_items]):
        if not isinstance(it, dict):
            continue
        price = _parse_float_safe(it.get("price"), 0.0)
        rooms = max(1, _parse_int_safe(it.get("rooms"), 1))
        if price <= 0 or rooms < min_rooms:
            continue
        img = str(it.get("thumbnail") or "").strip()
        if not img:
            continue
        out.append(_normalize_flat(
            flat_id=id_start + idx,
            city_id=cid,
            provider="Idealista" if country == "es" else f"Idealista {country.upper()}",
            title=str(it.get("suggestedTexts", {}).get("title") or it.get("address") or info["name"]),
            url=str(it.get("url") or ""),
            lat=_parse_float_safe(it.get("latitude"), info["lat"]),
            lng=_parse_float_safe(it.get("longitude"), info["lng"]),
            district=str(it.get("district") or it.get("neighborhood") or info["name"]),
            address=str(it.get("address") or info["name"]),
            rooms=rooms,
            area_m2=_parse_int_safe(it.get("size"), 50),
            rent_eur=price,
            bills_eur=0.0,
            deposit_eur=price,
            cc=info["cc"],
            photos=[img],
            description=str(it.get("description") or ""),
            property_type="privateRoom" if property_type == "privateRoom" else "entire",
            fee_label="0,00 € (API oficial)",
        ))
    return out


def fetch_flatfox_ch(
    city_id: str,
    max_eur: float = 3500.0,
    min_rooms: int = 1,
    property_type: str = "entire",
    max_items: int = 10,
    id_start: int = 9000,
) -> List[Dict[str, Any]]:
    """Official public Flatfox REST API connector for Swiss cities (CHF -> EUR -> PLN)."""
    cid = (city_id or "").lower().strip()
    pt_norm = _normalize_property_type(property_type)
    info = get_city_info(cid)
    if not info or info["cc"] != "CH":
        return []

    pool_key = f"flatfox:pool:{cid}"
    cached_pool = cache_get(pool_key)
    if isinstance(cached_pool, list) and cached_pool:
        return _filter_listing_pool(cached_pool, max_eur, min_rooms, max_items, id_start, property_type=pt_norm)

    url = "https://flatfox.ch/api/v1/public-listing/?offer_type=RENT&expand=images&limit=100"
    data = polite_fetch_json(url, timeout=10)
    if not isinstance(data, dict):
        return []

    results = data.get("results") or []
    city_match = info["name"].lower()
    pool: List[Dict[str, Any]] = []

    for idx, it in enumerate(results):
        if not isinstance(it, dict):
            continue
        it_city = str(it.get("city") or "").lower()
        lat = _parse_float_safe(it.get("latitude"), 0.0)
        lng = _parse_float_safe(it.get("longitude"), 0.0)
        near_city = (city_match in it_city) or (lat and lng and abs(lat - info["lat"]) < 0.25 and abs(lng - info["lng"]) < 0.35)
        if not near_city:
            continue
        cat = str(it.get("object_category") or it.get("object_type") or "").upper()
        if cat and cat not in ("APARTMENT", "HOUSE", "SHARED"):
            continue
        rent_chf = _parse_float_safe(it.get("rent_gross") or it.get("rent_net") or it.get("price_display"), 0.0)
        if rent_chf <= 0:
            continue
        rent_eur = round(rent_chf * CHF_TO_EUR, 2)
        if rent_eur < 400:
            continue
        title = _strip_html(str(it.get("short_title") or it.get("public_title") or f"Piso en {info['name']}"))
        desc = _strip_html(str(it.get("description") or ""))
        rooms_f = _parse_float_safe(it.get("number_of_rooms"), 1.0)
        rooms = max(1, int(round(rooms_f)))
        pt = "privateRoom" if cat == "SHARED" else _classify_property_type(title, desc, category=cat, rooms=rooms)
        imgs_raw = it.get("images") or []
        photos = []
        for im in imgs_raw:
            if isinstance(im, dict):
                pu = im.get("url_listing_search") or im.get("url_thumb_m") or im.get("url")
                if pu:
                    photos.append(f"https://flatfox.ch{pu}" if str(pu).startswith("/") else str(pu))
        if not photos:
            continue
        rel_url = str(it.get("url") or f"/en/flat/{it.get('slug','')}/{it.get('pk','')}/")
        full_url = f"https://flatfox.ch{rel_url}" if rel_url.startswith("/") else rel_url
        pool.append(_normalize_flat(
            flat_id=id_start + idx,
            city_id=cid,
            provider="Flatfox",
            title=title,
            url=full_url,
            lat=lat or info["lat"],
            lng=lng or info["lng"],
            district=str(it.get("city") or info["name"]),
            address=str(it.get("street") or it.get("city") or info["name"]),
            rooms=1 if pt == "privateRoom" else rooms,
            area_m2=_parse_int_safe(it.get("livingspace"), max(30, rooms * 22)),
            rent_eur=rent_eur,
            bills_eur=0.0,
            deposit_eur=rent_eur,
            cc="CH",
            photos=photos[:10],
            description=desc,
            dishwasher="dishwasher" in desc.lower() or "geschirrspüler" in desc.lower(),
            washer="washing" in desc.lower() or "waschmaschine" in desc.lower(),
            furnished=True,
            property_type=pt,
            fee_label="0,00 € (Portal local)",
        ))

    if pool:
        cache_set(pool_key, pool)
        return _filter_listing_pool(pool, max_eur, min_rooms, max_items, id_start, property_type=pt_norm)
    return []


# ---------------------------------------------------------------------------
# Unified Pan-European Connector Orchestrator
# ---------------------------------------------------------------------------
def fetch_europe_connectors(
    city_id: str,
    max_eur: float = 1800.0,
    min_rooms: int = 1,
    id_base: int = 8000,
    property_type: str = "entire",
    check_in: str = "",
    check_out: str = "",
    flex_days: int = 0,
) -> Tuple[List[Dict[str, Any]], Dict[str, int]]:
    """Run all applicable pan-European connectors & partner feed hooks in parallel."""
    cid = (city_id or "").lower().strip()
    pt_norm = _normalize_property_type(property_type)
    info = get_city_info(cid)

    providers: Dict[str, int] = {
        "HousingAnywhere": 0,
        "Flatio": 0,
        "Spotahome": 0,
        "Uniplaces": 0,
    }
    tasks = {
        "HousingAnywhere": lambda: fetch_housinganywhere(cid, max_eur=max_eur, min_rooms=min_rooms, id_start=id_base, property_type=pt_norm, check_in=check_in, check_out=check_out, flex_days=flex_days),
        "Flatio": lambda: fetch_flatio(cid, max_eur=max_eur, min_rooms=min_rooms, property_type=pt_norm, id_start=id_base + 600, check_in=check_in, check_out=check_out, flex_days=flex_days),
        "Spotahome": lambda: fetch_spotahome(cid, max_eur=max_eur, min_rooms=min_rooms, property_type=pt_norm, id_start=id_base + 700, check_in=check_in, check_out=check_out, flex_days=flex_days),
        "Uniplaces": lambda: fetch_uniplaces(cid, max_eur=max_eur, min_rooms=min_rooms, property_type=pt_norm, id_start=id_base + 800, check_in=check_in, check_out=check_out, flex_days=flex_days),
    }

    if info and info.get("pepe"):
        providers["Pepe Housing"] = 0
        tasks["Pepe Housing"] = lambda: fetch_pepehousing(cid, max_eur=max_eur, min_rooms=min_rooms, id_start=id_base + 500)
    if info and info["cc"] == "ES" and pt_norm != "privateRoom":
        providers["Pisos.com"] = 0
        providers["Fotocasa"] = 0
        tasks["Pisos.com"] = lambda: fetch_pisos_es(cid, max_eur=max_eur, min_rooms=min_rooms, property_type=pt_norm, id_start=id_base + 900, check_in=check_in, flex_days=flex_days)
        tasks["Fotocasa"] = lambda: fetch_fotocasa_es(cid, max_eur=max_eur, min_rooms=min_rooms, property_type=pt_norm, id_start=id_base + 1100, check_in=check_in, flex_days=flex_days)
    if info and info["cc"] == "CH":
        providers["Flatfox"] = 0
        tasks["Flatfox"] = lambda: fetch_flatfox_ch(cid, max_eur=max_eur, min_rooms=min_rooms, property_type=pt_norm, id_start=id_base + 1000)
    if info and info["cc"] in ("ES", "IT", "PT"):
        pkeys = _get_partner_keys()
        if pkeys.get("IDEALISTA_API_KEY") and pkeys.get("IDEALISTA_API_SECRET"):
            id_name = "Idealista" if info["cc"] == "ES" else f"Idealista {info['cc']}"
            providers[id_name] = 0
            tasks[id_name] = lambda: fetch_idealista_partner_api(cid, max_eur=max_eur, min_rooms=min_rooms, property_type=pt_norm, id_start=id_base + 1300)

    # Plug in all 9 fast search-page-only national European portal connectors
    try:
        import national_providers
        nat_tasks = national_providers.get_national_tasks(
            cid,
            max_eur=max_eur,
            min_rooms=min_rooms,
            property_type=pt_norm,
            check_in=check_in,
            flex_days=flex_days,
        ) or {}
        for nk, nfn in nat_tasks.items():
            if nk not in tasks:
                providers[nk] = 0
                tasks[nk] = nfn
    except Exception:
        pass

    all_flats: List[Dict[str, Any]] = []
    seen_urls = set()
    with ThreadPoolExecutor(max_workers=len(tasks)) as ex:
        fut_map = {ex.submit(fn): name for name, fn in tasks.items()}
        for fut in as_completed(fut_map):
            name = fut_map[fut]
            try:
                rows = fut.result() or []
                kept = []
                for r in rows:
                    if not _matches_property_type(str(r.get("property_type") or "entire"), pt_norm):
                        continue
                    if int(r.get("rooms", 1)) < int(min_rooms):
                        continue
                    if not _is_available_for_dates(str(r.get("available_from") or ""), check_in, flex_days):
                        continue
                    uk = str(r.get("url") or "").split("?")[0].rstrip("/").lower()
                    if uk and uk in seen_urls:
                        continue
                    if uk:
                        seen_urls.add(uk)
                    kept.append(r)
                providers[name] = len(kept)
                all_flats.extend(kept)
            except Exception:
                providers[name] = 0

    return all_flats, providers
