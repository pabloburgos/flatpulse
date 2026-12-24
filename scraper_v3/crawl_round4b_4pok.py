import os
import re
import ssl
import gzip
import json
import base64
import time
import urllib.request
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
from io import BytesIO
try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    Image = ImageDraw = ImageFont = None

CTX = ssl.create_default_context()
HDRS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "pl-PL,pl;q=0.9,en;q=0.8",
    "Accept-Encoding": "gzip, deflate",
}

SUBURBS = [
    "piaseczno", "ząbki", "zabki", "marki", "łomianki", "lomianki", "pruszków", "pruszkow",
    "piastów", "piastow", "legionowo", "otwock", "józefów", "jozefow", "konstancin",
    "raszyn", "janki", "ożarów", "ozarow", "stare babice", "babice", "zielonka",
    "kobyłka", "kobylka", "wołomin", "wolomin", "sulejówek", "sulejowek", "wiązowna",
    "wiazowna", "niedarzyn", "nadarzyn", "magdalenka", "lesznowola", "mysiadło",
    "józefosław", "jozefoslaw", "julianów", "dawidy", "michałowice", "michalowice",
    "reguły", "bronisze", "nieporęt", "jabłonna", "wieliszew", "grodzisk", "żyrardów",
    "łochów", "siedlce", "radom", "nowy dwór", "mińsk mazowiecki", "płock", "powsin"
]

MAX_TOTAL_PLN = 5955
EUR_RATE = 0.2267

def fetch(url, timeout=16):
    req = urllib.request.Request(url, headers=HDRS)
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as resp:
        data = resp.read()
        if resp.info().get("Content-Encoding") == "gzip":
            data = gzip.decompress(data)
        return resp.status, resp.geturl(), data

def fetch_text(url, timeout=16):
    st, final_url, data = fetch(url, timeout=timeout)
    return st, final_url, data.decode("utf-8", "replace")

def in_warsaw(lat, lng):
    if lat is None or lng is None:
        return True
    try:
        la, lo = float(lat), float(lng)
        return (52.10 <= la <= 52.36) and (20.85 <= lo <= 21.21)
    except Exception:
        return False

def parse_num(s):
    if s is None:
        return None
    if isinstance(s, (int, float)):
        return float(s)
    m = re.search(r"(\d[\d\s]*[\.,]?\d*)", str(s).replace("\xa0", " "))
    if not m:
        return None
    val = m.group(1).replace(" ", "").replace(",", ".")
    try:
        return float(val)
    except Exception:
        return None

def extract_czynsz_from_text(desc, base_pln):
    txt = desc.lower().replace("\xa0", " ")
    # direct mentions of czynsz administracyjny / opłaty administracyjne / wspólnota
    pats = [
        r"(?:czynsz\s*administracyjn\w*|opłat\w*\s*administracyjn\w*|czynsz\s*(?:do\s*)?wspólnot\w*|czynsz\s*(?:do\s*)?spółdzieln\w*|dodatkowo\s*czynsz)\D{0,25}?(\d[\d\s]{2,4})\s*(?:zł|pln)",
        r"(?:\+|plus)\s*(?:czynsz\w*)\D{0,18}?(\d[\d\s]{2,4})\s*(?:zł|pln)",
        r"czynsz\s*(?:wynosi|ok\.?|około|:)\s*(\d[\d\s]{2,4})\s*(?:zł|pln)",
    ]
    for p in pats:
        m = re.search(p, txt)
        if m:
            v = int(m.group(1).replace(" ", ""))
            if 250 <= v <= 2600 and v != base_pln:
                return v
    if re.search(r"(?:czynsz\s*administracyjny\s*(?:w\s*cenie|wliczony)|w\s*cenie\s*(?:najmu\s*)?zawart\w*\s*(?:jest\s*)?czynsz|brak\s*czynszu)", txt):
        return 0
    return None

def parse_appliances_and_flags(title, desc, attrs_text=""):
    full = (title + "\n" + desc + "\n" + attrs_text).lower()
    has_dw = bool(re.search(r"zmywark|dishwasher", full)) and not bool(re.search(r"brak\s+zmywark|bez\s+zmywark|nie\s+ma\s+zmywark", full))
    has_w = bool(re.search(r"pralk|washing\s*machine", full)) and not bool(re.search(r"brak\s+pralk|bez\s+pralk", full))
    unfurn = bool(re.search(r"\b(nieumeblowan|bez\s+mebli|puste\s+mieszkanie|do\s+własnej\s+aranżacji|lokal\s+nieumeblowany)\b", full))
    women_only = bool(re.search(r"(?:tylko|wyłącznie)\s+(?:dla\s+)?(?:pań|dziewczyn|studentek|kobiet|panów|narodowości\s+polskiej)", full))
    room_only = bool(re.search(r"\b(cena\s+za\s+(?:1\s+)?pokój|wynajmę\s+pokój|pokój\s+w\s+mieszkaniu)\b", full))
    no_comm = bool(re.search(r"\b(bez\s+prowizji|0%\s+prowizji|brak\s+prowizji|bezpośrednio\s+od\s+właściciela)\b", full))
    has_comm = bool(re.search(r"\b(pobieramy\s+prowizj|prowizj[aę]\s+(?:biura|agencji)|wynagrodzenie\s+(?:biura|pośrednika)|jednorazow\w+\s+prowizj)\b", full)) and not no_comm
    return {
        "has_dw": has_dw,
        "has_w": has_w,
        "unfurn": unfurn,
        "women_only": women_only,
        "room_only": room_only,
        "no_comm": no_comm,
        "has_comm": has_comm,
    }

def resolve_nuxt(arr, idx, depth=0):
    if depth > 7:
        return idx
    val = arr[idx] if (isinstance(idx, int) and 0 <= idx < len(arr)) else idx
    if isinstance(val, list):
        return [resolve_nuxt(arr, x, depth + 1) for x in val]
    if isinstance(val, dict):
        return {k: resolve_nuxt(arr, v, depth + 1) for k, v in val.items()}
    return val

def decode_morizon_photo_id(pid):
    try:
        pad = pid + "=" * ((4 - len(pid) % 4) % 4)
        dec = base64.b64decode(pad).decode("utf-8", "ignore")
        if dec.startswith("http"):
            return dec
    except Exception:
        pass
    return None

def discover_urls(seen_urls):
    found = {}  # url -> source
    def add(u, src):
        if not u:
            return
        u_clean = u.split("#")[0].strip()
        if src == "otodom":
            u_clean = u_clean.split("?")[0]
        if u_clean in seen_urls or u_clean in found:
            return
        found[u_clean] = src

    # 1. Otodom 4-5 rooms & houses
    print("[1/9] Scanning Otodom 4-5 pokoje & domy...")
    otodom_searches = [
        f"https://www.otodom.pl/pl/wyniki/wynajem/mieszkanie/mazowieckie/warszawa?roomsNumber=%5BFOUR%2CFIVE%5D&priceMax=5500&page={p}"
        for p in range(1, 7)
    ] + [
        f"https://www.otodom.pl/pl/wyniki/wynajem/dom/mazowieckie/warszawa?roomsNumber=%5BTHREE%2CFOUR%2CFIVE%5D&priceMax=5500&page={p}"
        for p in range(1, 4)
    ]
    for su in otodom_searches:
        try:
            _, _, t = fetch_text(su)
            slugs = re.findall(r'"slug":"([^"]+-ID[A-Za-z0-9]+)"', t)
            for s in slugs:
                add(f"https://www.otodom.pl/pl/oferta/{s}", "otodom")
        except Exception as e:
            print("  otodom search err:", e)

    # 2. OLX 4 rooms, keyword 4p/3sypialnie, domy
    print("[2/9] Scanning OLX 4 pokoje / 3 sypialnie / domy...")
    olx_searches = [
        f"https://www.olx.pl/nieruchomosci/mieszkania/wynajem/warszawa/?search%5Bfilter_enum_rooms%5D%5B0%5D=four&search%5Bfilter_float_price%3Ato%5D=5500&page={p}"
        for p in range(1, 6)
    ] + [
        "https://www.olx.pl/nieruchomosci/mieszkania/wynajem/warszawa/q-4-pokoje/?search%5Bfilter_float_price%3Ato%5D=5500",
        "https://www.olx.pl/nieruchomosci/mieszkania/wynajem/warszawa/q-4-niezalezne-pokoje/?search%5Bfilter_float_price%3Ato%5D=5600",
        "https://www.olx.pl/nieruchomosci/mieszkania/wynajem/warszawa/q-cztery-pokoje/?search%5Bfilter_float_price%3Ato%5D=5600",
        "https://www.olx.pl/nieruchomosci/mieszkania/wynajem/warszawa/q-3-sypialnie-salon/?search%5Bfilter_float_price%3Ato%5D=5600",
        "https://www.olx.pl/nieruchomosci/mieszkania/wynajem/warszawa/q-trzy-sypialnie/?search%5Bfilter_float_price%3Ato%5D=5600",
        "https://www.olx.pl/nieruchomosci/domy/wynajem/warszawa/?search%5Bfilter_float_price%3Ato%5D=5600",
    ]
    for su in olx_searches:
        try:
            _, _, t = fetch_text(su)
            for m in re.findall(r'href="(/d/oferta/[^"]+\.html|https://www\.olx\.pl/d/oferta/[^"]+\.html)"', t):
                u = ("https://www.olx.pl" + m) if m.startswith("/") else m
                add(u.split("?")[0], "olx")
        except Exception as e:
            print("  olx search err:", e)

    # 3. Adresowo 4-5p & domy
    print("[3/9] Scanning Adresowo...")
    for su in [
        "https://adresowo.pl/mieszkania/warszawa/4-pokojowe/",
        "https://adresowo.pl/mieszkania/warszawa/4-pokojowe/l2",
        "https://adresowo.pl/mieszkania/warszawa/5-pokojowe/",
        "https://adresowo.pl/domy/warszawa/",
    ]:
        try:
            _, _, t = fetch_text(su)
            for m in re.findall(r'href="(/o/[^"]+)"', t):
                add("https://adresowo.pl" + m.split("?")[0], "adresowo")
        except Exception:
            pass

    # 4. Gethome 4-5p & domy
    print("[4/9] Scanning Gethome...")
    for su in [
        "https://gethome.pl/mieszkania/do-wynajecia/warszawa/?rooms=4&price__lte=5600",
        "https://gethome.pl/mieszkania/do-wynajecia/warszawa/?rooms=4&price__lte=5600&page=2",
        "https://gethome.pl/mieszkania/do-wynajecia/warszawa/?rooms=5&price__lte=5600",
        "https://gethome.pl/domy/do-wynajecia/warszawa/?rooms=4&price__lte=5600",
    ]:
        try:
            _, _, t = fetch_text(su)
            for m in re.findall(r'href="(/oferta/wynajme-[^"]+)"', t):
                add("https://gethome.pl" + m, "gethome")
        except Exception:
            pass

    # 5. Morizon 4p & domy
    print("[5/9] Scanning Morizon...")
    for su in [
        f"https://www.morizon.pl/do-wynajecia/mieszkania/warszawa/?ps%5Bnumber_of_rooms_from%5D=4&ps%5Bprice_to%5D=5600&page={p}"
        for p in range(1, 5)
    ] + ["https://www.morizon.pl/do-wynajecia/domy/warszawa/?ps%5Bnumber_of_rooms_from%5D=4&ps%5Bprice_to%5D=5600"]:
        try:
            _, _, t = fetch_text(su)
            for m in re.findall(r'href="(/oferta/wynajem[^"]+|https://www\.morizon\.pl/oferta/wynajem[^"]+)"', t):
                u = ("https://www.morizon.pl" + m) if m.startswith("/") else m
                add(u.split("?")[0], "morizon")
        except Exception:
            pass

    # 6. Gratka 4p & domy
    print("[6/9] Scanning Gratka...")
    for su in [
        f"https://gratka.pl/nieruchomosci/mieszkania/warszawa/wynajem?liczba-pokoi:od=4&cena-calkowita:do=5600&page={p}"
        for p in range(1, 5)
    ]:
        try:
            _, _, t = fetch_text(su)
            for m in re.findall(r'href="(/nieruchomosci/[^"]+/ob/\d+|https://gratka\.pl/nieruchomosci/[^"]+/ob/\d+)"', t):
                u = ("https://gratka.pl" + m) if m.startswith("/") else m
                add(u.split("?")[0], "gratka")
        except Exception:
            pass

    # 7. Domiporta
    print("[7/9] Scanning Domiporta...")
    for su in [
        f"https://www.domiporta.pl/mieszkanie/wynajem/mazowieckie/warszawa?Rooms.From=4&Price.To=5600&PageNumber={p}"
        for p in range(1, 4)
    ]:
        try:
            _, _, t = fetch_text(su)
            for m in re.findall(r'href="(/nieruchomosci/wynajme-[^"]+|https://www\.domiporta\.pl/nieruchomosci/wynajme-[^"]+)"', t):
                u = ("https://www.domiporta.pl" + m) if m.startswith("/") else m
                # keep only 4+p or unknown room counts, skip explicit dwupokojowe/kawalerka
                if not re.search(r"jednopokojow|dwupokojow|kawaler", u, re.I):
                    add(u.split("?")[0], "domiporta")
        except Exception:
            pass

    # 8. Lento
    print("[8/9] Scanning Lento...")
    for su in [
        f"https://warszawa.lento.pl/nieruchomosci/mieszkania/do-wynajecia.html?page={p}"
        for p in range(1, 5)
    ]:
        try:
            _, _, t = fetch_text(su)
            for m in re.findall(r'href="(https://warszawa\.lento\.pl/[^"]+,\d+\.html)"', t):
                if re.search(r"4-?pok|cztero|5-?pok|3-?pok|sypialn", m, re.I):
                    add(m.split("?")[0], "lento")
        except Exception:
            pass

    # 9. Nieruchomosci-online (filter 4-room/multi-room candidates across first 5 pages)
    print("[9/9] Scanning Nieruchomosci-Online...")
    for su in [
        f"https://warszawa.nieruchomosci-online.pl/szukaj.html?3,mieszkanie,wynajem,,Warszawa&p={p}"
        for p in range(1, 5)
    ]:
        try:
            _, _, t = fetch_text(su)
            # find tiles mentioning 4 pok or >=60 m2
            for block in re.split(r'class="tile[^"]*"', t)[1:]:
                um = re.search(r'href="(https://warszawa\.nieruchomosci-online\.pl/(?:mieszkanie|nowe-mieszkanie|dom)[^"]+\.html)"', block)
                if um and re.search(r"(?:4|5)\s*pok", block, re.I):
                    add(um.group(1).split("?")[0], "nieronline")
        except Exception:
            pass

    by_src = {}
    for u, s in found.items():
        by_src[s] = by_src.get(s, 0) + 1
    print("Discovered unseen URLs:", len(found), by_src)
    return list(found.items())

def parse_otodom(url):
    st, _, t = fetch_text(url)
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', t, re.S)
    if not m:
        return None
    data = json.loads(m.group(1))
    ad = data.get("props", {}).get("pageProps", {}).get("ad")
    if not ad:
        return None
    if ad.get("status") and ad.get("status") != "active":
        return None
    chars = {c.get("key"): c.get("value") for c in ad.get("characteristics", [])}
    title = ad.get("title", "")
    desc = re.sub(r"<[^>]+>", "\n", ad.get("description", ""))
    rooms = parse_num(chars.get("rooms_num"))
    m2 = parse_num(chars.get("m"))
    base = parse_num(chars.get("price"))
    rent = parse_num(chars.get("rent"))
    floor = chars.get("floor_no", "")
    loc = ad.get("location", {}) or {}
    coords = loc.get("coordinates", {}) or {}
    lat, lng = coords.get("latitude"), coords.get("longitude")
    addr = loc.get("address", {}) or {}
    district = (addr.get("district") or {}).get("name", "")
    subdistrict = (addr.get("subdistrict") or {}).get("name", "")
    street = (addr.get("street") or {}).get("name", "")
    city = (addr.get("city") or {}).get("name", "")
    if city and "warszawa" not in city.lower():
        return None
    photos = [p.get("large") or p.get("medium") for p in ad.get("images", []) if (p.get("large") or p.get("medium"))]
    seller_type = "agency" if (ad.get("advertiserType") or "").lower() == "agency" else "private"
    attrs_txt = " ".join(str(x) for x in [ad.get("features", []), ad.get("featuresByCategory", [])])
    return {
        "source": "otodom", "seller_type": seller_type, "url": url, "title": title,
        "district": district or subdistrict, "street": street, "lat": lat, "lng": lng,
        "rooms": rooms, "area_m2": m2, "floor": str(floor), "base_pln": base,
        "struct_czynsz": rent, "photos": photos[:15], "description": desc, "attrs": attrs_txt
    }

def parse_olx(url):
    st, final_u, t = fetch_text(url)
    if "otodom.pl" in final_u:
        return parse_otodom(final_u.split("?")[0])
    m = re.search(r'window\.__PRERENDERED_STATE__\s*=\s*"((?:\\.|[^"\\])*)"', t)
    if not m:
        return None
    raw = json.loads('"' + m.group(1) + '"')
    state = json.loads(raw)
    ad = (state.get("ad") or {}).get("ad") or {}
    if not ad or not ad.get("isActive", True):
        return None
    ext = ad.get("externalUrl") or ""
    if "otodom.pl" in ext:
        return None  # dedup, Otodom crawled directly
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
    if loc.get("cityName") and "warszawa" not in loc["cityName"].lower():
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
        "floor": str(pv("floor_select") or ""), "base_pln": base, "struct_czynsz": rent,
        "photos": photos[:15], "description": desc, "attrs": attrs_txt
    }

def parse_morizon_or_gratka(url, src):
    _, _, t = fetch_text(url)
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
    res = {k: resolve_nuxt(arr, v, 0) for k, v in prop_obj.items() if k in ("title", "description", "price", "location", "numberOfRoomsCount", "numberOfRooms", "area", "floorFormatted", "photos", "equipments", "detailedInformation", "contact", "utilities")}
    loc = res.get("location") or {}
    loc_list = " ".join(str(x) for x in (loc.get("location") or []))
    if loc_list and "warszawa" not in loc_list.lower():
        return None
    center = (loc.get("map") or {}).get("center") or {}
    lat, lng = center.get("latitude"), center.get("longitude")
    price_obj = res.get("price") or {}
    base = parse_num(price_obj.get("amount") if isinstance(price_obj, dict) else price_obj)
    rooms = parse_num(res.get("numberOfRoomsCount") or res.get("numberOfRooms"))
    area_obj = res.get("area") or {}
    m2 = parse_num(area_obj.get("total") if isinstance(area_obj, dict) else area_obj)
    # decode clean gallery from prop_obj photos ONLY (never sidebar!)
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
        "rooms": rooms, "area_m2": m2, "floor": str(res.get("floorFormatted") or ""),
        "base_pln": base, "struct_czynsz": None, "photos": photos[:15],
        "description": desc, "attrs": attrs
    }

def parse_gethome(url):
    _, _, t = fetch_text(url)
    m = re.search(r'window\.__INITIAL_STATE__\s*=\s*(\{.*?\});?\s*(?:</script>|window\.)', t, re.S)
    if not m:
        return None
    st = json.loads(m.group(1))
    off = ((st.get("offer") or {}).get("offer")) or {}
    if not off or not off.get("is_active", True):
        return None
    prop = off.get("property") or {}
    price = off.get("price") or {}
    curr = str((price.get("currency") if isinstance(price, dict) else "") or off.get("currency") or "pln").strip().lower()
    raw_base = parse_num(price.get("total") if isinstance(price, dict) else price)
    raw_czynsz = parse_num(prop.get("administrative_fee") or prop.get("rent"))
    if raw_base:
        if curr in ("eur", "€"):
            base = int(round(raw_base / EUR_RATE))
        elif curr in ("usd", "$"):
            base = int(round(raw_base * 4.0))
        else:
            base = raw_base
    else:
        base = raw_base
    if raw_czynsz and curr in ("eur", "€") and raw_czynsz < 1200:
        struct_czynsz = int(round(raw_czynsz / EUR_RATE))
    elif raw_czynsz and curr in ("usd", "$") and raw_czynsz < 1200:
        struct_czynsz = int(round(raw_czynsz * 4.0))
    else:
        struct_czynsz = raw_czynsz
    coords = off.get("coordinates") or {}
    lat = coords.get("lat") or coords.get("latitude")
    lng = coords.get("lon") or coords.get("lng") or coords.get("longitude")
    rooms = parse_num(prop.get("rooms"))
    title = off.get("title") or off.get("name") or ""
    m2 = parse_num(prop.get("area") or prop.get("usable_area") or prop.get("surface") or off.get("area"))
    if not m2:
        m2_m = re.search(r"(\d+(?:[.,]\d+)?)\s*m(?:2|²)", title, re.I)
        if m2_m:
            m2 = parse_num(m2_m.group(1))
    if not m2 and isinstance(price, dict):
        p_tot = parse_num(price.get("total"))
        p_sqm = parse_num(price.get("per_sqm"))
        if p_tot and p_sqm and p_sqm > 0:
            m2 = round(p_tot / p_sqm, 1)
    desc = re.sub(r"<[^>]+>", "\n", str(off.get("description") or ""))
    # collect all unique media/ paths from HTML + pictures array
    pics = []
    for p in (off.get("pictures") or []):
        if isinstance(p, str):
            pics.append(p)
        elif isinstance(p, dict):
            u = p.get("url") or p.get("original") or p.get("large") or ""
            if u:
                pics.append(u)
    for mp in re.findall(r'https://thumbs\.gethome\.pl/[^"\'\s>]*500x0/[^"\'\s>]+|https://media\.gethome\.pl/[^"\'\s>]+', t):
        pics.append(mp)
    # deduplicate by basename hash
    clean_pics, seen_b = [], set()
    for p in pics:
        bn = p.split("/")[-1]
        if bn not in seen_b and not re.search(r"logo|avatar|agent", p, re.I):
            seen_b.add(bn)
            clean_pics.append(p)
    attrs = json.dumps(prop, ensure_ascii=False)
    return {
        "source": "gethome", "seller_type": "private" if off.get("is_private") else "agency",
        "url": url, "title": title, "district": str(prop.get("location") or ""),
        "street": str(prop.get("street") or ""), "lat": lat, "lng": lng,
        "rooms": rooms, "area_m2": m2, "floor": str(prop.get("floor") or ""),
        "base_pln": base, "struct_czynsz": struct_czynsz,
        "photos": clean_pics[:15], "description": desc, "attrs": attrs
    }

def parse_adresowo(url):
    _, _, t = fetch_text(url)
    if re.search(r"ogłoszenie nieaktualne|strona nie została znaleziona", t, re.I):
        return None
    title_m = re.search(r"<h1[^>]*>(.*?)</h1>", t, re.S)
    title = re.sub(r"<[^>]+>", " ", title_m.group(1)).strip() if title_m else ""
    desc_m = re.search(r'class="offer-description[^"]*"[^>]*>(.*?)</div>', t, re.S)
    desc = re.sub(r"<[^>]+>", "\n", desc_m.group(1)).strip() if desc_m else ""
    if not desc:
        dm2 = re.search(r'<meta\s+name="description"\s+content="([^"]+)"', t)
        desc = dm2.group(1) if dm2 else ""
    pr_m = re.search(r'Cena[^0-9]*([\d\s]+)\s*zł|(\d[\d\s]{2,4})\s*zł\s*/\s*mies', t, re.I)
    base = parse_num(pr_m.group(1) or pr_m.group(2)) if pr_m else None
    rm_m = re.search(r"(\d+)\s*pok", title + " " + desc, re.I)
    rooms = int(rm_m.group(1)) if rm_m else None
    ar_m = re.search(r"(\d+(?:[,\.]\d+)?)\s*m²", title + " " + t[:5000])
    m2 = parse_num(ar_m.group(1)) if ar_m else None
    lat_m = re.search(r'lat["\']?\s*[:=]\s*([0-9]{2}\.[0-9]+)', t)
    lng_m = re.search(r'(?:lon|lng)["\']?\s*[:=]\s*([0-9]{2}\.[0-9]+)', t)
    photos = list(dict.fromkeys(re.findall(r'https://static\.adresowo\.pl/[^"\'\s>]+\.(?:jpg|jpeg|webp)', t)))
    photos = [p for p in photos if "/s/" not in p and "thumb" not in p.lower()][:15]
    return {
        "source": "adresowo", "seller_type": "private", "url": url, "title": title,
        "district": "", "street": "", "lat": float(lat_m.group(1)) if lat_m else None,
        "lng": float(lng_m.group(1)) if lng_m else None, "rooms": rooms, "area_m2": m2,
        "floor": "", "base_pln": base, "struct_czynsz": None, "photos": photos,
        "description": desc, "attrs": ""
    }

def parse_generic_html(url, src):
    _, _, t = fetch_text(url)
    title_m = re.search(r"<h1[^>]*>(.*?)</h1>", t, re.S)
    title = re.sub(r"<[^>]+>", " ", title_m.group(1)).strip() if title_m else ""
    if not title:
        return None
    if re.search(r"ogłoszenie\s*(?:zakończone|nieaktualne|wygasło)", t, re.I):
        return None
    ld_txt = "\n".join(re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', t, re.S))
    desc = ""
    for p in [r'<div[^>]*id="offer-description"[^>]*>(.*?)</div>', r'<div[^>]*class="[^"]*(?:description|ad-desc|offer__description)[^"]*"[^>]*>(.*?)</div>', r'"description"\s*:\s*"((?:\\.|[^"\\])+)"']:
        dm = re.search(p, t, re.S)
        if dm:
            desc = re.sub(r"<[^>]+>", "\n", dm.group(1))
            if len(desc) > 80:
                break
    rooms_m = re.search(r"(?:Liczba\s*pokoi|Pokoje)[^0-9]{0,25}(\d+)", t, re.I) or re.search(r"(\d+)\s*pok", title, re.I)
    rooms = int(rooms_m.group(1)) if rooms_m else None
    m2_m = re.search(r"(?:Powierzchnia)[^0-9]{0,25}(\d+(?:[,\.]\d+)?)\s*m", t, re.I) or re.search(r"(\d+(?:[,\.]\d+)?)\s*m²", title)
    m2 = parse_num(m2_m.group(1)) if m2_m else None
    pr_m = re.search(r'"price"\s*:\s*"?(\d+(?:\.\d+)?)"?', ld_txt + t) or re.search(r"(\d[\d\s]{2,4})\s*zł", title + " " + desc)
    base = parse_num(pr_m.group(1)) if pr_m else None
    lat_m = re.search(r'"?(?:lat|latitude)"?\s*:\s*([0-9]{2}\.[0-9]+)', t)
    lng_m = re.search(r'"?(?:lng|lon|longitude)"?\s*:\s*([0-9]{2}\.[0-9]+)', t)
    if src == "lento":
        imgs = list(dict.fromkeys(re.findall(r'https://st-lento\.pl/adpics/(?:original|large)/[^"\'\s>]+\.jpg', t)))
    elif src == "nieronline":
        imgs = list(dict.fromkeys(re.findall(r'https://i\.st-nieruchomosci-online\.pl/[^"\'\s>]+\.jpg', t)))
        imgs = [x for x in imgs if "contact" not in x and "logo" not in x]
    else:
        imgs = list(dict.fromkeys(re.findall(r'https://[^"\'\s>]*domiporta[^"\'\s>]+\.(?:jpg|jpeg|webp)', t)))
    return {
        "source": src, "seller_type": "private" if re.search(r"bezpośrednio|prywatn", t, re.I) else "agency",
        "url": url, "title": title, "district": "", "street": "",
        "lat": float(lat_m.group(1)) if lat_m else None,
        "lng": float(lng_m.group(1)) if lng_m else None,
        "rooms": rooms, "area_m2": m2, "floor": "", "base_pln": base,
        "struct_czynsz": None, "photos": imgs[:15], "description": desc, "attrs": ""
    }

def process_url(args):
    url, src = args
    try:
        if src == "otodom":
            return parse_otodom(url)
        elif src == "olx":
            return parse_olx(url)
        elif src in ("morizon", "gratka"):
            return parse_morizon_or_gratka(url, src)
        elif src == "gethome":
            return parse_gethome(url)
        elif src == "adresowo":
            return parse_adresowo(url)
        else:
            return parse_generic_html(url, src)
    except Exception:
        return None

def make_contact_sheet(item, out_path):
    photos = item["photos"][:15]
    thumbs = []
    def dl(idx_u):
        idx, u = idx_u
        try:
            _, _, data = fetch(u, timeout=12)
            im = Image.open(BytesIO(data)).convert("RGB")
            im.thumbnail((420, 315))
            return idx, im
        except Exception:
            return idx, None

    with ThreadPoolExecutor(max_workers=6) as ex:
        res = list(ex.map(dl, enumerate(photos)))
    res = [(i, im) for i, im in res if im is not None]
    if len(res) < 5:
        return 0
    cols = 4
    rows = (len(res) + cols - 1) // cols
    cell_w, cell_h = 430, 330
    header_h = 95
    canvas = Image.new("RGB", (cols * cell_w, header_h + rows * cell_h), (24, 24, 28))
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 18)
        font_sm = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 15)
    except Exception:
        font = ImageFont.load_default()
        font_sm = font

    hdr1 = f"{item['sheet_id']} | {item['rooms']}P | {item['source']} | {'0%?' if item['no_comm'] else item['seller_type'].upper()} | {item['area_m2']}m2 | tot={item['total_pln']} PLN ({item['eur_p']} E/p)"
    hdr2 = item["title"][:115]
    hdr3 = item["url"]
    draw.text((12, 10), hdr1, fill=(255, 220, 90), font=font)
    draw.text((12, 38), hdr2, fill=(235, 235, 240), font=font_sm)
    draw.text((12, 64), hdr3, fill=(130, 190, 255), font=font_sm)

    for pos, (orig_idx, im) in enumerate(res):
        r, c = pos // cols, pos % cols
        x0, y0 = c * cell_w + 5, header_h + r * cell_h + 5
        canvas.paste(im, (x0, y0))
        draw.rectangle([x0 + 4, y0 + 4, x0 + 48, y0 + 30], fill=(0, 0, 0))
        draw.text((x0 + 8, y0 + 7), f"[{orig_idx}]", fill=(255, 230, 80), font=font_sm)

    canvas.save(out_path, "JPEG", quality=84)
    return len(res)

def _extract_seen_urls(obj, seen_set):
    if isinstance(obj, list):
        for el in obj:
            if isinstance(el, dict) and el.get("url"):
                seen_set.add(el["url"].split("?")[0].rstrip("/"))
            elif isinstance(el, str) and el.startswith("http"):
                seen_set.add(el.split("?")[0].rstrip("/"))
    elif isinstance(obj, dict):
        for v in obj.values():
            _extract_seen_urls(v, seen_set)

def main():
    seen = set()
    with open("all_apts_v2.json", "r", encoding="utf-8") as f:
        _extract_seen_urls(json.load(f), seen)
    if os.path.exists("scraper_v3/r4_visual_queue.json"):
        with open("scraper_v3/r4_visual_queue.json", "r", encoding="utf-8") as f:
            _extract_seen_urls(json.load(f), seen)

    candidates = discover_urls(seen)
    print(f"Fetching {len(candidates)} unseen candidate details across 9 portals...")
    parsed = []
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = [ex.submit(process_url, c) for c in candidates]
        for fut in as_completed(futs):
            r = fut.result()
            if r:
                parsed.append(r)

    print(f"Successfully parsed {len(parsed)} active Warsaw listings. Filtering for 4+ rooms & strict criteria...")
    shortlist = []
    seen_urls = set()
    for p in parsed:
        u = p["url"].split("?")[0].rstrip("/")
        if u in seen_urls or u in seen:
            continue
        seen_urls.add(u)
        title_desc = (p["title"] + "\n" + p["description"]).lower()
        if any(sb in (p["district"] + " " + title_desc) for sb in SUBURBS):
            continue
        if not in_warsaw(p["lat"], p["lng"]):
            continue
        rooms = p["rooms"]
        is_4p = (rooms is not None and rooms >= 4) or bool(re.search(r"\b(4\s*(?:pok|niezależn\w*\s*pok|oddzieln\w*\s*pok)|cztery\s*pok|3\s*sypialn\w*\s*\+\s*salon|3\s*niezależne\s*sypialnie\s*oraz\s*salon)\b", title_desc))
        if not is_4p:
            continue
        # must have at least 7 photos? Allow >=6 photos in case of high precision, prefer >=7
        if len(p["photos"]) < 6:
            continue
        flags = parse_appliances_and_flags(p["title"], p["description"], p["attrs"])
        if flags["unfurn"] or flags["women_only"] or flags["room_only"]:
            continue
        if not flags["has_dw"] or not flags["has_w"]:
            continue
        base = p["base_pln"]
        if not base or base < 1500 or base > 5600:
            continue
        parsed_cz = extract_czynsz_from_text(p["description"], base)
        cz = p["struct_czynsz"] if (p["struct_czynsz"] and p["struct_czynsz"] > 0) else parsed_cz
        if cz is None:
            cz = 0
        media = 250 if cz > 0 else 650
        # Add rough commission proration only if explicitly mentioned >= 50%? Here check budget cap strictly
        total_pln = round(base + cz + media)
        if total_pln > MAX_TOTAL_PLN:
            continue
        eur_p = round((total_pln / 3.0) * EUR_RATE, 2)
        item = {
            "source": p["source"],
            "seller_type": p["seller_type"],
            "no_comm": flags["no_comm"],
            "url": p["url"],
            "title": p["title"],
            "district": p["district"],
            "street": p["street"],
            "lat": p["lat"],
            "lng": p["lng"],
            "rooms": int(rooms) if rooms else 4,
            "area_m2": p["area_m2"],
            "floor": p["floor"],
            "base_pln": int(base),
            "czynsz_pln": int(cz),
            "media_pln": int(media),
            "total_pln": int(total_pln),
            "eur_p": eur_p,
            "photos": p["photos"][:15],
            "description": p["description"],
        }
        shortlist.append(item)

    shortlist.sort(key=lambda x: (not x["no_comm"], x["total_pln"]))
    with open("scraper_v3/round4b_4pok_shortlist.json", "w", encoding="utf-8") as f:
        json.dump(shortlist, f, ensure_ascii=False, indent=2)

    os.makedirs("scraper_v3/sheets_r4b", exist_ok=True)
    # clean old files in sheets_r4b if any
    for fn in os.listdir("scraper_v3/sheets_r4b"):
        os.remove(os.path.join("scraper_v3/sheets_r4b", fn))

    queue = []
    for idx, item in enumerate(shortlist, 1):
        sid = f"R4B_{idx:02d}"
        item["sheet_id"] = sid
        out_p = f"scraper_v3/sheets_r4b/{sid}.jpg"
        n_ok = make_contact_sheet(item, out_p)
        if n_ok >= 5:
            item["sheet_path"] = out_p
            item["valid_imgs"] = n_ok
            queue.append(item)

    with open("scraper_v3/r4b_visual_queue.json", "w", encoding="utf-8") as f:
        json.dump(queue, f, ensure_ascii=False, indent=2)

    by_src = {}
    for x in queue:
        by_src[x["source"]] = by_src.get(x["source"], 0) + 1
    print(f"Round 4b DONE: {len(shortlist)} shortlisted -> {len(queue)} contact sheets rendered in scraper_v3/sheets_r4b/ | by source: {by_src}")

if __name__ == "__main__":
    main()
