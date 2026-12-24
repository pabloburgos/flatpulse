/* FlatEU — Animated 3D Transit Vehicles Engine (MapLibre GL JS native fill-extrusion)
 * Zero external dependencies, depth-tested with 3D buildings, works offline & on GitHub Pages.
 * Renders distinct multi-part 3D models per mode:
 *   - bus:  12m city bus in line color with tinted windows, white AC roof pod, headlights/taillights
 *   - metro: 3 articulated subway cars with sleek silver roof, line-color body stripe & cab lights
 *   - rail:  3 articulated commuter rail cars with elevated roof pantograph & cab lights
 *   - tram:  3 sleek articulated low-floor tram / light-rail modules with pantograph
 */
(function () {
  'use strict';

  const SRC_MODELS = 'flateu-vehicles-3d';
  const SRC_LABELS = 'flateu-vehicles-3d-labels';
  const LAYER_MODELS = 'flateu-vehicles-3d-extrusion';
  const LAYER_LABELS = 'flateu-vehicles-3d-label';

  const METERS_PER_DEG_LAT = 111320;
  const SPEED_MPS = {
    rail: 34,
    metro: 26,
    tram: 18,
    bus: 14
  };
  const STOP_PAUSE_SEC = 1.1;
  const TARGET_FRAME_MS = 50; // ~20fps smooth GeoJSON extrusion updates (low CPU)

  let mapRef = null;
  let enabled = false;
  let reducedMotion = false;
  let isInteracting = false;
  let vehicles = [];
  let rafId = null;
  let lastFrameTs = 0;
  let lastAnimTs = 0;
  let lastSignature = '';

  function distMeters(lat1, lng1, lat2, lng2) {
    const cosLat = Math.cos(((lat1 + lat2) * 0.5) * Math.PI / 180);
    const dy = (lat2 - lat1) * METERS_PER_DEG_LAT;
    const dx = (lng2 - lng1) * METERS_PER_DEG_LAT * cosLat;
    return Math.sqrt(dx * dx + dy * dy);
  }

  function buildTrack(segments, rawStops) {
    if (!Array.isArray(segments) || !segments.length) return null;
    // Choose the longest continuous segment (or stitch connected ones)
    let best = null;
    let bestLen = 0;
    for (let i = 0; i < segments.length; i++) {
      const seg = segments[i];
      if (!Array.isArray(seg) || seg.length < 2) continue;
      let len = 0;
      for (let j = 1; j < seg.length; j++) {
        len += distMeters(seg[j - 1][0], seg[j - 1][1], seg[j][0], seg[j][1]);
      }
      if (len > bestLen) {
        bestLen = len;
        best = seg;
      }
    }
    if (!best || bestLen < 150) return null;

    const pts = [];
    const cum = [0];
    let total = 0;
    for (let i = 0; i < best.length; i++) {
      const p = best[i];
      if (!p || p.length < 2 || !isFinite(p[0]) || !isFinite(p[1])) continue;
      if (pts.length > 0) {
        const d = distMeters(pts[pts.length - 1][0], pts[pts.length - 1][1], p[0], p[1]);
        if (d < 2) continue;
        total += d;
        cum.push(total);
      }
      pts.push([p[0], p[1]]);
    }
    if (pts.length < 2 || total < 150) return null;

    // Precompute stop distances along this track for brief station pauses
    const stopDists = [];
    if (Array.isArray(rawStops) && rawStops.length) {
      for (let s = 0; s < rawStops.length; s++) {
        const st = rawStops[s];
        if (!st || !isFinite(st.lat) || !isFinite(st.lng)) continue;
        let minD = 90;
        let foundDist = -1;
        for (let i = 0; i < pts.length; i++) {
          const d = distMeters(st.lat, st.lng, pts[i][0], pts[i][1]);
          if (d < minD) {
            minD = d;
            foundDist = cum[i];
          }
        }
        if (foundDist > 60 && foundDist < total - 60) {
          stopDists.push(foundDist);
        }
      }
      stopDists.sort((a, b) => a - b);
    }

    return { pts, cum, total, stopDists };
  }

  function sampleTrack(track, s) {
    const clamped = Math.max(0, Math.min(track.total, s));
    const { pts, cum } = track;
    let lo = 0;
    let hi = cum.length - 1;
    while (hi - lo > 1) {
      const mid = (lo + hi) >> 1;
      if (cum[mid] <= clamped) lo = mid;
      else hi = mid;
    }
    const segLen = Math.max(0.001, cum[hi] - cum[lo]);
    const t = (clamped - cum[lo]) / segLen;
    const p0 = pts[lo];
    const p1 = pts[hi];
    const lat = p0[0] + (p1[0] - p0[0]) * t;
    const lng = p0[1] + (p1[1] - p0[1]) * t;
    const cosLat = Math.cos(lat * Math.PI / 180);
    const dy = (p1[0] - p0[0]) * METERS_PER_DEG_LAT;
    const dx = (p1[1] - p0[1]) * METERS_PER_DEG_LAT * cosLat;
    // Unit forward vector (East, North) in meters
    const len = Math.max(0.001, Math.sqrt(dx * dx + dy * dy));
    return { lat, lng, fx: dx / len, fy: dy / len, cosLat };
  }

  function localRectToGeoPolygon(pose, fwdMin, fwdMax, halfWidth, base, height, color, opacity) {
    const { lat, lng, fx, fy, cosLat } = pose;
    // Right perpendicular vector
    const rx = fy;
    const ry = -fx;
    const corners = [
      [fwdMin, -halfWidth],
      [fwdMax, -halfWidth],
      [fwdMax,  halfWidth],
      [fwdMin,  halfWidth],
      [fwdMin, -halfWidth]
    ];
    const coords = corners.map(([f, r]) => {
      const eastM = fx * f + rx * r;
      const northM = fy * f + ry * r;
      return [
        lng + eastM / (METERS_PER_DEG_LAT * Math.max(0.1, cosLat)),
        lat + northM / METERS_PER_DEG_LAT
      ];
    });
    return {
      type: 'Feature',
      geometry: { type: 'Polygon', coordinates: [coords] },
      properties: { base, height, color, opacity: opacity === undefined ? 0.96 : opacity }
    };
  }

  function buildBusGeometry(v, out) {
    const pose = sampleTrack(v.track, v.dist);
    const sign = v.dir >= 0 ? 1 : -1;
    const p = { lat: pose.lat, lng: pose.lng, fx: pose.fx * sign, fy: pose.fy * sign, cosLat: pose.cosLat };
    // Lower body in vibrant line color
    out.push(localRectToGeoPolygon(p, -6.0, 6.0, 1.32, 0.25, 1.45, v.color, 0.98));
    // Tinted dark window belt
    out.push(localRectToGeoPolygon(p, -5.85, 5.85, 1.28, 1.45, 2.55, '#111827', 0.92));
    // Roof cap in line color
    out.push(localRectToGeoPolygon(p, -6.0, 6.0, 1.3, 2.55, 3.25, v.color, 0.98));
    // White AC roof pod
    out.push(localRectToGeoPolygon(p, -2.2, 1.8, 0.85, 3.25, 3.72, '#F1F5F9', 0.96));
    // Front warm headlights
    out.push(localRectToGeoPolygon(p, 5.85, 6.22, 1.15, 0.55, 1.05, '#FEF08A', 0.98));
    // Rear red taillights
    out.push(localRectToGeoPolygon(p, -6.2, -5.85, 1.15, 0.55, 1.05, '#EF4444', 0.98));
    return pose;
  }

  function buildArticulatedTrainGeometry(v, carCount, carHalfLen, carSpacing, halfWidth, bodyH, roofH, hasPantograph, out) {
    const sign = v.dir >= 0 ? 1 : -1;
    let leadPose = null;
    for (let i = 0; i < carCount; i++) {
      const offset = (i - (carCount - 1) * 0.5) * carSpacing * sign;
      const s = v.dist + offset;
      const rawPose = sampleTrack(v.track, s);
      const p = { lat: rawPose.lat, lng: rawPose.lng, fx: rawPose.fx * sign, fy: rawPose.fy * sign, cosLat: rawPose.cosLat };
      if (i === carCount - 1) leadPose = p;

      // Metallic silver/dark base + line-colored body stripe
      out.push(localRectToGeoPolygon(p, -carHalfLen, carHalfLen, halfWidth, 0.2, 1.55, v.color, 0.98));
      // Window belt
      out.push(localRectToGeoPolygon(p, -carHalfLen + 0.25, carHalfLen - 0.25, halfWidth - 0.04, 1.55, bodyH - 0.75, '#0F172A', 0.92));
      // Sleek silver roof
      out.push(localRectToGeoPolygon(p, -carHalfLen, carHalfLen, halfWidth, bodyH - 0.75, roofH, '#E2E8F0', 0.96));
      // Accent stripe along roof center
      out.push(localRectToGeoPolygon(p, -carHalfLen + 0.4, carHalfLen - 0.4, halfWidth * 0.42, roofH, roofH + 0.14, v.color, 0.98));

      // Pantograph on middle car for rail & tram/light rail
      if (hasPantograph && i === Math.floor(carCount / 2)) {
        out.push(localRectToGeoPolygon(p, -1.35, 1.35, 0.65, roofH + 0.14, roofH + 0.75, '#94A3B8', 0.95));
      }

      // Cab lights on front/back ends
      if (i === carCount - 1) {
        out.push(localRectToGeoPolygon(p, carHalfLen - 0.15, carHalfLen + 0.28, halfWidth * 0.85, 0.7, 1.25, '#FEF9C3', 0.98));
      } else if (i === 0) {
        out.push(localRectToGeoPolygon(p, -carHalfLen - 0.28, -carHalfLen + 0.15, halfWidth * 0.85, 0.7, 1.25, '#EF4444', 0.98));
      }
    }
    return leadPose || sampleTrack(v.track, v.dist);
  }

  function ensureLayers(map) {
    const m = map || mapRef;
    if (!m || !m.getStyle()) return;
    const emptyFC = { type: 'FeatureCollection', features: [] };

    if (!m.getSource(SRC_MODELS)) {
      m.addSource(SRC_MODELS, { type: 'geojson', data: emptyFC });
    }
    if (!m.getSource(SRC_LABELS)) {
      m.addSource(SRC_LABELS, { type: 'geojson', data: emptyFC });
    }
    if (!m.getLayer(LAYER_MODELS)) {
      m.addLayer({
        id: LAYER_MODELS,
        type: 'fill-extrusion',
        source: SRC_MODELS,
        minzoom: 11.2,
        paint: {
          'fill-extrusion-color': ['get', 'color'],
          'fill-extrusion-height': ['get', 'height'],
          'fill-extrusion-base': ['get', 'base'],
          'fill-extrusion-opacity': 0.95,
          'fill-extrusion-vertical-gradient': true
        }
      });
    }
    if (!m.getLayer(LAYER_LABELS)) {
      m.addLayer({
        id: LAYER_LABELS,
        type: 'symbol',
        source: SRC_LABELS,
        minzoom: 13.0,
        layout: {
          'text-field': ['get', 'id'],
          'text-font': ['Noto Sans Bold'],
          'text-size': ['interpolate', ['linear'], ['zoom'], 13, 9.5, 16, 12],
          'text-offset': [0, -1.2],
          'text-allow-overlap': true,
          'text-ignore-placement': true
        },
        paint: {
          'text-color': '#FFFFFF',
          'text-halo-color': ['get', 'color'],
          'text-halo-width': 2.2
        }
      });
    }
  }

  function clearSources() {
    if (!mapRef) return;
    const emptyFC = { type: 'FeatureCollection', features: [] };
    const ms = mapRef.getSource(SRC_MODELS);
    const ls = mapRef.getSource(SRC_LABELS);
    if (ms) ms.setData(emptyFC);
    if (ls) ls.setData(emptyFC);
  }

  function renderFrame() {
    if (!mapRef || !enabled || !vehicles.length) return;
    const ms = mapRef.getSource(SRC_MODELS);
    const ls = mapRef.getSource(SRC_LABELS);
    if (!ms) return;

    const polyFeatures = [];
    const labelFeatures = [];
    const bounds = mapRef.getBounds ? mapRef.getBounds() : null;
    const pad = 0.015;

    for (let i = 0; i < vehicles.length; i++) {
      const v = vehicles[i];
      const probe = sampleTrack(v.track, v.dist);
      if (bounds) {
        if (
          probe.lat < bounds.getSouth() - pad ||
          probe.lat > bounds.getNorth() + pad ||
          probe.lng < bounds.getWest() - pad ||
          probe.lng > bounds.getEast() + pad
        ) {
          continue;
        }
      }

      let labelPose = probe;
      if (v.mode === 'bus') {
        labelPose = buildBusGeometry(v, polyFeatures);
      } else if (v.mode === 'metro') {
        labelPose = buildArticulatedTrainGeometry(v, 3, 6.6, 14.3, 1.42, 3.3, 3.55, false, polyFeatures);
      } else if (v.mode === 'rail') {
        labelPose = buildArticulatedTrainGeometry(v, 3, 7.8, 16.9, 1.52, 3.9, 4.15, true, polyFeatures);
      } else {
        // tram / Metro Ligero
        labelPose = buildArticulatedTrainGeometry(v, 3, 4.9, 10.5, 1.24, 3.15, 3.35, true, polyFeatures);
      }

      labelFeatures.push({
        type: 'Feature',
        geometry: { type: 'Point', coordinates: [labelPose.lng, labelPose.lat] },
        properties: { id: v.lineId, color: v.color, mode: v.mode }
      });
    }

    ms.setData({ type: 'FeatureCollection', features: polyFeatures });
    if (ls) ls.setData({ type: 'FeatureCollection', features: labelFeatures });
  }

  function stepSimulation(dt) {
    for (let i = 0; i < vehicles.length; i++) {
      const v = vehicles[i];
      if (v.pauseLeft > 0) {
        v.pauseLeft -= dt;
        continue;
      }
      const prevDist = v.dist;
      const move = v.speed * dt * v.dir;
      let nextDist = prevDist + move;

      // Check station pauses
      const sd = v.track.stopDists;
      if (sd.length) {
        for (let j = 0; j < sd.length; j++) {
          const stD = sd[j];
          if ((v.dir > 0 && prevDist < stD && nextDist >= stD) || (v.dir < 0 && prevDist > stD && nextDist <= stD)) {
            nextDist = stD;
            v.pauseLeft = STOP_PAUSE_SEC;
            break;
          }
        }
      }

      const margin = v.mode === 'bus' ? 8 : 26;
      const maxD = Math.max(margin, v.track.total - margin);
      if (nextDist >= maxD) {
        nextDist = maxD;
        v.dir = -1;
        v.pauseLeft = 0.8;
      } else if (nextDist <= margin) {
        nextDist = margin;
        v.dir = 1;
        v.pauseLeft = 0.8;
      }
      v.dist = nextDist;
    }
  }

  function tick(ts) {
    if (!enabled || !mapRef) {
      rafId = null;
      return;
    }
    rafId = requestAnimationFrame(tick);
    if (document.hidden) {
      lastAnimTs = ts;
      return;
    }
    if (ts - lastFrameTs < TARGET_FRAME_MS) return;
    const dt = lastAnimTs ? Math.min(0.12, (ts - lastAnimTs) / 1000) : 0.05;
    lastFrameTs = ts;
    lastAnimTs = ts;

    if (!reducedMotion) {
      stepSimulation(dt);
    }
    if (isInteracting || (mapRef.getZoom && mapRef.getZoom() < 11.2)) return;
    renderFrame();
  }

  function startLoop() {
    if (rafId !== null || !enabled || !mapRef) return;
    lastFrameTs = 0;
    lastAnimTs = 0;
    rafId = requestAnimationFrame(tick);
  }

  function stopLoop() {
    if (rafId !== null) {
      cancelAnimationFrame(rafId);
      rafId = null;
    }
  }

  function onMapMoveStart() { isInteracting = true; }
  function onMapMoveEnd() {
    isInteracting = false;
    if (enabled && vehicles.length && mapRef && (!mapRef.getZoom || mapRef.getZoom() >= 11.2)) {
      renderFrame();
    }
  }

  function attach(map) {
    if (mapRef && mapRef !== map) {
      try {
        mapRef.off('movestart', onMapMoveStart);
        mapRef.off('moveend', onMapMoveEnd);
      } catch {}
    }
    mapRef = map;
    if (mapRef) {
      ensureLayers(mapRef);
      try {
        mapRef.off('movestart', onMapMoveStart);
        mapRef.off('moveend', onMapMoveEnd);
        mapRef.on('movestart', onMapMoveStart);
        mapRef.on('moveend', onMapMoveEnd);
      } catch {}
    }
    if (enabled && vehicles.length) {
      renderFrame();
      startLoop();
    }
  }

  function syncRoutes(activeLines, opts) {
    const o = opts || {};
    if (o.reducedMotion !== undefined) reducedMotion = Boolean(o.reducedMotion);
    const lines = Array.isArray(activeLines) ? activeLines : [];
    const isolatedCount = lines.filter((l) => l && l.isolated).length;
    const sig = lines.map((l) => `${l.mode}:${l.id}:${l.color}:${l.isolated ? 1 : 0}:${(l.segments || []).length}`).join('|');

    if (sig === lastSignature) {
      if (enabled) renderFrame();
      return;
    }
    lastSignature = sig;

    const nextVehicles = [];
    const maxTotal = isolatedCount > 0 ? 16 : 36;

    for (let i = 0; i < lines.length && nextVehicles.length < maxTotal; i++) {
      const ln = lines[i];
      if (!ln || !Array.isArray(ln.segments) || !ln.segments.length) continue;
      const track = buildTrack(ln.segments, ln.stops || ln.itinerary || []);
      if (!track) continue;

      const perLine = ln.isolated
        ? Math.min(4, Math.max(2, Math.floor(track.total / 2500)))
        : (track.total > 8000 ? 2 : 1);

      const count = Math.min(perLine, maxTotal - nextVehicles.length);
      for (let k = 0; k < count; k++) {
        const frac = count === 1 ? 0.35 + ((i * 0.17) % 0.4) : (k + 0.3) / count;
        nextVehicles.push({
          mode: ln.mode || 'bus',
          lineId: ln.id || '',
          color: ln.color || '#0EA5E9',
          track,
          dist: track.total * Math.max(0.08, Math.min(0.92, frac)),
          dir: k % 2 === 0 ? 1 : -1,
          speed: SPEED_MPS[ln.mode] || 15,
          pauseLeft: 0
        });
      }
    }

    vehicles = nextVehicles;
    if (enabled && vehicles.length) {
      ensureLayers(mapRef);
      renderFrame();
      startLoop();
    } else if (!vehicles.length) {
      clearSources();
    }
  }

  function setEnabled(val) {
    const next = Boolean(val);
    if (enabled === next) return;
    enabled = next;
    if (enabled && mapRef) {
      ensureLayers(mapRef);
      renderFrame();
      startLoop();
    } else {
      stopLoop();
      clearSources();
    }
  }

  function destroy() {
    stopLoop();
    clearSources();
    vehicles = [];
    lastSignature = '';
    mapRef = null;
    enabled = false;
  }

  window.FLATEU_VEHICLES_3D = {
    attach,
    ensureLayers,
    syncRoutes,
    setEnabled,
    destroy
  };
})();
