"""FlatEU Local Server & Pan-European Multi-Portal Live Aggregator API (CORS-Enabled)."""
import os
import sys
import re
import json
import time
import math
import html as _html_lib
import urllib.error
import urllib.parse
import urllib.request
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from concurrent.futures import ThreadPoolExecutor, as_completed

APP_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(APP_DIR)
SCRAPER_DIR = os.path.join(ROOT_DIR, "scraper_v3")
if SCRAPER_DIR not in sys.path:
    sys.path.insert(0, SCRAPER_DIR)
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

from crawl_round4b_4pok import (
    SUBURBS, fetch_text, parse_num, extract_czynsz_from_text,
    parse_appliances_and_flags, parse_adresowo, parse_gethome,
    resolve_nuxt, decode_morizon_photo_id
)
from europe_providers import (
    EUR_RATE,
    CACHE_TTL_SEC as EU_CACHE_TTL_SEC,
    EUROPE_CITY_SLUGS,
    CIRCUIT_BREAKER_CODES,
    cache_get,
    cache_set,
    cache_entry_count,
    get_partner_links,
    fetch_europe_connectors,
    polite_fetch_text,
    is_circuit_open,
    trip_circuit,
    get_circuit_status,
    _normalize_property_type,
    _matches_property_type,
    _normalize_iso_date,
    _is_available_for_dates,
    _jitter_coords,
    _is_physically_sane,
    _classify_property_type,
    _SALON_RX,
    _PRIVATE_ROOM_RX,
    _SEPARATE_ROOM_RENTAL_RX,
    extract_real_bedrooms,
    extract_financial_details,
    extract_furnishing_details,
    _strip_html,
)
from cache_db import (
    init_db as init_cache_db,
    upsert_listings,
    query_listings,
    enrich_flats_with_history,
    get_pool_state,
    get_pool_meta,
    mark_pool_fetched,
    clear_city_pools,
    db_stats,
    get_partner_keys_status,
    save_partner_keys,
    compute_listing_slug,
    get_listing_by_slug_or_id,
    get_cached_details_batch,
    get_cached_detail_envelopes_batch,
    get_geocode_cache,
    get_geocode_cache_batch,
    set_geocode_cache,
    update_listing_geo,
)
import cache_db as _cache_db_mod

# Initialize SQLite WAL cache on import
init_cache_db()

# Single-flight SWR background refresh tracking
import threading
_INFLIGHT_LOCK = threading.Lock()
_INFLIGHT_POOLS = set()

_PL_SINGLE_ROOM_RX = re.compile(
    r"wynajm[a-ząćęłńóśźż]*\s+poko[ij]|pok[oó]j\s+(?:do\s+wynaj|na\s+wynaj|jednoosobow|dwuosobow|w\s+mieszkaniu)|"
    r"jednoosobow\w*\s+pok[oó]j|^\s*pok[oó]j\b|na\s+pokoje|dla\s+1\s+os",
    re.I,
)

# All 18 official Warsaw districts (approximate centroids for fast direct search-page pins)
WARSAW_DISTRICT_COORDS = {
    "srodmiescie": (52.2319, 21.0067),
    "mokotow":     (52.1930, 21.0338),
    "wola":        (52.2356, 20.9675),
    "ochota":      (52.2121, 20.9726),
    "zoliborz":    (52.2690, 20.9800),
    "bielany":     (52.2905, 20.9350),
    "praga-polnoc": (52.2565, 21.0390),
    "praga polnoc": (52.2565, 21.0390),
    "praga-poludnie": (52.2310, 21.0730),
    "praga poludnie": (52.2310, 21.0730),
    "targowek":    (52.2790, 21.0550),
    "ursynow":     (52.1480, 21.0450),
    "bemowo":      (52.2395, 20.9090),
    "wilanow":     (52.1650, 21.0890),
    "wlochy":      (52.2015, 20.9165),
    "ursus":       (52.1950, 20.8810),
    "bialoleka":   (52.3175, 20.9650),
    "wawer":       (52.2030, 21.1580),
    "rembertow":   (52.2600, 21.1630),
    "wesola":      (52.2480, 21.2250),
}

# 55+ Warsaw sub-districts / neighborhoods (checked BEFORE coarse district centroids)
WARSAW_SUBDISTRICT_COORDS = {
    "sadyba": (52.1856, 21.0642),
    "stegny": (52.1818, 21.0505),
    "sluzewiec": (52.1782, 20.9960),
    "sluzew": (52.1725, 21.0235),
    "wierzbno": (52.1905, 21.0165),
    "czerniakow": (52.2015, 21.0565),
    "sielce": (52.2038, 21.0410),
    "siekierki": (52.2045, 21.0760),
    "wygledow": (52.1955, 20.9960),
    "ksawerow": (52.1845, 21.0140),
    "dolny mokotow": (52.2010, 21.0470),
    "gorny mokotow": (52.1975, 21.0155),
    "marymont": (52.2752, 20.9722),
    "mlociny": (52.2915, 20.9295),
    "wawrzyszew": (52.2862, 20.9395),
    "chomiczowka": (52.2772, 20.9235),
    "piaski": (52.2695, 20.9465),
    "stare bielany": (52.2815, 20.9495),
    "slodowiec": (52.2775, 20.9580),
    "kabaty": (52.1319, 21.0655),
    "natolin": (52.1404, 21.0575),
    "imielin": (52.1497, 21.0457),
    "stoklosy": (52.1563, 21.0345),
    "saska kepa": (52.2345, 21.0585),
    "goclaw": (52.2265, 21.0875),
    "grochow": (52.2435, 21.0845),
    "kamionek": (52.2485, 21.0555),
    "goclawek": (52.2385, 21.1195),
    "powisle": (52.2385, 21.0275),
    "muranow": (52.2495, 20.9950),
    "solec": (52.2315, 21.0355),
    "stare miasto": (52.2495, 21.0122),
    "nowe miasto": (52.2535, 21.0085),
    "filtry": (52.2195, 20.9965),
    "stara ochota": (52.2155, 20.9850),
    "rakowiec": (52.2035, 20.9765),
    "szczesliwice": (52.2075, 20.9575),
    "mlynow": (52.2365, 20.9645),
    "mirow": (52.2335, 20.9905),
    "czyste": (52.2275, 20.9745),
    "odolany": (52.2215, 20.9445),
    "ulrychow": (52.2385, 20.9335),
    "kolo": (52.2485, 20.9465),
    "jelonki": (52.2265, 20.9095),
    "chrzanow": (52.2195, 20.8925),
    "boernerowo": (52.2565, 20.8955),
    "tarchomin": (52.3235, 20.9445),
    "nowodwory": (52.3375, 20.9375),
    "brodno": (52.2903, 21.1165),
    "zacisze": (52.2852, 21.1011),
    "trocka": (52.2775, 21.0870),
    "miasteczko wilanow": (52.1610, 21.0765),
    "zawady": (52.1715, 21.1115),
    "wilanow krolewski": (52.1655, 21.0890),
    "stara milosna": (52.2255, 21.2250),
    "anin": (52.2185, 21.1685),
    "falenica": (52.1615, 21.2135),
    "szamoty": (52.2015, 20.8905),
    "skorosze": (52.1895, 20.8975),
    "okecie": (52.1835, 20.9575),
}
_WARSAW_SUBDIST_ITEMS = sorted(WARSAW_SUBDISTRICT_COORDS.items(), key=lambda kv: -len(kv[0]))

OTODOM_ROOMS_MAP = {
    "ONE": 1, "TWO": 2, "THREE": 3, "FOUR": 4, "FIVE": 5,
    "SIX": 6, "SEVEN": 7, "EIGHT": 8, "NINE": 9, "TEN": 10,
}

# Persistent Translation Cache (memory + disk)
import threading
_TRANS_LOCK = threading.Lock()
_TRANS_CACHE_PATH = os.path.join(APP_DIR, "data", "translation_cache.json")
_TRANS_CACHE = {}
_TRANS_LOADED = False


def _load_trans_cache_locked():
    global _TRANS_LOADED
    if _TRANS_LOADED:
        return
    _TRANS_LOADED = True
    try:
        if os.path.exists(_TRANS_CACHE_PATH):
            with open(_TRANS_CACHE_PATH, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if isinstance(raw, dict):
                _TRANS_CACHE.update(raw)
    except Exception:
        pass


def _save_trans_cache_locked():
    try:
        os.makedirs(os.path.dirname(_TRANS_CACHE_PATH), exist_ok=True)
        tmp = f"{_TRANS_CACHE_PATH}.tmp.{os.getpid()}.{threading.get_ident()}"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(_TRANS_CACHE, f, ensure_ascii=False)
        os.replace(tmp, _TRANS_CACHE_PATH)
    except Exception:
        pass


def _chunk_text_sentences(text, max_len=1150):
    s = str(text or "").strip()
    if len(s) <= max_len:
        return [s] if s else []
    chunks = []
    cur = ""
    for part in re.split(r"(?<=[.!?;\n])\s+", s):
        if len(cur) + len(part) + 1 <= max_len:
            cur = f"{cur} {part}".strip() if cur else part
        else:
            if cur:
                chunks.append(cur)
            if len(part) > max_len:
                for i in range(0, len(part), max_len):
                    chunks.append(part[i:i + max_len])
                cur = ""
            else:
                cur = part
    if cur:
        chunks.append(cur)
    return chunks


def _translate_chunk_online(chunk, target):
    q = urllib.parse.quote(chunk)
    # 1. Google Translate gtx endpoint (polite, respects circuit breaker)
    g_url = f"https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl={urllib.parse.quote(target)}&dt=t&q={q}"
    if not is_circuit_open(g_url):
        st, _, body = polite_fetch_text(g_url, timeout=8, accept="application/json")
        if st == 200 and body:
            try:
                data = json.loads(body)
                if isinstance(data, list) and data and isinstance(data[0], list):
                    txt = "".join(str(p[0]) for p in data[0] if isinstance(p, list) and p and p[0])
                    if txt.strip():
                        return txt.strip(), str(data[2] if len(data) > 2 else "auto"), "google"
            except Exception:
                pass
    # 2. Polite fallback: MyMemory public API (max ~450 chars per call cleanly)
    src_guess = "pl" if re.search(r"[ąćęłńóśźżĄĆĘŁŃÓŚŹŻ]", chunk) else "autodetect"
    if len(chunk) <= 420:
        mm_url = f"https://api.mymemory.translated.net/get?q={q}&langpair={src_guess}|{urllib.parse.quote(target)}"
        if not is_circuit_open(mm_url):
            st2, _, body2 = polite_fetch_text(mm_url, timeout=8, accept="application/json")
            if st2 == 200 and body2:
                try:
                    d2 = json.loads(body2)
                    t_out = str((d2.get("responseData") or {}).get("translatedText") or "").strip()
                    if t_out and "MYMEMORY WARNING" not in t_out.upper():
                        return t_out, src_guess, "mymemory"
                except Exception:
                    pass
    else:
        sub_out = []
        sub_chunks = _chunk_text_sentences(chunk, max_len=400)
        ok_all = True
        for sc in sub_chunks:
            sc_q = urllib.parse.quote(sc)
            mm_url = f"https://api.mymemory.translated.net/get?q={sc_q}&langpair={src_guess}|{urllib.parse.quote(target)}"
            if is_circuit_open(mm_url):
                ok_all = False
                break
            st2, _, body2 = polite_fetch_text(mm_url, timeout=8, accept="application/json")
            if st2 == 200 and body2:
                try:
                    d2 = json.loads(body2)
                    t_out = str((d2.get("responseData") or {}).get("translatedText") or "").strip()
                    if t_out and "MYMEMORY WARNING" not in t_out.upper():
                        sub_out.append(t_out)
                        continue
                except Exception:
                    pass
            ok_all = False
            break
        if ok_all and sub_out:
            return " ".join(sub_out), src_guess, "mymemory"
    return None, "auto", "none"


def _split_line_prefix(line):
    """Separate optional bullet / list numbering prefix so formatting stays verbatim."""
    m = re.match(r"^([*\-•▪‣–—]+|\d+[.)])\s+(.*)$", line)
    if m:
        return m.group(1) + " ", m.group(2)
    return "", line


def _restore_line_casing(orig_body, tr_body):
    """Mirror ALL-CAPS headings and leading capitalization from original line."""
    if not orig_body or not tr_body:
        return tr_body
    orig_alpha = [c for c in orig_body if c.isalpha()]
    if len(orig_alpha) >= 3 and all(c.isupper() for c in orig_alpha):
        return tr_body.upper()
    first_orig = orig_alpha[0] if orig_alpha else ""
    if first_orig and first_orig.isupper():
        chars = list(tr_body)
        for i, ch in enumerate(chars):
            if ch.isalpha():
                if ch.islower():
                    chars[i] = ch.upper()
                break
        return "".join(chars)
    return tr_body


_BULLET_LINE_RX = re.compile(
    r"^\s*(?:[•\-*–—▪‣▸→✓✔✅⭐🔹🔸📍🚇🚌🚋🏠💰📞]|\d+[.)])\s+"
)
_LANG_HEADER_RX = re.compile(
    r"^\s*(?:[-–—=*#\[\(]{0,4}\s*)"
    r"(polski|polish|wersja\s+polska|opis\s+po\s+polsku|pl|"
    r"english|english\s+version|angielski|wersja\s+angielska|en|eng|"
    r"deutsch|german|deutsche\s+version|de|"
    r"espa[ñn]ol|spanish|versi[oó]n\s+espa[ñn]ola|es|"
    r"fran[çc]ais|french|fr|"
    r"укра[їi]нська|ukrai[nń]ski|ua|ru|русский)"
    r"(?:\s*(?:version|wersja|opis)?)?"
    r"(?:\s*[:\-–—=*#\]\)]{0,4})\s*$",
    re.I,
)
_EN_STOP_RX = re.compile(
    r"\b(?:the|and|for|with|from|apartment|available|kitchen|bathroom|bedroom|deposit|monthly|rent|room|rooms|floor|building|near|min|walk|bus|tram|metro|furnished|balcony|parking|internet|included)\b",
    re.I,
)
_PL_STOP_RX = re.compile(
    r"\b(?:do|w|na|z|i|oraz|mieszkanie|mieszkania|pokój|pokoj|pokoje|kuchnia|łazienka|lazienka|czynsz|kaucja|najem|opłaty|oplaty|piętro|pietro|budynku|przystanek|blisko|pieszo|min|wyposażone|wyposazone)\b",
    re.I,
)


def _classify_lang_header(line):
    m = _LANG_HEADER_RX.match(str(line or "").strip())
    if not m:
        return None
    tok = m.group(1).lower()
    if tok in ("polski", "polish", "pl") or "polsk" in tok:
        return "pl"
    if tok in ("english", "en", "eng", "angielski") or "english" in tok or "angiel" in tok:
        return "en"
    if tok in ("deutsch", "german", "de") or "deutsch" in tok:
        return "de"
    if "espa" in tok or tok in ("spanish", "es"):
        return "es"
    if "fran" in tok or tok in ("french", "fr"):
        return "fr"
    return "other"


def _is_section_heading_line(line):
    s = str(line or "").strip()
    if not s or len(s) > 54:
        return False
    if _BULLET_LINE_RX.match(s):
        return False
    if s.endswith(":"):
        return True
    letters = [c for c in s if c.isalpha()]
    if len(letters) >= 4 and len(s) <= 42 and all(c.isupper() for c in letters):
        return True
    return False


def _normalize_desc_newlines(text):
    """Compact redundant OLX-style blank lines while keeping meaningful section breaks."""
    clean = str(text or "").replace("\r\n", "\n").replace("\r", "\n")
    raw_lines = [re.sub(r"[ \t\f\v\u00a0]+", " ", ln).strip() for ln in clean.split("\n")]
    collapsed = []
    blank_run = 0
    for ln in raw_lines:
        if not ln:
            blank_run += 1
            if blank_run == 1 and collapsed:
                collapsed.append("")
            continue
        blank_run = 0
        collapsed.append(ln)
    while collapsed and not collapsed[-1]:
        collapsed.pop()
    if not collapsed:
        return ""

    non_empty_indices = [i for i, ln in enumerate(collapsed) if ln]
    gaps_total = max(1, len(non_empty_indices) - 1)
    blank_between_count = 0
    for a, b in zip(non_empty_indices, non_empty_indices[1:]):
        if b - a > 1:
            blank_between_count += 1
    heavily_spaced = (len(non_empty_indices) >= 6 and (blank_between_count / gaps_total) >= 0.58)

    out = []
    n = len(collapsed)
    for i, ln in enumerate(collapsed):
        if ln:
            out.append(ln)
            continue
        if not out or i + 1 >= n:
            continue
        prev_ln = out[-1]
        next_ln = collapsed[i + 1]
        prev_is_bullet = bool(_BULLET_LINE_RX.match(prev_ln))
        next_is_bullet = bool(_BULLET_LINE_RX.match(next_ln))
        if prev_is_bullet and next_is_bullet:
            continue
        if heavily_spaced:
            if _is_section_heading_line(next_ln):
                out.append("")
            elif prev_is_bullet and not next_is_bullet:
                out.append("")
            elif prev_ln.endswith(":"):
                continue
            elif len(prev_ln) >= 75 and len(next_ln) >= 40 and not next_is_bullet:
                out.append("")
            elif _is_section_heading_line(prev_ln):
                continue
            else:
                continue
        else:
            out.append("")

    final_lines = []
    for ln in out:
        if not ln and (not final_lines or not final_lines[-1]):
            continue
        final_lines.append(ln)
    while final_lines and not final_lines[-1]:
        final_lines.pop()
    return "\n".join(final_lines).strip()


def _dedupe_bilingual_description(text, target="es"):
    """Detect bilingual duplicate ads (e.g. Polish + English) and keep only one clean block."""
    s = str(text or "").strip()
    if len(s) < 120:
        lines = s.split("\n")
        if lines and _classify_lang_header(lines[0]):
            return "\n".join(lines[1:]).strip()
        return s

    lines = s.split("\n")
    markers = []
    for idx, ln in enumerate(lines):
        lang_tag = _classify_lang_header(ln)
        if lang_tag:
            markers.append((idx, lang_tag))

    if len(markers) >= 2:
        segments = []
        for k, (m_idx, m_lang) in enumerate(markers):
            end_idx = markers[k + 1][0] if k + 1 < len(markers) else len(lines)
            body = "\n".join(lines[m_idx + 1:end_idx]).strip()
            if len(body) >= 100:
                segments.append((m_lang, body))
        if len(segments) >= 2:
            langs = {seg[0] for seg in segments}
            max_len = max(len(seg[1]) for seg in segments)
            min_len = min(len(seg[1]) for seg in segments)
            if len(langs) >= 2 and min_len >= max_len * 0.30:
                pref_order = [str(target or "es").lower()[:2], "en", "pl", "de", "es", "fr"]
                for plang in pref_order:
                    for sl, sb in segments:
                        if sl == plang:
                            return sb.strip()
                return segments[0][1].strip()
    elif len(markers) == 1:
        m_idx, m_lang = markers[0]
        if m_idx == 0:
            return "\n".join(lines[1:]).strip()
        before = "\n".join(lines[:m_idx]).strip()
        after = "\n".join(lines[m_idx + 1:]).strip()
        if len(before) >= 120 and len(after) >= 120:
            ratio = len(after) / max(len(before), 1)
            if 0.35 <= ratio <= 2.8:
                en_b = len(_EN_STOP_RX.findall(before))
                en_a = len(_EN_STOP_RX.findall(after))
                pl_b = len(_PL_STOP_RX.findall(before)) + len(re.findall(r"[ąćęłńóśźżĄĆĘŁŃÓŚŹŻ]", before))
                pl_a = len(_PL_STOP_RX.findall(after)) + len(re.findall(r"[ąćęłńóśźżĄĆĘŁŃÓŚŹŻ]", after))
                if (pl_b >= 4 and en_a >= 5 and en_a > en_b * 1.5) or (en_b >= 5 and pl_a >= 4 and pl_a > pl_b * 1.5) or m_lang in ("en", "pl", "de", "es", "fr"):
                    if str(target or "").lower()[:2] == "en" and en_a >= en_b:
                        return after
                    if str(target or "").lower()[:2] == "pl" and pl_a >= pl_b:
                        return after
                    return before if len(before) >= len(after) * 0.85 else after

    paras = [p.strip() for p in re.split(r"\n{2,}", s) if p.strip()]
    if len(paras) >= 4:
        total_len = sum(len(p) for p in paras)
        acc = 0
        best_split = None
        for idx in range(1, len(paras)):
            acc += len(paras[idx - 1])
            frac = acc / max(total_len, 1)
            if 0.36 <= frac <= 0.64:
                left_txt = "\n\n".join(paras[:idx])
                right_txt = "\n\n".join(paras[idx:])
                pl_l = len(_PL_STOP_RX.findall(left_txt)) + len(re.findall(r"[ąćęłńóśźżĄĆĘŁŃÓŚŹŻ]", left_txt))
                en_l = len(_EN_STOP_RX.findall(left_txt))
                pl_r = len(_PL_STOP_RX.findall(right_txt)) + len(re.findall(r"[ąćęłńóśźżĄĆĘŁŃÓŚŹŻ]", right_txt))
                en_r = len(_EN_STOP_RX.findall(right_txt))
                lines_l = max(1, len(left_txt.splitlines()))
                lines_r = max(1, len(right_txt.splitlines()))
                line_ratio = lines_r / lines_l
                if 0.55 <= line_ratio <= 1.8:
                    is_pl_en = (pl_l >= 8 and en_r >= 8 and en_r > en_l * 2.0 and pl_l > pl_r * 2.0)
                    is_en_pl = (en_l >= 8 and pl_r >= 8 and pl_r > pl_l * 2.0 and en_l > en_r * 2.0)
                    if is_pl_en or is_en_pl:
                        score = abs(frac - 0.5)
                        if best_split is None or score < best_split[0]:
                            best_split = (score, left_txt, right_txt, is_pl_en)
        if best_split:
            _, left_txt, right_txt, is_pl_en = best_split
            if str(target or "").lower()[:2] == "en":
                return right_txt if is_pl_en else left_txt
            return left_txt
    return s


def _clean_description_for_display(text, target="es"):
    return _normalize_desc_newlines(_dedupe_bilingual_description(_normalize_desc_newlines(text), target=target))


def translate_text(text, target="es"):
    import hashlib
    tl = re.sub(r"[^a-zA-Z-]", "", str(target or "es")).lower()[:5] or "es"
    clean = _clean_description_for_display(text, target=tl)
    if not clean:
        return {"ok": True, "translated": "", "source_lang": "auto", "target": tl, "provider": "none", "cached": True}
    cache_key = f"v4:{tl}:{hashlib.sha1(clean.encode('utf-8')).hexdigest()}"
    with _TRANS_LOCK:
        _load_trans_cache_locked()
        if cache_key in _TRANS_CACHE:
            entry = dict(_TRANS_CACHE[cache_key])
            entry["cached"] = True
            return entry

    # Preserve every blank line, bullet prefix, capitalization and paragraph structure 1:1
    raw_lines = clean.split("\n")
    parsed = []  # (idx, prefix, orig_body, is_blank)
    for idx, ln in enumerate(raw_lines):
        stripped = ln.strip()
        if not stripped:
            parsed.append((idx, "", "", True))
        else:
            pref, body = _split_line_prefix(stripped)
            parsed.append((idx, pref, body, False))

    out_lines = [""] * len(raw_lines)
    detected = "auto"
    used_provider = "none"

    # Large batches (<= 1350 chars) minimize external HTTP calls & prevent 429/timeouts
    batches = []
    cur_batch = []
    cur_len = 0
    for item in parsed:
        idx, pref, body, is_blank = item
        if is_blank:
            if cur_batch:
                batches.append(cur_batch)
                cur_batch = []
                cur_len = 0
            out_lines[idx] = ""
            continue
        if not body or not any(c.isalpha() for c in body):
            if cur_batch:
                batches.append(cur_batch)
                cur_batch = []
                cur_len = 0
            out_lines[idx] = f"{pref}{body}"
            continue
        add_len = len(body) + (1 if cur_batch else 0)
        if cur_batch and cur_len + add_len > 1350:
            batches.append(cur_batch)
            cur_batch = [item]
            cur_len = len(body)
        else:
            cur_batch.append(item)
            cur_len += add_len
    if cur_batch:
        batches.append(cur_batch)

    # Merge consecutive small batches separated by blank lines into super-chunks (<= 1350 chars)
    # so a typical 1,500-char listing translates in 1-2 fast HTTP requests!
    def _group_batches(batch_list, max_chars=1350):
        grouped = []
        cur = []
        cur_sz = 0
        for b in batch_list:
            b_txt = "\n".join(it[2] for it in b)
            add_sz = len(b_txt) + (2 if cur else 0)
            if cur and cur_sz + add_sz > max_chars:
                grouped.append(cur)
                cur = [b]
                cur_sz = len(b_txt)
            else:
                cur.append(b)
                cur_sz += add_sz
        if cur:
            grouped.append(cur)
        return grouped

    cache_key = f"v4:{tl}:{hashlib.sha1(clean.encode('utf-8')).hexdigest()}"
    with _TRANS_LOCK:
        _load_trans_cache_locked()
        if cache_key in _TRANS_CACHE:
            entry = dict(_TRANS_CACHE[cache_key])
            entry["cached"] = True
            return entry

    def _safe_tr_fail():
        # NEVER put raw untranslated text into `translated`!
        return {
            "ok": False,
            "translated": "",
            "source_lang": detected,
            "target": tl,
            "provider": "fallback",
            "cached": False,
        }

    super_groups = _group_batches(batches, max_chars=1350)
    for sg in super_groups:
        # Join paragraph batches with sentinel blank lines "\n\n"
        para_texts = []
        for b in sg:
            para_texts.append("\n".join(it[2] for it in b))
        sg_text = "\n\n".join(para_texts)
        if len(sg_text) <= 1400:
            tr_sg, sl, prov = _translate_chunk_online(sg_text, tl)
            if not tr_sg:
                return _safe_tr_fail()
            if detected == "auto" and sl:
                detected = sl
            used_provider = prov
            tr_paras = re.split(r"\n\s*\n", tr_sg.replace("\r\n", "\n").strip())
            if len(tr_paras) == len(sg):
                for b, tr_p in zip(sg, tr_paras):
                    tr_lns = [ln.strip() for ln in tr_p.split("\n")]
                    if len(tr_lns) == len(b):
                        for (idx, pref, body, _), tr_ln in zip(b, tr_lns):
                            out_lines[idx] = f"{pref}{_restore_line_casing(body, tr_ln)}"
                    else:
                        # Cleanly preserve paragraph text on first line without firing 15 single-line HTTP calls!
                        joined_orig = " ".join(it[2] for it in b)
                        out_lines[b[0][0]] = f"{b[0][1]}{_restore_line_casing(joined_orig, tr_p.strip())}"
                        for it_rest in b[1:]:
                            out_lines[it_rest[0]] = None
                continue
            # Fallback: translate each paragraph in this super-group (still max 2-4 calls, NEVER per-line storm)
            if len(sg) == 1:
                b = sg[0]
                out_lines[b[0][0]] = f"{b[0][1]}{_restore_line_casing(b[0][2], tr_sg.strip())}"
                for it_rest in b[1:]:
                    out_lines[it_rest[0]] = None
                continue

        for b in sg:
            b_txt = "\n".join(it[2] for it in b)
            if len(b) == 1 and len(b[0][2]) > 1200:
                idx, pref, body, _ = b[0]
                sub_chunks = _chunk_text_sentences(body, max_len=1100)
                tr_parts = []
                for sc in sub_chunks:
                    tr_s, sl, prov = _translate_chunk_online(sc, tl)
                    if not tr_s:
                        return _safe_tr_fail()
                    tr_parts.append(tr_s)
                    if detected == "auto" and sl:
                        detected = sl
                    used_provider = prov
                out_lines[idx] = f"{pref}{_restore_line_casing(body, ' '.join(tr_parts).strip())}"
                continue
            tr_batch, sl, prov = _translate_chunk_online(b_txt, tl)
            if not tr_batch:
                return _safe_tr_fail()
            if detected == "auto" and sl:
                detected = sl
            used_provider = prov
            tr_lines = [ln.strip() for ln in tr_batch.replace("\r\n", "\n").split("\n")]
            if len(tr_lines) == len(b):
                for (idx, pref, body, _), tr_ln in zip(b, tr_lines):
                    out_lines[idx] = f"{pref}{_restore_line_casing(body, tr_ln)}"
            else:
                out_lines[b[0][0]] = f"{b[0][1]}{_restore_line_casing(b[0][2], tr_batch.strip())}"
                for it_rest in b[1:]:
                    out_lines[it_rest[0]] = None

    final_lines = [ln for ln in out_lines if ln is not None]
    result = {
        "ok": True,
        "translated": "\n".join(final_lines).strip(),
        "source_lang": detected,
        "target": tl,
        "provider": used_provider,
        "cached": False,
    }
    with _TRANS_LOCK:
        _load_trans_cache_locked()
        _TRANS_CACHE[cache_key] = result
        _save_trans_cache_locked()
    return result


def _otodom_rooms_query(min_rooms):
    if min_rooms >= 4:
        return "%5BFOUR%2CFIVE%2CSIX%2CSEVEN%2CEIGHT%2CNINE%2CTEN%5D"
    if min_rooms == 3:
        return "%5BTHREE%2CFOUR%2CFIVE%2CSIX%2CSEVEN%2CEIGHT%2CNINE%2CTEN%5D"
    if min_rooms == 2:
        return "%5BTWO%2CTHREE%2CFOUR%2CFIVE%5D"
    return "%5BONE%2CTWO%2CTHREE%2CFOUR%5D"


def _geo_cache_key(cid, street, district=""):
    st = _ascii_pl(re.sub(r"\b(?:ul\.?|al\.?|pl\.?|os\.?)\s*", "", str(street or ""), flags=re.I)).strip()
    if len(st) < 3:
        return ""
    dist = _ascii_pl(str(district or "")).strip()
    return f"{str(cid or 'warsaw').lower()}:{st}:{dist}"


def _match_warsaw_subdistrict(hay_text):
    h = _ascii_pl(str(hay_text or ""))
    if not h:
        return None
    for sk, coords in _WARSAW_SUBDIST_ITEMS:
        if len(sk) >= 4 and re.search(rf"\b{re.escape(sk)}\b", h):
            return sk, coords
    return None


def _resolve_pl_geo_with_radius(cid, district_name, street_name, seed_str, clat, clng, extra_text=""):
    if cid == "warsaw":
        sub = _match_warsaw_subdistrict(f"{district_name} {street_name} {extra_text}")
        if sub:
            _, (slat, slng) = sub
            la, lo = _jitter_coords(slat, slng, f"{seed_str}:{street_name}")
            return la, lo, 450
        d_norm = _ascii_pl(district_name).strip()
        if len(d_norm) >= 4:
            for dk, (dlat, dlng) in WARSAW_DISTRICT_COORDS.items():
                if dk in d_norm or d_norm in dk:
                    la, lo = _jitter_coords(dlat, dlng, f"{seed_str}:{street_name}")
                    return la, lo, 750
    la, lo = _jitter_coords(clat, clng, f"{cid}:{district_name}:{seed_str}")
    return la, lo, 900


def _resolve_pl_district_coords(cid, district_name, street_name, seed_str, clat, clng, extra_text=""):
    la, lo, _ = _resolve_pl_geo_with_radius(cid, district_name, street_name, seed_str, clat, clng, extra_text=extra_text)
    return la, lo


def _extract_otodom_search_items(html_txt, cid, cfg, city_match, clat, clng):
    """Extract listings directly from Otodom search page __NEXT_DATA__ (36+ items/page)."""
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html_txt, re.S)
    if not m:
        return []
    try:
        data = json.loads(m.group(1))
        items = (((data.get("props") or {}).get("pageProps") or {}).get("data") or {}).get("searchAds", {}).get("items") or []
    except Exception:
        return []
    out = []
    for it in items:
        if not isinstance(it, dict):
            continue
        slug = str(it.get("slug") or "").strip()
        if not slug:
            continue
        rm_raw = str(it.get("roomsNumber") or "").upper()
        rooms = OTODOM_ROOMS_MAP.get(rm_raw, int(parse_num(rm_raw) or 0))
        tp = it.get("totalPrice") or {}
        tp_curr = str(tp.get("currency") or "PLN").strip().upper() if isinstance(tp, dict) else "PLN"
        base = parse_num(tp.get("value") if isinstance(tp, dict) else tp)
        if base and tp_curr in ("EUR", "€"):
            base = int(round(base / EUR_RATE))
        elif base and tp_curr in ("USD", "$"):
            base = int(round(base * 4.0))
        rp = it.get("rentPrice") or {}
        rp_curr = str(rp.get("currency") or "PLN").strip().upper() if isinstance(rp, dict) else "PLN"
        rent = parse_num(rp.get("value") if isinstance(rp, dict) else rp) or 0
        if rent and rp_curr in ("EUR", "€"):
            rent = int(round(rent / EUR_RATE))
        elif rent and rp_curr in ("USD", "$"):
            rent = int(round(rent * 4.0))
        m2 = parse_num(it.get("areaInSquareMeters")) or 50
        imgs_raw = it.get("images") or []
        photos = []
        for im in imgs_raw:
            if isinstance(im, dict):
                pu = im.get("large") or im.get("medium") or im.get("url")
                if pu and str(pu).startswith("http"):
                    photos.append(str(pu))
            elif isinstance(im, str) and im.startswith("http"):
                photos.append(im)
        if not base or not photos:
            continue
        loc = it.get("location") or {}
        addr = loc.get("address") or {}
        street = str((addr.get("street") or {}).get("name") or "").strip()
        rg_locs = ((loc.get("reverseGeocoding") or {}).get("locations")) or []
        city_name = ""
        district = ""
        for rl in rg_locs:
            if not isinstance(rl, dict):
                continue
            lvl = str(rl.get("locationLevel") or "")
            if lvl == "city_or_village":
                city_name = str(rl.get("name") or "")
            elif lvl in ("district", "residential") and not district:
                district = str(rl.get("name") or "")
        if city_name and city_match not in _ascii_pl(city_name):
            continue
        lat, lng = _resolve_pl_district_coords(cid, district, street, str(it.get("id") or slug), clat, clng)
        seller_type = "private" if (it.get("agency") is None or it.get("isPrivateOwner")) else "agency"
        title = str(it.get("title") or "").strip()
        short_desc = re.sub(r"<[^>]+>", " ", str(it.get("shortDescription") or "")).strip()
        desc = short_desc or f"{title} — {district or cfg['label']} ({int(round(m2))} m², {rooms} hab.)."
        out.append({
            "source": "otodom",
            "seller_type": seller_type,
            "url": f"https://www.otodom.pl/pl/oferta/{slug}",
            "title": title,
            "district": district or cfg["label"],
            "street": street,
            "lat": lat,
            "lng": lng,
            "rooms": rooms,
            "area_m2": m2,
            "base_pln": base,
            "struct_czynsz": rent if rent > 0 else None,
            "photos": photos[:15],
            "description": desc,
            "attrs": "",
        })
    return out

PL_HEADERS = {
    "Accept-Language": "pl-PL,pl;q=0.9,en;q=0.8",
}


def _polite_pl_fetch_text(url, timeout=12):
    status, final_u, text = polite_fetch_text(url, timeout=timeout, headers=PL_HEADERS)
    if status != 200 or not text:
        raise RuntimeError(f"HTTP {status} for {url}")
    return status, final_u, text

POLISH_CITY_CFG = {
    "warsaw":  {"slug": "warszawa", "voiv": "mazowieckie",   "match": "warsz", "lat": 52.2297, "lng": 21.0122, "label": "Varsovia"},
    "krakow":  {"slug": "krakow",   "voiv": "malopolskie",   "match": "krak",  "lat": 50.0647, "lng": 19.9450, "label": "Cracovia"},
    "wroclaw": {"slug": "wroclaw",  "voiv": "dolnoslaskie",  "match": "wroc",  "lat": 51.1079, "lng": 17.0385, "label": "Breslavia"},
    "gdansk":  {"slug": "gdansk",   "voiv": "pomorskie",     "match": "gdan",  "lat": 54.3520, "lng": 18.6466, "label": "Gdansk"},
    "poznan":  {"slug": "poznan",   "voiv": "wielkopolskie", "match": "pozn",  "lat": 52.4064, "lng": 16.9252, "label": "Poznań"},
    "lodz":    {"slug": "lodz",     "voiv": "lodzkie",       "match": "lodz",  "lat": 51.7592, "lng": 19.4560, "label": "Łódź"},
}

WARSAW_METRO_STATIONS = [
    ("Kabaty", "M1", 52.1319, 21.0655), ("Natolin", "M1", 52.1404, 21.0575),
    ("Imielin", "M1", 52.1497, 21.0457), ("Stokłosy", "M1", 52.1563, 21.0345),
    ("Ursynów", "M1", 52.1642, 21.0270), ("Służew", "M1", 52.1726, 21.0265),
    ("Wilanowska", "M1", 52.1817, 21.0227), ("Wierzbno", "M1", 52.1904, 21.0167),
    ("Racławicka", "M1", 52.1984, 21.0129), ("Pole Mokotowskie", "M1", 52.2089, 21.0079),
    ("Politechnika", "M1", 52.2175, 21.0148), ("Centrum", "M1", 52.2307, 21.0108),
    ("Świętokrzyska", "M1", 52.2355, 21.0085), ("Ratusz Arsenał", "M1", 52.2447, 21.0014),
    ("Dworzec Gdański", "M1", 52.2535, 20.9990), ("Plac Wilsona", "M1", 52.2688, 20.9854),
    ("Marymont", "M1", 52.2768, 20.9721), ("Słodowiec", "M1", 52.2804, 20.9617),
    ("Stare Bielany", "M1", 52.2815, 20.9495), ("Wawrzyszew", "M1", 52.2862, 20.9393),
    ("Młociny", "M1", 52.2913, 20.9293),
    ("Bemowo", "M2", 52.2398, 20.9136), ("Ulrychów", "M2", 52.2387, 20.9334),
    ("Księcia Janusza", "M2", 52.2367, 20.9502), ("Młynów", "M2", 52.2345, 20.9628),
    ("Płocka", "M2", 52.2319, 20.9735), ("Rondo Daszyńskiego", "M2", 52.2301, 20.9840),
    ("Rondo ONZ", "M2", 52.2330, 20.9985), ("Nowy Świat-Uniwersytet", "M2", 52.2371, 21.0169),
    ("Centrum Nauki Kopernik", "M2", 52.2403, 21.0315), ("Stadion Narodowy", "M2", 52.2465, 21.0442),
    ("Dworzec Wileński", "M2", 52.2546, 21.0537), ("Szwedzka", "M2", 52.2618, 21.0631),
    ("Targówek Mieszkaniowy", "M2", 52.2690, 21.0748), ("Trocka", "M2", 52.2775, 21.0870),
    ("Zacisze", "M2", 52.2852, 21.1011), ("Bródno", "M2", 52.2903, 21.1165)
]

def _ascii_pl(s):
    return (s or "").lower().translate(str.maketrans("ąćęłńóśźż", "acelnoszz"))

def translate_pl_title_es(title):
    s = str(title or "").strip()
    replacements = [
        (r"\bdo wynaj[eę]cia\b", "En alquiler"),
        (r"\boddzielne pokoje\b", "habitaciones independientes"),
        (r"\bniezale[zż]ne pokoje\b", "habitaciones independientes"),
        (r"\bmieszkanie\b", "Piso"),
        (r"\bblisko metra\b", "cerca del metro"),
        (r"\bblisko metro\b", "cerca del metro"),
        (r"\bod zaraz\b", "disponible ya"),
        (r"\bbezpo[sś]rednio\b", "Particular"),
        (r"\bbez prowizji\b", "sin comisión"),
        (r"\bgarderob[aąę]\b", "vestidor"),
        (r"\bbalkonem\b", "con balcón"),
        (r"\bbalkon\b", "balcón"),
        (r"\bgara[zż]em\b", "con garaje"),
        (r"\bgara[zż]\b", "garaje"),
        (r"\bparkingiem\b", "con garaje"),
        (r"\bparking\b", "garaje"),
        (r"\btarasem\b", "con terraza"),
        (r"\btaras\b", "terraza"),
        (r"\bwind[aąę]\b", "ascensor"),
        (r"\bklimatyzacj[aąę]\b", "aire acondicionado"),
        (r"\bklimatyzowane\b", "con aire acondicionado"),
        (r"\bzmywark[aąę]\b", "lavavajillas"),
        (r"\bpralk[aąę]\b", "lavadora"),
        (r"\bpokoje\b", "hab."),
        (r"\bpok\.", "hab."),
        (r"\b(\d+)P\b", r"\1 hab."),
        (r"\s*\|\s*", " · "),
    ]
    for pat, rep in replacements:
        s = re.sub(pat, rep, s, flags=re.IGNORECASE)
    return re.sub(r"\s{2,}", " ", s).strip(" ·,-|")

def nearest_metro_warsaw(lat, lng):
    best = ("Centrum", "M1", 15)
    best_d = 9e9
    for st, ln, slat, slng in WARSAW_METRO_STATIONS:
        d_m = math.hypot((lat - slat) * 111320.0, (lng - slng) * 68400.0)
        if d_m < best_d:
            best_d = d_m
            walk_min = max(2, int(round((d_m * 1.28) / 78.0)))
            best = (st, ln, walk_min)
    return best

def parse_otodom_city(url, city_match):
    _, _, t = _polite_pl_fetch_text(url)
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', t, re.S)
    if not m:
        return None
    data = json.loads(m.group(1))
    ad = data.get("props", {}).get("pageProps", {}).get("ad")
    if not ad or (ad.get("status") and ad.get("status") != "active"):
        return None
    chars = {c.get("key"): c.get("value") for c in ad.get("characteristics", [])}
    title = ad.get("title", "")
    desc = re.sub(r"<[^>]+>", "\n", ad.get("description", ""))
    rooms = parse_num(chars.get("rooms_num"))
    m2 = parse_num(chars.get("m"))
    base = parse_num(chars.get("price"))
    rent = parse_num(chars.get("rent"))
    loc = ad.get("location", {}) or {}
    coords = loc.get("coordinates", {}) or {}
    lat, lng = coords.get("latitude"), coords.get("longitude")
    addr = loc.get("address", {}) or {}
    district = (addr.get("district") or {}).get("name", "")
    subdistrict = (addr.get("subdistrict") or {}).get("name", "")
    street = (addr.get("street") or {}).get("name", "")
    city = (addr.get("city") or {}).get("name", "")
    if city and city_match not in _ascii_pl(city):
        return None
    photos = [p.get("large") or p.get("medium") for p in ad.get("images", []) if (p.get("large") or p.get("medium"))]
    seller_type = "agency" if (ad.get("advertiserType") or "").lower() == "agency" else "private"
    attrs_txt = " ".join(str(x) for x in [ad.get("features", []), ad.get("featuresByCategory", [])])
    return {
        "source": "otodom", "seller_type": seller_type, "url": url, "title": title,
        "district": district or subdistrict, "street": street, "lat": lat, "lng": lng,
        "rooms": rooms, "area_m2": m2, "base_pln": base, "struct_czynsz": rent,
        "photos": photos[:15], "description": desc, "attrs": attrs_txt
    }

def parse_olx_city(url, city_match):
    _, final_u, t = _polite_pl_fetch_text(url)
    if "otodom.pl" in final_u:
        return parse_otodom_city(final_u.split("?")[0], city_match)
    m = re.search(r'window\.__PRERENDERED_STATE__\s*=\s*"((?:\\.|[^"\\])*)"', t)
    if not m:
        return None
    raw = json.loads('"' + m.group(1) + '"')
    st_data = json.loads(raw)
    ad = (st_data.get("ad") or {}).get("ad") or {}
    if not ad or not ad.get("isActive", True):
        return None
    if "otodom.pl" in (ad.get("externalUrl") or ""):
        return None
    params = {p.get("key"): p for p in ad.get("params", [])}
    def pv(k):
        p = params.get(k) or {}
        return p.get("normalizedValue") or p.get("value")
    rooms_raw = pv("rooms")
    rm = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}.get(str(rooms_raw).lower(), parse_num(rooms_raw))
    m2 = parse_num(pv("m"))
    rent = parse_num(pv("rent"))
    pr = ad.get("price") or {}
    base = parse_num(pr.get("regularPrice", {}).get("value") if isinstance(pr, dict) else pr)
    loc = ad.get("location") or {}
    if loc.get("cityName") and city_match not in _ascii_pl(loc["cityName"]):
        return None
    mp = ad.get("map") or {}
    lat, lng = mp.get("lat"), mp.get("lon")
    photos = []
    for ph in ad.get("photos", []):
        if isinstance(ph, str):
            photos.append(ph.split(";")[0])
        elif isinstance(ph, dict) and ph.get("link"):
            photos.append(ph["link"].replace("{width}", "1200").replace("{height}", "900"))
    desc = re.sub(r"<[^>]+>", "\n", ad.get("description", ""))
    attrs_txt = " ".join(f"{p.get('name','')}: {p.get('value','')}" for p in ad.get("params", []))
    return {
        "source": "olx", "seller_type": "private" if not ad.get("isBusiness") else "agency",
        "url": url, "title": ad.get("title", ""), "district": loc.get("districtName", ""),
        "street": "", "lat": lat, "lng": lng, "rooms": rm, "area_m2": m2,
        "base_pln": base, "struct_czynsz": rent, "photos": photos[:15],
        "description": desc, "attrs": attrs_txt
    }

def parse_morizon_or_gratka_city(url, src, city_match):
    _, _, t = _polite_pl_fetch_text(url)
    m = re.search(r'<script[^>]*id="__NUXT_DATA__"[^>]*>(.*?)</script>', t, re.S)
    if not m:
        return None
    arr = json.loads(m.group(1))
    prop_obj = None
    for el in arr[:30]:
        if isinstance(el, dict) and "description" in el and ("photos" in el or "numberOfRoomsCount" in el):
            prop_obj = el
            break
    if not prop_obj:
        return None
    res = {k: resolve_nuxt(arr, v, 0) for k, v in prop_obj.items() if k in (
        "title", "description", "price", "location", "numberOfRoomsCount", "numberOfRooms",
        "area", "floorFormatted", "photos", "equipments", "detailedInformation", "contact", "utilities"
    )}
    loc = res.get("location") or {}
    loc_list = " ".join(str(x) for x in (loc.get("location") or []))
    if loc_list and city_match not in _ascii_pl(loc_list):
        return None
    center = (loc.get("map") or {}).get("center") or {}
    lat, lng = center.get("latitude"), center.get("longitude")
    price_obj = res.get("price") or {}
    base = parse_num(price_obj.get("amount") if isinstance(price_obj, dict) else price_obj)
    rooms = parse_num(res.get("numberOfRoomsCount") or res.get("numberOfRooms"))
    area_obj = res.get("area") or {}
    m2 = parse_num(area_obj.get("total") if isinstance(area_obj, dict) else area_obj)
    photos = []
    for ph in (res.get("photos") or []):
        if isinstance(ph, dict):
            pid = ph.get("id") or ""
            dec = decode_morizon_photo_id(pid)
            if dec:
                photos.append(dec)
            elif ph.get("url"):
                photos.append(ph["url"])
    desc = re.sub(r"<[^>]+>", "\n", str(res.get("description") or ""))
    attrs = json.dumps([res.get("equipments"), res.get("detailedInformation"), res.get("utilities")], ensure_ascii=False)
    contact = res.get("contact") or {}
    seller_type = "agency" if contact.get("agency") or contact.get("companyName") else "private"
    return {
        "source": src, "seller_type": seller_type, "url": url,
        "title": str(res.get("title") or ""), "district": loc_list,
        "street": str(loc.get("street") or ""), "lat": lat, "lng": lng,
        "rooms": rooms, "area_m2": m2, "base_pln": base, "struct_czynsz": None,
        "photos": photos[:15], "description": desc, "attrs": attrs
    }

CACHE = {}
CACHE_TTL_SEC = EU_CACHE_TTL_SEC
SWR_STALE_TTL_SEC = 21600  # 6 hours stale-while-revalidate window

def load_base_warsaw_flats():
    path = os.path.join(APP_DIR, "data", "warsaw_flats.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _normalize_url_key(u):
    return str(u or "").split("?")[0].split("#")[0].rstrip("/").lower()


def _extract_olx_search_items(html_txt, city_match):
    """Extract OLX listings directly from search page __PRERENDERED_STATE__ (50+ ads/page in 1 HTTP call)."""
    m = re.search(r'window\.__PRERENDERED_STATE__\s*=\s*"((?:\\.|[^"\\])*)"', html_txt)
    if not m:
        return []
    try:
        raw = json.loads('"' + m.group(1) + '"')
        sd = json.loads(raw)
        ads = (((sd.get("listing") or {}).get("listing") or {}).get("ads")) or []
    except Exception:
        return []
    out = []
    for ad in ads:
        if not isinstance(ad, dict) or not ad.get("isActive", True):
            continue
        ext_u = str(ad.get("externalUrl") or "")
        if "otodom.pl" in ext_u:
            continue
        ad_url = str(ad.get("url") or "").split("?")[0]
        if not ad_url or "olx.pl" not in ad_url:
            continue
        loc = ad.get("location") or {}
        cname = str(loc.get("cityName") or "")
        if cname and city_match not in _ascii_pl(cname):
            continue
        params = {p.get("key"): p for p in (ad.get("params") or []) if isinstance(p, dict)}
        def _pv(k):
            p = params.get(k) or {}
            return p.get("normalizedValue") or p.get("value")
        rooms_raw = _pv("rooms")
        rm = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}.get(str(rooms_raw).lower(), parse_num(rooms_raw))
        m2 = parse_num(_pv("m"))
        rent = parse_num(_pv("rent"))
        pr = ad.get("price") or {}
        reg_pr = pr.get("regularPrice") if isinstance(pr, dict) else {}
        pr_curr = str((reg_pr or {}).get("currencyCode") or (pr.get("currencyCode") if isinstance(pr, dict) else "") or "PLN").strip().upper()
        base = parse_num((reg_pr or {}).get("value") if isinstance(pr, dict) else pr)
        if base and pr_curr in ("EUR", "€"):
            base = int(round(base / EUR_RATE))
        elif base and pr_curr in ("USD", "$"):
            base = int(round(base * 4.0))
        mp = ad.get("map") or {}
        lat, lng = mp.get("lat"), mp.get("lon")
        photos = []
        for ph in (ad.get("photos") or []):
            if isinstance(ph, str):
                photos.append(ph.split(";")[0])
            elif isinstance(ph, dict) and ph.get("link"):
                photos.append(ph["link"].replace("{width}", "1200").replace("{height}", "900"))
        if not photos:
            for ps in (ad.get("photosSet") or []):
                if isinstance(ps, str) and ps.startswith("http"):
                    photos.append(ps.split(";")[0])
        if not base or not photos:
            continue
        desc = re.sub(r"<[^>]+>", "\n", str(ad.get("description") or ""))
        attrs_txt = " ".join(f"{p.get('name','')}: {p.get('value','')}" for p in (ad.get("params") or []) if isinstance(p, dict))
        out.append({
            "source": "olx",
            "seller_type": "private" if not ad.get("isBusiness") else "agency",
            "url": ad_url,
            "title": str(ad.get("title") or ""),
            "district": str(loc.get("districtName") or ""),
            "street": "",
            "lat": lat,
            "lng": lng,
            "rooms": rm,
            "area_m2": m2,
            "base_pln": base,
            "struct_czynsz": rent if (rent and rent > 0) else None,
            "photos": photos[:15],
            "description": desc,
            "attrs": attrs_txt,
        })
    return out


def _extract_adresowo_search_items(html_txt, cid, cfg, clat, clng):
    """Extract direct-owner rental flats directly from Adresowo search cards (0% agency fee!)."""
    cards = re.split(r'data-id="', html_txt or "")[1:]
    out = []
    seen = set()
    for c in cards:
        ad_id = c.split('"', 1)[0].strip()
        href_m = re.search(r'href="(/o/[^"]+)"', c)
        if not href_m:
            continue
        full_url = f"https://adresowo.pl{href_m.group(1).split('?')[0]}"
        if full_url in seen:
            continue
        img_m = re.search(r'<img[^>]+src="(https://[^"]*adresow[^"]+\.(?:webp|jpg|jpeg))"', c, re.I)
        if not img_m:
            continue
        img_u = img_m.group(1).replace("/cover-", "/cover@2x-")
        pr_m = re.search(r'font-bold">\s*([^<]+?)\s*</span>\s*<span[^>]*>\s*zł', c, re.I)
        base = parse_num(_strip_html(pr_m.group(1))) if pr_m else None
        if not base or base < 1200:
            continue
        ar_m = re.search(r'font-bold">\s*(\d+(?:[.,]\d+)?)\s*</span>\s*<span[^>]*>\s*m²', c, re.I)
        rm_m = re.search(r'font-bold">\s*(\d+)\s*</span>\s*<span[^>]*>\s*pok\.', c, re.I)
        m2 = parse_num(ar_m.group(1)) if ar_m else 0
        rooms = int(rm_m.group(1)) if rm_m else 0
        if rooms <= 0:
            alt_rm = re.search(r'(\d+)[-\s]?pokojow', c[:1800], re.I)
            rooms = int(alt_rm.group(1)) if alt_rm else 1
        loc_spans = re.findall(r'line-clamp-1[^>]*>([^<]+)</span>', c)
        district_raw = _strip_html(loc_spans[0]) if loc_spans else cfg["label"]
        street = _strip_html(loc_spans[1]) if len(loc_spans) > 1 else ""
        district = re.sub(r"^Warszawa\s*", "", district_raw, flags=re.I).strip() or cfg["label"]
        alt_m = re.search(r'alt="([^"]+)"', c)
        title = _strip_html(alt_m.group(1)) if alt_m else f"{rooms} pok. · {district}"
        if street and street not in title:
            title = f"{title}, {street}"
        lat, lng = _resolve_pl_district_coords(cid, district, street, ad_id or full_url, clat, clng, extra_text=title)
        seen.add(full_url)
        out.append({
            "source": "adresowo",
            "seller_type": "private",
            "url": full_url,
            "title": title,
            "district": district,
            "street": street,
            "lat": lat,
            "lng": lng,
            "rooms": rooms,
            "area_m2": m2,
            "base_pln": base,
            "struct_czynsz": None,
            "photos": [img_u],
            "description": f"{title} ({int(round(m2 or 0))} m², {rooms} pok.) — Oferta directa de propietario en Adresowo (sin comisión de agencia).",
            "attrs": "bez prowizji bezpośrednio od właściciela",
        })
    return out


def _extract_gratka_search_items(html_txt, cid, cfg, city_match, clat, clng):
    """Extract rental listings directly from Gratka search JSON-LD @graph (37+ items/page)."""
    out = []
    seen = set()
    for ld_raw in re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', html_txt or "", re.S):
        if "RealEstateListing" not in ld_raw:
            continue
        try:
            ld = json.loads(ld_raw)
        except Exception:
            continue
        nodes = ld.get("@graph") if isinstance(ld, dict) else (ld if isinstance(ld, list) else [])
        for node in (nodes or []):
            if not isinstance(node, dict) or "RealEstateListing" not in str(node.get("additionalType") or ""):
                continue
            full_url = str(node.get("url") or "").split("?")[0].strip()
            if not full_url or full_url in seen:
                continue
            offers = node.get("offers") or {}
            if not isinstance(offers, dict):
                continue
            off_curr = str(offers.get("priceCurrency") or "PLN").strip().upper()
            base = parse_num(offers.get("price"))
            if base and off_curr in ("EUR", "€"):
                base = int(round(base / EUR_RATE))
            elif base and off_curr in ("USD", "$"):
                base = int(round(base * 4.0))
            if not base or base < 1200:
                continue
            item_off = offers.get("itemOffered") or {}
            rooms = int(parse_num(item_off.get("numberOfRooms")) or 0)
            fs = item_off.get("floorSize") or {}
            m2 = parse_num(fs.get("value") if isinstance(fs, dict) else fs) or 0
            addr = item_off.get("address") or {}
            locality = str(addr.get("addressLocality") or "")
            if locality and city_match not in _ascii_pl(locality):
                continue
            street = str(addr.get("streetAddress") or "").strip()
            img_obj = node.get("image") or {}
            img_u = str((img_obj.get("url") or img_obj.get("contentUrl")) if isinstance(img_obj, dict) else img_obj).strip()
            if not img_u.startswith("http"):
                continue
            title = _strip_html(str(node.get("name") or "")).strip()
            desc = _strip_html(str(node.get("description") or title)).strip()
            hay_d = _ascii_pl(f"{title} {desc[:200]}")
            district = cfg["label"]
            if cid == "warsaw":
                for dk in WARSAW_DISTRICT_COORDS:
                    if dk in hay_d:
                        district = dk.title().replace("Srodmiescie", "Śródmieście").replace("Mokotow", "Mokotów").replace("Zoliborz", "Żoliborz").replace("Targowek", "Targówek").replace("Ursynow", "Ursynów").replace("Wilanow", "Wilanów").replace("Wlochy", "Włochy").replace("Bialoleka", "Białołęka").replace("Rembertow", "Rembertów").replace("Wesola", "Wesoła").replace("Polnoc", "Północ").replace("Poludnie", "Południe")
                        break
            if rooms <= 0:
                rm_m = re.search(r"(\d+)\s*pok", hay_d)
                rooms = int(rm_m.group(1)) if rm_m else 1
            low_d = desc.lower()
            is_priv = any(w in low_d for w in ("bezpośrednio", "bez prowizji", "właściciel", "0% prowizji"))
            lat, lng = _resolve_pl_district_coords(cid, district, street, full_url, clat, clng)
            seen.add(full_url)
            out.append({
                "source": "gratka",
                "seller_type": "private" if is_priv else "agency",
                "url": full_url,
                "title": title,
                "district": district,
                "street": street,
                "lat": lat,
                "lng": lng,
                "rooms": rooms,
                "area_m2": m2,
                "base_pln": base,
                "struct_czynsz": None,
                "photos": [img_u],
                "description": desc,
                "attrs": "",
            })
    return out


def _build_provider_counts(flats, seed_keys=None):
    counts = {k: 0 for k in (seed_keys or [])}
    for f in flats:
        pk = f.get("platform_key", "")
        if pk:
            counts[pk] = counts.get(pk, 0) + 1
    return counts


def _spawn_swr_refresh(pool_key, fn):
    with _INFLIGHT_LOCK:
        if pool_key in _INFLIGHT_POOLS:
            return
        _INFLIGHT_POOLS.add(pool_key)

    def _runner():
        try:
            fn()
        except Exception:
            pass
        finally:
            with _INFLIGHT_LOCK:
                _INFLIGHT_POOLS.discard(pool_key)

    t = threading.Thread(target=_runner, name=f"swr-{pool_key}", daemon=True)
    t.start()


def _extract_house_num(addr_text):
    """Extract normalized building/house number from an address (ignoring floor/room cues)."""
    s = _ascii_pl(str(addr_text or "")).lower()
    s = re.split(r"[,;/]", s)[0] if s else ""
    s = re.sub(r"\b\d+\s*(?:p\.?|pietro|piso|floor|fl|zi|pok\.?)\b", " ", s)
    s = re.sub(r"\b(?:ul|ulica|al|aleja|aleje|os|osiedle|pl|plac|str|strasse|rue|av|avenue|calle|via|street|road|rd|st)\b\.?", " ", s)
    m = re.search(r"\b(\d{1,4}\s*[a-z]?)\b", s)
    if not m:
        return ""
    return re.sub(r"\s+", "", m.group(1))


def _dedupe_norm_street(addr_text):
    s = _ascii_pl(str(addr_text or "")).lower()
    s = re.split(r"[,;/]", s)[0] if s else ""
    s = re.sub(r"\b(ul|ulica|al|aleja|aleje|os|osiedle|pl|plac|str|strasse|rue|av|avenue|calle|via|street|road|rd|st)\b\.?", " ", s)
    s = re.sub(r"\b\d+[a-z]?\b", " ", s)
    s = re.sub(r"[^a-z]+", " ", s).strip()
    return s if len(s) >= 4 else ""


def _dedupe_title_tokens(title):
    s = _ascii_pl(str(title or "")).lower()
    stop = {"mieszkanie", "wynajem", "wynajme", "piso", "alquiler", "apartamento", "pokoje", "pokojowe", "warszawa", "berlin", "madrid", "hab", "rooms", "room", "flat", "apartment", "bez", "prowizji", "przy", "metrze", "near", "with", "dla"}
    return {w for w in re.findall(r"[a-z]{3,}", s) if w not in stop}


def _dedupe_geo_dist_m(lat1, lng1, lat2, lng2):
    dy = (lat2 - lat1) * 111320.0
    dx = (lng2 - lng1) * 111320.0 * max(0.2, math.cos(math.radians((lat1 + lat2) * 0.5)))
    return math.hypot(dx, dy)


def _enrich_flat_bedrooms(f, default_cc="PL", extra_desc="", detail_env=None, geo_cache_map=None):
    cid = str(f.get("city_id") or "warsaw").lower()
    cc = str((EUROPE_CITY_SLUGS.get(cid) or {}).get("cc") or default_cc).upper()
    base_desc = str(f.get("description") or "").strip()
    env = detail_env if isinstance(detail_env, dict) else {}
    ext_desc = str(extra_desc or env.get("desc") or "").strip()
    best_desc = ext_desc if len(ext_desc) > len(base_desc) else base_desc
    title_txt = f.get("raw_title") or f.get("name") or ""
    info = extract_real_bedrooms(
        title_txt,
        best_desc,
        rooms=int(f.get("rooms") or 1),
        cc=cc,
        has_salon=bool(f.get("has_salon")),
    )
    out = dict(f)
    out["slug_id"] = out.get("slug_id") or compute_listing_slug(out.get("url"))
    out["rooms"] = info["rooms"]
    out["bedrooms"] = info["bedrooms"]
    out["bedrooms_verified"] = info["bedrooms_verified"]
    out["has_salon"] = info["has_salon"]
    out["room_layout_label"] = info["room_layout_label"]
    if best_desc and len(best_desc) > len(base_desc):
        out["description"] = best_desc

    rent_val = int(round(float(out.get("rent_pln") or 0)))
    if rent_val > 0:
        fin = extract_financial_details(
            title_txt,
            best_desc,
            base_pln=rent_val,
            existing_bills_pln=int(round(float(out.get("bills_pln") or 0))),
            existing_deposit_pln=int(round(float(out.get("deposit_pln") or 0))),
            existing_agency_fee_pln=int(round(float(out.get("agency_fee_pln") or 0))),
            existing_fee_label=str(out.get("fee_label") or ""),
            platform_key=str(out.get("platform_key") or out.get("platform") or ""),
            no_commission=bool(out.get("no_commission")),
            struct_bills_pln=env.get("struct_bills_pln"),
            struct_deposit_pln=env.get("struct_deposit_pln"),
            advertiser_type=str(env.get("advertiser_type") or ""),
        )
        out.update(fin)
        area_v = max(1, int(round(float(out.get("area_m2") or 40))))
        out["price_per_m2_pln"] = round(float(fin["total_pln"]) / area_v, 1)
    furn = extract_furnishing_details(
        title_txt,
        best_desc,
        platform_key=str(out.get("platform_key") or out.get("platform") or ""),
    )
    out.update(furn)

    # Apply true portal coordinates/radius from detail_cache, cached street geocode, or Warsaw sub-district snap
    cur_lat = float(out.get("lat") or 0)
    cur_lng = float(out.get("lng") or 0)
    geo_updated = False
    if env.get("geo_lat") is not None and env.get("geo_lng") is not None:
        glat = float(env["geo_lat"])
        glng = float(env["geo_lng"])
        grad = max(0, int(round(float(env.get("geo_radius_m") or 0))))
        if abs(glat) > 1 and abs(glng) > 1:
            out["lat"] = round(glat, 6)
            out["lng"] = round(glng, 6)
            out["location_radius_m"] = grad
            out["location_exact"] = bool(grad < 60)
            cur_lat, cur_lng = glat, glng
            geo_updated = True
    elif not bool(out.get("location_exact")) and cid == "warsaw":
        addr_s = str(out.get("address") or "")
        st_part = addr_s.split(",")[0].strip() if "," in addr_s else ""
        dist_part = str(out.get("district") or "")
        gc = geo_cache_map.get(_geo_cache_key(cid, st_part, dist_part)) if (geo_cache_map and st_part) else None
        if gc:
            glat, glng, grad = gc
            out["lat"] = round(float(glat), 6)
            out["lng"] = round(float(glng), 6)
            out["location_radius_m"] = int(grad or 0)
            out["location_exact"] = bool(int(grad or 0) < 60)
            cur_lat, cur_lng = float(glat), float(glng)
            geo_updated = True
        else:
            sub = _match_warsaw_subdistrict(f"{title_txt} {addr_s} {dist_part} {best_desc[:350]}")
            if sub:
                _, (slat, slng) = sub
                if _dedupe_geo_dist_m(cur_lat, cur_lng, slat, slng) > 900.0:
                    sla, slo = _jitter_coords(slat, slng, str(out.get("url") or out.get("slug_id") or title_txt))
                    out["lat"] = round(float(sla), 6)
                    out["lng"] = round(float(slo), 6)
                    out["location_radius_m"] = 450
                    out["location_exact"] = False
                    cur_lat, cur_lng = float(sla), float(slo)
                    geo_updated = True
            if not out.get("location_radius_m") and not re.search(r"\b\d{1,4}[a-z]?\b", st_part):
                plat_l = str(out.get("platform_key") or "").lower()
                if any(p in plat_l for p in ("adresowo", "otodom", "gratka", "morizon")):
                    out["location_radius_m"] = 350
                    out["location_exact"] = False

    if geo_updated and cid == "warsaw" and abs(cur_lat) > 1 and abs(cur_lng) > 1:
        st_name, st_line, walk_min = nearest_metro_warsaw(cur_lat, cur_lng)
        out["metro_station"] = st_name
        out["metro_line"] = st_line
        out["metro_walk_min"] = walk_min
    return out


def _enrich_flats_bedrooms_batch(flats, default_cc="PL"):
    if not flats:
        return []
    env_map = {}
    geo_cache_map = {}
    try:
        urls = [str(f.get("url") or "") for f in flats]
        env_map = get_cached_detail_envelopes_batch(urls, ttl=86400 * 30)
    except Exception:
        env_map = {}
    try:
        gkeys = []
        for f in flats:
            if not bool(f.get("location_exact")):
                addr_s = str(f.get("address") or "")
                st_part = addr_s.split(",")[0].strip() if "," in addr_s else ""
                gk = _geo_cache_key(f.get("city_id") or "warsaw", st_part, f.get("district") or "")
                if gk:
                    gkeys.append(gk)
        if gkeys:
            geo_cache_map = get_geocode_cache_batch(gkeys)
    except Exception:
        geo_cache_map = {}
    out = []
    for f in flats:
        uk = _normalize_url_key(f.get("url") or "")
        env = env_map.get(uk) if uk else None
        if not env and hasattr(_cache_db_mod, "_normalize_url_key"):
            env = env_map.get(_cache_db_mod._normalize_url_key(f.get("url") or ""))
        out.append(_enrich_flat_bedrooms(f, default_cc=default_cc, detail_env=env, geo_cache_map=geo_cache_map))
    return out


def _dedupe_cross_portal_flats(flats):
    """Strictly cluster identical listings across portals, keeping cheapest / 0%-commission."""
    n = len(flats or [])
    if n < 2:
        return list(flats or []), 0

    meta = []
    for f in flats:
        cid = str(f.get("city_id") or "").lower()
        pt = str(f.get("property_type") or "entire").lower()
        rm = int(f.get("rooms") or 0)
        area = float(f.get("area_m2") or 0)
        tot = float(f.get("total_pln") or 0)
        rent = float(f.get("rent_pln") or tot)
        lat = float(f.get("lat") or 0)
        lng = float(f.get("lng") or 0)
        street = _dedupe_norm_street(f.get("address") or "")
        hnum = _extract_house_num(f.get("address") or "") or _extract_house_num(f.get("name") or "")
        dist = _ascii_pl(str(f.get("district") or "")).lower().strip()
        toks = _dedupe_title_tokens(f"{f.get('raw_title') or ''} {f.get('name') or ''}")
        pk = str(f.get("platform_key") or "").strip().lower()
        fee = float(f.get("agency_fee_pln") or 0)
        eff = tot + fee / 4.0
        meta.append((cid, pt, rm, area, tot, rent, lat, lng, street, hnum, dist, toks, pk, eff))

    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    buckets = {}
    for i, m in enumerate(meta):
        key = (m[0], m[1], m[2])
        buckets.setdefault(key, []).append(i)

    for idxs in buckets.values():
        m_len = len(idxs)
        if m_len < 2:
            continue
        idxs.sort(key=lambda idx: meta[idx][3])
        for ii in range(m_len):
            i = idxs[ii]
            mi = meta[i]
            if mi[3] <= 0 or mi[6] == 0:
                continue
            for jj in range(ii + 1, m_len):
                j = idxs[jj]
                mj = meta[j]
                if mj[3] - mi[3] > 1.0:
                    break
                if mj[3] <= 0 or mj[6] == 0:
                    continue
                same_portal = (mi[12] and mi[12] == mj[12])
                if same_portal:
                    continue
                d_m = _dedupe_geo_dist_m(mi[6], mi[7], mj[6], mj[7])
                if d_m > 150.0:
                    continue
                max_rent = max(mi[5], mj[5], 1.0)
                max_tot = max(mi[4], mj[4], 1.0)
                rent_diff = abs(mi[5] - mj[5]) / max_rent
                tot_diff = abs(mi[4] - mj[4]) / max_tot
                if tot_diff > 0.12 or rent_diff > 0.12:
                    continue
                hnum_i, hnum_j = mi[9], mj[9]
                if hnum_i and hnum_j and hnum_i != hnum_j:
                    continue
                hnum_exact_match = bool(hnum_i and hnum_j and hnum_i == hnum_j)
                street_match = bool(mi[8] and mj[8] and mi[8] == mj[8])
                dist_match = bool(mi[10] and mj[10] and (mi[10] in mj[10] or mj[10] in mi[10]))
                union_toks = len(mi[11] | mj[11])
                jacc = (len(mi[11] & mj[11]) / union_toks) if union_toks else 0.0

                if street_match and d_m <= 150.0 and tot_diff <= 0.10 and (hnum_exact_match or jacc >= 0.35 or tot_diff <= 0.05):
                    union(i, j)
                elif d_m <= 60.0 and dist_match and tot_diff <= 0.08 and (jacc >= 0.45 or (abs(mi[3] - mj[3]) <= 0.5 and tot_diff <= 0.04)):
                    union(i, j)

    groups = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)

    out = []
    collapsed = 0
    for members in groups.values():
        if len(members) == 1:
            fc = dict(flats[members[0]])
            fc.setdefault("also_on", [])
            out.append(fc)
            continue
        members.sort(key=lambda idx: (
            meta[idx][13],
            0 if flats[idx].get("no_commission") else 1,
            -len(flats[idx].get("gallery") or []),
            idx,
        ))
        win_idx = members[0]
        winner = dict(flats[win_idx])
        win_tot = int(winner.get("total_pln") or 0)
        alt_list = []
        seen_alt_urls = {_normalize_url_key(winner.get("url"))}
        for o_idx in members[1:]:
            of = flats[o_idx]
            ouk = _normalize_url_key(of.get("url"))
            if ouk in seen_alt_urls:
                continue
            seen_alt_urls.add(ouk)
            o_tot = int(of.get("total_pln") or 0)
            alt_list.append({
                "platform_key": str(of.get("platform_key") or ""),
                "url": str(of.get("url") or ""),
                "total_pln": o_tot,
                "rent_pln": int(of.get("rent_pln") or 0),
                "bills_pln": int(of.get("bills_pln") or 0),
                "agency_fee_pln": int(of.get("agency_fee_pln") or 0),
                "no_commission": bool(of.get("no_commission")),
                "fee_label": str(of.get("fee_label") or ""),
                "diff_pln": o_tot - win_tot,
            })
        alt_list.sort(key=lambda x: x["total_pln"] + x["agency_fee_pln"] / 4.0)
        winner["also_on"] = alt_list
        collapsed += len(alt_list)
        out.append(winner)

    out.sort(key=lambda x: int(x.get("total_pln") or 0))
    return out, collapsed


def search_europe_city(
    city_id="warsaw",
    min_pln=0,
    max_pln=9000,
    min_rooms=1,
    property_type="entire",
    people=1,
    check_in="",
    check_out="",
    flex_days=0,
    refresh=False,
):
    cid = (city_id or "warsaw").lower().strip()
    min_pln = max(0, int(min_pln))
    max_pln = max(min_pln, int(max_pln))
    pt_norm = _normalize_property_type(property_type)
    raw_min_rooms = int(min_rooms or 0)
    people_n = max(1, int(people or 1))
    eff_min_rooms = max(raw_min_rooms, people_n if (pt_norm == "entire" and raw_min_rooms <= 0) else 1)
    ci = _normalize_iso_date(check_in)
    co = _normalize_iso_date(check_out)
    fx = max(0, int(flex_days or 0))
    max_eur = max(350.0, round(max_pln * EUR_RATE, 2))

    partner_links = get_partner_links(cid, max_eur=int(round(max_eur)), min_rooms=eff_min_rooms)
    pool_key = f"pool:v15:{cid}:{pt_norm}:{eff_min_rooms}"
    min_pln_loose = max(0, int(min_pln * 0.75))
    scrape_max_pln = max(max_pln + 2000, int(max_pln * 1.3))
    ret_max_pln = int(round(max_pln * 1.08))

    # SQLite WAL Fast Path: Fresh Hit (<5ms) or Stale-While-Revalidate (instant + background refresh)
    if not refresh:
        pstate = get_pool_state(pool_key, fresh_ttl=CACHE_TTL_SEC, stale_ttl=SWR_STALE_TTL_SEC)
        if pstate in ("fresh", "stale"):
            rows = query_listings(
                cid,
                property_type=pt_norm,
                min_rooms=eff_min_rooms,
                min_pln=min_pln_loose,
                max_pln=max_pln,
                check_in=ci,
                flex_days=fx,
                max_age_sec=SWR_STALE_TTL_SEC,
            )
            if rows:
                rows = enrich_flats_with_history(rows)
                rows = _enrich_flats_bedrooms_batch(rows)
                if pt_norm == "entire":
                    rows = [
                        r for r in rows
                        if not _SEPARATE_ROOM_RENTAL_RX.search(f"{r.get('raw_title') or ''} {r.get('name') or ''}\n{r.get('description') or ''}")
                    ]
                rows, deduped_cnt = _dedupe_cross_portal_flats(rows)
                pmeta = get_pool_meta(pool_key) or {}
                seed_p = list((pmeta.get("providers") or {}).keys())
                prov_counts = _build_provider_counts(rows, seed_keys=seed_p)
                if pstate == "stale":
                    _spawn_swr_refresh(
                        pool_key,
                        lambda: search_europe_city(
                            city_id=cid, min_pln=0, max_pln=max(max_pln, 25000),
                            min_rooms=eff_min_rooms, property_type=pt_norm, people=people_n,
                            check_in=ci, check_out=co, flex_days=fx, refresh=True,
                        ),
                    )
                return {
                    "source": "live",
                    "city": cid,
                    "property_type": pt_norm,
                    "eff_min_rooms": eff_min_rooms,
                    "check_in": ci,
                    "check_out": co,
                    "cached": True,
                    "cache_mode": "sqlite_fresh" if pstate == "fresh" else "swr",
                    "providers": prov_counts,
                    "scraped_count": len(rows) + deduped_cnt,
                    "parsed_count": len(rows) + deduped_cnt,
                    "deduped_count": deduped_cnt,
                    "new_added": len(rows),
                    "total": len(rows),
                    "partner_links": partner_links,
                    "flats": rows,
                }

    # Non-Polish European cities: run pan-European + national connectors in parallel
    if cid not in POLISH_CITY_CFG:
        eu_flats, eu_providers = fetch_europe_connectors(
            cid, max_eur=max(max_eur, 5000.0), min_rooms=eff_min_rooms, id_base=8000,
            property_type=pt_norm, check_in=ci, check_out=co, flex_days=fx,
        )
        # Bulk index full city pool into SQLite before narrowing by caller's price range
        if eu_flats:
            upsert_listings(cid, eu_flats)
        filtered = [
            f for f in eu_flats
            if min_pln_loose <= int(f.get("total_pln", 0)) <= max_pln
            and (pt_norm != "entire" or int(f.get("rooms", 1)) >= eff_min_rooms)
            and _matches_property_type(str(f.get("property_type") or "entire"), pt_norm)
            and _is_available_for_dates(str(f.get("available_from") or ""), ci, fx)
        ]
        filtered = enrich_flats_with_history(filtered)
        filtered = _enrich_flats_bedrooms_batch(filtered)
        filtered, eu_deduped = _dedupe_cross_portal_flats(filtered)
        # Recompute provider counts after strict price/type/rooms/date filtering
        post_providers = _build_provider_counts(filtered, seed_keys=(eu_providers or {}).keys())
        ha_open = "housinganywhere.com" in get_circuit_status()
        # Mark pool fresh when we have real listings (only withhold caching if degraded to tiny/empty result)
        if eu_flats and not (len(eu_flats) < 5 and ha_open and (eu_providers or {}).get("HousingAnywhere", 0) == 0):
            mark_pool_fetched(pool_key, len(eu_flats), _build_provider_counts(eu_flats, seed_keys=(eu_providers or {}).keys()))
        return {
            "source": "live" if filtered else "partner_links",
            "city": cid,
            "property_type": pt_norm,
            "eff_min_rooms": eff_min_rooms,
            "check_in": ci,
            "check_out": co,
            "cached": False,
            "cache_mode": "live",
            "providers": post_providers,
            "scraped_count": len(eu_flats),
            "parsed_count": len(eu_flats),
            "deduped_count": eu_deduped,
            "new_added": len(filtered),
            "total": len(filtered),
            "partner_links": partner_links,
            "flats": filtered,
        }
        ha_open = "housinganywhere.com" in get_circuit_status()
        if filtered and not (ha_open and post_providers.get("HousingAnywhere", 0) == 0):
            cache_set(cache_key, payload, ttl=CACHE_TTL_SEC)
        return payload

    cfg = POLISH_CITY_CFG[cid]
    slug, voiv, city_match, clat, clng = cfg["slug"], cfg["voiv"], cfg["match"], cfg["lat"], cfg["lng"]

    # Equal treatment across all 80 European cities: do NOT prepend static warsaw_flats.json
    base_flats = []
    seen_urls = set()
    by_portal = {k: [] for k in ["olx", "otodom", "adresowo", "morizon", "gratka", "gethome"]}
    seen_cand = set()
    otodom_direct_raw = []

    def add_cand(url, src):
        cu = url.split("?")[0].split("#")[0].rstrip("/")
        ck = cu.lower()
        if ck not in seen_urls and ck not in seen_cand:
            seen_cand.add(ck)
            by_portal[src].append((cu, src))

    if eff_min_rooms >= 4:
        olx_rooms = ["four"]
        adr_rooms = ["4-pokojowe"]
    elif eff_min_rooms == 3:
        olx_rooms = ["three", "four"]
        adr_rooms = ["3-pokojowe", "4-pokojowe"]
    elif eff_min_rooms == 2:
        olx_rooms = ["two", "three", "four"]
        adr_rooms = ["2-pokojowe", "3-pokojowe", "4-pokojowe"]
    else:
        olx_rooms = ["one", "two", "three", "four"]
        adr_rooms = ["1-pokojowe", "2-pokojowe", "3-pokojowe", "4-pokojowe"]

    ot_rooms = _otodom_rooms_query(eff_min_rooms)

    search_pages = []
    if pt_norm in ("privateRoom", "residence"):
        for pg in (1, 2, 3):
            search_pages.append(("olx", f"https://www.olx.pl/nieruchomosci/stancje-pokoje/{slug}/?search%5Border%5D=filter_float_price%3Aasc&search%5Bfilter_float_price%3Ato%5D={scrape_max_pln}&page={pg}"))
    else:
        ot_min_q = "&priceMin=1600" if (pt_norm == "entire" and eff_min_rooms >= 2) else ""
        olx_min_q = "&search%5Bfilter_float_price%3Afrom%5D=1600" if (pt_norm == "entire" and eff_min_rooms >= 2) else ""
        # Cheapest-first pages (gems!) + newest default pages
        for rm in olx_rooms:
            for pg in (1, 2, 3, 4, 5):
                search_pages.append(("olx", f"https://www.olx.pl/nieruchomosci/mieszkania/wynajem/{slug}/?search%5Bfilter_enum_rooms%5D%5B0%5D={rm}{olx_min_q}&search%5Bfilter_float_price%3Ato%5D={scrape_max_pln}&search%5Border%5D=filter_float_price%3Aasc&page={pg}"))
            search_pages.append(("olx", f"https://www.olx.pl/nieruchomosci/mieszkania/wynajem/{slug}/?search%5Bfilter_enum_rooms%5D%5B0%5D={rm}{olx_min_q}&search%5Bfilter_float_price%3Ato%5D={scrape_max_pln}&page=1"))
        for pg in (1, 2, 3, 4, 5, 6):
            search_pages.append(("otodom", f"https://www.otodom.pl/pl/wyniki/wynajem/mieszkanie/{voiv}/{slug}?roomsNumber={ot_rooms}{ot_min_q}&priceMax={scrape_max_pln}&by=PRICE&direction=ASC&page={pg}"))
        for pg in (1, 2, 3):
            search_pages.append(("otodom", f"https://www.otodom.pl/pl/wyniki/wynajem/mieszkanie/{voiv}/{slug}?roomsNumber={ot_rooms}{ot_min_q}&priceMax={scrape_max_pln}&page={pg}"))
        # Adresowo DIRECT RENTAL (100% private owners, 0% agency fee!)
        for pg_sfx in ("", "l2", "l3", "l4", "l5"):
            search_pages.append(("adresowo", f"https://adresowo.pl/mieszkania-wynajem/{slug}/{pg_sfx}"))
        # Gratka JSON-LD cheapest-first
        for pg in (1, 2, 3, 4):
            search_pages.append(("gratka", f"https://gratka.pl/nieruchomosci/mieszkania/{slug}/wynajem?liczba-pokoi:min={eff_min_rooms}&cena-calkowita:max={scrape_max_pln}&sort=price-asc&page={pg}"))
        for pg in (1, 2):
            search_pages.append(("gethome", f"https://gethome.pl/mieszkania/do-wynajecia/{slug}/?rooms={max(2, eff_min_rooms)}&price__lte={scrape_max_pln}&sort=price&page={pg}"))

    olx_direct_raw = []
    adresowo_direct_raw = []
    gratka_direct_raw = []

    def discover_one(sp):
        src, su = sp
        found = []
        direct = []
        try:
            _, _, html = _polite_pl_fetch_text(su)
            if src == "olx":
                direct = _extract_olx_search_items(html, city_match)
                if not direct:
                    for m in re.findall(r'href="((?:https://www\.olx\.pl)?/d/oferta/[^"]+?\.html)(?:\?[^"]*)?"', html)[:16]:
                        found.append((("https://www.olx.pl" + m) if m.startswith("/") else m, "olx"))
            elif src == "adresowo":
                direct = _extract_adresowo_search_items(html, cid, cfg, clat, clng)
            elif src == "otodom":
                direct = _extract_otodom_search_items(html, cid, cfg, city_match, clat, clng)
                if not direct:
                    for s in re.findall(r'"slug":"([^"]+-ID[A-Za-z0-9]+)"', html)[:16]:
                        found.append((f"https://www.otodom.pl/pl/oferta/{s}", "otodom"))
            elif src == "gratka":
                direct = _extract_gratka_search_items(html, cid, cfg, city_match, clat, clng)
            elif src == "gethome":
                for m in re.findall(r'href="(/oferta/[^"]+-\d+/?|https://gethome\.pl/oferta/[^"]+-\d+/?)"', html)[:18]:
                    found.append((("https://gethome.pl" + m) if m.startswith("/") else m, "gethome"))
        except Exception:
            pass
        return src, found, direct

    # Kick off pan-European connectors (HA + Flatio + Spotahome + Uniplaces + Pepe + partner feeds) in parallel
    with ThreadPoolExecutor(max_workers=2) as eu_ex:
        eu_future = eu_ex.submit(
            fetch_europe_connectors, cid, max_eur, eff_min_rooms, 8000, pt_norm, ci, co, fx
        )

        with ThreadPoolExecutor(max_workers=8) as ex:
            for src_tag, found_list, direct_list in ex.map(discover_one, search_pages):
                for u, src in found_list:
                    add_cand(u, src)
                if direct_list:
                    if src_tag == "otodom":
                        otodom_direct_raw.extend(direct_list)
                    elif src_tag == "olx":
                        olx_direct_raw.extend(direct_list)
                    elif src_tag == "adresowo":
                        adresowo_direct_raw.extend(direct_list)
                    elif src_tag == "gratka":
                        gratka_direct_raw.extend(direct_list)

        # Keep up to 24 quick detail enrichments for Gethome/fallback links
        candidates = []
        idx = 0
        while len(candidates) < 24:
            added_round = False
            for src in ["gethome", "adresowo", "gratka", "olx", "otodom"]:
                if idx < len(by_portal[src]):
                    candidates.append(by_portal[src][idx])
                    added_round = True
                    if len(candidates) >= 24:
                        break
            if not added_round:
                break
            idx += 1

        def parse_one(item):
            u, src = item
            if is_circuit_open(u):
                return None
            try:
                if src == "olx": return parse_olx_city(u, city_match)
                if src == "otodom": return parse_otodom_city(u, city_match)
                if src == "adresowo": return parse_adresowo(u)
                if src in ("morizon", "gratka"): return parse_morizon_or_gratka_city(u, src, city_match)
                if src == "gethome": return parse_gethome(u)
            except urllib.error.HTTPError as e:
                if e.code in CIRCUIT_BREAKER_CODES:
                    trip_circuit(u, e.code)
                return None
            except Exception:
                return None

        scraped_raw = list(otodom_direct_raw) + list(olx_direct_raw) + list(adresowo_direct_raw) + list(gratka_direct_raw)
        if candidates:
            with ThreadPoolExecutor(max_workers=6) as ex:
                futs = [ex.submit(parse_one, c) for c in candidates]
                for fut in as_completed(futs):
                    res = fut.result()
                    if res:
                        scraped_raw.append(res)

        try:
            eu_flats, eu_providers = eu_future.result()
        except Exception:
            eu_flats, eu_providers = [], {}

    live_extras = []
    city_offset = {"warsaw": 1000, "krakow": 2000, "wroclaw": 3000, "gdansk": 4000, "poznan": 5000, "lodz": 6000}[cid]
    next_id = city_offset + 1
    providers_count = {k: 0 for k in ["OLX", "Otodom", "Adresowo", "Morizon", "Gratka", "Gethome", "Pepe Housing", "HousingAnywhere", "Flatio", "Spotahome", "Uniplaces"]}
    for pk in (eu_providers or {}):
        providers_count.setdefault(pk, 0)
    normalized_base = []
    for bf in base_flats:
        bcopy = dict(bf)
        bcopy.setdefault("property_type", "entire")
        bcopy.setdefault("available_from", "")
        if (
            _matches_property_type(bcopy["property_type"], pt_norm)
            and int(bcopy.get("rooms", 1)) >= eff_min_rooms
            and min_pln <= int(bcopy.get("total_pln", 0)) <= max_pln
        ):
            normalized_base.append(bcopy)
            pk = bcopy.get("platform_key", "")
            if pk in providers_count:
                providers_count[pk] += 1
    base_flats = normalized_base

    plat_map = {"olx": "OLX", "otodom": "Otodom", "adresowo": "Adresowo", "morizon": "Morizon", "gratka": "Gratka", "gethome": "Gethome"}
    for p in scraped_raw:
        lat = p.get("lat")
        lng = p.get("lng")
        if lat is None or lng is None:
            lat, lng = _resolve_pl_district_coords(cid, p.get("district", ""), p.get("street", ""), p["url"], clat, clng)
        if abs(float(lat) - clat) >= 0.22 or abs(float(lng) - clng) >= 0.30:
            continue
        td = (p["title"] + "\n" + p["description"]).lower()
        loc_hay = (str(p.get("district") or "") + " " + str(p.get("street") or "")).lower()
        if cid == "warsaw" and any(sb in loc_hay for sb in SUBURBS):
            continue
        rooms = int(p["rooms"] or 0)
        if pt_norm == "entire" and rooms < eff_min_rooms:
            continue
        if len(p["photos"]) < 1:
            continue
        area_m2_chk = int(round(p["area_m2"] or 50))
        if pt_norm in ("privateRoom", "residence"):
            pl_pt = "privateRoom"
            rooms = 1
        else:
            pl_pt = _classify_property_type(p["title"], p["description"], rooms=rooms, area_m2=area_m2_chk)
            if not _matches_property_type(pl_pt, pt_norm):
                continue
            if not _is_physically_sane(rooms, area_m2_chk, pl_pt):
                continue
        if pt_norm == "entire":
            if (area_m2_chk < 24 and rooms >= 2) or (area_m2_chk < 32 and rooms >= 3):
                continue
            if _SEPARATE_ROOM_RENTAL_RX.search(td):
                continue
            room_chk_txt = p["title"] if (rooms >= 2 and area_m2_chk >= 35) else td
            if _PL_SINGLE_ROOM_RX.search(p["title"]) or _PL_SINGLE_ROOM_RX.search(room_chk_txt) or _PRIVATE_ROOM_RX.search(room_chk_txt):
                continue
        flags = parse_appliances_and_flags(p["title"], p["description"], p["attrs"])
        if flags["women_only"]:
            continue
        if pt_norm == "entire" and flags["room_only"] and not (rooms >= 2 and area_m2_chk >= 35):
            continue
        base = p["base_pln"]
        if pt_norm == "entire" and rooms >= 3 and base and base < 2200 and re.search(r"za\s+pok[oó]j|per\s+room|wsp[oó]ln", td, re.I):
            continue
        min_base = 1500 if (pt_norm == "entire" and rooms >= 2) else (450 if pt_norm in ("privateRoom", "residence") else 1200)
        if not base or base < min_base or base > max(12000, scrape_max_pln * 1.15):
            continue
        plat_key = plat_map.get(p["source"], p["source"].title())
        fin = extract_financial_details(
            p["title"],
            p["description"],
            base_pln=int(round(base)),
            struct_bills_pln=int(round(p["struct_czynsz"])) if (p.get("struct_czynsz") and p["struct_czynsz"] > 0) else None,
            platform_key=plat_key,
            no_commission=bool(flags["no_comm"] or p["seller_type"] == "private"),
            advertiser_type=str(p.get("seller_type") or ""),
        )
        total_pln = fin["total_pln"]
        if total_pln > scrape_max_pln:
            continue

        area_m2 = int(round(p["area_m2"] or 50))
        if cid == "warsaw":
            st_name, st_line, walk_min = nearest_metro_warsaw(float(lat), float(lng))
        else:
            st_name, st_line, walk_min = "", "", 0

        url_key = _normalize_url_key(p["url"])
        if url_key in seen_urls:
            continue
        seen_urls.add(url_key)

        if plat_key in providers_count:
            providers_count[plat_key] += 1
        no_comm = fin["no_commission"]
        agency_fee_pln = fin["agency_fee_pln"]
        fee_lbl = fin["fee_label"]
        disp_title = translate_pl_title_es(p["title"])
        raw_dist = str(p.get("district") or "").strip()
        if raw_dist.startswith("{") and "'name':" in raw_dist:
            nm_m = re.search(r"'name':\s*'([^']+)'", raw_dist)
            if nm_m:
                parts_d = [x.strip() for x in nm_m.group(1).split(",") if x.strip() and x.strip().lower() not in ("mazowieckie", "warszawa", "malopolskie", "krakow", "dolnoslaskie", "wroclaw", "pomorskie", "gdansk", "wielkopolskie", "poznan", "lodzkie", "lodz")]
                raw_dist = ", ".join(parts_d[-2:]) if parts_d else cfg["label"]
        clean_dist = raw_dist or cfg["label"]

        live_extras.append({
            "id": next_id,
            "city_id": cid,
            "property_type": pl_pt,
            "available_from": "",
            "name": p["title"],
            "raw_title": p["title"],
            "display_title": disp_title,
            "sub": clean_dist,
            "address": f"{p['street']}, {clean_dist}".strip(", ") or cfg["label"],
            "district": clean_dist,
            "platform": f"{plat_key} / {'Particular' if no_comm else 'Agencia'}",
            "platform_key": plat_key,
            "url": p["url"],
            "lat": float(lat),
            "lng": float(lng),
            "metro_station": st_name,
            "metro_line": st_line,
            "metro_walk_min": walk_min,
            "area_m2": area_m2,
            "rooms": rooms,
            "has_salon": bool(pl_pt == "entire" and area_m2 >= 50 and _SALON_RX.search(td)),
            "bed_type": "mixed",
            "dishwasher": bool(flags["has_dw"]),
            "washer": bool(flags["has_w"]),
            **extract_furnishing_details(p["title"], p["description"], platform_key=plat_key, attrs_text=p.get("attrs") or ""),
            "total_pln": total_pln,
            "rent_pln": int(round(base)),
            "bills_pln": fin["bills_pln"],
            "bills_verified": fin["bills_verified"],
            "bills_missing": fin["bills_missing"],
            "parking_extra_pln": fin["parking_extra_pln"],
            "deposit_pln": fin["deposit_pln"],
            "deposit_verified": fin["deposit_verified"],
            "utilities_extra": fin["utilities_extra"],
            "no_commission": no_comm,
            "commission_eur": fin["commission_eur"],
            "agency_fee_pln": agency_fee_pln,
            "commission_status": fin["commission_status"],
            "fee_label": fee_lbl,
            "price_per_m2_pln": round(total_pln / max(area_m2, 1), 1),
            "is_new": True,
            "description": p["description"][:2400],
            "cover": p["photos"][0],
            "gallery": p["photos"],
            "gallery_labels": []
        })
        next_id += 1

    # Merge pan-European connector listings with strict deduplication, room, budget, type & date checks
    eu_added = 0
    for ef in eu_flats:
        uk = _normalize_url_key(ef.get("url"))
        if uk in seen_urls:
            continue
        if int(ef.get("rooms", 1)) < eff_min_rooms:
            continue
        if not (min_pln <= int(ef.get("total_pln", 0)) <= max_pln):
            continue
        if not _matches_property_type(str(ef.get("property_type") or "entire"), pt_norm):
            continue
        if not _is_available_for_dates(str(ef.get("available_from") or ""), ci, fx):
            continue
        seen_urls.add(uk)
        if cid == "warsaw" and ef.get("lat") and ef.get("lng"):
            st_name, st_line, walk_min = nearest_metro_warsaw(float(ef["lat"]), float(ef["lng"]))
            ef = dict(ef)
            ef["metro_station"] = st_name
            ef["metro_line"] = st_line
            ef["metro_walk_min"] = walk_min
        pk = ef.get("platform_key", "")
        if pk:
            providers_count[pk] = providers_count.get(pk, 0) + 1
        live_extras.append(ef)
        eu_added += 1

    # Index ALL valid flats (up to scrape_max_pln) into SQLite before filtering return payload
    all_valid_flats = base_flats + live_extras
    if all_valid_flats:
        upsert_listings(cid, all_valid_flats)
    all_flats = [
        f for f in all_valid_flats
        if min_pln_loose <= int(f.get("total_pln", 0)) <= ret_max_pln
    ]
    all_flats = enrich_flats_with_history(all_flats)
    all_flats = _enrich_flats_bedrooms_batch(all_flats)
    all_flats, pl_deduped = _dedupe_cross_portal_flats(all_flats)
    post_providers = _build_provider_counts(all_flats, seed_keys=providers_count.keys())
    payload = {
        "source": "live",
        "city": cid,
        "property_type": pt_norm,
        "eff_min_rooms": eff_min_rooms,
        "check_in": ci,
        "check_out": co,
        "cached": False,
        "cache_mode": "live",
        "providers": post_providers,
        "scraped_count": len(candidates) + len(otodom_direct_raw) + len(olx_direct_raw) + len(adresowo_direct_raw) + len(gratka_direct_raw) + len(eu_flats),
        "parsed_count": len(scraped_raw) + len(eu_flats),
        "deduped_count": pl_deduped,
        "new_added": len(all_valid_flats),
        "total": len(all_flats),
        "partner_links": partner_links,
        "flats": all_flats
    }
    open_circuits = get_circuit_status()
    ha_degraded = ("housinganywhere.com" in open_circuits) and (post_providers.get("HousingAnywhere", 0) == 0)
    pl_degraded = any(
        h in open_circuits
        for h in ("www.olx.pl", "www.otodom.pl", "adresowo.pl", "www.morizon.pl", "gratka.pl", "gethome.pl")
    )
    # Mark pool fresh when multi-portal yield is healthy (even if one secondary host like HA is cooling down)
    if all_valid_flats and not pl_degraded and not (ha_degraded and len(all_valid_flats) < 10):
        mark_pool_fetched(pool_key, len(all_valid_flats), _build_provider_counts(all_valid_flats, seed_keys=providers_count.keys()))
    return payload


# ---------------------------------------------------------------------------
# Full Untruncated Listing Detail Extractor + Complete Translation
# ---------------------------------------------------------------------------
def _strip_html_paragraphs(raw_html):
    """Strip HTML tags while preserving paragraph and line-break structure."""
    if not raw_html:
        return ""
    s = str(raw_html)
    # Remove embedded script/style noise if present
    s = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", s, flags=re.S | re.I)
    # Preserve line breaks from block tags and <br>
    s = re.sub(r"<br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"</?(p|div|li|ul|ol|h[1-6]|tr|section|article|blockquote)[^>]*>", "\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = _html_lib.unescape(s)
    lines = [re.sub(r"[ \t\r\f\v\u00a0]+", " ", ln).strip() for ln in s.splitlines()]
    out_lines = []
    blank_run = 0
    for ln in lines:
        if not ln:
            blank_run += 1
            if blank_run == 1 and out_lines:
                out_lines.append("")
            continue
        blank_run = 0
        out_lines.append(ln)
    return _normalize_desc_newlines("\n".join(out_lines).strip())


def _desc_candidate_score(txt):
    """Score a description candidate: favor longer, complete, natural-language text."""
    if not txt or len(txt) < 40:
        return -1
    t = txt.strip()
    if t.startswith(("http://", "https://", "{", "[")):
        return -1
    # Penalize trailing ellipsis / truncation markers
    truncated = bool(re.search(r"(\.{3}|…)\s*$", t))
    score = len(t)
    if truncated:
        score = int(score * 0.55)
    # Bonus for multi-sentence / paragraph structure
    if "\n" in t or t.count(". ") >= 2:
        score += 120
    return score


def _extract_best_desc_from_obj(obj, keys=("description", "descriptionV2", "propertyDescription", "fullDescription", "longDescription", "descriptionHtml", "summary"), max_depth=8):
    """Recursively find the best full description string inside a JSON object."""
    best = ""
    best_score = -1
    stack = [(obj, 0)]
    seen_ids = set()
    key_set = {k.lower() for k in keys}
    while stack:
        cur, depth = stack.pop()
        if depth > max_depth or cur is None:
            continue
        oid = id(cur)
        if oid in seen_ids:
            continue
        seen_ids.add(oid)
        if isinstance(cur, dict):
            for k, v in cur.items():
                kl = str(k).lower()
                if kl in key_set:
                    if isinstance(v, str) and len(v) >= 60:
                        cand = _strip_html_paragraphs(v)
                        sc = _desc_candidate_score(cand)
                        if sc > best_score:
                            best_score = sc
                            best = cand
                    elif isinstance(v, dict):
                        for lang_k in ("en", "de", "es", "pl", "fr", "it", "nl", "pt", "cs", "value", "text", "content"):
                            lv = v.get(lang_k)
                            if isinstance(lv, str) and len(lv) >= 60:
                                cand = _strip_html_paragraphs(lv)
                                sc = _desc_candidate_score(cand)
                                if sc > best_score:
                                    best_score = sc
                                    best = cand
                elif isinstance(v, (dict, list)) and kl not in ("images", "photos", "gallery", "media", "coordinates", "features", "amenities", "translations"):
                    stack.append((v, depth + 1))
        elif isinstance(cur, list):
            for item in cur[:60]:
                if isinstance(item, (dict, list)):
                    stack.append((item, depth + 1))
    return best


def _extract_balanced_json_after(text, marker):
    """Extract a balanced JSON object/array immediately following a JS assignment marker."""
    idx = text.find(marker)
    if idx < 0:
        return None
    start = idx + len(marker)
    while start < len(text) and text[start] in " \t\r\n=":
        start += 1
    if start >= len(text) or text[start] not in "{[":
        return None
    open_ch = text[start]
    close_ch = "}" if open_ch == "{" else "]"
    depth = 0
    in_str = False
    esc = False
    for i in range(start, min(len(text), start + 600000)):
        ch = text[i]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(text[start:i + 1])
                except Exception:
                    return None
    return None


def _accept_lang_for_url(url):
    u = str(url or "").lower()
    if any(d in u for d in (".pl/", ".pl?", "otodom.pl", "olx.pl", "adresowo.pl", "gratka.pl", "morizon.pl", "gethome.pl")):
        return "pl-PL,pl;q=0.9,en;q=0.7"
    if any(d in u for d in (".de/", ".at/", "kleinanzeigen.de", "immowelt.de", "willhaben.at")):
        return "de-DE,de;q=0.9,en;q=0.7"
    if any(d in u for d in (".es/", "pisos.com", "fotocasa.es", "idealista.com")):
        return "es-ES,es;q=0.9,en;q=0.7"
    if any(d in u for d in (".fr/", "leboncoin.fr", "seloger.com")):
        return "fr-FR,fr;q=0.9,en;q=0.7"
    if any(d in u for d in (".it/", "immobiliare.it", "idealista.it")):
        return "it-IT,it;q=0.9,en;q=0.7"
    if any(d in u for d in (".nl/", "kamernet.nl", "pararius.com", "funda.nl")):
        return "nl-NL,nl;q=0.9,en;q=0.7"
    if any(d in u for d in (".pt/", "idealista.pt", "imovirtual.com")):
        return "pt-PT,pt;q=0.9,en;q=0.7"
    if any(d in u for d in (".cz/", "bezrealitky.cz", "sreality.cz")):
        return "cs-CZ,cs;q=0.9,en;q=0.7"
    return "en-US,en;q=0.9"


def _extract_full_description_from_html(url, html_txt):
    u_low = str(url or "").lower()
    # 1. Pisos.com description__content
    if "pisos.com" in u_low:
        m = re.search(r'<div[^>]*class="[^"]*description__content[^"]*"[^>]*>(.*?)</div>', html_txt, re.S)
        if m:
            txt = _strip_html_paragraphs(m.group(1))
            if len(txt) > 60:
                return txt
    # 2. Fotocasa __initial_props__ detail description
    if "fotocasa.es" in u_low:
        m = re.search(r'<script[^>]*id="__initial_props__"[^>]*>(.*?)</script>', html_txt, re.S)
        if m:
            try:
                props = json.loads(m.group(1))
                re_obj = ((props.get("initialDetail") or {}).get("realEstate")) or {}
                d_txt = _strip_html_paragraphs(str(re_obj.get("description") or ""))
                if len(d_txt) > 60:
                    return d_txt
            except Exception:
                pass
    # 3. Otodom __NEXT_DATA__
    if "otodom.pl" in u_low:
        m = re.search(r'<script[^>]*id="__NEXT_DATA__"[^>]*>(.*?)</script>', html_txt, re.S)
        if m:
            try:
                data = json.loads(m.group(1))
                ad = (data.get("props") or {}).get("pageProps", {}).get("ad") or {}
                d_txt = _strip_html_paragraphs(str(ad.get("description") or ""))
                if len(d_txt) > 60:
                    return d_txt
            except Exception:
                pass
    # 4. OLX __PRERENDERED_STATE__
    if "olx.pl" in u_low:
        m = re.search(r'window\.__PRERENDERED_STATE__\s*=\s*"((?:\\.|[^"\\])*)"', html_txt)
        if m:
            try:
                st_data = json.loads(json.loads('"' + m.group(1) + '"'))
                ad = ((st_data.get("ad") or {}).get("ad")) or {}
                d_txt = _strip_html_paragraphs(str(ad.get("description") or ""))
                if len(d_txt) > 60:
                    return d_txt
            except Exception:
                pass
    # 5. Adresowo offer-description block
    if "adresowo.pl" in u_low:
        best_ad = ""
        for pat in (
            r'<[^>]+data-testid=["\']offer-description["\'][^>]*>(.*?)</(?:div|p|section)>',
            r'<(?:div|p|section)[^>]+class="[^"]*offer-description[^"]*"[^>]*>(.*?)</(?:div|p|section)>',
            r'<(?:div|p)[^>]+class="[^"]*whitespace-pre-line[^"]*"[^>]*>(.*?)</(?:div|p)>',
        ):
            for mm in re.finditer(pat, html_txt, re.S | re.I):
                cand = _strip_html_paragraphs(mm.group(1))
                if _desc_candidate_score(cand) > _desc_candidate_score(best_ad):
                    best_ad = cand
        if len(best_ad) > 60:
            return best_ad
    # 6. Gratka / Morizon __NUXT_DATA__ via resolve_nuxt
    if "gratka.pl" in u_low or "morizon.pl" in u_low:
        m = re.search(r'<script[^>]*id="__NUXT_DATA__"[^>]*>(.*?)</script>', html_txt, re.S)
        if m:
            try:
                arr = json.loads(m.group(1))
                if isinstance(arr, list):
                    best_n = ""
                    for item in arr:
                        if isinstance(item, dict) and "description" in item:
                            dv = resolve_nuxt(arr, item.get("description"), 0)
                            if isinstance(dv, str) and len(dv) >= 60:
                                cand = _strip_html_paragraphs(dv)
                                if _desc_candidate_score(cand) > _desc_candidate_score(best_n):
                                    best_n = cand
                    if len(best_n) > 60:
                        return best_n
            except Exception:
                pass
    # 7. Gethome window.__INITIAL_STATE__
    if "gethome.pl" in u_low:
        st_obj = _extract_balanced_json_after(html_txt, "window.__INITIAL_STATE__")
        if isinstance(st_obj, dict):
            off = ((st_obj.get("offer") or {}).get("offer")) or {}
            cand = _strip_html_paragraphs(str(off.get("description") or ""))
            if len(cand) > 60:
                return cand
            deep = _extract_best_desc_from_obj(st_obj)
            if len(deep) > 60:
                return deep
    # 8. Kleinanzeigen viewad-description-text
    if "kleinanzeigen.de" in u_low:
        m = re.search(r'<p[^>]*id=["\']viewad-description-text["\'][^>]*>(.*?)</p>', html_txt, re.S | re.I)
        if m:
            txt = _strip_html_paragraphs(m.group(1))
            if len(txt) > 40:
                return txt
    # 9. Wunderflats data-hydrant JSON
    if "wunderflats.com" in u_low:
        m = re.search(r'<script[^>]*id=["\']data-hydrant["\'][^>]*>(.*?)</script>', html_txt, re.S)
        if m:
            try:
                hyd = json.loads(m.group(1))
                listing = ((hyd.get("pageData") or {}).get("listing")) or hyd.get("listing") or {}
                d_val = listing.get("descriptionV2") or listing.get("description")
                add_val = listing.get("additionalInformation")
                best_w = ""
                if isinstance(d_val, dict):
                    parts = []
                    for lk in ("en", "de"):
                        if isinstance(d_val.get(lk), str) and d_val[lk].strip():
                            txt_lk = _strip_html_paragraphs(d_val[lk])
                            if isinstance(add_val, dict) and isinstance(add_val.get(lk), str) and add_val[lk].strip():
                                txt_lk = f"{txt_lk}\n\n{_strip_html_paragraphs(add_val[lk])}"
                            parts.append(txt_lk)
                    if parts:
                        best_w = max(parts, key=lambda x: _desc_candidate_score(x))
                elif isinstance(d_val, str):
                    best_w = _strip_html_paragraphs(d_val)
                if len(best_w) > 60:
                    return best_w
                deep_w = _extract_best_desc_from_obj(listing or hyd)
                if len(deep_w) > 60:
                    return deep_w
            except Exception:
                pass
    # 10. Immowelt main description / __UFRN_FETCHER__
    if "immowelt.de" in u_low:
        m = re.search(r'data-testid=["\']aviv\.cdp\.sections\.description\.main-description\.content["\'][^>]*>(.*?)</(?:div|p|section)>', html_txt, re.S | re.I)
        if m:
            cand = _strip_html_paragraphs(m.group(1))
            if len(cand) > 60:
                return cand
        ufrn = _extract_balanced_json_after(html_txt, "__UFRN_FETCHER__")
        if ufrn:
            deep_iw = _extract_best_desc_from_obj(ufrn)
            if len(deep_iw) > 60:
                return deep_iw
        # Regex fallback for escaped description string inside UFRN script
        best_iw = ""
        for dm in re.finditer(r'"description"\s*:\s*"((?:\\.|[^"\\]){80,8000})"', html_txt):
            try:
                raw_s = json.loads('"' + dm.group(1) + '"')
                cand = _strip_html_paragraphs(raw_s)
                if _desc_candidate_score(cand) > _desc_candidate_score(best_iw):
                    best_iw = cand
            except Exception:
                continue
        if len(best_iw) > 60:
            return best_iw
    # 11. Generic __NEXT_DATA__ deep extractor (imovirtual, willhaben, rightmove, bezrealitky, kamernet, daft.ie, uniplaces...)
    m_nd = re.search(r'<script[^>]*id=["\']__NEXT_DATA__["\'][^>]*>(.*?)</script>', html_txt, re.S)
    if m_nd:
        try:
            nd_obj = json.loads(m_nd.group(1))
            pp = (nd_obj.get("props") or {}).get("pageProps") or nd_obj
            deep_nd = _extract_best_desc_from_obj(pp)
            if len(deep_nd) > 80:
                return deep_nd
        except Exception:
            pass
    # 12. JSON-LD longest description fallback
    best_desc = ""
    for ld_raw in re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', html_txt, re.S):
        try:
            ld = json.loads(ld_raw)
        except Exception:
            continue
        objs = ld if isinstance(ld, list) else [ld]
        for obj in objs:
            if not isinstance(obj, dict):
                continue
            nodes = obj.get("@graph") if isinstance(obj.get("@graph"), list) else [obj]
            for n in nodes:
                if isinstance(n, dict) and n.get("description"):
                    cand = _strip_html_paragraphs(str(n["description"]))
                    if _desc_candidate_score(cand) > _desc_candidate_score(best_desc):
                        best_desc = cand
    if len(best_desc) > 60:
        return best_desc
    # 13. OpenGraph / meta description fallback
    for pat in (
        r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"',
        r'<meta[^>]+name="description"[^>]+content="([^"]+)"',
    ):
        mm = re.search(pat, html_txt, re.I)
        if mm:
            cand = _strip_html_paragraphs(mm.group(1))
            if _desc_candidate_score(cand) > _desc_candidate_score(best_desc):
                best_desc = cand
    return best_desc


_BAD_IMG_RX = re.compile(
    r"(logo|avatar|agent|broker|agency|icon|sprite|placeholder|favicon|badge|watermark|banner|\.svg(\?|$)|1x1|blank\.|pixel)",
    re.I,
)


def _img_dedupe_key(url):
    u = str(url or "").strip()
    if not u:
        return ""
    base = u.split("?")[0].split("#")[0].lower()
    # Normalize Kleinanzeigen image UUID regardless of $_XX size suffix
    m_ka = re.search(r"/prod-ads/images/[a-z0-9]+/([a-z0-9\-]+)", base)
    if m_ka:
        return f"ka:{m_ka.group(1)}"
    # Normalize Gethome basename hash
    if "gethome.pl" in base:
        return f"gh:{base.rsplit('/', 1)[-1]}"
    # Normalize Otodom/OLX/Oreo CDN image id using the FULL token before /image (JWTs share the eyJ header!)
    m_v1 = re.search(r"/v1/files/([^/]+)", base)
    if m_v1:
        return f"v1:{m_v1.group(1)}"
    m_ot = re.search(r"/image/(\d+)", base)
    if m_ot and "otodom" in base:
        return f"ot:{m_ot.group(1)}"
    return base


def _push_unique_img(out, seen, raw_url):
    u = str(raw_url or "").strip().replace("\\u002F", "/").replace("\\/", "/")
    if not u.startswith("http") or _BAD_IMG_RX.search(u):
        return
    if "{width}" in u or "{height}" in u:
        u = u.replace("{width}", "1200").replace("{height}", "900")
    k = _img_dedupe_key(u)
    if not k or k in seen:
        return
    seen.add(k)
    out.append(u)


def _extract_images_from_obj(obj, out, seen, max_depth=7):
    stack = [(obj, 0)]
    visited = set()
    while stack and len(out) < 30:
        cur, depth = stack.pop()
        if depth > max_depth or cur is None:
            continue
        oid = id(cur)
        if oid in visited:
            continue
        visited.add(oid)
        if isinstance(cur, dict):
            for k, v in cur.items():
                kl = str(k).lower()
                if kl in ("large", "original", "full", "url", "src", "contenturl", "medium") and isinstance(v, str):
                    if v.startswith("http") and re.search(r"\.(jpg|jpeg|webp|png)|/image/|/images/|/files/", v, re.I):
                        _push_unique_img(out, seen, v)
                elif kl in ("images", "photos", "gallery", "pictures", "media", "medias") and isinstance(v, (list, dict)):
                    stack.append((v, depth + 1))
                elif isinstance(v, (dict, list)) and kl in ("ad", "listing", "offer", "property", "realestate", "data", "pageprops"):
                    stack.append((v, depth + 1))
        elif isinstance(cur, list):
            for item in cur[:40]:
                if isinstance(item, str) and item.startswith("http") and re.search(r"\.(jpg|jpeg|webp|png)|/image/|/images/|/files/", item, re.I):
                    _push_unique_img(out, seen, item)
                elif isinstance(item, (dict, list)):
                    stack.append((item, depth + 1))


def _extract_gallery_from_html(url, html_txt):
    """Extract all unique high-resolution public photos from a listing detail page."""
    if not html_txt:
        return []
    u_low = str(url or "").lower()
    out, seen = [], set()

    # 1. Otodom __NEXT_DATA__ -> props.pageProps.ad.images (typically 10-30 photos!)
    if "otodom.pl" in u_low:
        m = re.search(r'<script[^>]*id="__NEXT_DATA__"[^>]*>(.*?)</script>', html_txt, re.S)
        if m:
            try:
                data = json.loads(m.group(1))
                ad = ((data.get("props") or {}).get("pageProps") or {}).get("ad") or {}
                for img in (ad.get("images") or []):
                    if isinstance(img, dict):
                        u = img.get("large") or img.get("medium") or img.get("thumbnail") or img.get("url")
                        _push_unique_img(out, seen, u)
                    elif isinstance(img, str):
                        _push_unique_img(out, seen, img)
            except Exception:
                pass
        if out:
            return out[:30]

    # 2. OLX __PRERENDERED_STATE__ -> ad.ad.photos
    if "olx.pl" in u_low:
        m = re.search(r'window\.__PRERENDERED_STATE__\s*=\s*"((?:\\.|[^"\\])*)"', html_txt)
        if m:
            try:
                sd = json.loads(json.loads('"' + m.group(1) + '"'))
                ad = ((sd.get("ad") or {}).get("ad")) or {}
                for ph in (ad.get("photos") or []):
                    if isinstance(ph, str):
                        _push_unique_img(out, seen, ph)
                    elif isinstance(ph, dict):
                        _push_unique_img(out, seen, ph.get("link") or ph.get("url"))
            except Exception:
                pass
        if out:
            return out[:30]

    # 3. Gratka / Morizon __NUXT_DATA__ + regex fallback
    if "gratka.pl" in u_low or "morizon.pl" in u_low:
        m = re.search(r'<script[^>]*id="__NUXT_DATA__"[^>]*>(.*?)</script>', html_txt, re.S)
        if m:
            try:
                arr = json.loads(m.group(1))
                if isinstance(arr, list):
                    for item in arr:
                        if isinstance(item, dict):
                            for key in ("photos", "images", "gallery"):
                                if key in item:
                                    val = resolve_nuxt(arr, item.get(key), 0)
                                    if isinstance(val, list):
                                        for el in val:
                                            if isinstance(el, str):
                                                if el.startswith("http"):
                                                    _push_unique_img(out, seen, el)
                                                else:
                                                    dec = decode_morizon_photo_id(el)
                                                    if dec:
                                                        _push_unique_img(out, seen, dec)
                                            elif isinstance(el, dict):
                                                raw_u = el.get("url") or el.get("src") or el.get("large") or el.get("original")
                                                if raw_u:
                                                    _push_unique_img(out, seen, raw_u)
                                                elif el.get("id"):
                                                    dec = decode_morizon_photo_id(str(el["id"]))
                                                    if dec:
                                                        _push_unique_img(out, seen, dec)
            except Exception:
                pass
        for rx in (
            r'https://d-art\.ppstatic\.pl/[^\s"\'<>]+?(?:\.jpg|\.jpeg|\.webp)',
            r'https://img\d*\.morizon\.pl/[^\s"\'<>]+?(?:\.jpg|\.jpeg|\.webp)',
        ):
            for mu in re.findall(rx, html_txt, re.I):
                if re.search(r"/\d+x\d+/", mu) and ("/100x" in mu or "/200x" in mu or "/320x" in mu):
                    continue
                _push_unique_img(out, seen, mu)
        if out:
            return out[:30]

    # 4. Gethome window.__INITIAL_STATE__
    if "gethome.pl" in u_low:
        st_obj = _extract_balanced_json_after(html_txt, "window.__INITIAL_STATE__")
        if isinstance(st_obj, dict):
            off = ((st_obj.get("offer") or {}).get("offer")) or {}
            for p in (off.get("pictures") or []):
                if isinstance(p, str):
                    _push_unique_img(out, seen, p)
                elif isinstance(p, dict):
                    _push_unique_img(out, seen, p.get("original") or p.get("large") or p.get("url"))
        for mp in re.findall(r'https://media\.gethome\.pl/[^"\'\s>]+|https://thumbs\.gethome\.pl/[^"\'\s>]*500x0/[^"\'\s>]+', html_txt):
            _push_unique_img(out, seen, mp)
        if out:
            return out[:30]

    # 5. Adresowo static.adresowo.pl (exclude tiny /s/ thumbnails)
    if "adresowo.pl" in u_low:
        for mp in re.findall(r'https://static\.adresowo\.pl/[^"\'\s>]+\.(?:jpg|jpeg|webp)', html_txt, re.I):
            if "/s/" in mp or "thumb" in mp.lower():
                continue
            _push_unique_img(out, seen, mp)
        if out:
            return out[:30]

    # 6. Kleinanzeigen data-imgsrc + prod-ads/images UUID-dedup preferring high-res $_59/$_57
    if "kleinanzeigen.de" in u_low:
        for mp in re.findall(r'data-imgsrc="(https://img\.kleinanzeigen\.de/[^"]+)"', html_txt, re.I):
            _push_unique_img(out, seen, re.sub(r"_\d+\.", "_59.", mp))
        for mp in re.findall(r'https://img\.kleinanzeigen\.de/api/v1/prod-ads/images/[^\s"\'<>]+', html_txt, re.I):
            if "$_2." in mp or "$_1." in mp:
                mp = re.sub(r"\$_\d+\.", "$_59.", mp)
            _push_unique_img(out, seen, mp)
        if out:
            return out[:30]

    # 7. Wunderflats data-hydrant -> pageData.listing.pictures / images
    if "wunderflats.com" in u_low:
        m = re.search(r'<script[^>]*id=["\']data-hydrant["\'][^>]*>(.*?)</script>', html_txt, re.S)
        if m:
            try:
                hyd = json.loads(m.group(1))
                listing = ((hyd.get("pageData") or {}).get("listing")) or hyd.get("listing") or {}
                for key in ("images", "pictures"):
                    for item in (listing.get(key) or []):
                        if isinstance(item, str):
                            _push_unique_img(out, seen, item)
                        elif isinstance(item, dict):
                            urls_obj = item.get("urls") if isinstance(item.get("urls"), dict) else {}
                            _push_unique_img(
                                out, seen,
                                urls_obj.get("original") or urls_obj.get("large") or urls_obj.get("medium")
                                or item.get("original") or item.get("large") or item.get("url") or item.get("src")
                            )
            except Exception:
                pass
        if out:
            return out[:30]

    # 8. Pisos.com / Fotocasa
    if "fotocasa.es" in u_low:
        m = re.search(r'<script[^>]*id="__initial_props__"[^>]*>(.*?)</script>', html_txt, re.S)
        if m:
            try:
                props = json.loads(m.group(1))
                re_obj = ((props.get("initialDetail") or {}).get("realEstate")) or {}
                for item in (re_obj.get("multimedia") or []):
                    if isinstance(item, dict) and item.get("url"):
                        _push_unique_img(out, seen, item["url"])
            except Exception:
                pass
    if "pisos.com" in u_low:
        for mp in re.findall(r'https://fotos\.imghs\.net/[^\s"\'<>]+?(?:\.jpg|\.jpeg|\.webp)', html_txt, re.I):
            _push_unique_img(out, seen, mp)

    # 9. Generic __NEXT_DATA__ deep image extractor
    m_nd = re.search(r'<script[^>]*id=["\']__NEXT_DATA__["\'][^>]*>(.*?)</script>', html_txt, re.S)
    if m_nd:
        try:
            nd_obj = json.loads(m_nd.group(1))
            pp = (nd_obj.get("props") or {}).get("pageProps") or nd_obj
            _extract_images_from_obj(pp, out, seen)
        except Exception:
            pass

    # 10. JSON-LD image fallback
    if len(out) < 2:
        for ld_raw in re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', html_txt, re.S):
            try:
                ld = json.loads(ld_raw)
            except Exception:
                continue
            objs = ld if isinstance(ld, list) else [ld]
            for obj in objs:
                if not isinstance(obj, dict):
                    continue
                nodes = obj.get("@graph") if isinstance(obj.get("@graph"), list) else [obj]
                for n in nodes:
                    if not isinstance(n, dict):
                        continue
                    im = n.get("image")
                    if isinstance(im, str):
                        _push_unique_img(out, seen, im)
                    elif isinstance(im, dict):
                        _push_unique_img(out, seen, im.get("url") or im.get("contentUrl"))
                    elif isinstance(im, list):
                        for el in im[:30]:
                            if isinstance(el, str):
                                _push_unique_img(out, seen, el)
                            elif isinstance(el, dict):
                                _push_unique_img(out, seen, el.get("url") or el.get("contentUrl"))
    return out[:30]


_LOGIN_GATE_PHOTO_RX = re.compile(
    r"(zaloguj\s+si[ęe].{0,40}zdj[ęe]|zarejestruj\s+si[ęe].{0,40}zdj[ęe]|poka[żz]\s+wszystkie\s+zdj[ęe]cia|sign\s+in\s+to\s+(?:view|see)\s+(?:all\s+)?photos|log\s+in\s+to\s+(?:view|see)\s+(?:all\s+)?photos|inicia\s+sesi[óo]n\s+para\s+ver)",
    re.I | re.S,
)


def _detect_photos_login_gated(url, html_txt, gallery):
    if len(gallery or []) > 1:
        return False
    u_low = str(url or "").lower()
    if html_txt and _LOGIN_GATE_PHOTO_RX.search(html_txt):
        return True
    if any(dom in u_low for dom in ("adresowo.pl", "immowelt.de", "fotocasa.es")):
        return True
    return False


def _extract_otodom_detail_meta(html_txt):
    """Extract structured rent (czynsz), deposit (kaucja), and advertiserType from Otodom detail __NEXT_DATA__."""
    meta = {"struct_bills_pln": None, "struct_deposit_pln": None, "advertiser_type": ""}
    if not html_txt:
        return meta
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html_txt, re.S)
    if not m:
        return meta
    try:
        data = json.loads(m.group(1))
        ad = ((data.get("props") or {}).get("pageProps") or {}).get("ad") or {}
        if not isinstance(ad, dict):
            return meta
        chars = {str(c.get("key") or ""): c.get("value") for c in (ad.get("characteristics") or []) if isinstance(c, dict)}
        r_val = parse_num(chars.get("rent"))
        d_val = parse_num(chars.get("deposit"))
        if r_val and r_val > 0:
            meta["struct_bills_pln"] = int(round(r_val))
        if d_val and d_val > 0:
            meta["struct_deposit_pln"] = int(round(d_val))
        adv = str(ad.get("advertiserType") or "").lower().strip()
        if adv:
            meta["advertiser_type"] = adv
    except Exception:
        pass
    return meta


def _extract_detail_geo(url, html_txt, city_id="warsaw"):
    """Extract real lat/lng and privacy radius (meters) from portal detail HTML."""
    u_low = str(url or "").lower()
    txt = str(html_txt or "")
    cfg = POLISH_CITY_CFG.get(str(city_id or "warsaw").lower()) or POLISH_CITY_CFG["warsaw"]
    clat, clng = float(cfg["lat"]), float(cfg["lng"])

    def _valid(la, ln):
        try:
            la_f, ln_f = float(la), float(ln)
            return _dedupe_geo_dist_m(la_f, ln_f, clat, clng) <= 40000.0
        except Exception:
            return False

    # 1. Adresowo: re.geo.lat / re.geo.lng / re.geo.radius
    if "adresowo.pl" in u_low and txt:
        mlat = re.search(r"re\.geo\.lat\s*=\s*(-?\d{1,3}\.\d+)", txt)
        mlng = re.search(r"re\.geo\.lng\s*=\s*(-?\d{1,3}\.\d+)", txt)
        mrad = re.search(r"re\.geo\.radius\s*=\s*(\d+)", txt)
        if mlat and mlng and _valid(mlat.group(1), mlng.group(1)):
            rad = int(mrad.group(1)) if mrad else 0
            return float(mlat.group(1)), float(mlng.group(1)), max(0, min(rad, 5000))

    # 2. Otodom: __NEXT_DATA__ ad.location.coordinates + mapDetails.radius
    if "otodom.pl" in u_low and txt:
        m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', txt, re.S)
        if m:
            try:
                data = json.loads(m.group(1))
                loc = (((data.get("props") or {}).get("pageProps") or {}).get("ad") or {}).get("location") or {}
                c = loc.get("coordinates") or {}
                md = loc.get("mapDetails") or {}
                la, ln = c.get("latitude"), c.get("longitude")
                if la is not None and ln is not None and _valid(la, ln):
                    rad = int(round(float(md.get("radius") or 0)))
                    return float(la), float(ln), max(0, min(rad, 5000))
            except Exception:
                pass

    # 3. OLX: __PRERENDERED_STATE__ ad.map.lat / lon / radius
    if "olx.pl" in u_low and txt:
        m = re.search(r'window\.__PRERENDERED_STATE__\s*=\s*"((?:\\.|[^"\\])*)"', txt)
        if m:
            try:
                raw = json.loads('"' + m.group(1) + '"')
                st = json.loads(raw)
                mp = (((st.get("ad") or {}).get("ad") or {}).get("map")) or {}
                la, ln = mp.get("lat"), mp.get("lon")
                if la is not None and ln is not None and _valid(la, ln):
                    r_raw = float(mp.get("radius") or 0)
                    rad = int(round(r_raw * 1000)) if (0 < r_raw <= 15) else int(round(r_raw))
                    return float(la), float(ln), max(0, min(rad, 5000))
            except Exception:
                pass

    # 4. Generic JSON-LD geo.latitude / geo.longitude
    if txt:
        for ld_raw in re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', txt, re.S):
            try:
                ld = json.loads(ld_raw)
            except Exception:
                continue
            objs = ld if isinstance(ld, list) else [ld]
            for obj in objs:
                if not isinstance(obj, dict):
                    continue
                g = obj.get("geo")
                if isinstance(g, dict) and g.get("latitude") is not None and g.get("longitude") is not None:
                    if _valid(g["latitude"], g["longitude"]):
                        return float(g["latitude"]), float(g["longitude"]), 0
    return None


def _geocode_street_cached(street, district, city_id="warsaw"):
    """Cached Photon street geocoder fallback when detail HTML has no embedded lat/lng."""
    st_clean = re.sub(r"\b(?:ul\.?|al\.?|pl\.?|os\.?)\s*", "", str(street or ""), flags=re.I).strip()
    if len(st_clean) < 3:
        return None
    qk = _geo_cache_key(city_id, st_clean, district)
    if not qk:
        return None
    cached = get_geocode_cache(qk)
    if cached:
        return cached
    cfg = POLISH_CITY_CFG.get(str(city_id or "warsaw").lower()) or POLISH_CITY_CFG["warsaw"]
    clat, clng = float(cfg["lat"]), float(cfg["lng"])
    q = f"{st_clean}, {district or ''}, {cfg.get('label') or city_id}".strip(", ")
    url = f"https://photon.komoot.io/api/?q={urllib.parse.quote(q)}&lat={clat}&lon={clng}&limit=1"
    st, _, body = polite_fetch_text(url, timeout=4, accept="application/json")
    if st == 200 and body:
        try:
            feats = (json.loads(body) or {}).get("features") or []
            if feats:
                coords = (feats[0].get("geometry") or {}).get("coordinates") or []
                if len(coords) >= 2:
                    ln, la = float(coords[0]), float(coords[1])
                    if _dedupe_geo_dist_m(la, ln, clat, clng) <= 25000.0:
                        rad = 0 if re.search(r"\b\d{1,4}[a-z]?\b", st_clean) else 150
                        set_geocode_cache(qk, la, ln, rad)
                        return (la, ln, rad)
        except Exception:
            pass
    return None


def fetch_listing_detail(url, target="es", title=""):
    raw_u = str(url or "").strip()
    if not raw_u.startswith("http"):
        return {
            "ok": False, "error": "Invalid URL", "description": "", "original_description": "",
            "translated_description": "", "gallery": [], "photos_login_gated": False,
        }
    uk = _normalize_url_key(raw_u)
    full_desc = None
    gallery = []
    photos_login_gated = False
    detail_cached = False
    struct_meta = {"struct_bills_pln": None, "struct_deposit_pln": None, "advertiser_type": ""}
    geo_meta = {"geo_lat": None, "geo_lng": None, "geo_radius_m": 0}
    row_match = None
    try:
        row_match = get_listing_by_slug_or_id(compute_listing_slug(raw_u))
    except Exception:
        row_match = None
    cid_m = str((row_match or {}).get("city_id") or "warsaw").lower()

    if hasattr(_cache_db_mod, "get_cached_detail"):
        try:
            raw_cached = _cache_db_mod.get_cached_detail(uk, ttl=86400)
            if raw_cached and str(raw_cached).lstrip().startswith("{"):
                env = json.loads(raw_cached)
                if isinstance(env, dict) and env.get("v") in (2, 3):
                    full_desc = str(env.get("desc") or "").strip()
                    gallery = [str(u) for u in (env.get("gallery") or []) if str(u).startswith("http")]
                    photos_login_gated = bool(env.get("photos_login_gated"))
                    if env.get("struct_bills_pln") is not None:
                        struct_meta["struct_bills_pln"] = env.get("struct_bills_pln")
                    if env.get("struct_deposit_pln") is not None:
                        struct_meta["struct_deposit_pln"] = env.get("struct_deposit_pln")
                    struct_meta["advertiser_type"] = str(env.get("advertiser_type") or "")
                    if env.get("geo_lat") is not None and env.get("geo_lng") is not None:
                        geo_meta["geo_lat"] = float(env.get("geo_lat"))
                        geo_meta["geo_lng"] = float(env.get("geo_lng"))
                        geo_meta["geo_radius_m"] = int(round(float(env.get("geo_radius_m") or 0)))
                    has_geo = geo_meta["geo_lat"] is not None
                    needs_geo_refresh = (not has_geo) and any(d in raw_u.lower() for d in ("adresowo.pl", "otodom.pl", "olx.pl"))
                    detail_cached = bool(full_desc or gallery) and not needs_geo_refresh
        except Exception:
            detail_cached = False

    if not detail_cached:
        st, _, html_txt = polite_fetch_text(raw_u, timeout=12, headers={"Accept-Language": _accept_lang_for_url(raw_u)})
        if st == 200 and html_txt:
            full_desc = _extract_full_description_from_html(raw_u, html_txt) or full_desc
            g_new = _extract_gallery_from_html(raw_u, html_txt)
            if g_new:
                gallery = g_new
            photos_login_gated = _detect_photos_login_gated(raw_u, html_txt, gallery)
            if "otodom.pl" in raw_u.lower():
                struct_meta = _extract_otodom_detail_meta(html_txt)
            det_geo = _extract_detail_geo(raw_u, html_txt, city_id=cid_m)
            if not det_geo and row_match:
                addr_s = str(row_match.get("address") or "")
                st_part = addr_s.split(",")[0].strip() if "," in addr_s else ""
                if st_part:
                    det_geo = _geocode_street_cached(st_part, str(row_match.get("district") or ""), city_id=cid_m)
            if det_geo:
                geo_meta = {"geo_lat": float(det_geo[0]), "geo_lng": float(det_geo[1]), "geo_radius_m": int(det_geo[2] or 0)}
            if (full_desc or gallery or geo_meta["geo_lat"] is not None) and hasattr(_cache_db_mod, "set_cached_detail"):
                try:
                    env = {
                        "v": 3, "desc": full_desc or "", "gallery": gallery,
                        "photos_login_gated": photos_login_gated,
                        "struct_bills_pln": struct_meta["struct_bills_pln"],
                        "struct_deposit_pln": struct_meta["struct_deposit_pln"],
                        "advertiser_type": struct_meta["advertiser_type"],
                        "geo_lat": geo_meta["geo_lat"],
                        "geo_lng": geo_meta["geo_lng"],
                        "geo_radius_m": geo_meta["geo_radius_m"],
                    }
                    _cache_db_mod.set_cached_detail(uk, json.dumps(env, ensure_ascii=False))
                except Exception:
                    pass
        elif any(dom in raw_u.lower() for dom in ("adresowo.pl", "immowelt.de")):
            photos_login_gated = True

    metro_upd = None
    if geo_meta["geo_lat"] is not None and geo_meta["geo_lng"] is not None:
        glat, glng, grad = geo_meta["geo_lat"], geo_meta["geo_lng"], int(geo_meta["geo_radius_m"] or 0)
        if cid_m == "warsaw":
            st_n, st_l, wk_m = nearest_metro_warsaw(glat, glng)
            metro_upd = (st_n, st_l, wk_m)
            update_listing_geo(uk, glat, glng, grad, st_n, st_l, wk_m)
        else:
            update_listing_geo(uk, glat, glng, grad)

    full_desc = _clean_description_for_display(str(full_desc or "").strip(), target=target)
    bed_info = None
    fin_info = None
    furn_info = None
    try:
        cc_m = str((EUROPE_CITY_SLUGS.get(cid_m) or {}).get("cc") or "PL").upper()
        rm_m = int((row_match or {}).get("rooms") or 1)
        if full_desc:
            bed_info = extract_real_bedrooms(title or (row_match or {}).get("raw_title") or "", full_desc, rooms=rm_m, cc=cc_m, has_salon=bool((row_match or {}).get("has_salon")))
        furn_info = extract_furnishing_details(
            title or ((row_match or {}).get("raw_title") or ""),
            full_desc or str((row_match or {}).get("description") or ""),
            platform_key=str((row_match or {}).get("platform_key") or (row_match or {}).get("platform") or ""),
        )
        if row_match and int(round(float(row_match.get("rent_pln") or 0))) > 0:
            fin_info = extract_financial_details(
                title or row_match.get("raw_title") or "",
                full_desc or str(row_match.get("description") or ""),
                base_pln=int(round(float(row_match.get("rent_pln") or 0))),
                existing_bills_pln=int(round(float(row_match.get("bills_pln") or 0))),
                existing_deposit_pln=int(round(float(row_match.get("deposit_pln") or 0))),
                existing_agency_fee_pln=int(round(float(row_match.get("agency_fee_pln") or 0))),
                existing_fee_label=str(row_match.get("fee_label") or ""),
                platform_key=str(row_match.get("platform_key") or row_match.get("platform") or ""),
                no_commission=bool(row_match.get("no_commission")),
                struct_bills_pln=struct_meta.get("struct_bills_pln"),
                struct_deposit_pln=struct_meta.get("struct_deposit_pln"),
                advertiser_type=struct_meta.get("advertiser_type") or "",
            )
    except Exception:
        bed_info = None
        fin_info = None
    tr_desc_res = translate_text(full_desc, target=target) if full_desc else {"ok": False, "translated": "", "source_lang": "auto", "provider": "none", "cached": True}
    tr_title_res = translate_text(title, target=target) if str(title or "").strip() else {"ok": False, "translated": ""}
    tr_desc = tr_desc_res.get("translated", "") if tr_desc_res.get("ok") else ""
    tr_title = tr_title_res.get("translated", "") if tr_title_res.get("ok") else ""
    resp = {
        "ok": True,
        "url": raw_u,
        "cached": detail_cached,
        "target": target,
        "source_lang": tr_desc_res.get("source_lang", "auto"),
        "translation_provider": tr_desc_res.get("provider", "none"),
        "description": full_desc,
        "original_description": full_desc,
        "translated": tr_desc,
        "translated_description": tr_desc,
        "original_title": str(title or "").strip(),
        "translated_title": tr_title,
        "gallery": gallery,
        "photos_login_gated": bool(photos_login_gated),
    }
    if bed_info:
        resp["rooms"] = bed_info["rooms"]
        resp["bedrooms"] = bed_info["bedrooms"]
        resp["bedrooms_verified"] = bed_info["bedrooms_verified"]
        resp["has_salon"] = bed_info["has_salon"]
        resp["room_layout_label"] = bed_info["room_layout_label"]
    if fin_info:
        resp.update(fin_info)
    if furn_info:
        resp.update(furn_info)
    if geo_meta["geo_lat"] is not None and geo_meta["geo_lng"] is not None:
        resp["lat"] = round(float(geo_meta["geo_lat"]), 6)
        resp["lng"] = round(float(geo_meta["geo_lng"]), 6)
        resp["location_radius_m"] = int(geo_meta["geo_radius_m"] or 0)
        resp["location_exact"] = bool(int(geo_meta["geo_radius_m"] or 0) < 60)
        if metro_upd:
            resp["metro_station"] = metro_upd[0]
            resp["metro_line"] = metro_upd[1]
            resp["metro_walk_min"] = metro_upd[2]
    return resp


# ---------------------------------------------------------------------------
# Cached Multi-Modal Transit Endpoint (GET /api/transit)
# ---------------------------------------------------------------------------
TRANSIT_CACHE_DIR = os.path.join(APP_DIR, "data", "transit_cache")
TRANSIT_CACHE_TTL_SEC = 7 * 24 * 3600  # 7 days
TRANSIT_OVERPASS_MIRRORS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://lz4.overpass-api.de/api/interpreter",
]
TRANSIT_BUS_PALETTE = [
    "#E11D48", "#2563EB", "#16A34A", "#F59E0B", "#9333EA", "#06B6D4",
    "#EA580C", "#84CC16", "#DB2777", "#0EA5E9", "#DC2626", "#10B981",
    "#4F46E5", "#EAB308", "#C026D3", "#0D9488", "#F97316", "#65A30D",
    "#7C3AED", "#0284C7", "#BE123C", "#14B8A6", "#A855F7", "#FB7185",
]
TRANSIT_MODE_PALETTES = {
    "metro": ["#30A3DC", "#E51937", "#FFD000", "#82C341", "#F7941D", "#993399", "#E36DA9", "#0055A4", "#009966", "#996633"],
    "rail":  ["#008B47", "#004A99", "#E30613", "#F5A800", "#8E3A8D", "#52A9DF", "#8CC63F", "#EA580C"],
    "tram":  ["#F59E0B", "#14B8A6", "#8B5CF6", "#EC4899", "#06B6D4", "#84CC16"],
    "bus":   TRANSIT_BUS_PALETTE,
}
TRANSIT_OFFICIAL_COLORS = {
    "madrid": {
        "1": "#30A3DC", "L1": "#30A3DC", "2": "#E51937", "L2": "#E51937",
        "3": "#FFD000", "L3": "#FFD000", "4": "#996633", "L4": "#996633",
        "5": "#82C341", "L5": "#82C341", "6": "#8C8C8C", "L6": "#8C8C8C",
        "7": "#F7941D", "L7": "#F7941D", "8": "#E36DA9", "L8": "#E36DA9",
        "9": "#993399", "L9": "#993399", "10": "#0055A4", "L10": "#0055A4",
        "11": "#009966", "L11": "#009966", "12": "#A68A3E", "L12": "#A68A3E",
        "R": "#0055A4",
        "C-1": "#52A9DF", "C1": "#52A9DF", "C-2": "#008B47", "C2": "#008B47",
        "C-3": "#8E3A8D", "C3": "#8E3A8D", "C-4": "#004A99", "C-4a": "#004A99", "C-4b": "#004A99", "C4": "#004A99",
        "C-5": "#F5A800", "C5": "#F5A800", "C-7": "#E30613", "C7": "#E30613",
        "C-8": "#6B7280", "C8": "#6B7280", "C-9": "#F97316", "C9": "#F97316",
        "C-10": "#8CC63F", "C10": "#8CC63F",
        "ML1": "#3B82F6", "ML2": "#9333EA", "ML3": "#EF4444", "ML4": "#10B981",
    },
    "barcelona": {
        "L1": "#E1251B", "L2": "#9B26B6", "L3": "#009E49", "L4": "#F7B500",
        "L5": "#0072CE", "L6": "#7C6992", "L7": "#A0522D", "L8": "#E47BB2",
        "L9N": "#F77F00", "L9S": "#F77F00", "L10N": "#00A3E0", "L10S": "#00A3E0", "L11": "#84BD00",
    },
    "burgos": {
        "L1": "#E11D48", "L01": "#E11D48", "1": "#E11D48",
        "L2": "#F59E0B", "L02": "#F59E0B", "2": "#F59E0B",
        "L3": "#84CC16", "L03": "#84CC16", "3": "#84CC16",
        "L4": "#64748B", "L04": "#64748B", "4": "#64748B",
        "L5": "#C084FC", "L05": "#C084FC", "5": "#C084FC",
        "L6": "#86198F", "L06": "#86198F", "6": "#86198F",
        "L7": "#7C3AED", "L07": "#7C3AED", "7": "#7C3AED",
        "L8": "#0D9488", "L08": "#0D9488", "8": "#0D9488",
        "L9": "#38BDF8", "L09": "#38BDF8", "9": "#38BDF8",
        "L10": "#4F46E5", "10": "#4F46E5",
        "L11": "#FB7185", "11": "#FB7185",
        "L12": "#2563EB", "12": "#2563EB",
        "L13": "#0284C7", "13": "#0284C7",
        "L14": "#0E7490", "14": "#0E7490",
        "L15": "#1D4ED8", "15": "#1D4ED8",
        "L16": "#B45309", "16": "#B45309",
        "L17": "#4ADE80", "17": "#4ADE80",
        "L18": "#DB2777", "18": "#DB2777",
        "L19": "#14B8A6", "19": "#14B8A6",
        "L20": "#A3E635", "20": "#A3E635",
        "L21": "#16A34A", "21": "#16A34A",
        "L22": "#EA580C", "22": "#EA580C", "L22 C1": "#EA580C", "L22 C2": "#EA580C",
        "L23": "#06B6D4", "23": "#06B6D4",
    },
    "warsaw": {"M1": "#0066B3", "M2": "#E30613", "S1": "#E30613", "S2": "#009640", "S3": "#FFD000", "S4": "#9333EA"},
}
_TRANSIT_LOCK = threading.Lock()
_TRANSIT_LONG_DIST_RE = re.compile(r"^(ICE|TGV|AVE|AVLO|IRYO|OUIGO|EUROSTAR|THALYS|NIGHTJET|NJ|EC|IC|EN|FRECCIAROSSA|ITALO|MD|LD|ALVIA|EUROMED|INTERCITY|TALGO)\b", re.I)
_BUS_COACH_RE = re.compile(r"\b(flixbus|blablacar|blablabus|eurolines|alsa|avanza|socibus|damas|monbus|national\s+express|megabus|ouibus|sindbad|regiojet|student\s+agency|ecolines|lux\s+express|marinobus|itabus|long[\s_-]?distance|intercity|coach|vac[\s-]?\d+)\b", re.I)
_MADRID_CERCANIAS_RE = re.compile(r"^C-?\d+[a-z]?$", re.I)


def _haversine_km(lat1, lng1, lat2, lng2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


_PLATFORM_LABEL_RE = re.compile(
    r"^(vies?|v[ií]as?|voie[s]?|and[eé]n(?:es)?|platforms?|plat\.?|gleis(?:e)?|quais?|binari(?:o|os)?|peron(?:y|s)?|perrong(?:er)?|tracks?|spoor|sporen|n[aá]stupi[sš]t[eě]|v[aá]g[aá]ny|d[aá]rsenas?|stands?|bays?|gates?|kaje?s?|bahnsteig(?:e)?|steig|pl\.?)\s*[:#nº°.]?\s*(?:\d[\dA-Za-z\-/–—&,\.\s]{0,13}|[A-Za-z](?:\s*[-/–—&,]\s*[A-Za-z0-9]){0,3})$",
    re.I,
)
_PURE_DIGITS_RE = re.compile(r"^\d{1,3}(\s*[-/–—&,]\s*\d{1,3})*$")
_PURE_SHORT_CODE_RE = re.compile(r"^[\dA-Z]{1,3}(\s*[-/–—&,]\s*[\dA-Z]{1,3})*$", re.I)


def _tr_is_platform_junk_name(name, mode):
    s = str(name or "").strip()
    if not s:
        return True
    if _PLATFORM_LABEL_RE.match(s):
        return True
    if _PURE_DIGITS_RE.match(s):
        return True
    if mode != "bus" and _PURE_SHORT_CODE_RE.match(s):
        return True
    return False


def _tr_find_line_crossing_near(lat, lng, line_a, line_b, max_km):
    if not line_a or not line_b:
        return None
    cos_lat = max(0.2, math.cos(math.radians(lat)))

    def to_xy(pt):
        return ((pt[1] - lng) * 111.32 * cos_lat, (pt[0] - lat) * 110.574)

    def collect_segs(ln):
        out = []
        for arr in (ln.get("segments") or [], ln.get("returnSegments") or []):
            for seg in arr:
                if not isinstance(seg, list) or len(seg) < 2:
                    continue
                for i in range(1, len(seg)):
                    x1, y1 = to_xy(seg[i - 1])
                    x2, y2 = to_xy(seg[i])
                    mnx, mxx = (x1, x2) if x1 < x2 else (x2, x1)
                    mny, mxy = (y1, y2) if y1 < y2 else (y2, y1)
                    if mxx < -max_km or mnx > max_km or mxy < -max_km or mny > max_km:
                        continue
                    out.append((x1, y1, x2, y2, mnx, mxx, mny, mxy))
        return out

    segs_a = collect_segs(line_a)
    segs_b = collect_segs(line_b)
    if not segs_a or not segs_b:
        return None

    best_ix = None
    best_ix_d = 1e9
    best_mid = None
    best_mid_d = 1e9

    for ax1, ay1, ax2, ay2, amnx, amxx, amny, amxy in segs_a:
        rx, ry = ax2 - ax1, ay2 - ay1
        for bx1, by1, bx2, by2, bmnx, bmxx, bmny, bmxy in segs_b:
            if amxx >= bmnx - 0.04 and amnx <= bmxx + 0.04 and amxy >= bmny - 0.04 and amny <= bmxy + 0.04:
                sx, sy = bx2 - bx1, by2 - by1
                denom = rx * sy - ry * sx
                if abs(denom) > 1e-10:
                    qpx, qpy = bx1 - ax1, by1 - ay1
                    t = (qpx * sy - qpy * sx) / denom
                    u = (qpx * ry - qpy * rx) / denom
                    if 0.0 <= t <= 1.0 and 0.0 <= u <= 1.0:
                        ix, iy = ax1 + t * rx, ay1 + t * ry
                        d_orig = math.hypot(ix, iy)
                        if d_orig <= max_km and d_orig < best_ix_d:
                            best_ix_d = d_orig
                            best_ix = (round(lat + iy / 110.574, 5), round(lng + ix / (111.32 * cos_lat), 5))
            if best_ix is None:
                for px, py in ((ax1, ay1), (ax2, ay2)):
                    for qx, qy in ((bx1, by1), (bx2, by2)):
                        d = math.hypot(px - qx, py - qy)
                        if d < best_mid_d:
                            best_mid_d = d
                            mx, my = (px + qx) * 0.5, (py + qy) * 0.5
                            best_mid = (round(lat + my / 110.574, 5), round(lng + mx / (111.32 * cos_lat), 5))

    if best_ix is not None:
        return best_ix
    if best_mid is not None and best_mid_d <= 0.035:
        return best_mid
    return None


def _tr_norm_stop_key(name):
    import unicodedata
    s = unicodedata.normalize("NFD", str(name or ""))
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn").lower()
    s = re.sub(r"\b(metro|estacion|station|bahnhof|gare|stazione|przystanek|stop|parada|cercanias)\b", "", s)
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def _tr_darken_hex(hex_str, amount=0.34):
    raw = str(hex_str or "").strip()
    m = re.match(r"^#([0-9a-f]{3}|[0-9a-f]{6})$", raw, re.I)
    if not m:
        return raw or "#334155"
    h = m.group(1)
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    f = max(0.0, min(1.0, 1.0 - amount))
    r = int(round(int(h[0:2], 16) * f))
    g = int(round(int(h[2:4], 16) * f))
    b = int(round(int(h[4:6], 16) * f))
    return f"#{r:02x}{g:02x}{b:02x}"


def _tr_hash_color(ref, mode):
    pal = TRANSIT_MODE_PALETTES.get(mode, TRANSIT_MODE_PALETTES["metro"])
    h = 2166136261
    for ch in str(ref or "X").upper():
        h = ((h ^ ord(ch)) * 2654435761) & 0xFFFFFFFF
    h = ((h ^ (h >> 15)) * 2246822519) & 0xFFFFFFFF
    return pal[h % len(pal)]


def _tr_color(raw, city_id, ref, mode):
    cmap = TRANSIT_OFFICIAL_COLORS.get(city_id) or {}
    if ref:
        if ref in cmap:
            return cmap[ref]
        up = str(ref).upper().strip()
        if up in cmap:
            return cmap[up]
    c = str(raw or "").strip()
    if mode != "bus" and re.match(r"^#([0-9a-f]{3}|[0-9a-f]{6})$", c, re.I):
        return c
    if mode == "bus" and re.match(r"^#([0-9a-f]{3}|[0-9a-f]{6})$", c, re.I):
        if c.lower() not in ("#000", "#000000", "#fff", "#ffffff", "#808080", "#333333", "#666666"):
            return c
    return _tr_hash_color(ref, mode)


def _tr_format_ref(tags, mode):
    ref = str((tags or {}).get("ref") or (tags or {}).get("short_name") or "").strip()
    if not ref and (tags or {}).get("name"):
        m = re.search(r"\b([LMURSTNC]\d+[A-Za-z]?|ML\d+|C-\d+[a-z]?|RER\s?[A-E]|\d{1,3}[A-Z]?)\b", str(tags["name"]))
        ref = m.group(1) if m else re.split(r"[:(–—-]", str(tags["name"]))[0].strip()[:14]
    if not ref:
        ref = {"metro": "M", "rail": "C", "tram": "T", "bus": "B"}.get(mode, "L")
    if mode == "metro" and ref.isdigit():
        ref = "L" + ref
    return ref


def _tr_simplify(pts, min_deg=0.00018):
    if not pts or len(pts) <= 2:
        return pts or []
    out = [pts[0]]
    last = pts[0]
    for p in pts[1:-1]:
        if abs(p[0] - last[0]) + abs(p[1] - last[1]) >= min_deg:
            out.append(p)
            last = p
    out.append(pts[-1])
    return out


def _tr_build_overpass_query(mode, lat, lng):
    spans = {
        "metro": (0.20, 0.27),
        "rail":  (0.26, 0.34),
        "tram":  (0.16, 0.22),
        "bus":   (0.10, 0.14),
    }
    d_lat, d_lng = spans.get(mode, (0.14, 0.18))
    b = f"{round(lat - d_lat, 5)},{round(lng - d_lng, 5)},{round(lat + d_lat, 5)},{round(lng + d_lng, 5)}"
    if mode == "metro":
        return f"""[out:json][timeout:25];
(relation["route"="subway"]({b});)->.rels;
.rels out geom;
(node(r.rels);way(r.rels:"platform");node["station"="subway"]({b});node["railway"="station"]["subway"="yes"]({b}););
out center tags;"""
    if mode == "rail":
        return f"""[out:json][timeout:25];
(
  relation["route"="train"]["service"~"^(commuter|suburban)$"]({b});
  relation["route"="train"]["network"~"Cercan|Rodalies|RER|Transilien|S-Bahn|Overground|Elizabeth|SKM|Passante|Suburbano|Euskotren|FGC|Proastiakos|HÉV|Pendeltåg|S-tog|DART|Esko|Sprinter|S-Trein|FL"]({b});
  relation["route"="light_rail"]["network"~"Cercan|RER|S-Bahn|Overground|DLR|FGC|Euskotren|Suburbano"]({b});
)->.rels;
.rels out geom 120;
(node(r.rels);way(r.rels:"platform");node["railway"~"^(station|halt)$"]({b}););
out center tags;"""
    if mode == "tram":
        return f"""[out:json][timeout:25];
(relation["route"~"^(tram|light_rail)$"]({b});)->.rels;
.rels out geom 120;
(node(r.rels);way(r.rels:"platform");node["railway"="tram_stop"]({b}););
out center tags;"""
    return f"""[out:json][timeout:25];
(relation["route"~"^(bus|trolleybus)$"]["tourism"!~"."]["service"!="long_distance"]({b});)->.rels;
.rels out geom 160;
(node(r.rels);way(r.rels:"platform");node["highway"="bus_stop"]({b});node["public_transport"~"^(platform|stop_position)$"]["bus"="yes"]({b}););
out center tags;"""


def _tr_post_overpass(query):
    import urllib.request
    import ssl
    ctx = ssl.create_default_context()
    last_err = None
    body = ("data=" + urllib.parse.quote(query)).encode("utf-8")
    for endpoint in TRANSIT_OVERPASS_MIRRORS:
        try:
            req = urllib.request.Request(
                endpoint,
                data=body,
                headers={
                    "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8",
                    "User-Agent": "FlatEU/1.0 TransitCache (https://github.com/pabloburgos/flatpulse)",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=25, context=ctx) as resp:
                if resp.status == 200:
                    return json.loads(resp.read().decode("utf-8", "replace"))
        except Exception as exc:
            last_err = exc
    raise last_err or RuntimeError("all_overpass_mirrors_failed")


def _tr_parse_overpass(raw_json, city_id, mode, center_lat, center_lng):
    els = raw_json.get("elements") if isinstance(raw_json, dict) else []
    els = els if isinstance(els, list) else []
    radii = {"bus": 13.0, "tram": 18.0, "metro": 22.0, "rail": 30.0}
    max_r = radii.get(mode, 18.0)

    node_idx = {}
    way_center_idx = {}
    standalone_stations = []
    standalone_stops = []

    for el in els:
        et = el.get("type")
        tags = el.get("tags") or {}
        name = tags.get("name") or tags.get("name:es") or tags.get("name:en") or tags.get("official_name") or ""
        if et == "node" and isinstance(el.get("lat"), (int, float)) and isinstance(el.get("lon"), (int, float)):
            lat_v, lng_v = float(el["lat"]), float(el["lon"])
            is_stop_tag = bool(
                tags.get("public_transport") or tags.get("railway") in ("station", "halt", "subway_entrance", "tram_stop", "stop")
                or tags.get("station") == "subway" or tags.get("highway") == "bus_stop" or tags.get("subway") == "yes"
            )
            node_idx[el["id"]] = (lat_v, lng_v, str(name), is_stop_tag)
            if name and not _tr_is_platform_junk_name(name, mode) and _haversine_km(center_lat, center_lng, lat_v, lng_v) <= max_r:
                if mode == "metro" and (tags.get("station") == "subway" or (tags.get("railway") == "station" and tags.get("subway") == "yes")):
                    standalone_stations.append({"name": str(name).strip(), "lat": round(lat_v, 5), "lng": round(lng_v, 5)})
                elif mode == "rail" and tags.get("railway") in ("station", "halt"):
                    standalone_stations.append({"name": str(name).strip(), "lat": round(lat_v, 5), "lng": round(lng_v, 5)})
                elif mode == "tram" and tags.get("railway") == "tram_stop":
                    standalone_stations.append({"name": str(name).strip(), "lat": round(lat_v, 5), "lng": round(lng_v, 5)})
                elif mode == "bus" and (tags.get("highway") == "bus_stop" or tags.get("public_transport") in ("platform", "stop_position")):
                    standalone_stops.append({"name": str(name).strip(), "lat": round(lat_v, 5), "lng": round(lng_v, 5)})
        elif et == "way" and isinstance(el.get("center"), dict):
            c = el["center"]
            if isinstance(c.get("lat"), (int, float)) and isinstance(c.get("lon"), (int, float)):
                way_center_idx[el["id"]] = (float(c["lat"]), float(c["lon"]), str(name))

    rels_by_line = {}
    for el in els:
        if el.get("type") != "relation" or not isinstance(el.get("members"), list):
            continue
        tags = el.get("tags") or {}
        if mode == "bus":
            if tags.get("tourism") or tags.get("service") == "long_distance" or tags.get("coach") == "yes":
                continue
            coach_meta = f"{tags.get('ref') or ''} {tags.get('name') or ''} {tags.get('operator') or ''} {tags.get('network') or ''} {tags.get('brand') or ''}"
            if _BUS_COACH_RE.search(coach_meta):
                continue
        ref = _tr_format_ref(tags, mode)
        if mode == "rail":
            if _TRANSIT_LONG_DIST_RE.match(ref):
                continue
            if city_id == "madrid" and not _MADRID_CERCANIAS_RE.match(ref):
                continue
            net = str(tags.get("network") or "")
            if city_id == "madrid" and net and not re.search(r"cercan", net, re.I):
                continue
        key = f"{mode}:{ref.upper()}"
        if key not in rels_by_line:
            rels_by_line[key] = {"ref": ref, "tags": tags, "rels": []}
        rels_by_line[key]["rels"].append(el)

    ida_grid = 6000  # ~18m cells so ONLY the exact same street/carriageway merges

    def _near_ida(pt, buckets):
        gx, gy = int(round(pt[0] * ida_grid)), int(round(pt[1] * ida_grid))
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                lst = buckets.get((gx + dx, gy + dy))
                if not lst:
                    continue
                for ip in lst:
                    if _haversine_km(pt[0], pt[1], ip[0], ip[1]) <= 0.018:
                        return True
        return False

    valid_lines = []
    for data in rels_by_line.values():
        ref, tags, rels = data["ref"], data["tags"], data["rels"]
        base_color = _tr_color(tags.get("colour") or tags.get("color"), city_id, ref, mode)
        entry = {
            "id": ref,
            "name": str(tags.get("name") or ref),
            "color": base_color,
            "returnColor": _tr_darken_hex(base_color, 0.34),
            "segments": [],
            "returnSegments": [],
            "stops": [],
            "itinerary": [],
            "_stop_keys": set(),
        }
        ida_buckets = {}
        ida_hashes = set()
        ret_hashes = set()

        for rel_idx, rel in enumerate(rels):
            is_primary = rel_idx == 0
            rel_itin = []
            rel_itin_seen = set()
            for m in rel["members"]:
                mt = m.get("type")
                role = str(m.get("role") or "")
                if mt == "way" and isinstance(m.get("geometry"), list) and len(m["geometry"]) >= 2:
                    if "platform" in role.lower():
                        w_info = way_center_idx.get(m.get("ref"))
                        if w_info and w_info[2] and not _tr_is_platform_junk_name(w_info[2], mode) and _haversine_km(center_lat, center_lng, w_info[0], w_info[1]) <= max_r:
                            nb = _tr_norm_stop_key(w_info[2])
                            sk = (nb, int(round(w_info[0] * 2800)), int(round(w_info[1] * 2800)))
                            st_obj = {"name": w_info[2].strip(), "lat": round(w_info[0], 5), "lng": round(w_info[1], 5)}
                            if nb and sk not in entry["_stop_keys"]:
                                entry["_stop_keys"].add(sk)
                                entry["stops"].append(st_obj)
                            if nb and sk not in rel_itin_seen:
                                rel_itin_seen.add(sk)
                                rel_itin.append(st_obj)
                        continue
                    raw_pts = [
                        [round(float(g["lat"]), 5), round(float(g["lon"]), 5)]
                        for g in m["geometry"]
                        if isinstance(g.get("lat"), (int, float)) and isinstance(g.get("lon"), (int, float))
                        and _haversine_km(center_lat, center_lng, float(g["lat"]), float(g["lon"])) <= max_r
                    ]
                    pts = _tr_simplify(raw_pts, 0.00022 if mode == "bus" else 0.00015)
                    if len(pts) < 2:
                        continue
                    a, b, mid = pts[0], pts[-1], pts[len(pts) // 2]
                    k1 = f"{a[0]:.4f},{a[1]:.4f}|{mid[0]:.4f},{mid[1]:.4f}|{b[0]:.4f},{b[1]:.4f}"
                    k2 = f"{b[0]:.4f},{b[1]:.4f}|{mid[0]:.4f},{mid[1]:.4f}|{a[0]:.4f},{a[1]:.4f}"
                    if is_primary:
                        if k1 not in ida_hashes and k2 not in ida_hashes:
                            ida_hashes.add(k1)
                            entry["segments"].append(pts)
                            for p in pts:
                                bk = (int(round(p[0] * ida_grid)), int(round(p[1] * ida_grid)))
                                ida_buckets.setdefault(bk, []).append(p)
                    else:
                        if mode == "metro":
                            continue
                        if k1 in ida_hashes or k2 in ida_hashes or k1 in ret_hashes or k2 in ret_hashes:
                            continue
                        near_hits = sum(1 for p in pts if _near_ida(p, ida_buckets))
                        if near_hits / len(pts) >= 0.85:
                            continue
                        ret_hashes.add(k1)
                        entry["returnSegments"].append(pts)
                elif mt == "node":
                    info = node_idx.get(m.get("ref"))
                    if not info or not info[2] or _tr_is_platform_junk_name(info[2], mode):
                        continue
                    role_ok = bool(re.search(r"stop|platform", role, re.I)) or info[3]
                    if not role_ok:
                        continue
                    if _haversine_km(center_lat, center_lng, info[0], info[1]) <= max_r:
                        nb = _tr_norm_stop_key(info[2])
                        sk = (nb, int(round(info[0] * 2800)), int(round(info[1] * 2800)))
                        st_obj = {"name": info[2].strip(), "lat": round(info[0], 5), "lng": round(info[1], 5)}
                        if nb and sk not in entry["_stop_keys"]:
                            entry["_stop_keys"].add(sk)
                            entry["stops"].append(st_obj)
                        if nb and sk not in rel_itin_seen:
                            rel_itin_seen.add(sk)
                            rel_itin.append(st_obj)
            if len(rel_itin) > len(entry["itinerary"]):
                entry["itinerary"] = rel_itin

        if entry["segments"] or entry["returnSegments"]:
            valid_lines.append(entry)

    if mode != "bus" and standalone_stations and valid_lines:
        line_cells = []
        for ln in valid_lines:
            cs = set()
            for arr in (ln["segments"], ln["returnSegments"]):
                for seg in arr:
                    for p in seg:
                        cs.add((int(round(p[0] * 1200)), int(round(p[1] * 1200))))
            line_cells.append(cs)
        for st in standalone_stations:
            gx, gy = int(round(st["lat"] * 1200)), int(round(st["lng"] * 1200))
            sk = (_tr_norm_stop_key(st["name"]), int(round(st["lat"] * 2800)), int(round(st["lng"] * 2800)))
            for i, ln in enumerate(valid_lines):
                if sk in ln["_stop_keys"]:
                    continue
                cs = line_cells[i]
                if not any((gx + dx, gy + dy) in cs for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                    continue
                min_km = 99.0
                for arr in (ln["segments"], ln["returnSegments"]):
                    for seg in arr:
                        for p in seg:
                            d = _haversine_km(st["lat"], st["lng"], p[0], p[1])
                            if d < min_km:
                                min_km = d
                if min_km <= 0.095:
                    ln["_stop_keys"].add(sk)
                    ln["stops"].append({"name": st["name"], "lat": st["lat"], "lng": st["lng"]})

    lines = []
    line_by_id = {}
    buckets_by_key = {}
    for ln in valid_lines:
        itin = ln["itinerary"] if len(ln["itinerary"]) >= 2 else ln["stops"]
        dist_km = 0.0
        for i in range(1, len(itin)):
            dist_km += _haversine_km(itin[i - 1]["lat"], itin[i - 1]["lng"], itin[i]["lat"], itin[i]["lng"])
        line_out = {
            "id": ln["id"],
            "name": ln["name"],
            "color": ln["color"],
            "returnColor": ln["color"] if mode == "metro" else ln["returnColor"],
            "mode": mode,
            "segments": ln["segments"],
            "returnSegments": [] if mode == "metro" else ln["returnSegments"],
            "stops": ln["stops"],
            "itinerary": itin,
            "distanceKm": round(dist_km, 1),
        }
        lines.append(line_out)
        line_by_id[line_out["id"]] = line_out
        for st in ln["stops"]:
            kb = _tr_norm_stop_key(st["name"])
            if not kb:
                continue
            blist = buckets_by_key.setdefault(kb, [])
            bucket = None
            for probe in blist:
                d = _haversine_km(st["lat"], st["lng"], probe["lat"], probe["lng"])
                if d <= 0.042 or (d <= 0.28 and ln["id"] in probe["_ids"]):
                    bucket = probe
                    break
            if bucket is None:
                bucket = {"name": st["name"], "lat": st["lat"], "lng": st["lng"], "mode": mode, "lines": [], "_ids": set(), "_merged": False}
                blist.append(bucket)
            if ln["id"] not in bucket["_ids"]:
                bucket["_ids"].add(ln["id"])
                bucket["lines"].append({"id": ln["id"], "color": ln["color"], "mode": mode})

    if mode == "metro":
        for blist in buckets_by_key.values():
            if len(blist) < 2:
                continue
            for i in range(len(blist)):
                if blist[i]["_merged"]:
                    continue
                for j in range(i + 1, len(blist)):
                    if blist[j]["_merged"]:
                        continue
                    a, b = blist[i], blist[j]
                    if _haversine_km(a["lat"], a["lng"], b["lat"], b["lng"]) > 0.16:
                        continue
                    if a["_ids"] & b["_ids"]:
                        continue
                    ln_a = line_by_id.get(a["lines"][0]["id"])
                    ln_b = line_by_id.get(b["lines"][0]["id"])
                    cross = _tr_find_line_crossing_near((a["lat"] + b["lat"]) * 0.5, (a["lng"] + b["lng"]) * 0.5, ln_a, ln_b, 0.20)
                    if cross:
                        for lo in b["lines"]:
                            if lo["id"] not in a["_ids"]:
                                a["_ids"].add(lo["id"])
                                a["lines"].append(lo)
                        a["lat"], a["lng"] = cross[0], cross[1]
                        b["_merged"] = True

    lines.sort(key=lambda x: [int(p) if p.isdigit() else p.lower() for p in re.split(r"(\d+)", str(x["id"]))])
    max_cross_km = 0.09 if mode == "bus" else 0.22
    stops = []
    existing_keys = set()
    for blist in buckets_by_key.values():
        for b in blist:
            if b["_merged"]:
                continue
            b["lines"].sort(key=lambda x: [int(p) if p.isdigit() else p.lower() for p in re.split(r"(\d+)", str(x["id"]))])
            lat_s, lng_s = b["lat"], b["lng"]
            if len(b["lines"]) >= 2:
                cross = _tr_find_line_crossing_near(lat_s, lng_s, line_by_id.get(b["lines"][0]["id"]), line_by_id.get(b["lines"][1]["id"]), max_cross_km)
                if cross:
                    lat_s, lng_s = cross[0], cross[1]
            stops.append({"name": b["name"], "lat": lat_s, "lng": lng_s, "mode": mode, "lines": b["lines"]})
            existing_keys.add((_tr_norm_stop_key(b["name"]), int(round(lat_s * 2800)), int(round(lng_s * 2800))))

    if mode == "bus":
        for st in standalone_stops:
            k = (_tr_norm_stop_key(st["name"]), int(round(st["lat"] * 2800)), int(round(st["lng"] * 2800)))
            if k[0] and k not in existing_keys:
                existing_keys.add(k)
                stops.append({"name": st["name"], "lat": st["lat"], "lng": st["lng"], "mode": "bus", "lines": []})

    return {"ok": True, "source": "osm", "mode": mode, "lines": lines, "stops": stops}


def fetch_cached_transit(city_id, mode, lat=None, lng=None):
    cid = re.sub(r"[^a-z0-9_-]", "", str(city_id or "").lower())[:64] or "city"
    m = str(mode or "").lower().strip()
    if m not in ("metro", "rail", "tram", "bus"):
        return {"ok": False, "error": "Invalid mode", "mode": m, "lines": [], "stops": []}

    info = EUROPE_CITY_SLUGS.get(cid)
    if lat is None or lng is None:
        if info:
            lat, lng = float(info["lat"]), float(info["lng"])
        else:
            return {"ok": False, "error": "Missing coordinates", "mode": m, "lines": [], "stops": []}
    else:
        lat, lng = float(lat), float(lng)

    os.makedirs(TRANSIT_CACHE_DIR, exist_ok=True)
    cache_path = os.path.join(TRANSIT_CACHE_DIR, f"{cid}_{m}.json")
    with _TRANSIT_LOCK:
        if os.path.exists(cache_path):
            age = time.time() - os.path.getmtime(cache_path)
            if age < TRANSIT_CACHE_TTL_SEC:
                try:
                    with open(cache_path, "r", encoding="utf-8") as f:
                        cached = json.load(f)
                    if isinstance(cached, dict) and (cached.get("lines") or cached.get("stops")):
                        cached["cached"] = True
                        return cached
                except Exception:
                    pass

    try:
        query = _tr_build_overpass_query(m, lat, lng)
        raw = _tr_post_overpass(query)
        parsed = _tr_parse_overpass(raw, cid, m, lat, lng)
        parsed["cached"] = False
        if parsed.get("lines") or parsed.get("stops"):
            tmp = f"{cache_path}.tmp.{os.getpid()}"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(parsed, f, ensure_ascii=False)
            os.replace(tmp, cache_path)
        return parsed
    except Exception as exc:
        return {"ok": False, "source": "unavailable", "mode": m, "error": str(exc), "lines": [], "stops": []}


# Backwards-compatible alias
scrape_live_city = search_europe_city

# ---------------------------------------------------------------------------
# Live ECB Exchange Rates & 30-Day History (Frankfurter API, cached 6h)
# ---------------------------------------------------------------------------
_FX_LOCK = threading.Lock()
_FX_CACHE = {}
_FX_TTL_SEC = 6 * 3600
_FX_STATIC_FROM_PLN = {
    "PLN": 1.0, "EUR": 0.2267, "USD": 0.2448, "GBP": 0.1927, "CHF": 0.2142,
    "CZK": 5.71, "SEK": 2.55, "DKK": 1.69, "HUF": 89.0, "RON": 1.13,
    "NOK": 2.66, "BGN": 0.4434,
}


def fetch_fx_latest():
    key = "latest:PLN"
    now = time.time()
    with _FX_LOCK:
        hit = _FX_CACHE.get(key)
        if hit and (now - hit["ts"]) < _FX_TTL_SEC:
            return hit["data"]
    symbols = "EUR,GBP,CHF,CZK,USD,SEK,DKK,HUF,RON,NOK,BGN"
    url = f"https://api.frankfurter.dev/v1/latest?base=PLN&symbols={symbols}"
    data = None
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "FlatEU/1.0"})
        with urllib.request.urlopen(req, timeout=6) as resp:
            if resp.status == 200:
                raw = json.loads(resp.read().decode("utf-8", "replace"))
                rates = dict(raw.get("rates") or {})
                rates["PLN"] = 1.0
                if "EUR" in rates and rates["EUR"] > 0:
                    data = {
                        "ok": True,
                        "live": True,
                        "source": "ECB / Frankfurter",
                        "base": "PLN",
                        "date": str(raw.get("date") or ""),
                        "rates_from_pln": {k: round(float(v), 6) for k, v in rates.items()},
                    }
    except Exception:
        data = None
    if not data:
        data = {
            "ok": True,
            "live": False,
            "source": "fallback",
            "base": "PLN",
            "date": "",
            "rates_from_pln": dict(_FX_STATIC_FROM_PLN),
        }
    with _FX_LOCK:
        _FX_CACHE[key] = {"ts": now, "data": data}
    return data


def fetch_fx_series(base="EUR", target="PLN", days=30):
    import datetime
    b = re.sub(r"[^A-Z]", "", str(base or "EUR").upper())[:3] or "EUR"
    t = re.sub(r"[^A-Z]", "", str(target or "PLN").upper())[:3] or "PLN"
    d_n = max(7, min(90, int(days or 30)))
    if b == t:
        return {"ok": True, "base": b, "target": t, "latest": 1.0, "change_pct": 0.0, "min": 1.0, "max": 1.0, "series": []}
    key = f"series:{b}:{t}:{d_n}"
    now = time.time()
    with _FX_LOCK:
        hit = _FX_CACHE.get(key)
        if hit and (now - hit["ts"]) < _FX_TTL_SEC:
            return hit["data"]
    end_d = datetime.date.today()
    start_d = end_d - datetime.timedelta(days=d_n + 4)
    url = f"https://api.frankfurter.dev/v1/{start_d.isoformat()}..{end_d.isoformat()}?base={b}&symbols={t}"
    series = []
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "FlatEU/1.0"})
        with urllib.request.urlopen(req, timeout=7) as resp:
            if resp.status == 200:
                raw = json.loads(resp.read().decode("utf-8", "replace"))
                rates_map = raw.get("rates") or {}
                for dt in sorted(rates_map.keys()):
                    val = (rates_map[dt] or {}).get(t)
                    if val is not None:
                        series.append({"date": dt, "rate": round(float(val), 5)})
    except Exception:
        series = []
    if series:
        vals = [p["rate"] for p in series]
        first_v, last_v = vals[0], vals[-1]
        chg = round(((last_v - first_v) / max(first_v, 1e-9)) * 100.0, 2)
        out = {
            "ok": True,
            "live": True,
            "source": "ECB / Frankfurter",
            "base": b,
            "target": t,
            "latest": last_v,
            "date": series[-1]["date"],
            "change_pct": chg,
            "min": min(vals),
            "max": max(vals),
            "series": series,
        }
    else:
        r_b = _FX_STATIC_FROM_PLN.get(b, 0.2267)
        r_t = _FX_STATIC_FROM_PLN.get(t, 1.0)
        est = round(r_t / max(r_b, 1e-9), 5)
        out = {
            "ok": True,
            "live": False,
            "source": "fallback",
            "base": b,
            "target": t,
            "latest": est,
            "date": "",
            "change_pct": 0.0,
            "min": est,
            "max": est,
            "series": [],
        }
    with _FX_LOCK:
        _FX_CACHE[key] = {"ts": now, "data": out}
    return out


# ---------------------------------------------------------------------------
# Fast PIL Image Corner Luminance Endpoint (POST /api/img_corners)
# ---------------------------------------------------------------------------
_CORNER_LOCK = threading.Lock()
_IMG_CORNER_CACHE = {}


def _probe_single_image_corners(url):
    u = str(url or "").strip()
    if not u.startswith(("http://", "https://")):
        return u, None
    with _CORNER_LOCK:
        if u in _IMG_CORNER_CACHE:
            return u, _IMG_CORNER_CACHE[u]
    try:
        import io
        from PIL import Image
        parsed = urllib.parse.urlparse(u)
        origin = f"{parsed.scheme}://{parsed.netloc}/"
        req = urllib.request.Request(u, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
            "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
            "Referer": origin,
        })
        with urllib.request.urlopen(req, timeout=3.0) as resp:
            if resp.status != 200:
                return u, None
            raw = resp.read(2 * 1024 * 1024)
        img = Image.open(io.BytesIO(raw)).convert("RGB").resize((120, 80))

        def _mean_lum(box):
            crop = img.crop(box)
            px = list(crop.getdata())
            if not px:
                return 0.0
            return sum(0.299 * r + 0.587 * g + 0.114 * b for (r, g, b) in px) / len(px)

        tl_lum = _mean_lum((0, 0, 44, 24))
        tr_lum = _mean_lum((84, 0, 120, 24))
        res = {
            "tlLight": bool(tl_lum >= 158.0),
            "trLight": bool(tr_lum >= 158.0),
            "tlLum": round(tl_lum, 1),
            "trLum": round(tr_lum, 1),
        }
        with _CORNER_LOCK:
            if len(_IMG_CORNER_CACHE) < 6000:
                _IMG_CORNER_CACHE[u] = res
        return u, res
    except Exception:
        return u, None


def analyze_image_corners(urls):
    uniq = []
    seen = set()
    for raw_u in (urls or []):
        cu = str(raw_u or "").strip()
        if cu and cu.startswith(("http://", "https://")) and cu not in seen:
            seen.add(cu)
            uniq.append(cu)
        if len(uniq) >= 24:
            break
    corners = {}
    to_fetch = []
    with _CORNER_LOCK:
        for cu in uniq:
            if cu in _IMG_CORNER_CACHE:
                corners[cu] = _IMG_CORNER_CACHE[cu]
            else:
                to_fetch.append(cu)
    if to_fetch:
        with ThreadPoolExecutor(max_workers=min(8, len(to_fetch))) as ex:
            futs = [ex.submit(_probe_single_image_corners, cu) for cu in to_fetch]
            for fut in as_completed(futs):
                try:
                    u, val = fut.result()
                    if val is not None:
                        corners[u] = val
                except Exception:
                    pass
    return {"ok": True, "corners": corners}


def compute_price_histogram(city_id="warsaw", property_type="entire", people=3, per_person=True, min_rooms=0, bedrooms_only=False, curr="EUR"):
    cid = str(city_id or "warsaw").lower().strip()
    pt_norm = _normalize_property_type(property_type)
    ppl = max(1, int(people or 1))
    eff_rm = max(int(min_rooms or 0), ppl if (pt_norm == "entire" and int(min_rooms or 0) <= 0) else 1)
    curr_u = str(curr or "EUR").upper().strip()
    fx = fetch_fx_latest().get("rates_from_pln") or _FX_STATIC_FROM_PLN
    rate = float(fx.get(curr_u) or fx.get("EUR") or 0.2267)

    rows = query_listings(cid, property_type=pt_norm, min_rooms=1 if bedrooms_only else eff_rm, min_pln=0, max_pln=45000, max_age_sec=SWR_STALE_TTL_SEC)
    if not rows:
        return {"ok": True, "city": cid, "curr": curr_u, "total_count": 0, "min_val": 0, "max_val": 1000, "buckets": [], "prices_sample": []}

    vals = []
    enriched_rows = _enrich_flats_bedrooms_batch(rows)
    for rb in enriched_rows:
        if pt_norm == "entire" and _SEPARATE_ROOM_RENTAL_RX.search(f"{rb.get('raw_title') or ''} {rb.get('name') or ''}\n{rb.get('description') or ''}"):
            continue
        if pt_norm == "entire" and eff_rm > 1:
            if bedrooms_only and (int(rb.get("bedrooms") or 0) < eff_rm or not bool(rb.get("bedrooms_verified"))):
                continue
            if not bedrooms_only and int(rb.get("rooms") or 1) < eff_rm:
                continue
        tot = float(rb.get("total_pln") or 0)
        fee = float(rb.get("agency_fee_pln") or 0)
        eff_pln = tot + fee / 4.0
        div = ppl if per_person else 1
        val = (eff_pln / div) * rate
        if val > 0:
            vals.append(int(round(val)))

    if not vals:
        return {"ok": True, "city": cid, "curr": curr_u, "total_count": 0, "min_val": 0, "max_val": 1000, "buckets": [], "prices_sample": []}

    vals.sort()
    n = len(vals)
    p98 = vals[min(n - 1, int(n * 0.98))]
    lo_raw = max(0, (vals[0] // 25) * 25)
    hi_raw = max(lo_raw + 100, ((p98 + 24) // 25) * 25)
    num_buckets = 28
    step = max(1.0, (hi_raw - lo_raw) / num_buckets)
    buckets = []
    for i in range(num_buckets):
        b_lo = lo_raw + i * step
        b_hi = lo_raw + (i + 1) * step
        cnt = sum(1 for v in vals if (v >= b_lo and (v < b_hi or i == num_buckets - 1)))
        buckets.append({"lo": int(round(b_lo)), "hi": int(round(b_hi)), "count": cnt})

    sample = vals if n <= 800 else [vals[int(i * (n - 1) / 799)] for i in range(800)]
    return {
        "ok": True,
        "city": cid,
        "curr": curr_u,
        "total_count": n,
        "min_val": int(lo_raw),
        "max_val": int(hi_raw),
        "buckets": buckets,
        "prices_sample": sample,
    }


class EuroNestHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=APP_DIR, **kwargs)

    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.end_headers()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/img_corners":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                raw_body = self.rfile.read(min(length, 65536)).decode("utf-8", "replace")
                body = json.loads(raw_body) if raw_body.strip() else {}
                urls = body.get("urls") if isinstance(body, dict) else []
            except Exception:
                self._send_json(400, {"ok": False, "error": "Invalid JSON body"})
                return
            self._send_json(200, analyze_image_corners(urls))
            return
        if parsed.path == "/api/translate":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                raw_body = self.rfile.read(min(length, 65536)).decode("utf-8", "replace")
                body = json.loads(raw_body) if raw_body.strip() else {}
                text = str(body.get("text") or "")
                target = str(body.get("target") or "es")
            except Exception:
                self._send_json(400, {"ok": False, "error": "Invalid JSON body"})
                return
            self._send_json(200, translate_text(text, target=target))
            return
        if parsed.path == "/api/config":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                raw_body = self.rfile.read(min(length, 16384)).decode("utf-8", "replace")
                body = json.loads(raw_body) if raw_body.strip() else {}
                if not isinstance(body, dict):
                    raise ValueError("Expected JSON object")
            except Exception:
                self._send_json(400, {"ok": False, "error": "Invalid JSON body"})
                return
            keys_status = save_partner_keys(body)
            # Clear ES/IT/PT pools so newly configured Idealista API takes effect immediately
            for c_id, c_info in EUROPE_CITY_SLUGS.items():
                if c_info.get("cc") in ("ES", "IT", "PT"):
                    clear_city_pools(c_id)
            self._send_json(200, {
                "ok": True,
                "keys": keys_status,
                "db": db_stats(),
                "open_circuits": get_circuit_status(),
            })
            return
        self._send_json(404, {"ok": False, "error": "Not found"})

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/health":
            self._send_json(200, {
                "ok": True,
                "version": "9.0",
                "cache_entries": cache_entry_count(),
                "db": db_stats(),
                "cities_supported": len(EUROPE_CITY_SLUGS),
                "open_circuits": get_circuit_status(),
            })
            return
        if parsed.path == "/api/price_histogram":
            qs = urllib.parse.parse_qs(parsed.query)
            city_q = qs.get("city", ["warsaw"])[0].lower().strip()
            pt_q = qs.get("property_type", ["entire"])[0].strip()
            curr_q = qs.get("curr", ["EUR"])[0].strip()
            try:
                ppl_q = int(qs.get("people", ["3"])[0] or "3")
                min_rm_q = int(qs.get("min_rooms", ["0"])[0] or "0")
            except (ValueError, TypeError):
                ppl_q, min_rm_q = 3, 0
            per_p_q = qs.get("per_person", ["1"])[0].lower() in ("1", "true", "yes")
            bed_only_q = qs.get("bedrooms_only", ["0"])[0].lower() in ("1", "true", "yes")
            self._send_json(200, compute_price_histogram(
                city_id=city_q, property_type=pt_q, people=ppl_q,
                per_person=per_p_q, min_rooms=min_rm_q, bedrooms_only=bed_only_q, curr=curr_q,
            ))
            return
        if parsed.path == "/api/fx/latest":
            self._send_json(200, fetch_fx_latest())
            return
        if parsed.path == "/api/fx":
            qs = urllib.parse.parse_qs(parsed.query)
            base_q = qs.get("base", ["EUR"])[0].strip()
            target_q = qs.get("target", ["PLN"])[0].strip()
            try:
                days_q = int(qs.get("days", ["30"])[0] or "30")
            except (ValueError, TypeError):
                days_q = 30
            self._send_json(200, fetch_fx_series(base=base_q, target=target_q, days=days_q))
            return
        if parsed.path == "/api/listing":
            qs = urllib.parse.parse_qs(parsed.query)
            id_q = qs.get("id", [""])[0].strip()
            flat = get_listing_by_slug_or_id(id_q)
            if not flat:
                self._send_json(404, {"ok": False, "error": "Listing not found"})
                return
            flat = enrich_flats_with_history([flat])[0]
            flat = _enrich_flats_bedrooms_batch([flat])[0]
            self._send_json(200, {"ok": True, "flat": flat})
            return
        if parsed.path == "/api/listing_detail":
            qs = urllib.parse.parse_qs(parsed.query)
            url = qs.get("url", [""])[0].strip()
            target = qs.get("target", ["es"])[0].strip()
            title = qs.get("title", [""])[0].strip()
            self._send_json(200, fetch_listing_detail(url, target=target, title=title))
            return
        if parsed.path == "/api/config":
            self._send_json(200, {
                "ok": True,
                "keys": get_partner_keys_status(),
                "db": db_stats(),
                "open_circuits": get_circuit_status(),
            })
            return
        if parsed.path == "/api/translate":
            qs = urllib.parse.parse_qs(parsed.query)
            text = qs.get("text", [""])[0]
            target = qs.get("target", ["es"])[0]
            self._send_json(200, translate_text(text, target=target))
            return
        if parsed.path == "/api/transit":
            qs = urllib.parse.parse_qs(parsed.query)
            city_id = qs.get("city", [""])[0].lower().strip()
            mode = qs.get("mode", [""])[0].lower().strip()
            try:
                lat_q = float(qs["lat"][0]) if qs.get("lat") and qs["lat"][0] else None
                lng_q = float(qs["lng"][0]) if qs.get("lng") and qs["lng"][0] else None
            except (ValueError, TypeError):
                self._send_json(400, {"ok": False, "error": "Invalid lat/lng"})
                return
            self._send_json(200, fetch_cached_transit(city_id, mode, lat=lat_q, lng=lng_q))
            return
        if parsed.path == "/api/search":
            qs = urllib.parse.parse_qs(parsed.query)
            try:
                city_id = qs.get("city", ["warsaw"])[0].lower().strip()
                lat_q = qs.get("lat", [""])[0].strip()
                lng_q = qs.get("lng", [""])[0].strip()
                cc_q = qs.get("cc", [""])[0].strip().upper()
                name_q = qs.get("name", [""])[0].strip()
                if city_id and city_id not in EUROPE_CITY_SLUGS and lat_q and lng_q:
                    EUROPE_CITY_SLUGS[city_id] = {
                        "cc": cc_q or "EU",
                        "country": "Europe",
                        "name": name_q or city_id.replace("-", " ").title(),
                        "lat": float(lat_q),
                        "lng": float(lng_q),
                        "ha": "", "pepe": "", "spotahome": city_id,
                        "uniplaces": city_id, "flatio": city_id, "erasmusu": city_id,
                        "local_links": [],
                    }
                min_pln = int(qs.get("min_pln", ["0"])[0])
                max_pln = int(qs.get("max_pln", ["9000"])[0])
                min_rooms = int(qs.get("min_rooms", ["0"])[0])
                people = int(qs.get("people", ["1"])[0])
                property_type = qs.get("property_type", ["entire"])[0].strip()
                check_in = qs.get("check_in", [""])[0].strip()
                check_out = qs.get("check_out", [""])[0].strip()
                flex_days = int(qs.get("flex_days", ["0"])[0] or "0")
                refresh = qs.get("refresh", ["0"])[0].lower() in ("1", "true", "yes")
            except (ValueError, TypeError):
                self._send_json(400, {"ok": False, "error": "Invalid query parameters"})
                return
            payload = search_europe_city(
                city_id=city_id,
                min_pln=min_pln,
                max_pln=max_pln,
                min_rooms=min_rooms,
                property_type=property_type,
                people=people,
                check_in=check_in,
                check_out=check_out,
                flex_days=flex_days,
                refresh=refresh,
            )
            self._send_json(200, payload)
            return
        super().do_GET()

    def _send_json(self, code, data):
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8765"))
    srv = ThreadingHTTPServer((host, port), EuroNestHandler)
    print(f"FlatEU v1.0 pan-European server ({len(EUROPE_CITY_SLUGS)} cities, SQLite WAL) running at http://{host}:{port}/index.html")
    srv.serve_forever()
