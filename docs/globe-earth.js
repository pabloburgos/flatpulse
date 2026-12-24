/* FlatEU — High-Density 3D Dotted Earth Globe with Country Illumination & City Beacon */
(function () {
  'use strict';

  // Simplified [lng, lat] polygons for European countries (ISO-2) — checked FIRST so they override world land
  const EU_COUNTRIES = [
    ['PT', [[-9.5,38.7],[-8.9,37.0],[-7.4,37.2],[-7.0,38.5],[-6.2,41.6],[-6.8,41.9],[-8.1,42.1],[-8.9,41.8],[-9.5,38.7]]],
    ['ES', [[-9.3,42.0],[-8.9,43.7],[-4.0,43.5],[-1.8,43.4],[0.5,42.8],[3.3,42.4],[2.2,41.4],[0.2,40.0],[-0.6,37.6],[-2.2,36.7],[-5.6,36.0],[-7.4,37.2],[-7.0,38.5],[-6.2,41.6],[-6.8,41.9],[-8.1,42.1],[-9.3,42.0]]],
    ['FR', [[-4.8,48.4],[-1.5,49.5],[2.5,51.1],[4.2,50.0],[6.0,49.5],[8.2,49.0],[7.5,47.5],[6.9,46.0],[7.6,43.8],[5.0,43.3],[3.1,42.5],[0.5,42.8],[-1.8,43.4],[-1.6,46.0],[-4.8,48.4]]],
    ['GB', [[-5.7,50.1],[-3.0,50.4],[1.8,51.1],[1.7,52.8],[-0.1,53.6],[-1.6,55.6],[-1.8,57.7],[-5.1,58.6],[-5.8,56.8],[-3.0,54.0],[-5.3,51.9],[-5.7,50.1]]],
    ['IE', [[-10.4,51.6],[-6.2,52.2],[-5.9,55.1],[-8.5,55.3],[-10.2,53.8],[-10.4,51.6]]],
    ['BE', [[2.5,51.1],[4.8,51.5],[6.1,50.8],[6.0,49.5],[4.2,50.0],[2.5,51.1]]],
    ['NL', [[3.3,51.3],[4.8,51.5],[6.1,50.8],[7.1,52.3],[7.2,53.3],[5.4,53.4],[4.3,52.2],[3.3,51.3]]],
    ['LU', [[5.7,49.5],[6.5,49.5],[6.4,50.2],[5.7,50.1],[5.7,49.5]]],
    ['DE', [[6.0,51.0],[7.1,52.3],[7.2,53.4],[8.6,54.9],[10.9,54.5],[14.2,53.9],[14.7,52.2],[15.0,51.0],[12.1,50.2],[13.8,48.5],[13.0,47.5],[9.6,47.6],[7.5,47.5],[8.2,49.0],[6.0,49.5],[6.0,51.0]]],
    ['CH', [[6.0,46.2],[7.5,47.5],[9.6,47.6],[10.5,46.8],[9.5,46.1],[7.9,45.9],[6.0,46.2]]],
    ['AT', [[9.6,47.6],[13.0,47.5],[13.8,48.5],[16.9,48.7],[17.1,47.7],[16.0,46.7],[13.7,46.5],[10.5,46.8],[9.6,47.6]]],
    ['IT', [[6.6,45.1],[7.9,45.9],[9.5,46.1],[10.5,46.8],[13.7,46.5],[13.8,45.6],[12.3,44.4],[14.2,42.7],[16.1,41.9],[18.5,40.2],[16.5,38.0],[15.6,38.2],[13.5,41.2],[10.3,43.7],[7.6,43.8],[6.6,45.1]]],
    ['IT', [[12.4,37.9],[15.6,38.2],[15.1,36.7],[12.5,37.5],[12.4,37.9]]], // Sicily
    ['IT', [[8.2,40.8],[9.8,41.2],[9.7,39.2],[8.3,39.1],[8.2,40.8]]], // Sardinia
    ['PL', [[14.2,53.9],[19.6,54.5],[23.5,54.3],[24.1,51.2],[22.9,49.1],[18.9,49.4],[16.8,50.3],[15.0,51.0],[14.7,52.2],[14.2,53.9]]],
    ['CZ', [[12.1,50.2],[15.0,51.0],[16.8,50.3],[18.9,49.4],[16.9,48.7],[13.8,48.5],[12.1,50.2]]],
    ['SK', [[16.9,48.7],[18.9,49.4],[22.6,49.1],[22.1,48.4],[18.7,47.7],[17.1,47.7],[16.9,48.7]]],
    ['HU', [[16.0,46.7],[17.1,47.7],[18.7,47.7],[22.1,48.4],[22.9,47.9],[21.4,46.3],[19.0,45.9],[16.4,46.2],[16.0,46.7]]],
    ['SI', [[13.7,46.5],[16.0,46.7],[16.4,46.2],[15.1,45.5],[13.6,45.5],[13.7,46.5]]],
    ['HR', [[13.6,45.5],[15.1,45.5],[16.4,46.2],[19.0,45.9],[19.4,45.2],[17.0,43.0],[18.5,42.4],[15.2,43.8],[13.6,45.5]]],
    ['BA', [[15.8,45.2],[19.4,45.2],[19.6,43.5],[18.5,42.6],[17.0,43.0],[15.8,45.2]]],
    ['RS', [[18.9,46.1],[21.4,46.3],[22.6,44.7],[23.0,42.5],[20.7,42.2],[19.6,43.5],[19.4,45.2],[18.9,46.1]]],
    ['ME', [[18.5,42.6],[19.6,43.5],[20.3,42.8],[19.4,41.9],[18.5,42.4],[18.5,42.6]]],
    ['AL', [[19.4,42.5],[20.6,42.2],[21.0,40.9],[20.0,39.7],[19.3,40.5],[19.4,42.5]]],
    ['MK', [[20.5,42.2],[22.9,42.2],[23.0,41.2],[20.7,40.9],[20.5,42.2]]],
    ['GR', [[19.3,40.5],[20.0,39.7],[20.7,40.9],[23.0,41.2],[26.6,41.6],[26.2,40.3],[23.5,39.9],[24.1,37.8],[22.5,36.4],[21.2,37.0],[20.2,38.9],[19.3,40.5]]],
    ['GR', [[23.5,35.6],[26.3,35.4],[26.1,34.9],[23.6,35.2],[23.5,35.6]]], // Crete
    ['BG', [[22.4,44.2],[28.0,43.7],[28.6,42.0],[26.6,41.6],[23.0,41.2],[22.4,42.5],[22.4,44.2]]],
    ['RO', [[20.3,46.1],[22.9,47.9],[26.6,48.3],[29.7,45.3],[28.0,43.7],[22.4,44.2],[20.3,46.1]]],
    ['MD', [[26.6,48.3],[29.0,48.1],[30.1,46.5],[28.3,45.5],[26.6,48.3]]],
    ['UA', [[22.2,48.4],[24.1,51.2],[31.2,52.3],[38.0,50.5],[40.2,49.5],[38.0,47.0],[33.5,44.5],[29.7,45.3],[26.6,48.3],[22.2,48.4]]],
    ['BY', [[23.5,54.3],[28.2,56.2],[32.8,53.5],[31.2,52.3],[24.1,51.2],[23.5,54.3]]],
    ['LT', [[21.0,56.1],[26.8,55.9],[26.6,54.1],[23.5,54.3],[21.0,55.2],[21.0,56.1]]],
    ['LV', [[21.0,56.1],[21.9,57.8],[27.6,57.6],[28.2,56.2],[26.8,55.9],[21.0,56.1]]],
    ['EE', [[21.9,57.8],[24.5,59.5],[28.2,59.4],[27.6,57.6],[21.9,57.8]]],
    ['DK', [[8.1,55.0],[8.6,57.1],[10.7,57.7],[12.6,56.1],[12.2,54.6],[9.8,54.8],[8.1,55.0]]],
    ['NO', [[5.0,60.0],[5.5,62.3],[10.0,65.2],[15.5,68.8],[20.0,70.2],[28.0,71.1],[31.2,69.8],[25.5,69.0],[19.0,68.3],[13.5,64.2],[11.5,59.0],[8.0,58.0],[5.0,60.0]]],
    ['SE', [[11.5,59.0],[13.5,64.2],[19.0,68.3],[21.5,68.9],[24.1,65.8],[21.0,63.5],[18.8,60.2],[16.6,56.2],[12.8,55.4],[11.5,59.0]]],
    ['FI', [[21.5,68.9],[25.5,69.0],[29.0,69.2],[30.0,64.0],[27.5,60.5],[21.5,60.5],[21.0,63.5],[24.1,65.8],[21.5,68.9]]],
    ['IS', [[-24.0,64.0],[-22.5,66.2],[-15.0,66.4],[-13.5,64.6],[-19.0,63.4],[-24.0,64.0]]],
    ['TR', [[26.2,40.3],[28.8,41.3],[35.0,42.0],[41.5,41.5],[44.8,39.7],[43.5,37.2],[36.2,36.2],[29.2,36.2],[26.2,38.4],[26.2,40.3]]],
    ['CY', [[32.3,34.7],[34.6,35.6],[34.0,34.9],[32.3,34.7]]],
    ['MT', [[14.1,35.8],[14.6,35.8],[14.6,36.1],[14.1,36.1],[14.1,35.8]]]
  ];

  // Simplified world continent polygons [lng, lat]
  const WORLD_LAND = [
    // North America
    [[-168,66],[-162,55],[-140,60],[-124,49],[-122,37],[-110,23],[-97,26],[-90,21],[-84,9],[-77,8],[-81,25],[-75,35],[-70,42],[-60,46],[-55,52],[-64,60],[-78,63],[-95,70],[-130,70],[-160,71],[-168,66]],
    // Greenland
    [[-52,60],[-42,60],[-20,70],[-18,81],[-45,83],[-70,77],[-58,68],[-52,60]],
    // South America
    [[-79,9],[-72,12],[-60,9],[-50,0],[-35,-6],[-38,-14],[-42,-23],[-53,-34],[-64,-42],[-68,-55],[-74,-50],[-71,-30],[-71,-18],[-81,-5],[-79,9]],
    // Africa
    [[-17,15],[-15,25],[-6,36],[10,37],[11,33],[25,32],[33,31],[43,12],[51,11],[41,-3],[40,-15],[33,-26],[28,-33],[18,-35],[12,-17],[9,-1],[4,4],[-8,5],[-17,15]],
    // Madagascar
    [[44,-25],[47,-13],[50,-15],[48,-24],[44,-25]],
    // Eurasia (Russia + Asia + Middle East)
    [[26,40],[28,56],[28,60],[31,70],[55,70],[80,73],[110,76],[140,73],[175,66],[162,59],[142,54],[130,42],[122,31],[119,23],[108,18],[109,11],[104,2],[99,13],[92,22],[80,8],[72,21],[62,25],[56,27],[49,30],[36,36],[26,40]],
    // Arabian peninsula
    [[35,29],[44,31],[50,29],[59,22],[52,15],[43,12],[36,22],[35,29]],
    // Japan
    [[130,31],[136,34],[141,38],[145,44],[140,42],[135,36],[130,31]],
    // Indonesia / Maritime SE Asia (simplified)
    [[96,5],[105,-6],[115,-8],[114,-6],[104,0],[96,5]],
    [[109,2],[118,5],[118,-3],[110,-3],[109,2]],
    [[120,18],[126,12],[126,6],[122,8],[120,18]],
    // Australia
    [[114,-22],[122,-17],[132,-12],[142,-11],[153,-26],[150,-37],[140,-38],[129,-32],[115,-34],[114,-22]],
    // New Zealand
    [[167,-46],[172,-41],[178,-37],[174,-35],[172,-40],[167,-46]],
    // Antarctica (subtle polar rim)
    [[-180,-70],[-120,-73],[-60,-65],[0,-70],[60,-68],[120,-67],[180,-70],[180,-89],[-180,-89],[-180,-70]]
  ];

  // Ray-casting point in polygon (lng, lat)
  function pointInRing(lng, lat, ring) {
    let inside = false;
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      const xi = ring[i][0], yi = ring[i][1];
      const xj = ring[j][0], yj = ring[j][1];
      const intersect = ((yi > lat) !== (yj > lat)) &&
        (lng < ((xj - xi) * (lat - yi)) / (yj - yi + 1e-12) + xi);
      if (intersect) inside = !inside;
    }
    return inside;
  }

  function classifyPoint(lng, lat) {
    // Check European countries first (fast bounding gate)
    if (lng >= -25 && lng <= 46 && lat >= 34 && lat <= 72) {
      for (let i = 0; i < EU_COUNTRIES.length; i++) {
        const [cc, ring] = EU_COUNTRIES[i];
        if (pointInRing(lng, lat, ring)) return { isLand: true, cc };
      }
    }
    for (let i = 0; i < WORLD_LAND.length; i++) {
      if (pointInRing(lng, lat, WORLD_LAND[i])) return { isLand: true, cc: null };
    }
    return { isLand: false, cc: null };
  }

  function latLngToVec(latDeg, lngDeg) {
    const lat = (latDeg * Math.PI) / 180;
    const lng = (lngDeg * Math.PI) / 180;
    const cl = Math.cos(lat);
    return {
      x: cl * Math.sin(lng),
      y: Math.sin(lat),
      z: cl * Math.cos(lng)
    };
  }

  let earthDots = null;
  let countryCentroids = null;
  let euHubVecs = null;

  function ensureGeometry() {
    if (earthDots) return;
    const N = 2400;
    const goldenAngle = Math.PI * (3 - Math.sqrt(5));
    earthDots = [];
    const cSum = new Map();

    for (let i = 0; i < N; i++) {
      const y = 1 - (i / (N - 1)) * 2;
      const r = Math.sqrt(Math.max(0, 1 - y * y));
      const theta = goldenAngle * i;
      const x = Math.cos(theta) * r;
      const z = Math.sin(theta) * r;
      const lat = (Math.asin(Math.max(-1, Math.min(1, y))) * 180) / Math.PI;
      const lng = (Math.atan2(x, z) * 180) / Math.PI;
      const cls = classifyPoint(lng, lat);
      earthDots.push({
        x, y, z, lat, lng,
        isLand: cls.isLand,
        baseType: cls.cc ? 2 : (cls.isLand ? 1 : 0),
        cc: cls.cc,
        phase: (i * 0.41) % (Math.PI * 2)
      });
      if (cls.cc) {
        let acc = cSum.get(cls.cc);
        if (!acc) { acc = { x: 0, y: 0, z: 0, n: 0 }; cSum.set(cls.cc, acc); }
        acc.x += x; acc.y += y; acc.z += z; acc.n++;
      }
    }

    countryCentroids = cSum;
    euHubVecs = [
      { cc: 'ES', lat: 40.42, lng: -3.70 },
      { cc: 'PL', lat: 52.23, lng: 21.01 },
      { cc: 'FR', lat: 48.86, lng: 2.35 },
      { cc: 'DE', lat: 52.52, lng: 13.40 },
      { cc: 'IT', lat: 45.46, lng: 9.19 },
      { cc: 'GB', lat: 51.51, lng: -0.13 },
      { cc: 'PT', lat: 38.72, lng: -9.14 },
      { cc: 'NL', lat: 52.37, lng: 4.90 },
      { cc: 'CZ', lat: 50.08, lng: 14.44 },
      { cc: 'GR', lat: 37.98, lng: 23.73 }
    ].map((h) => ({ ...h, ...latLngToVec(h.lat, h.lng) }));
  }

  // Dense per-country holographic dot fill cache (so small/medium EU countries glow unmistakably)
  const denseCountryCache = new Map();
  function getDenseCountryDots(cc) {
    if (denseCountryCache.has(cc)) return denseCountryCache.get(cc);
    const rings = EU_COUNTRIES.filter(([code]) => code === cc).map(([, r]) => r);
    const pts = [];
    if (rings.length) {
      let minLng = 180, maxLng = -180, minLat = 90, maxLat = -90;
      rings.forEach((ring) => ring.forEach(([lo, la]) => {
        if (lo < minLng) minLng = lo;
        if (lo > maxLng) maxLng = lo;
        if (la < minLat) minLat = la;
        if (la > maxLat) maxLat = la;
      }));
      const span = Math.max(maxLng - minLng, maxLat - minLat);
      const step = Math.max(0.45, Math.min(1.5, span / 11));
      for (let la = minLat; la <= maxLat; la += step * 0.85) {
        const lngStep = step / Math.max(0.35, Math.cos((la * Math.PI) / 180));
        for (let lo = minLng; lo <= maxLng; lo += lngStep) {
          if (rings.some((ring) => pointInRing(lo, la, ring))) {
            const v = latLngToVec(la, lo);
            pts.push({ x: v.x, y: v.y, z: v.z, lat: la, lng: lo });
          }
        }
      }
    }
    denseCountryCache.set(cc, pts);
    return pts;
  }

  function formatCoordLabel(cityName, lat, lng) {
    const ns = lat >= 0 ? 'N' : 'S';
    const ew = lng >= 0 ? 'E' : 'W';
    const name = String(cityName || '').toUpperCase().slice(0, 18);
    return `${name} · ${Math.abs(lat).toFixed(2)}°${ns} ${Math.abs(lng).toFixed(2)}°${ew}`;
  }

  function easeOutCubic(t) {
    return 1 - Math.pow(1 - Math.max(0, Math.min(1, t)), 3);
  }

  function drawFrame(canvas, elapsedSec, opts = {}) {
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ensureGeometry();

    const cssW = canvas.clientWidth > 0 ? canvas.clientWidth : 290;
    const cssH = canvas.clientHeight > 0 ? canvas.clientHeight : 290;
    const diveT = Math.max(0, Math.min(1, Number(opts.diveT) || 0));
    // Adaptive DPR: cap at 1.5x normally and 1.0x during full-screen zoom for locked 60fps
    const dpr = diveT > 0 ? 1 : Math.min(window.devicePixelRatio || 1, 1.5);
    const targetW = Math.round(cssW * dpr);
    const targetH = Math.round(cssH * dpr);
    if (canvas.width !== targetW || canvas.height !== targetH) {
      canvas.width = targetW;
      canvas.height = targetH;
    }

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, cssW, cssH);

    const isLight = Boolean(opts.isLight);
    const targetCc = String(opts.cc || 'PL').toUpperCase();
    const targetLat = isFinite(opts.lat) ? Number(opts.lat) : 52.23;
    const targetLng = isFinite(opts.lng) ? Number(opts.lng) : 21.01;
    const targetName = opts.name || 'Varsovia';
    const dEase = diveT * diveT * (3 - 2 * diveT);
    const zoomMul = diveT > 0 ? Math.pow(26, Math.pow(diveT, 1.38)) : 1;

    const baseRadius = isFinite(opts.baseRadius) ? Number(opts.baseRadius) : (Math.min(cssW, cssH) * 0.42);
    const originCx = isFinite(opts.originCx) ? Number(opts.originCx) : (cssW * 0.5);
    const originCy = isFinite(opts.originCy) ? Number(opts.originCy) : (cssH * 0.5);
    const radius = baseRadius * zoomMul;
    const fov = 3.1;

    // Smooth camera sweep -> lock straight onto target city & country
    const lockT = easeOutCubic(elapsedSec / 1.15);
    const sway = Math.sin(Math.max(0, elapsedSec - 0.9) * 0.85) * 0.085 * lockT * (1 - dEase);
    const targetRotY = -(targetLng * Math.PI) / 180;
    const startRotY = targetRotY - 1.45; // sweeping ~83 deg spin in
    const rotY = startRotY + (targetRotY - startRotY) * lockT + sway;
    const targetTilt = (targetLat * 0.64 * Math.PI) / 180;
    const startTilt = 0.24;
    const tilt = startTilt + (targetTilt - startTilt) * lockT;

    const cosY = Math.cos(rotY);
    const sinY = Math.sin(rotY);
    const cosTilt = Math.cos(tilt);
    const sinTilt = Math.sin(tilt);

    // Keep exact city beacon pinned seamlessly as the 3D globe zooms 15x into it
    const targetVec = latLngToVec(targetLat, targetLng);
    const tx1 = targetVec.x * cosY + targetVec.z * sinY;
    const tz1 = -targetVec.x * sinY + targetVec.z * cosY;
    const ty2 = targetVec.y * cosTilt - tz1 * sinTilt;
    const tz2 = targetVec.y * sinTilt + tz1 * cosTilt;
    const tScale = fov / (fov - tz2);
    const rawTx = tx1 * baseRadius * tScale;
    const rawTy = -ty2 * baseRadius * tScale;
    const desiredPinX = (originCx + rawTx) * (1 - dEase) + (cssW * 0.5) * dEase;
    const desiredPinY = (originCy + rawTy) * (1 - dEase) + (cssH * 0.5) * dEase;
    const cx = desiredPinX - rawTx * zoomMul;
    const cy = desiredPinY - rawTy * zoomMul;

    // Subtle deep-space volumetric core disc
    const coreGrad = ctx.createRadialGradient(
      cx - radius * 0.26, cy - radius * 0.28, radius * 0.08,
      cx, cy, radius
    );
    if (isLight) {
      coreGrad.addColorStop(0, 'rgba(94, 98, 240, 0.14)');
      coreGrad.addColorStop(0.68, 'rgba(94, 98, 240, 0.06)');
      coreGrad.addColorStop(1, 'rgba(79, 70, 229, 0.16)');
    } else {
      coreGrad.addColorStop(0, 'rgba(56, 62, 148, 0.28)');
      coreGrad.addColorStop(0.62, 'rgba(14, 16, 38, 0.42)');
      coreGrad.addColorStop(1, 'rgba(94, 98, 240, 0.22)');
    }
    ctx.fillStyle = coreGrad;
    ctx.beginPath();
    ctx.arc(cx, cy, radius, 0, Math.PI * 2);
    ctx.fill();

    // Dual-layer Fresnel atmospheric glow
    const haloGrad = ctx.createRadialGradient(cx, cy, radius * 0.82, cx, cy, radius * 1.18);
    haloGrad.addColorStop(0, 'rgba(94, 98, 240, 0)');
    haloGrad.addColorStop(0.58, isLight ? 'rgba(94, 98, 240, 0.18)' : 'rgba(143, 146, 255, 0.20)');
    haloGrad.addColorStop(0.84, isLight ? 'rgba(99, 102, 241, 0.06)' : 'rgba(94, 98, 240, 0.08)');
    haloGrad.addColorStop(1, 'rgba(94, 98, 240, 0)');
    ctx.fillStyle = haloGrad;
    ctx.beginPath();
    ctx.arc(cx, cy, radius * 1.18, 0, Math.PI * 2);
    ctx.fill();

    const project = (x, y, z) => {
      const x1 = x * cosY + z * sinY;
      const z1 = -x * sinY + z * cosY;
      const y2 = y * cosTilt - z1 * sinTilt;
      const z2 = y * sinTilt + z1 * cosTilt;
      const scale = fov / (fov - z2);
      return {
        sx: cx + x1 * radius * scale,
        sy: cy - y2 * radius * scale,
        z: z2,
        scale
      };
    };

    // Subtle latitude graticule arcs on front hemisphere (skip when deeply zoomed)
    if (diveT <= 0.45) {
      ctx.strokeStyle = isLight ? 'rgba(79, 70, 229, 0.09)' : 'rgba(143, 146, 255, 0.075)';
      ctx.lineWidth = 0.75;
      ctx.beginPath();
      for (const latDeg of [-30, 0, 30, 60]) {
        let started = false;
        for (let lngDeg = -180; lngDeg <= 180; lngDeg += 8) {
          const v = latLngToVec(latDeg, lngDeg);
          const pr = project(v.x, v.y, v.z);
          if (pr.z < 0) { started = false; continue; }
          if (!started) { ctx.moveTo(pr.sx, pr.sy); started = true; }
          else ctx.lineTo(pr.sx, pr.sy);
        }
      }
      ctx.stroke();

      // Crisp rim outline
      ctx.strokeStyle = isLight ? 'rgba(79, 70, 229, 0.30)' : 'rgba(165, 180, 252, 0.24)';
      ctx.lineWidth = 1.15;
      ctx.beginPath();
      ctx.arc(cx, cy, radius, 0, Math.PI * 2);
      ctx.stroke();
    }

    // Target country ambient bloom halo behind dots
    const targetPr = project(targetVec.x, targetVec.y, targetVec.z);
    if (targetPr.z > -0.1) {
      const bloomVis = Math.max(0, Math.min(1, (targetPr.z + 0.1) / 0.6)) * (0.4 + 0.6 * lockT);
      const bGrad = ctx.createRadialGradient(targetPr.sx, targetPr.sy, 2, targetPr.sx, targetPr.sy, radius * 0.42);
      bGrad.addColorStop(0, isLight ? `rgba(94, 98, 240, ${(0.28 * bloomVis).toFixed(3)})` : `rgba(143, 146, 255, ${(0.42 * bloomVis).toFixed(3)})`);
      bGrad.addColorStop(0.5, isLight ? `rgba(99, 102, 241, ${(0.10 * bloomVis).toFixed(3)})` : `rgba(94, 98, 240, ${(0.16 * bloomVis).toFixed(3)})`);
      bGrad.addColorStop(1, 'rgba(94, 98, 240, 0)');
      ctx.fillStyle = bGrad;
      ctx.beginPath();
      ctx.arc(targetPr.sx, targetPr.sy, radius * 0.42, 0, Math.PI * 2);
      ctx.fill();
    }

    // Draw faint European country borders wireframe (single batched stroke, skipped when zoomed)
    if (diveT <= 0.45) {
      ctx.strokeStyle = isLight ? 'rgba(79, 70, 229, 0.16)' : 'rgba(143, 146, 255, 0.16)';
      ctx.lineWidth = 0.65;
      ctx.beginPath();
      for (let i = 0; i < EU_COUNTRIES.length; i++) {
        const [cc, ring] = EU_COUNTRIES[i];
        if (cc === targetCc) continue;
        let started = false;
        for (let k = 0; k < ring.length; k++) {
          const v = latLngToVec(ring[k][1], ring[k][0]);
          const pr = project(v.x, v.y, v.z);
          if (pr.z < 0.05) { started = false; continue; }
          if (!started) { ctx.moveTo(pr.sx, pr.sy); started = true; }
          else ctx.lineTo(pr.sx, pr.sy);
        }
      }
      ctx.stroke();
    }

    // Target country ILLUMINATED hologram (zero shadowBlur: fast 2-stroke layered glow!)
    const targetRings = EU_COUNTRIES.filter(([cc]) => cc === targetCc).map(([, r]) => r);
    const pulseWave = 0.5 + 0.5 * Math.sin(elapsedSec * 3.4);
    if (targetRings.length) {
      ctx.lineJoin = 'round';
      for (let i = 0; i < targetRings.length; i++) {
        const ring = targetRings[i];
        ctx.beginPath();
        let anyFront = false;
        for (let k = 0; k < ring.length; k++) {
          const v = latLngToVec(ring[k][1], ring[k][0]);
          const pr = project(v.x, v.y, v.z);
          if (pr.z > 0) anyFront = true;
          if (k === 0) ctx.moveTo(pr.sx, pr.sy);
          else ctx.lineTo(pr.sx, pr.sy);
        }
        if (!anyFront) continue;
        ctx.closePath();
        ctx.fillStyle = isLight
          ? `rgba(94, 98, 240, ${(0.24 + 0.12 * pulseWave).toFixed(3)})`
          : `rgba(129, 140, 248, ${(0.30 + 0.16 * pulseWave).toFixed(3)})`;
        ctx.fill();
        ctx.strokeStyle = isLight ? 'rgba(79, 70, 229, 0.28)' : 'rgba(165, 180, 252, 0.34)';
        ctx.lineWidth = 4.2;
        ctx.stroke();
        ctx.strokeStyle = isLight ? '#4F46E5' : '#E0E7FF';
        ctx.lineWidth = 1.65;
        ctx.stroke();
      }
    }

    // Dense holographic dots inside target country (batched into 2 paths: dim vs bright)
    const densePts = getDenseCountryDots(targetCc);
    const dDim = [];
    const dBright = [];
    const cull = diveT > 0;
    for (let i = 0; i < densePts.length; i++) {
      const dp = densePts[i];
      const pr = project(dp.x, dp.y, dp.z);
      if (pr.z < 0.02) continue;
      if (cull && (pr.sx < -16 || pr.sx > cssW + 16 || pr.sy < -16 || pr.sy > cssH + 16)) continue;
      const distDeg = Math.hypot(dp.lat - targetLat, dp.lng - targetLng);
      const ripple = 0.5 + 0.5 * Math.sin(elapsedSec * 4.4 - distDeg * 0.85);
      const sz = 1.05 + ripple * 0.95;
      if (ripple > 0.62) dBright.push(pr.sx, pr.sy, sz);
      else dDim.push(pr.sx, pr.sy, sz);
    }
    if (dDim.length) {
      ctx.fillStyle = isLight ? 'rgba(79, 70, 229, 0.62)' : '#C7D2FE';
      ctx.beginPath();
      for (let i = 0; i < dDim.length; i += 3) {
        const sx = dDim[i], sy = dDim[i + 1], sz = dDim[i + 2];
        ctx.moveTo(sx + sz, sy);
        ctx.arc(sx, sy, sz, 0, Math.PI * 2);
      }
      ctx.fill();
    }
    if (dBright.length) {
      ctx.fillStyle = isLight ? '#4338CA' : '#FFFFFF';
      ctx.beginPath();
      for (let i = 0; i < dBright.length; i += 3) {
        const sx = dBright[i], sy = dBright[i + 1], sz = dBright[i + 2];
        ctx.moveTo(sx + sz, sy);
        ctx.arc(sx, sy, sz, 0, Math.PI * 2);
      }
      ctx.fill();
    }

    // Batched Fibonacci-sphere dots (1 ocean fill pass + 4 land bucket paths!)
    const skipOcean = diveT > 0.35;
    const bBack = [];
    const bMidWorld = [];
    const bFrontWorld = [];
    const bFrontEU = [];
    ctx.fillStyle = isLight ? 'rgba(79,70,229,0.08)' : 'rgba(143,146,255,0.065)';

    for (let i = 0; i < earthDots.length; i++) {
      const d = earthDots[i];
      if (d.cc === targetCc) continue;
      if (!d.isLand && skipOcean) continue;
      const pr = project(d.x, d.y, d.z);
      if (cull && (pr.sx < -16 || pr.sx > cssW + 16 || pr.sy < -16 || pr.sy > cssH + 16)) continue;

      if (!d.isLand) {
        if (pr.z < -0.15) continue;
        ctx.fillRect(pr.sx - 0.5, pr.sy - 0.5, 1.1, 1.1);
        continue;
      }

      if (pr.z < -0.18) {
        bBack.push(pr.sx, pr.sy);
        continue;
      }
      const depth = (pr.z + 1) * 0.5;
      const isEU = d.baseType === 2;
      const sz = (isEU ? 0.92 : 0.78) + Math.pow(depth, 1.25) * (isEU ? 0.8 : 0.65);
      if (isEU) {
        bFrontEU.push(pr.sx, pr.sy, sz);
      } else if (depth >= 0.66) {
        bFrontWorld.push(pr.sx, pr.sy, sz);
      } else {
        bMidWorld.push(pr.sx, pr.sy, sz);
      }
    }

    if (bBack.length) {
      ctx.fillStyle = isLight ? 'rgba(79,70,229,0.05)' : 'rgba(143,146,255,0.045)';
      for (let i = 0; i < bBack.length; i += 2) {
        ctx.fillRect(bBack[i] - 0.5, bBack[i + 1] - 0.5, 1, 1);
      }
    }
    const drawDotBucket = (arr, color) => {
      if (!arr.length) return;
      ctx.fillStyle = color;
      ctx.beginPath();
      for (let i = 0; i < arr.length; i += 3) {
        const sx = arr[i], sy = arr[i + 1], sz = arr[i + 2];
        ctx.moveTo(sx + sz, sy);
        ctx.arc(sx, sy, sz, 0, Math.PI * 2);
      }
      ctx.fill();
    };
    drawDotBucket(bMidWorld, isLight ? 'rgba(100,116,139,0.28)' : 'rgba(116,120,210,0.26)');
    drawDotBucket(bFrontWorld, isLight ? 'rgba(100,116,139,0.44)' : 'rgba(116,120,210,0.42)');
    drawDotBucket(bFrontEU, isLight ? 'rgba(79,70,229,0.62)' : 'rgba(148,154,255,0.62)');

    // Subtle secondary European hub dots (batched)
    ctx.fillStyle = isLight ? 'rgba(79,70,229,0.48)' : 'rgba(199,210,254,0.52)';
    ctx.beginPath();
    for (let i = 0; i < euHubVecs.length; i++) {
      const h = euHubVecs[i];
      if (h.cc === targetCc) continue;
      const pr = project(h.x, h.y, h.z);
      if (pr.z < 0.08) continue;
      if (cull && (pr.sx < -16 || pr.sx > cssW + 16 || pr.sy < -16 || pr.sy > cssH + 16)) continue;
      ctx.moveTo(pr.sx + 1.45, pr.sy);
      ctx.arc(pr.sx, pr.sy, 1.45, 0, Math.PI * 2);
    }
    ctx.fill();

    // Exact target city beacon (triple sonar rings + luminous core + reticle + HUD label)
    if (targetPr.z > -0.05) {
      const vis = Math.max(0, Math.min(1, (targetPr.z + 0.05) / 0.35));
      for (let rIdx = 0; rIdx < 3; rIdx++) {
        const p = ((elapsedSec * 0.85) + rIdx / 3) % 1;
        const rr = 5 + p * 24;
        const ra = (1 - p) * 0.78 * vis;
        ctx.strokeStyle = isLight
          ? `rgba(79, 70, 229, ${ra.toFixed(3)})`
          : `rgba(199, 210, 254, ${ra.toFixed(3)})`;
        ctx.lineWidth = rIdx === 0 ? 1.6 : 1.1;
        ctx.beginPath();
        ctx.arc(targetPr.sx, targetPr.sy, rr, 0, Math.PI * 2);
        ctx.stroke();
      }

      // Outer luminous halo
      const cGrad = ctx.createRadialGradient(targetPr.sx, targetPr.sy, 1, targetPr.sx, targetPr.sy, 12);
      cGrad.addColorStop(0, isLight ? 'rgba(79,70,229,0.9)' : 'rgba(255,255,255,0.95)');
      cGrad.addColorStop(0.45, 'rgba(143,146,255,0.55)');
      cGrad.addColorStop(1, 'rgba(94,98,240,0)');
      ctx.fillStyle = cGrad;
      ctx.beginPath();
      ctx.arc(targetPr.sx, targetPr.sy, 12, 0, Math.PI * 2);
      ctx.fill();

      // Core pin
      ctx.fillStyle = isLight ? '#312E81' : '#FFFFFF';
      ctx.beginPath();
      ctx.arc(targetPr.sx, targetPr.sy, 3.6, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = isLight ? '#FFFFFF' : '#5E62F0';
      ctx.lineWidth = 1.6;
      ctx.stroke();

      // HUD coordinate pill fading out early during city dive so text never stretches
      const diveFade = Math.max(0, 1 - diveT / 0.14);
      const labelAlpha = Math.max(0, Math.min(1, (lockT - 0.58) / 0.35)) * vis * diveFade;
      if (labelAlpha > 0.02) {
        const label = formatCoordLabel(targetName, targetLat, targetLng);
        ctx.save();
        ctx.globalAlpha = labelAlpha;
        ctx.font = '700 9.5px "JetBrains Mono", ui-monospace, monospace';
        const tw = ctx.measureText(label).width;
        const pw = tw + 14;
        const ph = 18;
        let lx = targetPr.sx - pw / 2;
        let ly = targetPr.sy - 38;
        lx = Math.max(8, Math.min(cssW - pw - 8, lx));
        ly = Math.max(8, Math.min(cssH - ph - 8, ly));

        ctx.fillStyle = isLight ? 'rgba(255,255,255,0.92)' : 'rgba(12,12,24,0.88)';
        ctx.strokeStyle = isLight ? 'rgba(79,70,229,0.35)' : 'rgba(143,146,255,0.52)';
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.roundRect(lx, ly, pw, ph, 999);
        ctx.fill();
        ctx.stroke();

        ctx.fillStyle = isLight ? '#1E1B4B' : '#EEF2FF';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(label, lx + pw / 2, ly + ph / 2 + 0.5);
        ctx.restore();
      }
    }

    // Natural smooth luminous indigo wash emerging from deep inside the zoomed destination city
    if (diveT > 0.42) {
      const washT = Math.max(0, Math.min(1, (diveT - 0.42) / 0.58));
      const washA = Math.pow(washT, 1.75);
      const maxR = Math.hypot(cssW, cssH) * 0.94;
      const gR = Math.max(60, maxR * (0.20 + 0.80 * washT));
      const wGrad = ctx.createRadialGradient(targetPr.sx, targetPr.sy, 8, targetPr.sx, targetPr.sy, gR);
      wGrad.addColorStop(0, `rgba(143, 146, 255, ${Math.min(1, washA * 1.12).toFixed(3)})`);
      wGrad.addColorStop(0.45, `rgba(94, 98, 240, ${washA.toFixed(3)})`);
      wGrad.addColorStop(1, `rgba(76, 79, 224, ${Math.min(1, Math.pow(washT, 2.15) * 1.05).toFixed(3)})`);
      ctx.fillStyle = wGrad;
      ctx.fillRect(0, 0, cssW, cssH);
      if (washT > 0.82) {
        const solidA = Math.min(1, (washT - 0.82) / 0.18);
        ctx.fillStyle = `rgba(94, 98, 240, ${solidA.toFixed(3)})`;
        ctx.fillRect(0, 0, cssW, cssH);
      }
    }
    return { targetSx: targetPr.sx, targetSy: targetPr.sy, cssSize: cssW };
  }

  function getTargetScreenPos(canvas, elapsedSec, opts = {}) {
    ensureGeometry();
    const cssSize = (canvas && canvas.clientWidth > 0) ? canvas.clientWidth : 290;
    const targetLat = isFinite(opts.lat) ? Number(opts.lat) : 52.23;
    const targetLng = isFinite(opts.lng) ? Number(opts.lng) : 21.01;
    const cx = cssSize / 2;
    const cy = cssSize / 2;
    const radius = cssSize * 0.42;
    const fov = 3.1;
    const lockT = easeOutCubic(elapsedSec / 1.15);
    const sway = Math.sin(Math.max(0, elapsedSec - 0.9) * 0.85) * 0.085 * lockT;
    const targetRotY = -(targetLng * Math.PI) / 180;
    const startRotY = targetRotY - 1.45;
    const rotY = startRotY + (targetRotY - startRotY) * lockT + sway;
    const targetTilt = (targetLat * 0.64 * Math.PI) / 180;
    const tilt = 0.24 + (targetTilt - 0.24) * lockT;
    const v = latLngToVec(targetLat, targetLng);
    const x1 = v.x * Math.cos(rotY) + v.z * Math.sin(rotY);
    const z1 = -v.x * Math.sin(rotY) + v.z * Math.cos(rotY);
    const y2 = v.y * Math.cos(tilt) - z1 * Math.sin(tilt);
    const z2 = v.y * Math.sin(tilt) + z1 * Math.cos(tilt);
    const scale = fov / (fov - z2);
    return {
      targetSx: cx + x1 * radius * scale,
      targetSy: cy - y2 * radius * scale,
      cssSize
    };
  }

  window.FlatEUGlobe = {
    ensureGeometry,
    drawFrame,
    getTargetScreenPos
  };
})();
