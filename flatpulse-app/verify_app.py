"""EuroNest V9 End-to-End Verification Suite (Headless Chrome CDP)."""
import argparse
import base64
import json
import os
import re
import socket
import struct
import subprocess
import tempfile
import time
import urllib.request


def ws_connect(url):
    rest = url[5:]
    hostport, path = rest.split("/", 1)
    host, port = hostport.split(":")
    s = socket.create_connection((host, int(port)), timeout=20)
    key = base64.b64encode(os.urandom(16)).decode()
    s.sendall((
        f"GET /{path} HTTP/1.1\r\nHost: {hostport}\r\n"
        f"Upgrade: websocket\r\nConnection: Upgrade\r\n"
        f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n"
    ).encode())
    resp = b""
    while b"\r\n\r\n" not in resp:
        resp += s.recv(4096)
    return s


def ws_send(s, text):
    data = text.encode("utf-8")
    mask = os.urandom(4)
    header = bytearray([0x81])
    n = len(data)
    if n < 126:
        header.append(0x80 | n)
    elif n < 65536:
        header.append(0x80 | 126)
        header += struct.pack("!H", n)
    else:
        header.append(0x80 | 127)
        header += struct.pack("!Q", n)
    header += mask
    s.sendall(header + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))


def ws_recv(s):
    def read_exact(n):
        buf = b""
        while len(buf) < n:
            c = s.recv(n - len(buf))
            if not c:
                raise EOFError()
            buf += c
        return buf

    while True:
        b1, b2 = read_exact(2)
        op, m, n = b1 & 0x0F, b2 & 0x80, b2 & 0x7F
        if n == 126:
            n = struct.unpack("!H", read_exact(2))[0]
        elif n == 127:
            n = struct.unpack("!Q", read_exact(8))[0]
        mask = read_exact(4) if m else None
        payload = read_exact(n)
        if mask:
            payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        if op == 1:
            return payload.decode("utf-8", errors="replace")
        elif op == 8:
            raise EOFError()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--shots-dir", default="")
    args = parser.parse_args()

    html = open("flatpulse-app/index.html", encoding="utf-8").read()
    js = open("flatpulse-app/app.js", encoding="utf-8").read()
    html_ids = set(re.findall(r'id="([^"]+)"', html))
    js_dyn_ids = set(re.findall(r'id="([^"]+)"', js))
    js_refs = set(re.findall(r"\$\('([A-Za-z0-9_-]+)'\)", js))
    missing = js_refs - (html_ids | js_dyn_ids)
    assert not missing, f"Missing DOM IDs: {missing}"
    assert 'id="cityPreviewList"' not in html
    assert 'id="liveStatusBanner"' not in html

    shots_dir = args.shots_dir or os.path.abspath("flatpulse-app")
    os.makedirs(shots_dir, exist_ok=True)

    chrome = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    tmp_dir = tempfile.mkdtemp(prefix="en_cdp9_")
    port = 9315
    url = "file:///C:/Users/dam/Documents/antigravity/zealous-hypatia/varsovia_minimal_app.html"
    proc = subprocess.Popen([
        chrome, "--headless=new", f"--remote-debugging-port={port}",
        f"--user-data-dir={tmp_dir}", "--no-first-run", "--disable-gpu",
        "--window-size=1440,900", url,
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    try:
        page = None
        for _ in range(40):
            try:
                targets = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/json", timeout=2).read())
                page = next((t for t in targets if t.get("type") == "page"), None)
                if page:
                    break
            except Exception:
                time.sleep(0.25)
        assert page, "Chrome CDP page target not found"

        ws = ws_connect(page["webSocketDebuggerUrl"])
        errors = []
        _mid = [0]

        def cdp(method, params=None):
            _mid[0] += 1
            mid = _mid[0]
            ws_send(ws, json.dumps({"id": mid, "method": method, "params": params or {}}))
            while True:
                msg = json.loads(ws_recv(ws))
                m = msg.get("method")
                if m == "Runtime.exceptionThrown":
                    errors.append({"type": "exception", "details": msg["params"].get("exceptionDetails", {})})
                elif m == "Runtime.consoleAPICalled" and msg["params"].get("type") == "error":
                    errors.append({"type": "console.error", "args": msg["params"].get("args", [])})
                if msg.get("id") == mid:
                    return msg.get("result", {})

        def eval_js(expr):
            res = cdp("Runtime.evaluate", {"expression": expr, "returnByValue": True})
            if res.get("exceptionDetails"):
                raise RuntimeError(f"eval_js error: {res['exceptionDetails']}")
            return res.get("result", {}).get("value")

        def save_shot(filename):
            out = os.path.join(shots_dir, filename)
            shot = cdp("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": False})
            with open(out, "wb") as f:
                f.write(base64.b64decode(shot["data"]))
            return out

        def wait_scanner_hidden(max_s=60):
            for _ in range(int(max_s / 0.2)):
                if eval_js("document.getElementById('scannerOverlay').classList.contains('hidden')"):
                    return True
                time.sleep(0.2)
            return False

        def wait_images(n=4, max_s=6):
            for _ in range(int(max_s / 0.35)):
                ok = eval_js(f"""(() => {{
                  const imgs = Array.from(document.querySelectorAll('#cardsGrid .apt-card img')).slice(0, 6);
                  if (!imgs.length) return true;
                  return imgs.filter(im => im.complete && im.naturalWidth > 0).length >= Math.min({n}, imgs.length);
                }})()""")
                if ok:
                    return
                time.sleep(0.35)

        cdp("Page.enable")
        cdp("Runtime.enable")
        cdp("Emulation.setDeviceMetricsOverride", {
            "width": 1440, "height": 900, "deviceScaleFactor": 1, "mobile": False
        })
        time.sleep(1.5)

        # 1. Equal-treatment #cityPopover (no Live badge, no #cityPreviewList)
        eval_js("document.getElementById('citySearchInput').focus();")
        time.sleep(0.2)
        city_pop = eval_js("""(() => {
          const pop = document.getElementById('cityPopover');
          const txt = pop.innerText;
          return {
            hasPreview: !!document.getElementById('cityPreviewList'),
            hasLiveBadge: /\\bLive\\b/.test(txt),
            hasMejores: /MEJORES PISOS VERIFICADOS/i.test(txt),
            rowCount: pop.querySelectorAll('[data-city-id]').length,
          };
        })()""")
        assert not city_pop["hasPreview"] and not city_pop["hasLiveBadge"] and not city_pop["hasMejores"] and city_pop["rowCount"] >= 8, f"Bad #cityPopover: {city_pop}"

        # 2. Rich #guestsPopover (rooms group Auto(N+)/1+..5+, people up to 8, quick filters)
        eval_js("document.getElementById('guestsSeg').click();")
        time.sleep(0.2)
        # Click + several times to verify cap is 8
        eval_js("for (let i=0;i<7;i++) document.getElementById('peoplePlusBtn').click();")
        time.sleep(0.1)
        guests_max = eval_js("document.getElementById('peopleStepperVal').textContent.trim()")
        assert guests_max == "8", f"Expected people cap 8, got {guests_max}"
        # Reset back to 3 people
        eval_js("for (let i=0;i<5;i++) document.getElementById('peopleMinusBtn').click();")
        time.sleep(0.15)
        guests_info = eval_js("""(() => ({
          roomsText: document.getElementById('guestsRoomsGroup')?.innerText || '',
          hasNoComm: !!document.getElementById('gNoCommBtn'),
          hasDw: !!document.getElementById('gDwBtn'),
          hasWash: !!document.getElementById('gWashBtn'),
        }))()""")
        assert "Auto (3+)" in guests_info["roomsText"] and "5+" in guests_info["roomsText"], f"Bad rooms group: {guests_info}"
        assert guests_info["hasNoComm"] and guests_info["hasDw"] and guests_info["hasWash"], f"Missing quick filters in #guestsPopover: {guests_info}"
        shot_landing = save_shot("landing_guests_v9.png")

        # 3. Search BARCELONA (3 people, entire flat, No limit) + check anchored filters popover
        eval_js("document.getElementById('budgetSeg').click();")
        time.sleep(0.15)
        eval_js("document.querySelector('[data-budget-preset=\"9999\"]').click();")
        time.sleep(0.1)
        eval_js("""(() => {
          const inp = document.getElementById('citySearchInput');
          inp.focus(); inp.value = 'barcelona';
          inp.dispatchEvent(new Event('input', { bubbles: true }));
        })()""")
        time.sleep(0.15)
        eval_js("document.querySelector('[data-city-id=\"barcelona\"]').click();")
        time.sleep(0.1)
        eval_js("document.getElementById('heroSearchBtn').click();")
        assert wait_scanner_hidden(60), "Barcelona scanner did not finish"
        wait_images(4, 5)

        exp_check = eval_js("""(() => {
          const banner = document.getElementById('liveStatusBanner');
          const strip = document.getElementById('partnerLinksStrip');
          const pane = document.getElementById('cardsPane');
          const grid = document.getElementById('cardsGrid');
          const afterGrid = !!(strip && grid && (grid.compareDocumentPosition(strip) & Node.DOCUMENT_POSITION_FOLLOWING));
          const cards = pane.querySelectorAll('.apt-card').length;
          return { noBanner: !banner, afterGrid, cards };
        })()""")
        assert exp_check["noBanner"] and exp_check["afterGrid"] and exp_check["cards"] >= 10, f"Explorer layout check failed: {exp_check}"

        # Open anchored filters popover & verify geometry (no full-screen backdrop!)
        eval_js("document.getElementById('openFiltersBtn').click();")
        time.sleep(0.2)
        pop_geom = eval_js("""(() => {
          const btn = document.getElementById('openFiltersBtn').getBoundingClientRect();
          const el = document.getElementById('filtersDrawer');
          const r = el.getBoundingClientRect();
          const cs = getComputedStyle(el);
          return {
            hidden: el.classList.contains('hidden'),
            w: r.width, h: r.height, top: r.top, left: r.left,
            btnBottom: btn.bottom,
            pos: cs.position,
            isFullScreen: r.width >= window.innerWidth * 0.9 && r.height >= window.innerHeight * 0.9,
            hasBackdropClass: el.classList.contains('drawer-backdrop'),
          };
        })()""")
        assert not pop_geom["hidden"] and not pop_geom["isFullScreen"] and pop_geom["top"] >= pop_geom["btnBottom"] - 6, f"Filters popover not anchored: {pop_geom}"
        shot_bcn = save_shot("barcelona_filters_v9.png")
        eval_js("document.getElementById('openFiltersBtn').click();")  # close toggle
        time.sleep(0.15)

        # 4. Search VALENCIA (3+ entire) -> multi-portal check
        eval_js("document.getElementById('cspCityBtn').click();")
        time.sleep(0.2)
        eval_js("""(() => {
          const inp = document.getElementById('citySearchInput');
          inp.focus(); inp.value = 'valencia';
          inp.dispatchEvent(new Event('input', { bubbles: true }));
        })()""")
        time.sleep(0.15)
        eval_js("document.querySelector('[data-city-id=\"valencia\"]').click();")
        time.sleep(0.1)
        eval_js("document.getElementById('heroSearchBtn').click();")
        assert wait_scanner_hidden(60), "Valencia scanner did not finish"
        wait_images(4, 5)
        val_info = eval_js("""(() => {
          const cards = Array.from(document.querySelectorAll('#cardsGrid .apt-card'));
          const provs = new Set();
          for (const c of cards) {
            const b = c.querySelector('.platform-badge, .card-platform, .plat-badge, .badge-plat');
            provs.add(b ? b.textContent.trim() : c.innerText.split('\\n')[0].trim());
          }
          return { count: cards.length, providers: Array.from(provs) };
        })()""")
        assert val_info["count"] >= 15 and len(val_info["providers"]) >= 2, f"Valencia multi-portal check failed: {val_info}"
        shot_val = save_shot("valencia_v9.png")

        # 5. Open a Pisos.com listing detail page -> no 0 min (), no blank Electrodomésticos, unclipped ES badge, full description
        opened = eval_js("""(() => {
          const cards = Array.from(document.querySelectorAll('#cardsGrid .apt-card'));
          const target = cards.find(c => /Pisos\\.com/i.test(c.innerText)) || cards[0];
          if (!target) return false;
          (target.querySelector('[data-open-apt]') || target.querySelector('.apt-title') || target).click();
          return true;
        })()""")
        assert opened
        detail = None
        for _ in range(35):
            time.sleep(0.35)
            detail = eval_js("""(() => {
              const tEl = document.getElementById('listingDescTranslatedBody');
              const oEl = document.getElementById('listingDescOriginal');
              const hdr = document.querySelector('.desc-card-hdr');
              const pill = document.querySelector('.desc-lang-pill');
              if (!tEl || !oEl || !hdr || !pill) return { ready: false };
              const tTxt = tEl.textContent.trim();
              const oTxt = oEl.textContent.trim();
              const loading = /traduciendo|translating/i.test(tTxt);
              const hr = hdr.getBoundingClientRect();
              const pr = pill.getBoundingClientRect();
              const bodyTxt = document.getElementById('listingMainContent')?.innerText || '';
              return {
                ready: !loading && tTxt.length > 40 && oTxt.length > 40,
                tLen: tTxt.length,
                oLen: oTxt.length,
                pillUnclipped: pr.right <= hr.right + 1.5 && pr.width > 12,
                hasZeroMin: /0\\s*min\\s*\\(\\s*\\)/.test(bodyTxt),
                hasEmptyAppl: Array.from(document.querySelectorAll('.feat-tile, .feature-item, .listing-feat')).some(el => /Electrodom/i.test(el.innerText) && el.innerText.trim().split('\\n').filter(Boolean).length <= 1),
              };
            })()""")
            if detail and detail.get("ready"):
                break
        assert detail and detail.get("ready"), f"Detail failed to load: {detail}"
        assert detail["pillUnclipped"], f"ES pill clipped: {detail}"
        assert not detail["hasZeroMin"], f"Found 0 min () tile: {detail}"
        assert not detail["hasEmptyAppl"], f"Found blank Electrodomésticos tile: {detail}"
        eval_js("document.getElementById('listingDescTranslated')?.scrollIntoView({ behavior: 'instant', block: 'center' });")
        time.sleep(0.25)
        shot_detail = save_shot("listing_detail_v9.png")

        assert not errors, f"Console/JS errors: {errors}"

        print("EURONEST V9 VERIFY_APP PASSED!")
        print(f"  DOM_IDs={len(js_refs)} | errors=0 | cityPop={city_pop} | guestsMax={guests_max}")
        print(f"  EXP_LAYOUT={exp_check} | FILTERS_POP={pop_geom}")
        print(f"  VALENCIA cards={val_info['count']} providers={val_info['providers']}")
        print(f"  DETAIL={detail}")
        print(f"  SHOTS: {shot_landing} | {shot_bcn} | {shot_val} | {shot_detail}")
    finally:
        proc.terminate()


if __name__ == "__main__":
    main()
