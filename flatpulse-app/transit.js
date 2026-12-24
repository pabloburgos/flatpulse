/* FlatEU Multi-Modal Live Transit Engine (Metro, Cercanías/Rail, Tram/Metro Ligero, Bus + All Real Stops)
 * Features:
 *   - Per-city tailored transit profiles & local network labels (e.g. Burgos -> Bus Urbano only,
 *     Madrid -> Metro, Cercanías C-1..C-10, Metro Ligero, EMT Bus)
 *   - High-contrast 20-color palette for bus lines
 *   - Full-city loading with IndexedDB 7-day cache + backend /api/transit + 4 Overpass mirrors
 *   - Ordered stop itineraries & route distance calculation
 */
(function () {
  'use strict';

  const OVERPASS_ENDPOINTS = [
    'https://overpass-api.de/api/interpreter',
    'https://overpass.private.coffee/api/interpreter',
    'https://overpass.kumi.systems/api/interpreter',
    'https://lz4.overpass-api.de/api/interpreter'
  ];

  const IDB_NAME = 'flateu_transit_idb_v7';
  const IDB_STORE = 'layers';
  const CACHE_TTL_MS = 7 * 24 * 60 * 60 * 1000; // 7 days
  const memCache = new Map();
  let idbPromise = null;

  const MODE_META = {
    metro: { label: 'Metro', short: 'M', defaultColor: '#5E62F0' },
    rail:  { label: 'Cercanías', short: 'C', defaultColor: '#10B981' },
    tram:  { label: 'Tranvía', short: 'T', defaultColor: '#F59E0B' },
    bus:   { label: 'Bus', short: 'B', defaultColor: '#0EA5E9' }
  };

  const MODE_PALETTES = {
    metro: ['#30A3DC', '#E51937', '#FFD000', '#82C341', '#F7941D', '#993399', '#E36DA9', '#0055A4', '#009966', '#996633'],
    rail:  ['#008B47', '#004A99', '#E30613', '#F5A800', '#8E3A8D', '#52A9DF', '#8CC63F', '#EA580C'],
    tram:  ['#F59E0B', '#14B8A6', '#8B5CF6', '#EC4899', '#06B6D4', '#84CC16'],
    bus:   [
      '#E11D48', '#2563EB', '#16A34A', '#F59E0B', '#9333EA', '#06B6D4',
      '#EA580C', '#84CC16', '#DB2777', '#0EA5E9', '#DC2626', '#10B981',
      '#4F46E5', '#EAB308', '#C026D3', '#0D9488', '#F97316', '#65A30D',
      '#7C3AED', '#0284C7', '#BE123C', '#14B8A6', '#A855F7', '#FB7185'
    ]
  };

  // Per-city custom transit mode availability & official local branding
  const CITY_TRANSIT_PROFILES = {
    madrid:    { modes: ['metro', 'rail', 'tram', 'bus'], labels: { metro: 'Metro', rail: 'Cercanías', tram: 'Metro Ligero', bus: 'EMT Bus' }, defaultMode: 'metro', railRefRegex: /^C-?\d+[a-z]?$/i, radii: { metro: 22, rail: 30, tram: 18, bus: 14 } },
    barcelona: { modes: ['metro', 'rail', 'tram', 'bus'], labels: { metro: 'Metro', rail: 'Rodalies', tram: 'TRAM', bus: 'TMB Bus' }, defaultMode: 'metro' },
    valencia:  { modes: ['metro', 'rail', 'tram', 'bus'], labels: { metro: 'Metrovalencia', rail: 'Cercanías', tram: 'Tranvía', bus: 'EMT Bus' }, defaultMode: 'metro' },
    bilbao:    { modes: ['metro', 'rail', 'tram', 'bus'], labels: { metro: 'Metro Bilbao', rail: 'Cercanías', tram: 'Tranvía', bus: 'Bilbobus' }, defaultMode: 'metro' },
    sevilla:   { modes: ['metro', 'rail', 'tram', 'bus'], labels: { metro: 'Metro', rail: 'Cercanías', tram: 'MetroCentro', bus: 'TUSSAM' }, defaultMode: 'metro' },
    malaga:    { modes: ['metro', 'rail', 'bus'], labels: { metro: 'Metro', rail: 'Cercanías', bus: 'EMT Bus' }, defaultMode: 'metro' },
    granada:   { modes: ['tram', 'bus'], labels: { tram: 'Metro Granada', bus: 'Bus Urbano' }, defaultMode: 'tram' },
    zaragoza:  { modes: ['rail', 'tram', 'bus'], labels: { rail: 'Cercanías', tram: 'Tranvía', bus: 'Bus Urbano' }, defaultMode: 'tram' },
    alicante:  { modes: ['rail', 'tram', 'bus'], labels: { rail: 'Cercanías', tram: 'TRAM Alicante', bus: 'Bus Urbano' }, defaultMode: 'tram' },
    murcia:    { modes: ['rail', 'tram', 'bus'], labels: { rail: 'Cercanías', tram: 'Tranvía', bus: 'Bus Urbano' }, defaultMode: 'tram' },
    tenerife:  { modes: ['tram', 'bus'], labels: { tram: 'Tranvía Tenerife', bus: 'Titsa Bus' }, defaultMode: 'tram' },
    palma:     { modes: ['metro', 'rail', 'bus'], labels: { metro: 'Metro Palma', rail: 'SFM Tren', bus: 'EMT Palma' }, defaultMode: 'bus' },
    burgos:    { modes: ['bus'], labels: { bus: 'Bus Urbano' }, defaultMode: 'bus', radii: { bus: 12 } },
    paris:     { modes: ['metro', 'rail', 'tram', 'bus'], labels: { metro: 'Métro', rail: 'RER', tram: 'Tramway', bus: 'Bus RATP' }, defaultMode: 'metro' },
    berlin:    { modes: ['metro', 'rail', 'tram', 'bus'], labels: { metro: 'U-Bahn', rail: 'S-Bahn', tram: 'Tram', bus: 'BVG Bus' }, defaultMode: 'metro' },
    munich:    { modes: ['metro', 'rail', 'tram', 'bus'], labels: { metro: 'U-Bahn', rail: 'S-Bahn', tram: 'Tram', bus: 'MVG Bus' }, defaultMode: 'metro' },
    london:    { modes: ['metro', 'rail', 'tram', 'bus'], labels: { metro: 'Underground', rail: 'Overground', tram: 'Tram / DLR', bus: 'London Bus' }, defaultMode: 'metro' },
    warsaw:    { modes: ['metro', 'rail', 'tram', 'bus'], labels: { metro: 'Metro', rail: 'SKM', tram: 'Tramwaje', bus: 'ZTM Bus' }, defaultMode: 'metro' },
    milan:     { modes: ['metro', 'rail', 'tram', 'bus'], labels: { metro: 'Metro', rail: 'Suburbano S', tram: 'Tram ATM', bus: 'Bus ATM' }, defaultMode: 'metro' },
    rome:      { modes: ['metro', 'rail', 'tram', 'bus'], labels: { metro: 'Metro', rail: 'FL Regionali', tram: 'Tram', bus: 'Bus ATAC' }, defaultMode: 'metro' },
    lisbon:    { modes: ['metro', 'rail', 'tram', 'bus'], labels: { metro: 'Metro', rail: 'CP Urbanos', tram: 'Elétricos', bus: 'Carris Bus' }, defaultMode: 'metro' },
    prague:    { modes: ['metro', 'rail', 'tram', 'bus'], labels: { metro: 'Metro', rail: 'Esko S', tram: 'Tramvaje', bus: 'PID Bus' }, defaultMode: 'metro' },
    vienna:    { modes: ['metro', 'rail', 'tram', 'bus'], labels: { metro: 'U-Bahn', rail: 'S-Bahn', tram: 'Straßenbahn', bus: 'Bus' }, defaultMode: 'metro' },
    amsterdam: { modes: ['metro', 'rail', 'tram', 'bus'], labels: { metro: 'Metro', rail: 'NS Sprinter', tram: 'Tram', bus: 'GVB Bus' }, defaultMode: 'metro' },
    brussels:  { modes: ['metro', 'rail', 'tram', 'bus'], labels: { metro: 'Métro', rail: 'Train S', tram: 'Tram', bus: 'Bus STIB' }, defaultMode: 'metro' },
    budapest:  { modes: ['metro', 'rail', 'tram', 'bus'], labels: { metro: 'Metró', rail: 'HÉV', tram: 'Villamos', bus: 'BKK Bus' }, defaultMode: 'metro' },
    athens:    { modes: ['metro', 'rail', 'tram', 'bus'], labels: { metro: 'Metro', rail: 'Proastiakos', tram: 'Tram', bus: 'OASA Bus' }, defaultMode: 'metro' }
  };

  const CITIES_WITH_METRO = new Set([
    'madrid', 'barcelona', 'valencia', 'bilbao', 'sevilla', 'malaga', 'palma',
    'paris', 'lyon', 'marseille', 'lille', 'toulouse', 'rennes',
    'berlin', 'munich', 'hamburg', 'nuremberg', 'frankfurt',
    'london', 'glasgow', 'newcastle', 'liverpool',
    'milan', 'rome', 'naples', 'turin', 'genoa', 'catania', 'brescia',
    'lisbon', 'porto', 'warsaw', 'prague', 'vienna', 'amsterdam', 'rotterdam',
    'brussels', 'budapest', 'athens', 'thessaloniki', 'stockholm', 'copenhagen',
    'helsinki', 'oslo', 'bucharest', 'sofia', 'istanbul', 'ankara', 'izmir',
    'bursa', 'adana', 'kyiv', 'kharkiv', 'dnipro', 'tbilisi', 'yerevan', 'lausanne'
  ]);

  const CITIES_WITH_RAIL = new Set([
    'madrid', 'barcelona', 'valencia', 'bilbao', 'sevilla', 'malaga', 'zaragoza',
    'alicante', 'murcia', 'san-sebastian', 'cadiz', 'palma', 'alcala-de-henares', 'getafe', 'leganes',
    'sabadell', 'terrassa', 'badalona', 'santander', 'oviedo', 'gijon',
    'paris', 'lyon', 'berlin', 'munich', 'hamburg', 'frankfurt', 'stuttgart', 'cologne',
    'dusseldorf', 'leipzig', 'dresden', 'hannover', 'nuremberg', 'bremen', 'dortmund',
    'essen', 'bochum', 'duisburg', 'mannheim', 'mainz', 'wiesbaden', 'potsdam', 'rostock', 'magdeburg', 'halle',
    'london', 'birmingham', 'manchester', 'glasgow', 'leeds', 'liverpool', 'edinburgh', 'cardiff', 'belfast',
    'warsaw', 'gdansk', 'gdynia', 'sopot', 'krakow', 'wroclaw', 'poznan', 'katowice', 'lodz',
    'milan', 'rome', 'turin', 'naples', 'genoa', 'bologna', 'florence', 'palermo', 'bari',
    'lisbon', 'porto', 'coimbra', 'braga', 'aveiro',
    'prague', 'brno', 'ostrava', 'vienna', 'graz', 'salzburg', 'innsbruck', 'linz',
    'amsterdam', 'rotterdam', 'utrecht', 'the-hague', 'eindhoven', 'haarlem', 'leiden', 'delft',
    'brussels', 'antwerp', 'ghent', 'leuven', 'liege', 'charleroi',
    'budapest', 'athens', 'thessaloniki', 'dublin', 'stockholm', 'gothenburg', 'malmo',
    'copenhagen', 'oslo', 'helsinki', 'zurich', 'geneva', 'basel', 'bern', 'lausanne', 'lucerne', 'st-gallen', 'winterthur',
    'bratislava', 'zagreb', 'belgrade', 'istanbul', 'ankara', 'izmir', 'kyiv'
  ]);

  const CITIES_WITH_TRAM = new Set([
    'madrid', 'barcelona', 'valencia', 'bilbao', 'sevilla', 'granada', 'zaragoza', 'alicante', 'murcia', 'tenerife', 'vitoria',
    'paris', 'lyon', 'marseille', 'bordeaux', 'toulouse', 'lille', 'montpellier', 'nantes', 'strasbourg',
    'grenoble', 'nice', 'dijon', 'clermont-ferrand', 'reims', 'rouen', 'caen', 'orleans', 'besancon',
    'saint-etienne', 'mulhouse', 'tours', 'angers', 'brest', 'le-havre', 'toulon',
    'berlin', 'munich', 'hamburg', 'frankfurt', 'cologne', 'dusseldorf', 'stuttgart', 'leipzig',
    'dresden', 'hannover', 'nuremberg', 'bremen', 'dortmund', 'essen', 'bochum', 'duisburg',
    'karlsruhe', 'freiburg', 'heidelberg', 'augsburg', 'ulm', 'wurzburg', 'mainz', 'mannheim',
    'darmstadt', 'kassel', 'erfurt', 'jena', 'halle', 'magdeburg', 'potsdam', 'rostock', 'braunschweig', 'bielefeld', 'chemnitz', 'bonn',
    'warsaw', 'krakow', 'wroclaw', 'gdansk', 'poznan', 'lodz', 'szczecin', 'bydgoszcz', 'torun', 'katowice', 'olsztyn', 'czestochowa', 'gliwice', 'zabrze', 'bytom', 'elblag',
    'milan', 'rome', 'turin', 'florence', 'naples', 'venice', 'padua', 'bergamo', 'palermo', 'messina', 'cagliari', 'sassari',
    'lisbon', 'porto', 'prague', 'brno', 'ostrava', 'plzen', 'olomouc', 'liberec',
    'vienna', 'graz', 'linz', 'innsbruck', 'amsterdam', 'rotterdam', 'the-hague', 'utrecht',
    'brussels', 'antwerp', 'ghent', 'charleroi', 'budapest', 'debrecen', 'szeged', 'miskolc',
    'athens', 'dublin', 'stockholm', 'gothenburg', 'lund', 'oslo', 'bergen', 'trondheim',
    'helsinki', 'tampere', 'aarhus', 'odense', 'zurich', 'geneva', 'basel', 'bern',
    'tallinn', 'riga', 'daugavpils', 'liepaja', 'bratislava', 'kosice', 'bucharest', 'cluj', 'iasi', 'timisoara', 'oradea', 'arad', 'craiova', 'galati', 'ploiesti',
    'sofia', 'zagreb', 'osijek', 'belgrade', 'sarajevo', 'istanbul', 'izmir', 'eskisehir', 'antalya', 'konya', 'bursa', 'kyiv', 'lviv', 'odesa', 'kharkiv', 'dnipro',
    'london', 'manchester', 'edinburgh', 'birmingham', 'sheffield', 'nottingham', 'croydon'
  ]);

  const DEFAULT_LABELS_BY_CC = {
    ES: { metro: 'Metro', rail: 'Cercanías', tram: 'Tranvía', bus: 'Bus Urbano' },
    FR: { metro: 'Métro', rail: 'RER / TER', tram: 'Tramway', bus: 'Bus' },
    DE: { metro: 'U-Bahn', rail: 'S-Bahn', tram: 'Tram', bus: 'Bus' },
    AT: { metro: 'U-Bahn', rail: 'S-Bahn', tram: 'Straßenbahn', bus: 'Bus' },
    CH: { metro: 'Métro', rail: 'S-Bahn', tram: 'Tram', bus: 'Bus' },
    IT: { metro: 'Metro', rail: 'Suburbano', tram: 'Tram', bus: 'Bus Urbano' },
    PT: { metro: 'Metro', rail: 'Comboio', tram: 'Elétrico', bus: 'Autocarro' },
    PL: { metro: 'Metro', rail: 'SKM / Kolej', tram: 'Tramwaj', bus: 'Autobus' },
    GB: { metro: 'Metro', rail: 'Rail', tram: 'Tram', bus: 'Bus' },
    NL: { metro: 'Metro', rail: 'Sprinter', tram: 'Tram', bus: 'Bus' },
    BE: { metro: 'Métro', rail: 'Train S', tram: 'Tram', bus: 'Bus' },
    CZ: { metro: 'Metro', rail: 'Esko S', tram: 'Tramvaj', bus: 'Bus' },
    HU: { metro: 'Metró', rail: 'HÉV', tram: 'Villamos', bus: 'Bus' }
  };

  function getCityTransitProfile(city) {
    if (!city) {
      return { modes: ['bus'], labels: { bus: 'Bus Urbano' }, defaultMode: 'bus', railRefRegex: null, radii: { metro: 22, rail: 30, tram: 18, bus: 13 } };
    }
    const id = String(city.id || '').toLowerCase();
    const cc = String(city.cc || 'EU').toUpperCase();
    const custom = CITY_TRANSIT_PROFILES[id];
    if (custom) {
      return {
        modes: custom.modes.slice(),
        labels: Object.assign({}, MODE_META, custom.labels),
        defaultMode: custom.defaultMode || custom.modes[0] || 'bus',
        railRefRegex: custom.railRefRegex || null,
        radii: Object.assign({ metro: 22, rail: 30, tram: 18, bus: 13 }, custom.radii || {})
      };
    }

    const modes = [];
    if (CITIES_WITH_METRO.has(id)) modes.push('metro');
    if (CITIES_WITH_RAIL.has(id)) modes.push('rail');
    if (CITIES_WITH_TRAM.has(id)) modes.push('tram');
    modes.push('bus');

    const ccLabels = DEFAULT_LABELS_BY_CC[cc] || { metro: 'Metro', rail: 'Rail', tram: 'Tram', bus: 'Bus' };
    return {
      modes,
      labels: Object.assign({}, ccLabels),
      defaultMode: modes[0] || 'bus',
      railRefRegex: null,
      radii: { metro: 22, rail: 30, tram: 18, bus: 13 }
    };
  }

  function haversineKm(lat1, lng1, lat2, lng2) {
    const r = 6371;
    const toRad = Math.PI / 180;
    const p1 = lat1 * toRad;
    const p2 = lat2 * toRad;
    const dp = (lat2 - lat1) * toRad;
    const dl = (lng2 - lng1) * toRad;
    const a = Math.sin(dp / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2;
    return 2 * r * Math.asin(Math.min(1, Math.sqrt(a)));
  }

  // Official line color overrides for clean display when OSM omits a colour tag
  const OFFICIAL_LINE_COLORS = {
    madrid: {
      '1': '#30A3DC', 'L1': '#30A3DC', '2': '#E51937', 'L2': '#E51937',
      '3': '#FFD000', 'L3': '#FFD000', '4': '#996633', 'L4': '#996633',
      '5': '#82C341', 'L5': '#82C341', '6': '#8C8C8C', 'L6': '#8C8C8C',
      '7': '#F7941D', 'L7': '#F7941D', '8': '#E36DA9', 'L8': '#E36DA9',
      '9': '#993399', 'L9': '#993399', '10': '#0055A4', 'L10': '#0055A4',
      '11': '#009966', 'L11': '#009966', '12': '#A68A3E', 'L12': '#A68A3E',
      'R': '#0055A4', 'C-1': '#52A9DF', 'C1': '#52A9DF', 'C-2': '#008B47', 'C2': '#008B47',
      'C-3': '#8E3A8D', 'C3': '#8E3A8D', 'C-4': '#004A99', 'C-4a': '#004A99', 'C-4b': '#004A99', 'C4': '#004A99',
      'C-5': '#F5A800', 'C5': '#F5A800', 'C-7': '#E30613', 'C7': '#E30613',
      'C-8': '#6B7280', 'C8': '#6B7280', 'C-9': '#F97316', 'C9': '#F97316',
      'C-10': '#8CC63F', 'C10': '#8CC63F',
      'ML1': '#3B82F6', 'ML2': '#9333EA', 'ML3': '#EF4444', 'ML4': '#10B981'
    },
    barcelona: {
      'L1': '#E1251B', 'L2': '#9B26B6', 'L3': '#009E49', 'L4': '#F7B500',
      'L5': '#0072CE', 'L6': '#7C6992', 'L7': '#A0522D', 'L8': '#E47BB2',
      'L9N': '#F77F00', 'L9S': '#F77F00', 'L10N': '#00A3E0', 'L10S': '#00A3E0', 'L11': '#84BD00'
    },
    burgos: {
      'L1': '#E11D48', 'L01': '#E11D48', '1': '#E11D48',
      'L2': '#F59E0B', 'L02': '#F59E0B', '2': '#F59E0B',
      'L3': '#84CC16', 'L03': '#84CC16', '3': '#84CC16',
      'L4': '#64748B', 'L04': '#64748B', '4': '#64748B',
      'L5': '#C084FC', 'L05': '#C084FC', '5': '#C084FC',
      'L6': '#86198F', 'L06': '#86198F', '6': '#86198F',
      'L7': '#7C3AED', 'L07': '#7C3AED', '7': '#7C3AED',
      'L8': '#0D9488', 'L08': '#0D9488', '8': '#0D9488',
      'L9': '#38BDF8', 'L09': '#38BDF8', '9': '#38BDF8',
      'L10': '#4F46E5', '10': '#4F46E5',
      'L11': '#FB7185', '11': '#FB7185',
      'L12': '#2563EB', '12': '#2563EB',
      'L13': '#0284C7', '13': '#0284C7',
      'L14': '#0E7490', '14': '#0E7490',
      'L15': '#1D4ED8', '15': '#1D4ED8',
      'L16': '#B45309', '16': '#B45309',
      'L17': '#4ADE80', '17': '#4ADE80',
      'L18': '#DB2777', '18': '#DB2777',
      'L19': '#14B8A6', '19': '#14B8A6',
      'L20': '#A3E635', '20': '#A3E635',
      'L21': '#16A34A', '21': '#16A34A',
      'L22': '#EA580C', '22': '#EA580C', 'L22 C1': '#EA580C', 'L22 C2': '#EA580C',
      'L23': '#06B6D4', '23': '#06B6D4'
    },
    warsaw: { 'M1': '#0066B3', 'M2': '#E30613', 'S1': '#E30613', 'S2': '#009640', 'S3': '#FFD000', 'S4': '#9333EA' }
  };

  function darkenHex(hex, amount = 0.34) {
    const raw = String(hex || '').trim();
    const m = raw.match(/^#([0-9a-f]{3}|[0-9a-f]{6})$/i);
    if (!m) return raw || '#334155';
    let h = m[1];
    if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
    const f = Math.max(0, Math.min(1, 1 - amount));
    const r = Math.round(parseInt(h.slice(0, 2), 16) * f);
    const g = Math.round(parseInt(h.slice(2, 4), 16) * f);
    const b = Math.round(parseInt(h.slice(4, 6), 16) * f);
    return '#' + [r, g, b].map((v) => v.toString(16).padStart(2, '0')).join('');
  }

  function hashColor(str, mode) {
    const pal = MODE_PALETTES[mode] || MODE_PALETTES.metro;
    let h = 2166136261 >>> 0;
    const s = String(str || 'X').toUpperCase();
    for (let i = 0; i < s.length; i++) {
      h = Math.imul(h ^ s.charCodeAt(i), 2654435761) >>> 0;
    }
    h = Math.imul(h ^ (h >>> 15), 2246822519) >>> 0;
    return pal[h % pal.length];
  }

  function normalizeColor(raw, cityId, ref, mode) {
    const cityMap = OFFICIAL_LINE_COLORS[cityId];
    if (cityMap && ref) {
      if (cityMap[ref]) return cityMap[ref];
      const up = String(ref).toUpperCase().trim();
      if (cityMap[up]) return cityMap[up];
    }
    const c = String(raw || '').trim();
    if (mode !== 'bus' && /^#([0-9a-f]{3}|[0-9a-f]{6})$/i.test(c)) return c;
    if (mode === 'bus' && /^#([0-9a-f]{3}|[0-9a-f]{6})$/i.test(c)) {
      if (!/^#(000|000000|fff|ffffff|808080|333|333333|666|666666)$/i.test(c)) return c;
    }
    return hashColor(ref, mode);
  }

  const PLATFORM_LABEL_RE = /^(vies?|v[ií]as?|voie[s]?|and[eé]n(?:es)?|platforms?|plat\.?|gleis(?:e)?|quais?|binari(?:o|os)?|peron(?:y|s)?|perrong(?:er)?|tracks?|spoor|sporen|n[aá]stupi[sš]t[eě]|v[aá]g[aá]ny|d[aá]rsenas?|stands?|bays?|gates?|kaje?s?|bahnsteig(?:e)?|steig|pl\.?)\s*[:#nº°.]?\s*(?:\d[\dA-Za-z\-/–—&,\.\s]{0,13}|[A-Za-z](?:\s*[-/–—&,]\s*[A-Za-z0-9]){0,3})$/i;
  const PURE_DIGITS_RE = /^\d{1,3}(\s*[-/–—&,]\s*\d{1,3})*$/;
  const PURE_SHORT_CODE_RE = /^[\dA-Z]{1,3}(\s*[-/–—&,]\s*[\dA-Z]{1,3})*$/i;

  function isPlatformJunkName(name, mode) {
    const s = String(name || '').trim();
    if (!s) return true;
    if (PLATFORM_LABEL_RE.test(s)) return true;
    if (PURE_DIGITS_RE.test(s)) return true;
    if (mode !== 'bus' && PURE_SHORT_CODE_RE.test(s)) return true;
    return false;
  }

  function normStopKey(name) {
    return String(name || '')
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .toLowerCase()
      .replace(/\b(metro|estacion|estación|station|bahnhof|gare|stazione|przystanek|stop)\b/g, '')
      .replace(/[^a-z0-9]+/g, ' ')
      .trim();
  }

  function naturalCompare(a, b) {
    return String(a).localeCompare(String(b), undefined, { numeric: true, sensitivity: 'base' });
  }

  function roundCoord(n) {
    return Math.round(n * 100000) / 100000;
  }

  function simplifyCoords(pts, minDeg = 0.00016) {
    if (!pts || pts.length <= 2) return pts || [];
    const out = [pts[0]];
    let last = pts[0];
    for (let i = 1; i < pts.length - 1; i++) {
      const p = pts[i];
      if (Math.abs(p[0] - last[0]) + Math.abs(p[1] - last[1]) >= minDeg) {
        out.push(p);
        last = p;
      }
    }
    out.push(pts[pts.length - 1]);
    return out;
  }

  function formatLineRef(tags, mode) {
    let ref = String((tags && (tags.ref || tags.short_name)) || '').trim();
    if (!ref && tags && tags.name) {
      const m = String(tags.name).match(/\b([LMURSTNC]\d+[A-Za-z]?|ML\d+|C-\d+[a-z]?|RER\s?[A-E]|\d{1,3}[A-Z]?)\b/);
      if (m) ref = m[1];
      else ref = String(tags.name).split(/[:(–—-]/)[0].trim().slice(0, 14);
    }
    if (!ref) ref = MODE_META[mode].short;
    if (mode === 'metro' && /^\d+$/.test(ref)) ref = 'L' + ref;
    return ref;
  }

  function findLineCrossingNear(lat, lng, lineA, lineB, maxKm) {
    if (!lineA || !lineB) return null;
    const cosLat = Math.max(0.2, Math.cos((lat * Math.PI) / 180));
    const toXY = (pt) => [(pt[1] - lng) * 111.32 * cosLat, (pt[0] - lat) * 110.574];
    const collectSegs = (ln) => {
      const out = [];
      const pushArr = (arr) => {
        if (!Array.isArray(arr)) return;
        for (let s = 0; s < arr.length; s++) {
          const seg = arr[s];
          if (!Array.isArray(seg) || seg.length < 2) continue;
          for (let i = 1; i < seg.length; i++) {
            const p1 = toXY(seg[i - 1]);
            const p2 = toXY(seg[i]);
            const minX = Math.min(p1[0], p2[0]);
            const maxX = Math.max(p1[0], p2[0]);
            const minY = Math.min(p1[1], p2[1]);
            const maxY = Math.max(p1[1], p2[1]);
            if (maxX < -maxKm || minX > maxKm || maxY < -maxKm || minY > maxKm) continue;
            out.push([p1[0], p1[1], p2[0], p2[1], minX, maxX, minY, maxY]);
          }
        }
      };
      pushArr(ln.segments);
      pushArr(ln.returnSegments);
      return out;
    };
    const segsA = collectSegs(lineA);
    const segsB = collectSegs(lineB);
    if (!segsA.length || !segsB.length) return null;

    let bestIx = null;
    let bestIxD = Infinity;
    let bestMid = null;
    let bestMidD = Infinity;

    for (let i = 0; i < segsA.length; i++) {
      const a = segsA[i];
      const rx = a[2] - a[0];
      const ry = a[3] - a[1];
      for (let j = 0; j < segsB.length; j++) {
        const b = segsB[j];
        if (a[5] >= b[4] - 0.04 && a[4] <= b[5] + 0.04 && a[7] >= b[6] - 0.04 && a[6] <= b[7] + 0.04) {
          const sx = b[2] - b[0];
          const sy = b[3] - b[1];
          const denom = rx * sy - ry * sx;
          if (Math.abs(denom) > 1e-10) {
            const qpx = b[0] - a[0];
            const qpy = b[1] - a[1];
            const t = (qpx * sy - qpy * sx) / denom;
            const u = (qpx * ry - qpy * rx) / denom;
            if (t >= 0 && t <= 1 && u >= 0 && u <= 1) {
              const ix = a[0] + t * rx;
              const iy = a[1] + t * ry;
              const dOrigin = Math.hypot(ix, iy);
              if (dOrigin <= maxKm && dOrigin < bestIxD) {
                bestIxD = dOrigin;
                bestIx = [lat + iy / 110.574, lng + ix / (111.32 * cosLat)];
              }
            }
          }
        }
        // Track closest midpoint between endpoints if no exact intersection
        if (bestIx === null) {
          const ptsA = [[a[0], a[1]], [a[2], a[3]]];
          const ptsB = [[b[0], b[1]], [b[2], b[3]]];
          for (let pa = 0; pa < 2; pa++) {
            for (let pb = 0; pb < 2; pb++) {
              const d = Math.hypot(ptsA[pa][0] - ptsB[pb][0], ptsA[pa][1] - ptsB[pb][1]);
              if (d < bestMidD) {
                bestMidD = d;
                const mx = (ptsA[pa][0] + ptsB[pb][0]) * 0.5;
                const my = (ptsA[pa][1] + ptsB[pb][1]) * 0.5;
                bestMid = [lat + my / 110.574, lng + mx / (111.32 * cosLat)];
              }
            }
          }
        }
      }
    }

    if (bestIx) return [roundCoord(bestIx[0]), roundCoord(bestIx[1])];
    if (bestMid && bestMidD <= 0.035) return [roundCoord(bestMid[0]), roundCoord(bestMid[1])];
    return null;
  }

  function buildNormalizedResult(linesInput, mode, source) {
    const lines = [];
    const lineById = new Map();
    const bucketsByKey = new Map();

    const addStop = (name, lat, lng, lineObj) => {
      if (!name || !isFinite(lat) || !isFinite(lng)) return;
      const cleanName = String(name).trim();
      const keyBase = normStopKey(cleanName);
      if (!keyBase) return;
      let list = bucketsByKey.get(keyBase);
      if (!list) {
        list = [];
        bucketsByKey.set(keyBase, list);
      }
      let bucket = null;
      for (let i = 0; i < list.length; i++) {
        const probe = list[i];
        const d = haversineKm(lat, lng, probe.lat, probe.lng);
        // Merge within 42m (any lines), or within 280m when it's a duplicate stop on the SAME line
        if (d <= 0.042 || (lineObj && d <= 0.28 && probe._lineIds.has(lineObj.id))) {
          bucket = probe;
          break;
        }
      }
      if (!bucket) {
        bucket = { keyBase, name: cleanName, lat: roundCoord(lat), lng: roundCoord(lng), lines: [], _lineIds: new Set() };
        list.push(bucket);
      }
      if (lineObj && !bucket._lineIds.has(lineObj.id)) {
        bucket._lineIds.add(lineObj.id);
        bucket.lines.push({ id: lineObj.id, color: lineObj.color, mode });
      }
    };

    linesInput.forEach((ln) => {
      const itin = (Array.isArray(ln.itinerary) && ln.itinerary.length >= 2) ? ln.itinerary : (ln.stops || []);
      let distKm = typeof ln.distanceKm === 'number' ? ln.distanceKm : 0;
      if (!distKm && itin.length >= 2) {
        for (let i = 1; i < itin.length; i++) {
          distKm += haversineKm(itin[i - 1].lat, itin[i - 1].lng, itin[i].lat, itin[i].lng);
        }
        distKm = Math.round(distKm * 10) / 10;
      }
      const lineObj = {
        id: ln.id,
        name: ln.name || ln.id,
        color: ln.color,
        returnColor: mode === 'metro' ? ln.color : (ln.returnColor || darkenHex(ln.color, 0.34)),
        mode,
        segments: ln.segments || [],
        returnSegments: mode === 'metro' ? [] : (ln.returnSegments || []),
        stops: ln.stops || [],
        itinerary: itin,
        distanceKm: distKm
      };
      lines.push(lineObj);
      lineById.set(lineObj.id, lineObj);
      lineObj.stops.forEach((st) => addStop(st.name, st.lat, st.lng, lineObj));
    });

    // For metro interchanges, merge same-name buckets <=160m apart when their lines actually cross nearby
    if (mode === 'metro') {
      bucketsByKey.forEach((list) => {
        if (list.length < 2) return;
        for (let i = 0; i < list.length; i++) {
          if (list[i]._merged) continue;
          for (let j = i + 1; j < list.length; j++) {
            if (list[j]._merged) continue;
            const a = list[i];
            const b = list[j];
            if (haversineKm(a.lat, a.lng, b.lat, b.lng) > 0.16) continue;
            let sharesLine = false;
            a._lineIds.forEach((id) => { if (b._lineIds.has(id)) sharesLine = true; });
            if (sharesLine) continue;
            const lnA = lineById.get(a.lines[0].id);
            const lnB = lineById.get(b.lines[0].id);
            const midLat = (a.lat + b.lat) * 0.5;
            const midLng = (a.lng + b.lng) * 0.5;
            const cross = findLineCrossingNear(midLat, midLng, lnA, lnB, 0.20);
            if (cross) {
              b.lines.forEach((lo) => {
                if (!a._lineIds.has(lo.id)) {
                  a._lineIds.add(lo.id);
                  a.lines.push(lo);
                }
              });
              a.lat = cross[0];
              a.lng = cross[1];
              b._merged = true;
            }
          }
        }
      });
    }

    lines.sort((a, b) => naturalCompare(a.id, b.id));
    const maxCrossKm = mode === 'bus' ? 0.09 : 0.22;
    const stops = [];
    bucketsByKey.forEach((list) => {
      list.forEach((b) => {
        if (b._merged) return;
        b.lines.sort((a, c) => naturalCompare(a.id, c.id));
        let lat = b.lat;
        let lng = b.lng;
        if (b.lines.length >= 2) {
          const cross = findLineCrossingNear(lat, lng, lineById.get(b.lines[0].id), lineById.get(b.lines[1].id), maxCrossKm);
          if (cross) {
            lat = cross[0];
            lng = cross[1];
          }
        }
        stops.push({ name: b.name, lat, lng, mode, lines: b.lines });
      });
    });
    return { source, mode, lines, stops };
  }

  function makeBuiltInLine(id, name, color, stations, closedLoop) {
    const pts = stations.map((s) => [s[1], s[2]]);
    if (closedLoop && pts.length > 2) pts.push(pts[0]);
    return {
      id,
      name,
      color,
      segments: [pts],
      stops: stations.map((s) => ({ name: s[0], lat: s[1], lng: s[2] }))
    };
  }

  // ==================== BUILT-IN ACCURATE TRANSIT FALLBACKS ====================
  const BUILTIN_TRANSIT = {
    madrid: {
      metro: [
        makeBuiltInLine('L1', 'Línea 1 · Pinar de Chamartín – Valdecarros', '#30A3DC', [
          ['Pinar de Chamartín', 40.4801, -3.6668], ['Bambú', 40.4768, -3.6764], ['Chamartín', 40.4721, -3.6825],
          ['Plaza de Castilla', 40.4669, -3.6892], ['Valdeacederas', 40.4643, -3.6953], ['Tetuán', 40.4606, -3.6981],
          ['Estrecho', 40.4539, -3.7029], ['Alvarado', 40.4501, -3.7032], ['Cuatro Caminos', 40.4469, -3.7038],
          ['Ríos Rosas', 40.4420, -3.7016], ['Iglesia', 40.4348, -3.7015], ['Bilbao', 40.4290, -3.7022],
          ['Tribunal', 40.4263, -3.7010], ['Gran Vía', 40.4200, -3.7017], ['Sol', 40.4169, -3.7035],
          ['Tirso de Molina', 40.4123, -3.7045], ['Antón Martín', 40.4122, -3.6991], ['Estación del Arte', 40.4090, -3.6929],
          ['Atocha', 40.4066, -3.6895], ['Menéndez Pelayo', 40.4044, -3.6805], ['Pacífico', 40.4012, -3.6750],
          ['Puente de Vallecas', 40.3979, -3.6691], ['Nueva Numancia', 40.3951, -3.6630], ['Portazgo', 40.3932, -3.6574],
          ['Buenos Aires', 40.3914, -3.6531], ['Alto del Arenal', 40.3899, -3.6453], ['Miguel Hernández', 40.3877, -3.6383],
          ['Sierra de Guadalupe', 40.3822, -3.6248], ['Villa de Vallecas', 40.3797, -3.6213], ['Congosto', 40.3723, -3.6186],
          ['La Gavia', 40.3693, -3.6126], ['Las Suertes', 40.3633, -3.6000], ['Valdecarros', 40.3600, -3.5931]
        ]),
        makeBuiltInLine('L2', 'Línea 2 · Las Rosas – Cuatro Caminos', '#E51937', [
          ['Las Rosas', 40.4237, -3.6038], ['Avenida de Guadalajara', 40.4219, -3.6119], ['Alsacia', 40.4184, -3.6236],
          ['La Almudena', 40.4234, -3.6391], ['La Elipa', 40.4267, -3.6500], ['Ventas', 40.4310, -3.6634],
          ['Manuel Becerra', 40.4279, -3.6692], ['Goya', 40.4245, -3.6758], ['Príncipe de Vergara', 40.4232, -3.6801],
          ['Retiro', 40.4212, -3.6859], ['Banco de España', 40.4192, -3.6951], ['Sevilla', 40.4182, -3.6992],
          ['Sol', 40.4169, -3.7035], ['Ópera', 40.4179, -3.7094], ['Santo Domingo', 40.4201, -3.7082],
          ['Noviciado', 40.4247, -3.7073], ['San Bernardo', 40.4304, -3.7058], ['Quevedo', 40.4337, -3.7047],
          ['Canal', 40.4384, -3.7042], ['Cuatro Caminos', 40.4469, -3.7038]
        ]),
        makeBuiltInLine('L3', 'Línea 3 · Moncloa – Villaverde Alto', '#FFD000', [
          ['Moncloa', 40.4348, -3.7195], ['Argüelles', 40.4307, -3.7161], ['Ventura Rodríguez', 40.4272, -3.7137],
          ['Plaza de España', 40.4240, -3.7113], ['Callao', 40.4201, -3.7057], ['Sol', 40.4169, -3.7035],
          ['Lavapiés', 40.4086, -3.7009], ['Embajadores', 40.4052, -3.7024], ['Palos de la Frontera', 40.4032, -3.6941],
          ['Delicias', 40.3986, -3.6942], ['Legazpi', 40.3911, -3.6950], ['Almendrales', 40.3834, -3.6981],
          ['Hospital 12 de Octubre', 40.3753, -3.6961], ['San Fermín-Orcasur', 40.3698, -3.6922],
          ['Ciudad de los Ángeles', 40.3596, -3.6942], ['Villaverde Bajo-Cruce', 40.3507, -3.6927],
          ['San Cristóbal', 40.3422, -3.6935], ['Villaverde Alto', 40.3413, -3.7117]
        ]),
        makeBuiltInLine('L4', 'Línea 4 · Argüelles – Pinar de Chamartín', '#996633', [
          ['Argüelles', 40.4307, -3.7161], ['San Bernardo', 40.4304, -3.7058], ['Bilbao', 40.4290, -3.7022],
          ['Alonso Martínez', 40.4276, -3.6957], ['Colón', 40.4254, -3.6910], ['Serrano', 40.4257, -3.6867],
          ['Velázquez', 40.4252, -3.6836], ['Goya', 40.4245, -3.6758], ['Lista', 40.4293, -3.6753],
          ['Diego de León', 40.4348, -3.6746], ['Avenida de América', 40.4379, -3.6766], ['Prosperidad', 40.4437, -3.6744],
          ['Alfonso XIII', 40.4480, -3.6680], ['Avenida de la Paz', 40.4535, -3.6612], ['Arturo Soria', 40.4559, -3.6559],
          ['Esperanza', 40.4596, -3.6451], ['Canillas', 40.4642, -3.6365], ['Mar de Cristal', 40.4711, -3.6386],
          ['San Lorenzo', 40.4744, -3.6396], ['Parque de Santa María', 40.4767, -3.6455], ['Hortaleza', 40.4754, -3.6524],
          ['Manoteras', 40.4769, -3.6626], ['Pinar de Chamartín', 40.4801, -3.6668]
        ]),
        makeBuiltInLine('L5', 'Línea 5 · Alameda de Osuna – Casa de Campo', '#82C341', [
          ['Alameda de Osuna', 40.4576, -3.5880], ['El Capricho', 40.4533, -3.5951], ['Canillejas', 40.4492, -3.6088],
          ['Torre Arias', 40.4437, -3.6169], ['Suanzes', 40.4404, -3.6269], ['Ciudad Lineal', 40.4379, -3.6382],
          ['Pueblo Nuevo', 40.4357, -3.6427], ['Quintana', 40.4337, -3.6472], ['El Carmen', 40.4316, -3.6572],
          ['Ventas', 40.4310, -3.6634], ['Diego de León', 40.4348, -3.6746], ['Núñez de Balboa', 40.4326, -3.6815],
          ['Rubén Darío', 40.4335, -3.6890], ['Alonso Martínez', 40.4276, -3.6957], ['Chueca', 40.4228, -3.6976],
          ['Gran Vía', 40.4200, -3.7017], ['Callao', 40.4201, -3.7057], ['Ópera', 40.4179, -3.7094],
          ['La Latina', 40.4114, -3.7082], ['Puerta de Toledo', 40.4067, -3.7114], ['Acacias', 40.4038, -3.7067],
          ['Pirámides', 40.4017, -3.7114], ['Marqués de Vadillo', 40.3977, -3.7164], ['Urgel', 40.3935, -3.7240],
          ['Oporto', 40.3883, -3.7318], ['Vista Alegre', 40.3890, -3.7396], ['Carabanchel', 40.3877, -3.7412],
          ['Eugenia de Montijo', 40.3853, -3.7495], ['Aluche', 40.3856, -3.7604], ['Empalme', 40.3908, -3.7669],
          ['Campamento', 40.3947, -3.7685], ['Casa de Campo', 40.4032, -3.7611]
        ]),
        makeBuiltInLine('L6', 'Línea 6 · Circular', '#8C8C8C', [
          ['Laguna', 40.3991, -3.7443], ['Carpetana', 40.3926, -3.7412], ['Oporto', 40.3883, -3.7318],
          ['Opañel', 40.3897, -3.7231], ['Plaza Elíptica', 40.3849, -3.7186], ['Usera', 40.3867, -3.7070],
          ['Legazpi', 40.3911, -3.6950], ['Arganzuela-Planetario', 40.3933, -3.6887], ['Méndez Álvaro', 40.3955, -3.6778],
          ['Pacífico', 40.4012, -3.6750], ['Conde de Casal', 40.4071, -3.6708], ['Sainz de Baranda', 40.4152, -3.6695],
          ["O'Donnell", 40.4229, -3.6689], ['Manuel Becerra', 40.4279, -3.6692], ['Diego de León', 40.4348, -3.6746],
          ['Avenida de América', 40.4379, -3.6766], ['República Argentina', 40.4446, -3.6854],
          ['Nuevos Ministerios', 40.4464, -3.6920], ['Cuatro Caminos', 40.4469, -3.7038],
          ['Guzmán el Bueno', 40.4464, -3.7121], ['Vicente Aleixandre', 40.4464, -3.7186],
          ['Ciudad Universitaria', 40.4437, -3.7267], ['Moncloa', 40.4348, -3.7195], ['Argüelles', 40.4307, -3.7161],
          ['Príncipe Pío', 40.4212, -3.7204], ['Puerta del Ángel', 40.4140, -3.7271],
          ['Alto de Extremadura', 40.4097, -3.7385], ['Lucero', 40.4050, -3.7453]
        ], true),
        makeBuiltInLine('L7', 'Línea 7 · Estadio Metropolitano – Pitis', '#F7941D', [
          ['Estadio Metropolitano', 40.4328, -3.6002], ['Las Musas', 40.4331, -3.6079], ['San Blas', 40.4281, -3.6156],
          ['Simancas', 40.4276, -3.6258], ['García Noblejas', 40.4287, -3.6331], ['Ascao', 40.4300, -3.6409],
          ['Pueblo Nuevo', 40.4357, -3.6427], ['Barrio de la Concepción', 40.4384, -3.6515],
          ['Parque de las Avenidas', 40.4394, -3.6632], ['Cartagena', 40.4394, -3.6719],
          ['Avenida de América', 40.4379, -3.6766], ['Gregorio Marañón', 40.4383, -3.6914],
          ['Alonso Cano', 40.4386, -3.6991], ['Canal', 40.4384, -3.7042], ['Islas Filipinas', 40.4387, -3.7136],
          ['Guzmán el Bueno', 40.4464, -3.7121], ['Francos Rodríguez', 40.4567, -3.7125],
          ['Valdezarza', 40.4644, -3.7155], ['Antonio Machado', 40.4701, -3.7156], ['Peñagrande', 40.4757, -3.7163],
          ['Avenida de la Ilustración', 40.4799, -3.7182], ['Lacoma', 40.4847, -3.7239],
          ['Arroyofresno', 40.4904, -3.7255], ['Pitis', 40.4955, -3.7267]
        ]),
        makeBuiltInLine('L8', 'Línea 8 · Nuevos Ministerios – Aeropuerto T4', '#E36DA9', [
          ['Nuevos Ministerios', 40.4464, -3.6920], ['Colombia', 40.4564, -3.6767], ['Pinar del Rey', 40.4678, -3.6487],
          ['Mar de Cristal', 40.4711, -3.6386], ['Feria de Madrid', 40.4642, -3.6161],
          ['Aeropuerto T1-T2-T3', 40.4686, -3.5697], ['Barajas', 40.4759, -3.5827], ['Aeropuerto T4', 40.4918, -3.5933]
        ]),
        makeBuiltInLine('L9', 'Línea 9 · Paco de Lucía – Puerta de Arganda', '#993399', [
          ['Paco de Lucía', 40.4997, -3.7097], ['Mirasierra', 40.4908, -3.7157], ['Herrera Oria', 40.4841, -3.7078],
          ['Barrio del Pilar', 40.4775, -3.7037], ['Ventilla', 40.4700, -3.6956], ['Plaza de Castilla', 40.4669, -3.6892],
          ['Duque de Pastrana', 40.4673, -3.6790], ['Pío XII', 40.4631, -3.6758], ['Colombia', 40.4564, -3.6767],
          ['Concha Espina', 40.4508, -3.6784], ['Cruz del Rayo', 40.4442, -3.6788], ['Avenida de América', 40.4379, -3.6766],
          ['Núñez de Balboa', 40.4326, -3.6815], ['Príncipe de Vergara', 40.4232, -3.6801], ['Ibiza', 40.4183, -3.6776],
          ['Sainz de Baranda', 40.4152, -3.6695], ['Estrella', 40.4106, -3.6606], ['Vinateros', 40.4103, -3.6529],
          ['Artilleros', 40.4059, -3.6443], ['Pavones', 40.4005, -3.6353], ['Valdebernardo', 40.3999, -3.6213],
          ['Vicálvaro', 40.4043, -3.6087], ['San Cipriano', 40.4036, -3.6033], ['Puerta de Arganda', 40.4012, -3.5961]
        ]),
        makeBuiltInLine('L10', 'Línea 10 · Hospital Infanta Sofía – Puerta del Sur', '#0055A4', [
          ['Las Tablas', 40.5083, -3.6692], ['Montecarmelo', 40.5053, -3.6958], ['Tres Olivos', 40.5011, -3.6954],
          ['Fuencarral', 40.4945, -3.6932], ['Begoña', 40.4812, -3.6860], ['Chamartín', 40.4721, -3.6825],
          ['Plaza de Castilla', 40.4669, -3.6892], ['Cuzco', 40.4585, -3.6902], ['Santiago Bernabéu', 40.4519, -3.6908],
          ['Nuevos Ministerios', 40.4464, -3.6920], ['Gregorio Marañón', 40.4383, -3.6914],
          ['Alonso Martínez', 40.4276, -3.6957], ['Tribunal', 40.4263, -3.7010], ['Plaza de España', 40.4240, -3.7113],
          ['Príncipe Pío', 40.4212, -3.7204], ['Lago', 40.4162, -3.7351], ['Batán', 40.4077, -3.7532],
          ['Casa de Campo', 40.4032, -3.7611], ['Colonia Jardín', 40.3967, -3.7747], ['Aviación Española', 40.3836, -3.7840],
          ['Cuatro Vientos', 40.3771, -3.7918], ['Joaquín Vilumbrales', 40.3497, -3.8091], ['Puerta del Sur', 40.3452, -3.8124]
        ]),
        makeBuiltInLine('L11', 'Línea 11 · Plaza Elíptica – La Fortuna', '#009966', [
          ['Plaza Elíptica', 40.3849, -3.7186], ['Abrantes', 40.3806, -3.7279], ['Pan Bendito', 40.3759, -3.7339],
          ['San Francisco', 40.3733, -3.7393], ['Carabanchel Alto', 40.3705, -3.7513],
          ['La Peseta', 40.3644, -3.7568], ['La Fortuna', 40.3578, -3.7782]
        ]),
        makeBuiltInLine('L12', 'Línea 12 · MetroSur', '#A68A3E', [
          ['Puerta del Sur', 40.3452, -3.8124], ['Alcorcón Central', 40.3500, -3.8318],
          ['Universidad Rey Juan Carlos', 40.3347, -3.8726], ['Móstoles Central', 40.3289, -3.8634],
          ['Fuenlabrada Central', 40.2830, -3.7995], ['Getafe Central', 40.3095, -3.7336],
          ['El Casar', 40.3183, -3.7105], ['Leganés Central', 40.3288, -3.7712]
        ], true),
        makeBuiltInLine('R', 'Ramal · Ópera – Príncipe Pío', '#0055A4', [
          ['Ópera', 40.4179, -3.7094], ['Príncipe Pío', 40.4212, -3.7204]
        ])
      ],
      rail: [
        makeBuiltInLine('C-1', 'Cercanías C-1 · Príncipe Pío – Aeropuerto T4', '#52A9DF', [
          ['Príncipe Pío', 40.4212, -3.7204], ['Pirámides', 40.4027, -3.7115], ['Delicias', 40.3987, -3.6915],
          ['Méndez Álvaro', 40.3955, -3.6778], ['Atocha', 40.4066, -3.6895], ['Recoletos', 40.4206, -3.6908],
          ['Nuevos Ministerios', 40.4464, -3.6920], ['Chamartín', 40.4721, -3.6825],
          ['Fuente de la Mora', 40.4847, -3.6631], ['Valdebebas', 40.4820, -3.6164], ['Aeropuerto T4', 40.4918, -3.5933]
        ]),
        makeBuiltInLine('C-2', 'Cercanías C-2 · Chamartín – Alcalá / Guadalajara', '#008B47', [
          ['Chamartín', 40.4721, -3.6825], ['Nuevos Ministerios', 40.4464, -3.6920], ['Recoletos', 40.4206, -3.6908],
          ['Atocha', 40.4066, -3.6895], ['Asamblea de Madrid-Entrevías', 40.3822, -3.6685],
          ['El Pozo', 40.3765, -3.6584], ['Vallecas', 40.3823, -3.6251], ['Santa Eugenia', 40.3812, -3.6105],
          ['Vicálvaro', 40.4013, -3.5960], ['Coslada', 40.4237, -3.5612]
        ]),
        makeBuiltInLine('C-3', 'Cercanías C-3 · Aranjuez – Sol – Chamartín', '#8E3A8D', [
          ['El Casar', 40.3183, -3.7105], ['San Cristóbal Industrial', 40.3359, -3.6939],
          ['Villaverde Bajo', 40.3516, -3.6834], ['Atocha', 40.4066, -3.6895], ['Sol', 40.4169, -3.7035],
          ['Nuevos Ministerios', 40.4464, -3.6920], ['Chamartín', 40.4721, -3.6825]
        ]),
        makeBuiltInLine('C-4', 'Cercanías C-4 · Parla – Sol – Cantoblanco Universidad', '#004A99', [
          ['Getafe Centro', 40.3095, -3.7336], ['Las Margaritas-Universidad', 40.3230, -3.7212],
          ['Villaverde Alto', 40.3413, -3.7117], ['Villaverde Bajo', 40.3516, -3.6834], ['Atocha', 40.4066, -3.6895],
          ['Sol', 40.4169, -3.7035], ['Nuevos Ministerios', 40.4464, -3.6920], ['Chamartín', 40.4721, -3.6825],
          ['Fuencarral', 40.4940, -3.6813], ['Cantoblanco Universidad', 40.5446, -3.6996]
        ]),
        makeBuiltInLine('C-5', 'Cercanías C-5 · Móstoles – Embajadores – Atocha – Leganés', '#F5A800', [
          ['Móstoles', 40.3289, -3.8634], ['Alcorcón', 40.3500, -3.8318], ['Cuatro Vientos', 40.3771, -3.7918],
          ['Aluche', 40.3856, -3.7604], ['Laguna', 40.3991, -3.7443], ['Embajadores', 40.4052, -3.7024],
          ['Atocha', 40.4066, -3.6895], ['Méndez Álvaro', 40.3955, -3.6778], ['Doce de Octubre', 40.3767, -3.6860],
          ['Orcasitas', 40.3694, -3.7082], ['Puente Alcocer', 40.3517, -3.7124], ['Villaverde Alto', 40.3413, -3.7117],
          ['Leganés', 40.3288, -3.7712]
        ]),
        makeBuiltInLine('C-7', 'Cercanías C-7 · Príncipe Pío – Pozuelo – Pitis – Chamartín – Atocha', '#E30613', [
          ['Príncipe Pío', 40.4212, -3.7204], ['Aravaca', 40.4478, -3.7847], ['Pozuelo', 40.4470, -3.8075],
          ['Pitis', 40.4955, -3.7267], ['Mirasierra-Paco de Lucía', 40.4995, -3.7102],
          ['Ramón y Cajal', 40.4892, -3.6873], ['Chamartín', 40.4721, -3.6825],
          ['Nuevos Ministerios', 40.4464, -3.6920], ['Recoletos', 40.4206, -3.6908], ['Atocha', 40.4066, -3.6895]
        ]),
        makeBuiltInLine('C-10', 'Cercanías C-10 · Pozuelo – Príncipe Pío – Atocha – Chamartín', '#8CC63F', [
          ['Pozuelo', 40.4470, -3.8075], ['Aravaca', 40.4478, -3.7847], ['Príncipe Pío', 40.4212, -3.7204],
          ['Pirámides', 40.4027, -3.7115], ['Delicias', 40.3987, -3.6915], ['Méndez Álvaro', 40.3955, -3.6778],
          ['Atocha', 40.4066, -3.6895], ['Recoletos', 40.4206, -3.6908], ['Nuevos Ministerios', 40.4464, -3.6920],
          ['Chamartín', 40.4721, -3.6825]
        ])
      ],
      tram: [
        makeBuiltInLine('ML1', 'Metro Ligero 1 · Pinar de Chamartín – Las Tablas', '#3B82F6', [
          ['Pinar de Chamartín', 40.4801, -3.6668], ['Fuente de la Mora', 40.4847, -3.6631],
          ['Virgen del Cortijo', 40.4882, -3.6604], ['Antonio Saura', 40.4937, -3.6588],
          ['Álvarez de Villaamil', 40.4981, -3.6584], ['Blasco Ibáñez', 40.4998, -3.6638],
          ['María Tudor', 40.4983, -3.6688], ['Palas de Rey', 40.5037, -3.6699], ['Las Tablas', 40.5083, -3.6692]
        ]),
        makeBuiltInLine('ML2', 'Metro Ligero 2 · Colonia Jardín – Estación de Aravaca', '#9333EA', [
          ['Colonia Jardín', 40.3967, -3.7747], ['Prado de la Vega', 40.4018, -3.7852],
          ['Somosaguas Sur', 40.4119, -3.7913], ['Campus de Somosaguas', 40.4335, -3.7975],
          ['Avenida de Europa', 40.4408, -3.7945], ['Estación de Aravaca', 40.4478, -3.7847]
        ]),
        makeBuiltInLine('ML3', 'Metro Ligero 3 · Colonia Jardín – Puerta de Boadilla', '#EF4444', [
          ['Colonia Jardín', 40.3967, -3.7747], ['Ciudad de la Imagen', 40.3982, -3.7946],
          ['José Isbert', 40.4005, -3.7989], ['Ciudad del Cine', 40.4014, -3.8065],
          ['Montepríncipe', 40.4004, -3.8359], ['Boadilla Centro', 40.4063, -3.8768]
        ])
      ],
      bus: [
        makeBuiltInLine('1', 'EMT 1 · Cristo Rey – Prosperidad', '#0EA5E9', [
          ['Cristo Rey', 40.4398, -3.7192], ['Moncloa', 40.4348, -3.7195], ['Argüelles', 40.4307, -3.7161],
          ['Plaza de España', 40.4240, -3.7113], ['Gran Vía', 40.4200, -3.7017], ['Cibeles', 40.4193, -3.6931],
          ['Puerta de Alcalá', 40.4200, -3.6887], ['Serrano', 40.4257, -3.6867], ['Diego de León', 40.4348, -3.6746],
          ['Prosperidad', 40.4437, -3.6744]
        ]),
        makeBuiltInLine('14', 'EMT 14 · Conde de Casal – Pío XII', '#F97316', [
          ['Conde de Casal', 40.4071, -3.6708], ['Atocha', 40.4066, -3.6895], ['Neptuno', 40.4153, -3.6941],
          ['Cibeles', 40.4193, -3.6931], ['Colón', 40.4254, -3.6910], ['Gregorio Marañón', 40.4383, -3.6914],
          ['Nuevos Ministerios', 40.4464, -3.6920], ['Santiago Bernabéu', 40.4519, -3.6908], ['Pío XII', 40.4631, -3.6758]
        ]),
        makeBuiltInLine('C1', 'EMT Circular 1', '#10B981', [
          ['Cuatro Caminos', 40.4469, -3.7038], ['Nuevos Ministerios', 40.4464, -3.6920],
          ['Avenida de América', 40.4379, -3.6766], ['Diego de León', 40.4348, -3.6746],
          ['Manuel Becerra', 40.4279, -3.6692], ['Conde de Casal', 40.4071, -3.6708],
          ['Atocha', 40.4066, -3.6895], ['Embajadores', 40.4052, -3.7024],
          ['Príncipe Pío', 40.4212, -3.7204], ['Moncloa', 40.4348, -3.7195]
        ], true),
        makeBuiltInLine('C2', 'EMT Circular 2', '#EC4899', [
          ['Moncloa', 40.4348, -3.7195], ['Príncipe Pío', 40.4212, -3.7204],
          ['Embajadores', 40.4052, -3.7024], ['Atocha', 40.4066, -3.6895],
          ['Conde de Casal', 40.4071, -3.6708], ['Manuel Becerra', 40.4279, -3.6692],
          ['Diego de León', 40.4348, -3.6746], ['Avenida de América', 40.4379, -3.6766],
          ['Nuevos Ministerios', 40.4464, -3.6920], ['Cuatro Caminos', 40.4469, -3.7038]
        ], true),
        makeBuiltInLine('27', 'EMT 27 · Embajadores – Plaza de Castilla', '#8B5CF6', [
          ['Embajadores', 40.4052, -3.7024], ['Atocha', 40.4066, -3.6895], ['Neptuno', 40.4153, -3.6941],
          ['Cibeles', 40.4193, -3.6931], ['Colón', 40.4254, -3.6910], ['Gregorio Marañón', 40.4383, -3.6914],
          ['Nuevos Ministerios', 40.4464, -3.6920], ['Santiago Bernabéu', 40.4519, -3.6908], ['Plaza de Castilla', 40.4669, -3.6892]
        ]),
        makeBuiltInLine('G', 'EMT G · Moncloa – Ciudad Universitaria', '#EF4444', [
          ['Moncloa', 40.4348, -3.7195], ['Avenida Complutense', 40.4408, -3.7245],
          ['Ciudad Universitaria', 40.4437, -3.7267], ['Facultad de Filosofía', 40.4484, -3.7327],
          ['Facultad de Derecho', 40.4445, -3.7305]
        ]),
        makeBuiltInLine('82', 'EMT 82 · Moncloa – Ciudad Universitaria – Peñagrande', '#14B8A6', [
          ['Moncloa', 40.4348, -3.7195], ['Ciudad Universitaria', 40.4437, -3.7267],
          ['Guzmán el Bueno', 40.4464, -3.7121], ['Francos Rodríguez', 40.4567, -3.7125], ['Peñagrande', 40.4757, -3.7163]
        ]),
        makeBuiltInLine('132', 'EMT 132 · Moncloa – Ciudad Universitaria – Hospital La Paz', '#EAB308', [
          ['Moncloa', 40.4348, -3.7195], ['Ciudad Universitaria', 40.4437, -3.7267],
          ['Puerta de Hierro', 40.4570, -3.7395], ['Avenida de la Ilustración', 40.4799, -3.7182],
          ['Barrio del Pilar', 40.4775, -3.7037], ['Hospital La Paz', 40.4810, -3.6870]
        ]),
        makeBuiltInLine('F', 'EMT F · Cuatro Caminos – Ciudad Universitaria', '#6366F1', [
          ['Cuatro Caminos', 40.4469, -3.7038], ['Guzmán el Bueno', 40.4464, -3.7121],
          ['Vicente Aleixandre', 40.4464, -3.7186], ['Ciudad Universitaria', 40.4437, -3.7267]
        ]),
        makeBuiltInLine('U', 'EMT U · Avenida Séneca – Paraninfo', '#22C55E', [
          ['Avenida Séneca', 40.4384, -3.7279], ['Ciudad Universitaria', 40.4437, -3.7267],
          ['Facultad de Medicina', 40.4452, -3.7259], ['Paraninfo', 40.4508, -3.7294]
        ])
      ]
    },
    burgos: {
      bus: [
        makeBuiltInLine('L1', 'Línea 1 · Arzobispo de Castro – Gamonal', '#E51937', [
          ['Avenida del Arzobispo de Castro', 42.3372, -3.7176], ['El Parral', 42.3408, -3.7125],
          ['Plaza de Castilla', 42.3413, -3.7061], ['Catedral / Plaza del Rey San Fernando', 42.3409, -3.7042],
          ['Plaza del Mío Cid', 42.3404, -3.6997], ['Plaza de España', 42.3435, -3.6971],
          ['Calle Vitoria (Hacienda)', 42.3446, -3.6901], ['Avenida del Cid / Derechos Humanos', 42.3471, -3.6798],
          ['El Plantío', 42.3468, -3.6744], ['Gamonal (Iglesia Real)', 42.3508, -3.6662],
          ['Barriada Juan XXIII', 42.3532, -3.6584]
        ]),
        makeBuiltInLine('L2', 'Línea 2 · Hospital Universitario – Carretera de Arcos', '#0EA5E9', [
          ['Hospital Universitario (HUBU)', 42.3612, -3.6836], ['Avenida Islas Baleares', 42.3556, -3.6869],
          ['Avenida Cantabria', 42.3498, -3.6915], ['Plaza de España', 42.3435, -3.6971],
          ['Calle Madrid', 42.3376, -3.6987], ['Bulevar / San Agustín', 42.3324, -3.7014],
          ['Carretera de Arcos', 42.3264, -3.7046]
        ]),
        makeBuiltInLine('L3', 'Línea 3 · San Juan Bautista – Vista Alegre', '#10B981', [
          ['San Juan Bautista', 42.3549, -3.7048], ['Avenida del Cid', 42.3489, -3.6979],
          ['Plaza de España', 42.3435, -3.6971], ['Plaza de la Vega', 42.3388, -3.7012],
          ['Estación de Autobuses', 42.3382, -3.6988], ['San Pedro Cardeña', 42.3352, -3.6894],
          ['Vista Alegre', 42.3361, -3.6795]
        ]),
        makeBuiltInLine('L4', 'Línea 4 · Divino Valles – HUBU – Castañares', '#F97316', [
          ['Divino Valles', 42.3545, -3.6929], ['Hospital Universitario (HUBU)', 42.3612, -3.6836],
          ['Gamonal Centro', 42.3514, -3.6691], ['Avenida Constitución', 42.3539, -3.6621],
          ['Capiscón', 42.3517, -3.6512], ['Castañares', 42.3502, -3.6319]
        ]),
        makeBuiltInLine('L5', 'Línea 5 · Barrio del Pilar – Vista Alegre', '#8B5CF6', [
          ['Barrio del Pilar', 42.3351, -3.7192], ['Las Huelgas', 42.3366, -3.7204],
          ['Paseo de la Isla', 42.3401, -3.7102], ['Plaza del Mío Cid', 42.3404, -3.6997],
          ['Plaza de España', 42.3435, -3.6971], ['Calle Vitoria (Fórum)', 42.3434, -3.6913],
          ['Río Vena', 42.3483, -3.6845], ['Vista Alegre', 42.3361, -3.6795]
        ]),
        makeBuiltInLine('L6', 'Línea 6 · Plaza de España – HUBU – G-3', '#EC4899', [
          ['Plaza de España', 42.3435, -3.6971], ['Avenida de la Paz', 42.3465, -3.6924],
          ['Barrio San Pedro de la Fuente', 42.3488, -3.6992], ['Avenida Islas Baleares (G-3)', 42.3552, -3.6865],
          ['Hospital Universitario (HUBU)', 42.3612, -3.6836]
        ]),
        makeBuiltInLine('L7', 'Línea 7 · Barrio del Pilar – Universidad de Burgos', '#EAB308', [
          ['Barrio del Pilar', 42.3351, -3.7192], ['Hospital del Rey (UBU)', 42.3404, -3.7289],
          ['Campus Río Vena (UBU)', 42.3516, -3.6881], ['Plaza de España', 42.3435, -3.6971],
          ['Gamonal', 42.3508, -3.6662]
        ]),
        makeBuiltInLine('L8', 'Línea 8 · Villafría – Centro', '#14B8A6', [
          ['Villafría', 42.3596, -3.6214], ['Castañares', 42.3502, -3.6319],
          ['Calle Vitoria (Gamonal)', 42.3518, -3.6623], ['El Plantío', 42.3468, -3.6744],
          ['Plaza de España', 42.3435, -3.6971]
        ]),
        makeBuiltInLine('L16', 'Línea 16 · Carretera de Arcos – HUBU', '#6366F1', [
          ['Carretera de Arcos', 42.3264, -3.7046], ['Bulevar del Ferrocarril', 42.3337, -3.6989],
          ['Estación Rosa Manzano (AVE)', 42.3711, -3.6666], ['Hospital Universitario (HUBU)', 42.3612, -3.6836]
        ]),
        makeBuiltInLine('L18', 'Línea 18 · Plaza del Mío Cid – Fuentecillas', '#22C55E', [
          ['Plaza del Mío Cid', 42.3404, -3.6997], ['Paseo de la Isla', 42.3401, -3.7102],
          ['Hospital del Rey (UBU)', 42.3404, -3.7289], ['Fuentecillas', 42.3492, -3.7219]
        ])
      ]
    },
    warsaw: {
      metro: [
        makeBuiltInLine('M1', 'Metro M1 · Kabaty – Młociny', '#0066B3', [
          ['Kabaty', 52.1319, 21.0655], ['Natolin', 52.1404, 21.0575], ['Imielin', 52.1497, 21.0457],
          ['Stokłosy', 52.1563, 21.0345], ['Ursynów', 52.1642, 21.0270], ['Służew', 52.1726, 21.0265],
          ['Wilanowska', 52.1817, 21.0227], ['Wierzbno', 52.1904, 21.0167], ['Racławicka', 52.1984, 21.0129],
          ['Pole Mokotowskie', 52.2089, 21.0079], ['Politechnika', 52.2175, 21.0148], ['Centrum', 52.2307, 21.0108],
          ['Świętokrzyska', 52.2355, 21.0085], ['Ratusz Arsenał', 52.2447, 21.0014], ['Dworzec Gdański', 52.2535, 20.9990],
          ['Plac Wilsona', 52.2688, 20.9854], ['Marymont', 52.2719, 20.9718], ['Słodowiec', 52.2768, 20.9600],
          ['Stare Bielany', 52.2814, 20.9499], ['Wawrzyszew', 52.2862, 20.9393], ['Młociny', 52.2913, 20.9293]
        ]),
        makeBuiltInLine('M2', 'Metro M2 · Bemowo – Bródno', '#E30613', [
          ['Bemowo', 52.2398, 20.9136], ['Ulrychów', 52.2403, 20.9301], ['Księcia Janusza', 52.2392, 20.9430],
          ['Młynów', 52.2377, 20.9598], ['Płocka', 52.2325, 20.9665], ['Rondo Daszyńskiego', 52.2301, 20.9840],
          ['Rondo ONZ', 52.2330, 20.9985], ['Świętokrzyska', 52.2355, 21.0085],
          ['Nowy Świat-Uniwersytet', 52.2371, 21.0169], ['Centrum Nauki Kopernik', 52.2399, 21.0315],
          ['Stadion Narodowy', 52.2465, 21.0442], ['Dworzec Wileński', 52.2546, 21.0355],
          ['Szwedzka', 52.2623, 21.0454], ['Targówek Mieszkaniowy', 52.2690, 21.0507],
          ['Trocka', 52.2755, 21.0558], ['Zacisze', 52.2837, 21.0626], ['Kondratowicza', 52.2921, 21.0493], ['Bródno', 52.2935, 21.0294]
        ])
      ],
      rail: [
        makeBuiltInLine('S1', 'SKM S1 · Pruszków – Śródmieście – Otwock', '#E30613', [
          ['Warszawa Zachodnia', 52.2202, 20.9661], ['Warszawa Ochota', 52.2256, 20.9906],
          ['Warszawa Śródmieście', 52.2295, 21.0079], ['Warszawa Powiśle', 52.2328, 21.0247],
          ['Warszawa Stadion', 52.2423, 21.0439], ['Warszawa Wschodnia', 52.2516, 21.0522]
        ]),
        makeBuiltInLine('S2', 'SKM S2 · Lotnisko Chopina – Śródmieście – Sulejówek', '#009640', [
          ['Warszawa Lotnisko Chopina', 52.1672, 20.9679], ['Warszawa Służewiec', 52.1778, 20.9923],
          ['Warszawa Zachodnia', 52.2202, 20.9661], ['Warszawa Śródmieście', 52.2295, 21.0079],
          ['Warszawa Wschodnia', 52.2516, 21.0522]
        ])
      ]
    },
    barcelona: {
      metro: [
        makeBuiltInLine('L1', 'Metro L1 · Hospital de Bellvitge – Fondo', '#E1251B', [
          ['Hospital de Bellvitge', 41.3446, 2.1072], ['Torrassa', 41.3683, 2.1173], ['Plaça de Sants', 41.3753, 2.1355],
          ['Espanya', 41.3750, 2.1491], ['Universitat', 41.3854, 2.1636], ['Catalunya', 41.3870, 2.1700],
          ['Urquinaona', 41.3894, 2.1733], ['Arc de Triomf', 41.3911, 2.1806], ['Glòries', 41.4036, 2.1870],
          ['Clot', 41.4099, 2.1875], ['La Sagrera', 41.4222, 2.1869], ['Fondo', 41.4519, 2.2182]
        ]),
        makeBuiltInLine('L2', 'Metro L2 · Paral·lel – Badalona Pompeu Fabra', '#9B26B6', [
          ['Paral·lel', 41.3749, 2.1691], ['Sant Antoni', 41.3794, 2.1642], ['Universitat', 41.3854, 2.1636],
          ['Passeig de Gràcia', 41.3917, 2.1650], ['Tetuan', 41.3949, 2.1753], ['Sagrada Família', 41.4037, 2.1743],
          ['Clot', 41.4099, 2.1875], ['Sant Martí', 41.4184, 2.2036], ['Badalona Pompeu Fabra', 41.4488, 2.2456]
        ]),
        makeBuiltInLine('L3', 'Metro L3 · Zona Universitària – Trinitat Nova', '#009E49', [
          ['Zona Universitària', 41.3845, 2.1116], ['Maria Cristina', 41.3878, 2.1260], ['Sants Estació', 41.3791, 2.1401],
          ['Espanya', 41.3750, 2.1491], ['Paral·lel', 41.3749, 2.1691], ['Drassanes', 41.3761, 2.1753],
          ['Liceu', 41.3812, 2.1734], ['Catalunya', 41.3870, 2.1700], ['Passeig de Gràcia', 41.3917, 2.1650],
          ['Diagonal', 41.3953, 2.1618], ['Fontana', 41.4021, 2.1528], ['Lesseps', 41.4063, 2.1501],
          ["Vall d'Hebron", 41.4281, 2.1436], ['Trinitat Nova', 41.4487, 2.1852]
        ]),
        makeBuiltInLine('L4', 'Metro L4 · Trinitat Nova – La Pau', '#F7B500', [
          ['Trinitat Nova', 41.4487, 2.1852], ['Guinardó', 41.4158, 2.1731], ['Verdaguer', 41.3993, 2.1670],
          ['Passeig de Gràcia', 41.3917, 2.1650], ['Urquinaona', 41.3894, 2.1733], ['Jaume I', 41.3841, 2.1782],
          ['Barceloneta', 41.3822, 2.1856], ['Ciutadella-Vila Olímpica', 41.3886, 2.1924],
          ['Bogatell', 41.3946, 2.1909], ['Poblenou', 41.4023, 2.2030], ['Selva de Mar', 41.4098, 2.2121], ['La Pau', 41.4234, 2.2049]
        ]),
        makeBuiltInLine('L5', "Metro L5 · Cornellà Centre – Vall d'Hebron", '#0072CE', [
          ['Cornellà Centre', 41.3578, 2.0713], ['Collblanc', 41.3759, 2.1200], ['Sants Estació', 41.3791, 2.1401],
          ['Hospital Clínic', 41.3887, 2.1520], ['Diagonal', 41.3953, 2.1618], ['Verdaguer', 41.3993, 2.1670],
          ['Sagrada Família', 41.4037, 2.1743], ['La Sagrera', 41.4222, 2.1869], ['Horta', 41.4296, 2.1603],
          ["Vall d'Hebron", 41.4281, 2.1436]
        ])
      ],
      rail: [
        makeBuiltInLine('R1', 'Rodalies R1 · Molins de Rei – Mataró', '#52A9DF', [
          ['Sants Estació', 41.3791, 2.1401], ['Plaça de Catalunya', 41.3870, 2.1700],
          ['Arc de Triomf', 41.3911, 2.1806], ['El Clot-Aragó', 41.4090, 2.1873], ['Sant Adrià de Besòs', 41.4275, 2.2266]
        ]),
        makeBuiltInLine('R2', 'Rodalies R2 · Aeroport – Sants – Passeig de Gràcia', '#009E49', [
          ['El Prat de Llobregat', 41.3309, 2.0897], ['Sants Estació', 41.3791, 2.1401],
          ['Passeig de Gràcia', 41.3917, 2.1650], ['El Clot-Aragó', 41.4090, 2.1873], ['Sant Andreu', 41.4366, 2.1945]
        ])
      ]
    },
    valencia: {
      metro: [
        makeBuiltInLine('L3', 'Metrovalencia L3 · Rafelbunyol – Aeroport', '#E1251B', [
          ['Aeroport', 39.4917, -0.4743], ['Mislata', 39.4750, -0.4173], ['Àngel Guimerà', 39.4701, -0.3853],
          ['Xàtiva', 39.4673, -0.3769], ['Colón', 39.4703, -0.3709], ['Alameda', 39.4737, -0.3653],
          ['Facultats', 39.4783, -0.3612], ['Benimaclet', 39.4847, -0.3598], ['Machado', 39.4892, -0.3574]
        ]),
        makeBuiltInLine('L5', 'Metrovalencia L5 · Marítim – Aeroport', '#009E49', [
          ['Aeroport', 39.4917, -0.4743], ['Àngel Guimerà', 39.4701, -0.3853], ['Xàtiva', 39.4673, -0.3769],
          ['Colón', 39.4703, -0.3709], ['Alameda', 39.4737, -0.3653], ['Aragón', 39.4715, -0.3563],
          ['Amistat', 39.4718, -0.3490], ['Ayora', 39.4682, -0.3435], ['Marítim', 39.4631, -0.3365]
        ]),
        makeBuiltInLine('L1', 'Metrovalencia L1 · Bétera – Castelló', '#F7B500', [
          ['Empalme', 39.5008, -0.4021], ['Beniferri', 39.4922, -0.3999], ['Túria', 39.4793, -0.3910],
          ['Àngel Guimerà', 39.4701, -0.3853], ['Plaça Espanya', 39.4658, -0.3812], ['Jesús', 39.4596, -0.3831],
          ['Patraix', 39.4547, -0.3887]
        ])
      ],
      tram: [
        makeBuiltInLine('L4', 'Tranvía L4 · Mas del Rosari – Doctor Lluch', '#0072CE', [
          ['Empalme', 39.5008, -0.4021], ['Pont de Fusta', 39.4816, -0.3746], ['Benimaclet', 39.4847, -0.3598],
          ['Universitat Politècnica', 39.4809, -0.3446], ['Tarongers', 39.4796, -0.3396], ['La Marina', 39.4718, -0.3266]
        ])
      ]
    },
    milan: {
      metro: [
        makeBuiltInLine('M1', 'Metro M1 · Rho Fiera – Sesto 1° Maggio', '#E1251B', [
          ['Rho Fiera', 45.5198, 9.0872], ['Lotto', 45.4794, 9.1434], ['Cadorna FN', 45.4682, 9.1764],
          ['Duomo', 45.4642, 9.1900], ['San Babila', 45.4666, 9.1976], ['Porta Venezia', 45.4750, 9.2054],
          ['Loreto', 45.4859, 9.2165], ['Sesto 1° Maggio', 45.5416, 9.2386]
        ]),
        makeBuiltInLine('M2', 'Metro M2 · Assago – Gessate / Cologno', '#009E49', [
          ['Famagosta', 45.4368, 9.1680], ['Porta Genova', 45.4525, 9.1695], ['Cadorna FN', 45.4682, 9.1764],
          ['Garibaldi FS', 45.4835, 9.1879], ['Centrale FS', 45.4850, 9.2036], ['Loreto', 45.4859, 9.2165],
          ['Piola', 45.4812, 9.2261], ['Lambrate FS', 45.4847, 9.2356]
        ]),
        makeBuiltInLine('M3', 'Metro M3 · Comasina – San Donato', '#F7B500', [
          ['Maciachini', 45.4978, 9.1849], ['Zara', 45.4926, 9.1927], ['Centrale FS', 45.4850, 9.2036],
          ['Repubblica', 45.4785, 9.1970], ['Duomo', 45.4642, 9.1900], ['Porta Romana', 45.4514, 9.2028],
          ['Lodi T.I.B.B.', 45.4468, 9.2105], ['Rogoredo FS', 45.4337, 9.2383]
        ]),
        makeBuiltInLine('M4', 'Metro M4 · San Cristoforo – Linate Aeroporto', '#0055A4', [
          ['San Cristoforo', 45.4426, 9.1304], ["Sant'Ambrogio", 45.4619, 9.1731], ['San Babila', 45.4666, 9.1976],
          ['Dateo', 45.4682, 9.2170], ['Forlanini', 45.4650, 9.2367], ['Linate Aeroporto', 45.4610, 9.2775]
        ])
      ]
    },
    berlin: {
      metro: [
        makeBuiltInLine('U2', 'U-Bahn U2 · Ruhleben – Pankow', '#DA421E', [
          ['Zoologischer Garten', 52.5072, 13.3324], ['Potsdamer Platz', 52.5096, 13.3761],
          ['Stadtmitte', 52.5122, 13.3895], ['Alexanderplatz', 52.5219, 13.4132], ['Eberswalder Straße', 52.5419, 13.4121], ['Pankow', 52.5667, 13.4112]
        ]),
        makeBuiltInLine('U6', 'U-Bahn U6 · Alt-Tegel – Alt-Mariendorf', '#8C6DAB', [
          ['Wedding', 52.5425, 13.3660], ['Oranienburger Tor', 52.5252, 13.3877], ['Friedrichstraße', 52.5203, 13.3869],
          ['Stadtmitte', 52.5122, 13.3895], ['Hallesches Tor', 52.4977, 13.3910], ['Tempelhof', 52.4706, 13.3854]
        ]),
        makeBuiltInLine('U8', 'U-Bahn U8 · Wittenau – Hermannstraße', '#224F86', [
          ['Gesundbrunnen', 52.5487, 13.3895], ['Rosenthaler Platz', 52.5297, 13.4014],
          ['Alexanderplatz', 52.5219, 13.4132], ['Kottbusser Tor', 52.4991, 13.4184], ['Hermannplatz', 52.4872, 13.4247]
        ])
      ],
      rail: [
        makeBuiltInLine('S41', 'S-Bahn Ringbahn', '#A15623', [
          ['Gesundbrunnen', 52.5487, 13.3895], ['Ostkreuz', 52.5030, 13.4691], ['Südkreuz', 52.4754, 13.3655],
          ['Westkreuz', 52.5011, 13.2837], ['Wedding', 52.5425, 13.3660]
        ], true)
      ]
    },
    paris: {
      metro: [
        makeBuiltInLine('M1', 'Métro 1 · La Défense – Château de Vincennes', '#FFCD00', [
          ['La Défense', 48.8919, 2.2380], ['Charles de Gaulle-Étoile', 48.8738, 2.2950],
          ['Concorde', 48.8656, 2.3212], ['Châtelet', 48.8584, 2.3470], ['Bastille', 48.8531, 2.3691],
          ['Nation', 48.8483, 2.3959], ['Château de Vincennes', 48.8444, 2.4397]
        ]),
        makeBuiltInLine('M4', 'Métro 4 · Porte de Clignancourt – Bagneux', '#CF009E', [
          ['Porte de Clignancourt', 48.8977, 2.3449], ['Gare du Nord', 48.8809, 2.3553],
          ['Châtelet', 48.8584, 2.3470], ['Saint-Michel', 48.8535, 2.3439], ['Montparnasse-Bienvenüe', 48.8422, 2.3219],
          ['Denfert-Rochereau', 48.8338, 2.3324]
        ]),
        makeBuiltInLine('M14', "Métro 14 · Saint-Denis Pleyel – Aéroport d'Orly", '#62259D', [
          ['Saint-Lazare', 48.8756, 2.3254], ['Pyramides', 48.8669, 2.3338], ['Châtelet', 48.8584, 2.3470],
          ['Gare de Lyon', 48.8443, 2.3744], ['Bibliothèque François Mitterrand', 48.8298, 2.3762]
        ])
      ],
      rail: [
        makeBuiltInLine('RER A', 'RER A · La Défense – Châtelet – Nation', '#E3051C', [
          ['La Défense', 48.8919, 2.2380], ['Charles de Gaulle-Étoile', 48.8738, 2.2950],
          ['Auber', 48.8723, 2.3292], ['Châtelet-Les Halles', 48.8619, 2.3470], ['Gare de Lyon', 48.8443, 2.3744], ['Nation', 48.8483, 2.3959]
        ]),
        makeBuiltInLine('RER B', 'RER B · Gare du Nord – Châtelet – Cité Universitaire', '#5291CE', [
          ['Gare du Nord', 48.8809, 2.3553], ['Châtelet-Les Halles', 48.8619, 2.3470],
          ['Saint-Michel Notre-Dame', 48.8535, 2.3439], ['Luxembourg', 48.8461, 2.3398],
          ['Denfert-Rochereau', 48.8338, 2.3324], ['Cité Universitaire', 48.8215, 2.3389]
        ])
      ]
    },
    lisbon: {
      metro: [
        makeBuiltInLine('Azul', 'Linha Azul · Reboleira – Santa Apolónia', '#0072CE', [
          ['Colégio Militar', 38.7533, -9.1886], ['Jardim Zoológico', 38.7413, -9.1684], ['São Sebastião', 38.7347, -9.1536],
          ['Marquês de Pombal', 38.7250, -9.1500], ['Restauradores', 38.7158, -9.1419], ['Baixa-Chiado', 38.7107, -9.1400],
          ['Terreiro do Paço', 38.7073, -9.1342], ['Santa Apolónia', 38.7138, -9.1225]
        ]),
        makeBuiltInLine('Verde', 'Linha Verde · Telheiras – Cais do Sodré', '#009E49', [
          ['Campo Grande', 38.7602, -9.1579], ['Alvalade', 38.7534, -9.1440], ['Alameda', 38.7372, -9.1337],
          ['Anjos', 38.7270, -9.1348], ['Martim Moniz', 38.7166, -9.1357], ['Rossio', 38.7139, -9.1380],
          ['Baixa-Chiado', 38.7107, -9.1400], ['Cais do Sodré', 38.7061, -9.1450]
        ]),
        makeBuiltInLine('Amarela', 'Linha Amarela · Odivelas – Rato', '#F7B500', [
          ['Campo Grande', 38.7602, -9.1579], ['Cidade Universitária', 38.7518, -9.1590],
          ['Entre Campos', 38.7471, -9.1483], ['Saldanha', 38.7348, -9.1454], ['Marquês de Pombal', 38.7250, -9.1500],
          ['Rato', 38.7202, -9.1544]
        ]),
        makeBuiltInLine('Vermelha', 'Linha Vermelha · Aeroporto – São Sebastião', '#E1251B', [
          ['Aeroporto', 38.7686, -9.1283], ['Oriente', 38.7677, -9.0994], ['Olaias', 38.7402, -9.1235],
          ['Alameda', 38.7372, -9.1337], ['Saldanha', 38.7348, -9.1454], ['São Sebastião', 38.7347, -9.1536]
        ])
      ]
    },
    prague: {
      metro: [
        makeBuiltInLine('A', 'Metro A · Nemocnice Motol – Depo Hostivař', '#00A562', [
          ['Dejvická', 50.1003, 14.3924], ['Malostranská', 50.0909, 14.4094], ['Staroměstská', 50.0882, 14.4177],
          ['Můstek', 50.0837, 14.4235], ['Muzeum', 50.0797, 14.4310], ['Náměstí Míru', 50.0754, 14.4378],
          ['Želivského', 50.0785, 14.4743]
        ]),
        makeBuiltInLine('B', 'Metro B · Zličín – Černý Most', '#F7B500', [
          ['Anděl', 50.0715, 14.4041], ['Karlovo náměstí', 50.0757, 14.4184], ['Národní třída', 50.0815, 14.4198],
          ['Můstek', 50.0837, 14.4235], ['Náměstí Republiky', 50.0885, 14.4281], ['Florenc', 50.0903, 14.4388],
          ['Palmovka', 50.1038, 14.4744]
        ]),
        makeBuiltInLine('C', 'Metro C · Letňany – Háje', '#CF003D', [
          ['Nádraží Holešovice', 50.1095, 14.4404], ['Vltavská', 50.0995, 14.4385], ['Florenc', 50.0903, 14.4388],
          ['Hlavní nádraží', 50.0831, 14.4352], ['Muzeum', 50.0797, 14.4310], ['I. P. Pavlova', 50.0754, 14.4301],
          ['Vyšehrad', 50.0631, 14.4303], ['Pankrác', 50.0510, 14.4394]
        ])
      ]
    },
    athens: {
      metro: [
        makeBuiltInLine('M1', 'Metro M1 · Piraeus – Kifissia', '#009E49', [
          ['Piraeus', 37.9481, 23.6426], ['Monastiraki', 37.9760, 23.7256], ['Omonia', 37.9841, 23.7281],
          ['Victoria', 37.9930, 23.7302], ['Attiki', 37.9994, 23.7227], ['Kifissia', 38.0734, 23.8082]
        ]),
        makeBuiltInLine('M2', 'Metro M2 · Anthoupoli – Elliniko', '#E1251B', [
          ['Attiki', 37.9994, 23.7227], ['Omonia', 37.9841, 23.7281], ['Panepistimio', 37.9803, 23.7330],
          ['Syntagma', 37.9755, 23.7357], ['Acropoli', 37.9687, 23.7296], ['Syngrou-Fix', 37.9644, 23.7266], ['Elliniko', 37.8925, 23.7473]
        ]),
        makeBuiltInLine('M3', 'Metro M3 · Dimotiko Theatro – Airport', '#0055A4', [
          ['Kerameikos', 37.9787, 23.7111], ['Monastiraki', 37.9760, 23.7256], ['Syntagma', 37.9755, 23.7357],
          ['Evangelismos', 37.9761, 23.7469], ['Megaro Moussikis', 37.9791, 23.7528], ['Doukissis Plakentias', 38.0242, 23.8334]
        ])
      ]
    },
    vienna: {
      metro: [
        makeBuiltInLine('U1', 'U-Bahn U1 · Oberlaa – Leopoldau', '#E20A16', [
          ['Hauptbahnhof', 48.1852, 16.3759], ['Karlsplatz', 48.2007, 16.3694], ['Stephansplatz', 48.2082, 16.3738],
          ['Schwedenplatz', 48.2118, 16.3779], ['Praterstern', 48.2187, 16.3922], ['Donauinsel', 48.2292, 16.4109]
        ]),
        makeBuiltInLine('U3', 'U-Bahn U3 · Ottakring – Simmering', '#EF7C00', [
          ['Westbahnhof', 48.1966, 16.3379], ['Volkstheater', 48.2051, 16.3581], ['Stephansplatz', 48.2082, 16.3738],
          ['Landstraße', 48.2063, 16.3847], ['Erdberg', 48.1914, 16.4143]
        ]),
        makeBuiltInLine('U4', 'U-Bahn U4 · Hütteldorf – Heiligenstadt', '#00963F', [
          ['Schönbrunn', 48.1862, 16.3198], ['Karlsplatz', 48.2007, 16.3694], ['Landstraße', 48.2063, 16.3847],
          ['Schwedenplatz', 48.2118, 16.3779], ['Schottenring', 48.2170, 16.3716], ['Heiligenstadt', 48.2485, 16.3657]
        ])
      ]
    },
    rome: {
      metro: [
        makeBuiltInLine('A', 'Metro A · Battistini – Anagnina', '#F7941D', [
          ['Ottaviano', 41.9093, 12.4579], ['Spagna', 41.9061, 12.4832], ['Termini', 41.9009, 12.5010],
          ['San Giovanni', 41.8858, 12.5095], ['Cinecittà', 41.8492, 12.5750]
        ]),
        makeBuiltInLine('B', 'Metro B · Laurentina – Rebibbia', '#0072CE', [
          ['Laurentina', 41.8270, 12.4810], ['EUR Fermi', 41.8289, 12.4712], ['Piramide', 41.8756, 12.4820],
          ['Colosseo', 41.8914, 12.4914], ['Termini', 41.9009, 12.5010], ['Policlinico', 41.9087, 12.5121], ['Tiburtina', 41.9104, 12.5313]
        ])
      ]
    },
    amsterdam: {
      metro: [
        makeBuiltInLine('M52', 'Noord/Zuidlijn M52 · Noord – Zuid', '#00A3E0', [
          ['Noord', 52.4017, 4.9320], ['Centraal', 52.3788, 4.9003], ['Rokin', 52.3702, 4.8926],
          ['Vijzelgracht', 52.3607, 4.8913], ['De Pijp', 52.3536, 4.8908], ['Zuid', 52.3389, 4.8732]
        ])
      ]
    },
    budapest: {
      metro: [
        makeBuiltInLine('M2', 'Metro M2 · Déli pályaudvar – Örs vezér tere', '#E1251B', [
          ['Déli pályaudvar', 47.5003, 19.0253], ['Széll Kálmán tér', 47.5070, 19.0247], ['Deák Ferenc tér', 47.4979, 19.0546],
          ['Astoria', 47.4943, 19.0604], ['Keleti pályaudvar', 47.5003, 19.0840], ['Örs vezér tere', 47.5034, 19.1365]
        ]),
        makeBuiltInLine('M3', 'Metro M3 · Újpest – Kőbánya-Kispest', '#0055A4', [
          ['Nyugati pályaudvar', 47.5105, 19.0574], ['Deák Ferenc tér', 47.4979, 19.0546],
          ['Kálvin tér', 47.4895, 19.0617], ['Corvin-negyed', 47.4860, 19.0702], ['Népliget', 47.4754, 19.0990]
        ])
      ]
    },
    brussels: {
      metro: [
        makeBuiltInLine('M1', "Metro 1 · Gare de l'Ouest – Stockel", '#9333EA', [
          ["Gare de l'Ouest", 50.8485, 4.3210], ['De Brouckère', 50.8511, 4.3526], ['Gare Centrale', 50.8456, 4.3572],
          ['Arts-Loi', 50.8453, 4.3692], ['Schuman', 50.8432, 4.3821], ['Montgomery', 50.8380, 4.4073]
        ]),
        makeBuiltInLine('M2', 'Metro 2 · Simonis – Elisabeth', '#F97316', [
          ['Simonis', 50.8637, 4.3294], ['Rogier', 50.8555, 4.3582], ['Arts-Loi', 50.8453, 4.3692],
          ['Louise', 50.8357, 4.3556], ['Gare du Midi', 50.8357, 4.3366]
        ])
      ]
    },
    london: {
      metro: [
        makeBuiltInLine('Central', 'Central Line', '#E32017', [
          ['Notting Hill Gate', 51.5091, -0.1967], ['Bond Street', 51.5142, -0.1494], ['Oxford Circus', 51.5152, -0.1419],
          ['Holborn', 51.5174, -0.1200], ['Bank', 51.5133, -0.0886], ['Liverpool Street', 51.5178, -0.0823], ['Stratford', 51.5416, -0.0042]
        ]),
        makeBuiltInLine('Victoria', 'Victoria Line', '#0098D4', [
          ['Brixton', 51.4627, -0.1145], ['Victoria', 51.4965, -0.1447], ['Green Park', 51.5067, -0.1428],
          ['Oxford Circus', 51.5152, -0.1419], ['Euston', 51.5282, -0.1337], ["King's Cross", 51.5308, -0.1238], ['Finsbury Park', 51.5642, -0.1065]
        ])
      ]
    },
    heraklion: {
      bus: [
        makeBuiltInLine('1', 'Bus 1 · Center – Heraklion Airport', '#0EA5E9', [
          ['Platia Eleftherias', 35.3393, 25.1370], ['Heraklion Port', 35.3441, 25.1436],
          ['Nea Alikarnassos', 35.3372, 25.1604], ['Heraklion Airport', 35.3397, 25.1803]
        ]),
        makeBuiltInLine('11', 'Bus 11 · Center – University of Crete (Voutes)', '#38BDF8', [
          ['Heraklion Port', 35.3441, 25.1436], ['Platia Eleftherias', 35.3393, 25.1370],
          ['Chanioporta', 35.3366, 25.1258], ['Estavromenos (HMU)', 35.3188, 25.1021],
          ['Voutes Campus (UoC)', 35.3059, 25.0764]
        ]),
        makeBuiltInLine('2', 'Bus 2 · Center – Knossos', '#06B6D4', [
          ['Heraklion Port', 35.3441, 25.1436], ['Platia Eleftherias', 35.3393, 25.1370],
          ['Plateia Kornarou', 35.3358, 25.1341], ['Knossos Avenue', 35.3185, 25.1435],
          ['Knossos Palace', 35.2980, 25.1631]
        ])
      ]
    },
    chania: {
      bus: [
        makeBuiltInLine('18', 'Bus 18 · Center – Technical University of Crete (Kounoupidiana)', '#0EA5E9', [
          ['1866 Square', 35.5122, 24.0185], ['Municipal Market', 35.5142, 24.0209],
          ['Dikastiria', 35.5112, 24.0298], ['Kounoupidiana Square', 35.5349, 24.0581],
          ['TUC Campus', 35.5311, 24.0695]
        ]),
        makeBuiltInLine('20', 'Bus 20 · Center – Old Port – Nea Chora', '#22D3EE', [
          ['Bus Station (KTEL)', 35.5105, 24.0169], ['1866 Square', 35.5122, 24.0185],
          ['Old Venetian Port', 35.5173, 24.0195], ['Nea Chora Beach', 35.5150, 24.0069]
        ])
      ]
    },
    crete: {
      bus: [
        makeBuiltInLine('1', 'Heraklion 1 · Center – Airport', '#0EA5E9', [
          ['Platia Eleftherias', 35.3393, 25.1370], ['Heraklion Port', 35.3441, 25.1436],
          ['Nea Alikarnassos', 35.3372, 25.1604], ['Heraklion Airport', 35.3397, 25.1803]
        ]),
        makeBuiltInLine('11', 'Heraklion 11 · Center – UoC Voutes Campus', '#38BDF8', [
          ['Heraklion Port', 35.3441, 25.1436], ['Platia Eleftherias', 35.3393, 25.1370],
          ['Estavromenos (HMU)', 35.3188, 25.1021], ['Voutes Campus (UoC)', 35.3059, 25.0764]
        ]),
        makeBuiltInLine('18', 'Chania 18 · Center – TUC Campus', '#06B6D4', [
          ['1866 Square', 35.5122, 24.0185], ['Dikastiria', 35.5112, 24.0298],
          ['Kounoupidiana Square', 35.5349, 24.0581], ['TUC Campus', 35.5311, 24.0695]
        ])
      ]
    }
  };

  function getFallbackData(cityId, mode) {
    const cityData = BUILTIN_TRANSIT[cityId];
    if (!cityData || !cityData[mode] || !cityData[mode].length) return null;
    return buildNormalizedResult(cityData[mode], mode, 'builtin');
  }

  function openIdb() {
    if (idbPromise) return idbPromise;
    idbPromise = new Promise((resolve) => {
      try {
        if (typeof indexedDB === 'undefined') return resolve(null);
        const req = indexedDB.open(IDB_NAME, 1);
        req.onupgradeneeded = () => {
          const db = req.result;
          if (!db.objectStoreNames.contains(IDB_STORE)) {
            db.createObjectStore(IDB_STORE);
          }
        };
        req.onsuccess = () => resolve(req.result);
        req.onerror = () => resolve(null);
      } catch {
        resolve(null);
      }
    });
    return idbPromise;
  }

  async function readCache(key) {
    if (memCache.has(key)) return memCache.get(key);
    try {
      const db = await openIdb();
      if (!db) return null;
      return await new Promise((resolve) => {
        const tx = db.transaction(IDB_STORE, 'readonly');
        const store = tx.objectStore(IDB_STORE);
        const req = store.get(key);
        req.onsuccess = () => {
          const entry = req.result;
          if (!entry || !entry.ts || (Date.now() - entry.ts) > CACHE_TTL_MS || !entry.data) {
            resolve(null);
            return;
          }
          memCache.set(key, entry.data);
          resolve(entry.data);
        };
        req.onerror = () => resolve(null);
      });
    } catch {
      return null;
    }
  }

  async function writeCache(key, data) {
    memCache.set(key, data);
    try {
      const db = await openIdb();
      if (!db) return;
      const tx = db.transaction(IDB_STORE, 'readwrite');
      tx.objectStore(IDB_STORE).put({ ts: Date.now(), data }, key);
    } catch {
      // ignore quota or private-mode errors
    }
  }

  function buildBbox(city, mode) {
    // Always fetch the FULL urban network per city so bus lines NEVER disappear on pan/zoom
    const spans = {
      metro: [0.20, 0.27],
      rail:  [0.26, 0.34],
      tram:  [0.16, 0.22],
      bus:   [0.09, 0.12]
    };
    const [dLat, dLng] = spans[mode] || [0.14, 0.18];
    return [
      roundCoord(city.lat - dLat),
      roundCoord(city.lng - dLng),
      roundCoord(city.lat + dLat),
      roundCoord(city.lng + dLng)
    ];
  }

  function buildOverpassQuery(mode, bbox) {
    const b = bbox.join(',');
    if (mode === 'metro') {
      return `[out:json][timeout:25];
(relation["route"="subway"](${b});)->.rels;
.rels out geom;
(node(r.rels);way(r.rels:"platform");node["station"="subway"](${b});node["railway"="station"]["subway"="yes"](${b}););
out center tags;`;
    }
    if (mode === 'rail') {
      return `[out:json][timeout:25];
(
  relation["route"="train"]["service"~"^(commuter|suburban)$"](${b});
  relation["route"="train"]["network"~"Cercan|Rodalies|RER|Transilien|S-Bahn|Overground|Elizabeth|SKM|Passante|Suburbano|Euskotren|FGC|Proastiakos|HÉV|Pendeltåg|S-tog|DART|Esko|Sprinter|S-Trein|FL"](${b});
  relation["route"="light_rail"]["network"~"Cercan|RER|S-Bahn|Overground|DLR|FGC|Euskotren|Suburbano"](${b});
)->.rels;
.rels out geom 120;
(node(r.rels);way(r.rels:"platform");node["railway"~"^(station|halt)$"](${b}););
out center tags;`;
    }
    if (mode === 'tram') {
      return `[out:json][timeout:25];
(
  relation["route"~"^(tram|light_rail)$"](${b});
)->.rels;
.rels out geom 120;
(node(r.rels);way(r.rels:"platform");node["railway"="tram_stop"](${b}););
out center tags;`;
    }
    return `[out:json][timeout:25];
(relation["route"~"^(bus|trolleybus)$"]["tourism"!~"."]["service"!="long_distance"](${b});)->.rels;
.rels out geom 160;
(node(r.rels);way(r.rels:"platform");node["highway"="bus_stop"](${b});node["public_transport"~"^(platform|stop_position)$"]["bus"="yes"](${b}););
out center tags;`;
  }

  function parseOverpassResponse(json, city, mode) {
    const cityId = city.id;
    const profile = getCityTransitProfile(city);
    const maxR = (profile.radii && profile.radii[mode]) || 18;
    const els = Array.isArray(json && json.elements) ? json.elements : [];
    const nodeIndex = new Map();
    const wayCenterIndex = new Map();
    const standaloneStations = [];
    const standaloneBusStops = [];

    els.forEach((el) => {
      const tags = el.tags || {};
      const name = tags.name || tags['name:es'] || tags['name:en'] || tags.official_name || '';
      if (el.type === 'node' && isFinite(el.lat) && isFinite(el.lon)) {
        const isStopTag = Boolean(
          tags.public_transport || tags.railway === 'station' || tags.railway === 'halt' ||
          tags.railway === 'subway_entrance' || tags.railway === 'tram_stop' || tags.railway === 'stop' ||
          tags.station === 'subway' || tags.highway === 'bus_stop' || tags.subway === 'yes'
        );
        nodeIndex.set(el.id, { lat: el.lat, lng: el.lon, name, isStopTag, tags });
        if (name && !isPlatformJunkName(name, mode) && haversineKm(city.lat, city.lng, el.lat, el.lon) <= maxR) {
          if (mode === 'metro' && (tags.station === 'subway' || (tags.railway === 'station' && tags.subway === 'yes'))) {
            standaloneStations.push({ name: String(name).trim(), lat: el.lat, lng: el.lon });
          } else if (mode === 'rail' && (tags.railway === 'station' || tags.railway === 'halt')) {
            standaloneStations.push({ name: String(name).trim(), lat: el.lat, lng: el.lon });
          } else if (mode === 'tram' && tags.railway === 'tram_stop') {
            standaloneStations.push({ name: String(name).trim(), lat: el.lat, lng: el.lon });
          } else if (mode === 'bus' && (tags.highway === 'bus_stop' || tags.public_transport === 'platform' || tags.public_transport === 'stop_position')) {
            standaloneBusStops.push({ name: String(name).trim(), lat: el.lat, lng: el.lon });
          }
        }
      } else if (el.type === 'way' && el.center && isFinite(el.center.lat) && isFinite(el.center.lon)) {
        wayCenterIndex.set(el.id, { lat: el.center.lat, lng: el.center.lon, name });
      }
    });

    const relsByLine = new Map();
    const LONG_DIST_RE = /^(ICE|TGV|AVE|AVLO|IRYO|OUIGO|EUROSTAR|THALYS|NIGHTJET|NJ|EC|IC|EN|FRECCIAROSSA|ITALO|MD|LD|ALVIA|EUROMED|INTERCITY|TALGO)\b/i;
    const BUS_COACH_RE = /\b(flixbus|blablacar|blablabus|eurolines|alsa|avanza|socibus|damas|monbus|national\s+express|megabus|ouibus|sindbad|regiojet|student\s+agency|ecolines|lux\s+express|marinobus|itabus|long[\s_-]?distance|intercity|coach|vac[\s-]?\d+)\b/i;

    els.forEach((el) => {
      if (el.type !== 'relation' || !Array.isArray(el.members)) return;
      const tags = el.tags || {};
      if (mode === 'bus') {
        if (tags.tourism || tags.service === 'long_distance' || tags.coach === 'yes') return;
        const coachMeta = `${tags.ref || ''} ${tags.name || ''} ${tags.operator || ''} ${tags.network || ''} ${tags.brand || ''}`;
        if (BUS_COACH_RE.test(coachMeta)) return;
      }
      const ref = formatLineRef(tags, mode);
      if (mode === 'rail') {
        if (LONG_DIST_RE.test(ref)) return;
        if (profile.railRefRegex && !profile.railRefRegex.test(ref)) return;
        if (cityId === 'madrid' && tags.network && !/cercan/i.test(tags.network)) return;
      }
      const key = `${mode}:${ref.toUpperCase()}`;
      if (!relsByLine.has(key)) relsByLine.set(key, { ref, tags, rels: [] });
      relsByLine.get(key).rels.push(el);
    });

    const IDA_GRID = 6000; // ~18m cells so ONLY the exact same street/carriageway merges
    const isNearIda = (pt, idaBuckets) => {
      const gx = Math.round(pt[0] * IDA_GRID);
      const gy = Math.round(pt[1] * IDA_GRID);
      for (let dx = -1; dx <= 1; dx++) {
        for (let dy = -1; dy <= 1; dy++) {
          const list = idaBuckets.get(`${gx + dx}:${gy + dy}`);
          if (!list) continue;
          for (let k = 0; k < list.length; k++) {
            if (haversineKm(pt[0], pt[1], list[k][0], list[k][1]) <= 0.018) return true;
          }
        }
      }
      return false;
    };

    const validLines = [];
    relsByLine.forEach(({ ref, tags, rels }) => {
      const baseColor = normalizeColor(tags.colour || tags.color, cityId, ref, mode);
      const entry = {
        id: ref,
        name: tags.name || ref,
        color: baseColor,
        returnColor: darkenHex(baseColor, 0.34),
        segments: [],
        returnSegments: [],
        stops: [],
        itinerary: [],
        _stopKeys: new Set()
      };
      const idaBuckets = new Map();
      const idaSegHashes = new Set();
      const retSegHashes = new Set();

      rels.forEach((rel, relIdx) => {
        const isPrimary = relIdx === 0;
        const relItin = [];
        const relItinSeen = new Set();

        rel.members.forEach((m) => {
          if (m.type === 'way' && Array.isArray(m.geometry) && m.geometry.length >= 2) {
            if (m.role && /platform/i.test(m.role)) {
              const wi = wayCenterIndex.get(m.ref);
              if (wi && wi.name && !isPlatformJunkName(wi.name, mode) && haversineKm(city.lat, city.lng, wi.lat, wi.lng) <= maxR) {
                const stObj = { name: String(wi.name).trim(), lat: roundCoord(wi.lat), lng: roundCoord(wi.lng) };
                const sk = `${normStopKey(wi.name)}:${Math.round(wi.lat * 2800)}:${Math.round(wi.lng * 2800)}`;
                if (normStopKey(wi.name) && !entry._stopKeys.has(sk)) {
                  entry._stopKeys.add(sk);
                  entry.stops.push(stObj);
                }
                if (normStopKey(wi.name) && !relItinSeen.has(sk)) {
                  relItinSeen.add(sk);
                  relItin.push(stObj);
                }
              }
              return;
            }
            const rawPts = m.geometry
              .filter((g) => isFinite(g.lat) && isFinite(g.lon) && haversineKm(city.lat, city.lng, g.lat, g.lon) <= maxR)
              .map((g) => [roundCoord(g.lat), roundCoord(g.lon)]);
            const pts = simplifyCoords(rawPts, mode === 'bus' ? 0.00022 : 0.00014);
            if (pts.length < 2) return;
            const a = pts[0];
            const b = pts[pts.length - 1];
            const mid = pts[Math.floor(pts.length / 2)];
            const k1 = `${a[0].toFixed(4)},${a[1].toFixed(4)}|${mid[0].toFixed(4)},${mid[1].toFixed(4)}|${b[0].toFixed(4)},${b[1].toFixed(4)}`;
            const k2 = `${b[0].toFixed(4)},${b[1].toFixed(4)}|${mid[0].toFixed(4)},${mid[1].toFixed(4)}|${a[0].toFixed(4)},${a[1].toFixed(4)}`;

            if (isPrimary) {
              if (!idaSegHashes.has(k1) && !idaSegHashes.has(k2)) {
                idaSegHashes.add(k1);
                entry.segments.push(pts);
                pts.forEach((p) => {
                  const bk = `${Math.round(p[0] * IDA_GRID)}:${Math.round(p[1] * IDA_GRID)}`;
                  let arr = idaBuckets.get(bk);
                  if (!arr) { arr = []; idaBuckets.set(bk, arr); }
                  arr.push(p);
                });
              }
            } else {
              // Metro lines ALWAYS draw 1 single line (no parallel return track)
              if (mode === 'metro') return;
              if (idaSegHashes.has(k1) || idaSegHashes.has(k2) || retSegHashes.has(k1) || retSegHashes.has(k2)) return;
              let nearHits = 0;
              for (let i = 0; i < pts.length; i++) {
                if (isNearIda(pts[i], idaBuckets)) nearHits++;
              }
              // Only drop Vuelta segment when >=85% runs on the exact same carriageway (<=18m)
              if (nearHits / pts.length >= 0.85) return;
              retSegHashes.add(k1);
              entry.returnSegments.push(pts);
            }
          } else if (m.type === 'node') {
            const info = nodeIndex.get(m.ref);
            if (!info || !info.name || isPlatformJunkName(info.name, mode)) return;
            const roleOk = /stop|platform/i.test(m.role || '') || (!m.role && info.isStopTag) || (info.isStopTag);
            if (!roleOk) return;
            if (haversineKm(city.lat, city.lng, info.lat, info.lng) > maxR) return;
            const stObj = { name: String(info.name).trim(), lat: roundCoord(info.lat), lng: roundCoord(info.lng) };
            const sk = `${normStopKey(info.name)}:${Math.round(info.lat * 2800)}:${Math.round(info.lng * 2800)}`;
            if (normStopKey(info.name) && !entry._stopKeys.has(sk)) {
              entry._stopKeys.add(sk);
              entry.stops.push(stObj);
            }
            if (normStopKey(info.name) && !relItinSeen.has(sk)) {
              relItinSeen.add(sk);
              relItin.push(stObj);
            }
          }
        });

        if (relItin.length > entry.itinerary.length) {
          entry.itinerary = relItin;
        }
      });

      if (entry.segments.length > 0 || entry.returnSegments.length > 0) {
        validLines.push(entry);
      }
    });

    // Attach any unlinked standalone metro/rail/tram stations to lines passing within 95m
    if (mode !== 'bus' && standaloneStations.length && validLines.length) {
      const lineCellIdx = validLines.map((ln) => {
        const s = new Set();
        const addPts = (arr) => arr.forEach((seg) => seg.forEach((p) => s.add(`${Math.round(p[0] * 1200)}:${Math.round(p[1] * 1200)}`)));
        addPts(ln.segments);
        addPts(ln.returnSegments);
        return s;
      });
      standaloneStations.forEach((st) => {
        const gx = Math.round(st.lat * 1200);
        const gy = Math.round(st.lng * 1200);
        const sk = `${normStopKey(st.name)}:${Math.round(st.lat * 2800)}:${Math.round(st.lng * 2800)}`;
        for (let i = 0; i < validLines.length; i++) {
          const ln = validLines[i];
          if (ln._stopKeys.has(sk)) continue;
          const cells = lineCellIdx[i];
          let close = false;
          for (let dx = -1; dx <= 1 && !close; dx++) {
            for (let dy = -1; dy <= 1 && !close; dy++) {
              if (cells.has(`${gx + dx}:${gy + dy}`)) close = true;
            }
          }
          if (!close) continue;
          // Exact 95m check against segment points
          let minKm = 99;
          const checkArr = (arr) => {
            for (let s = 0; s < arr.length && minKm > 0.095; s++) {
              const seg = arr[s];
              for (let k = 0; k < seg.length; k++) {
                const d = haversineKm(st.lat, st.lng, seg[k][0], seg[k][1]);
                if (d < minKm) minKm = d;
              }
            }
          };
          checkArr(ln.segments);
          checkArr(ln.returnSegments);
          if (minKm <= 0.095) {
            ln._stopKeys.add(sk);
            ln.stops.push({ name: st.name, lat: roundCoord(st.lat), lng: roundCoord(st.lng) });
          }
        }
      });
    }

    const result = buildNormalizedResult(validLines, mode, 'osm');

    if (mode === 'bus' && standaloneBusStops.length) {
      const existing = new Set(result.stops.map((s) => `${normStopKey(s.name)}:${Math.round(s.lat * 2800)}:${Math.round(s.lng * 2800)}`));
      standaloneBusStops.forEach((st) => {
        const k = `${normStopKey(st.name)}:${Math.round(st.lat * 2800)}:${Math.round(st.lng * 2800)}`;
        if (!existing.has(k)) {
          existing.add(k);
          result.stops.push({ name: st.name, lat: roundCoord(st.lat), lng: roundCoord(st.lng), mode: 'bus', lines: [] });
        }
      });
    }

    return result;
  }

  async function postOverpass(query, externalSignal) {
    let lastErr = null;
    for (let i = 0; i < OVERPASS_ENDPOINTS.length; i++) {
      if (externalSignal && externalSignal.aborted) throw new DOMException('Aborted', 'AbortError');
      const ctrl = new AbortController();
      const onExtAbort = () => ctrl.abort();
      if (externalSignal) externalSignal.addEventListener('abort', onExtAbort, { once: true });
      const timer = setTimeout(() => ctrl.abort(), 25000);
      try {
        const res = await fetch(OVERPASS_ENDPOINTS[i], {
          method: 'POST',
          headers: { 'Content-Type': 'application/x-www-form-urlencoded;charset=UTF-8' },
          body: 'data=' + encodeURIComponent(query),
          signal: ctrl.signal
        });
        if (!res.ok) throw new Error('HTTP ' + res.status);
        return await res.json();
      } catch (err) {
        lastErr = err;
        if (externalSignal && externalSignal.aborted) throw err;
      } finally {
        clearTimeout(timer);
        if (externalSignal) externalSignal.removeEventListener('abort', onExtAbort);
      }
    }
    throw lastErr || new Error('overpass_failed');
  }

  async function fetchFromBackend(city, mode, apiBase, signal) {
    if (!apiBase) return null;
    const ctrl = new AbortController();
    const onExt = () => ctrl.abort();
    if (signal) signal.addEventListener('abort', onExt, { once: true });
    const timer = setTimeout(() => ctrl.abort(), 28000);
    try {
      const url = `${apiBase}/api/transit?city=${encodeURIComponent(city.id)}&mode=${encodeURIComponent(mode)}&lat=${encodeURIComponent(city.lat)}&lng=${encodeURIComponent(city.lng)}`;
      const res = await fetch(url, { signal: ctrl.signal });
      if (!res.ok) return null;
      const data = await res.json();
      if (data && data.ok && ((data.lines && data.lines.length > 0) || (data.stops && data.stops.length > 0))) {
        return data;
      }
      return null;
    } catch {
      return null;
    } finally {
      clearTimeout(timer);
      if (signal) signal.removeEventListener('abort', onExt);
    }
  }

  async function fetchTransitLayer(city, mode, apiBase, signal) {
    if (!city || !MODE_META[mode]) return { source: 'empty', mode, lines: [], stops: [] };
    const cacheKey = `${city.id}:${mode}`;

    const cached = await readCache(cacheKey);
    if (cached && ((cached.lines && cached.lines.length > 0) || (cached.stops && cached.stops.length > 0))) {
      return cached;
    }

    // 1. Try cached backend endpoint first when running against FlatEU server
    if (apiBase && typeof apiBase === 'string') {
      const backendData = await fetchFromBackend(city, mode, apiBase.replace(/\/+$/, ''), signal);
      if (backendData) {
        writeCache(cacheKey, backendData);
        return backendData;
      }
    }

    // 2. Fall back to 4 Overpass mirrors directly from browser
    try {
      const bbox = buildBbox(city, mode);
      const query = buildOverpassQuery(mode, bbox);
      const raw = await postOverpass(query, signal);
      const parsed = parseOverpassResponse(raw, city, mode);
      if (parsed.lines.length > 0 || parsed.stops.length > 0) {
        writeCache(cacheKey, parsed);
        return parsed;
      }
      const fb = getFallbackData(city.id, mode);
      return fb || parsed;
    } catch (err) {
      if (err && err.name === 'AbortError') throw err;
      const fb = getFallbackData(city.id, mode);
      return fb || { source: 'unavailable', mode, lines: [], stops: [] };
    }
  }

  window.FLATEU_TRANSIT = {
    MODES: MODE_META,
    darkenHex,
    getCityTransitProfile,
    getFallbackData,
    fetchTransitLayer,
    naturalCompare,
    haversineKm
  };
})();
