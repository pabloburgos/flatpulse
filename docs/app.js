/* FlatEU — Ultra-Minimalist App Logic with Live Scraper, Prorated Stay & Multi-City Metro */
(function () {
  'use strict';

  const LOCALES = window.FLATEU_LOCALES || window.FLATPULSE_LOCALES || {};
  const CITIES = window.FLATEU_CITIES || window.FLATPULSE_CITIES || [];
  let FLATS = [...(window.FLATEU_FLATS || window.FLATPULSE_FLATS || [])];

  const RATES_FROM_PLN = {
    PLN: 1, EUR: 0.2267, USD: 0.2448, GBP: 0.1927, CHF: 0.2142, CZK: 5.71,
    SEK: 2.55, DKK: 1.69, HUF: 89.0, RON: 1.13, NOK: 2.66, BGN: 0.4434
  };
  const CURR_SYMBOLS = {
    EUR: '€', PLN: 'zł', USD: '$', GBP: '£', CHF: 'CHF', CZK: 'Kč',
    SEK: 'kr', DKK: 'kr', HUF: 'Ft', RON: 'lei', NOK: 'kr', BGN: 'лв'
  };
  const CC_TO_NATIVE_CURR = {
    PL: 'PLN', GB: 'GBP', UK: 'GBP', CH: 'CHF', CZ: 'CZK',
    SE: 'SEK', DK: 'DKK', HU: 'HUF', NO: 'NOK', RO: 'RON', BG: 'BGN'
  };
  let fxLiveMeta = { live: false, date: '', source: 'fallback' };
  const fxSeriesCache = new Map();
  const cornerContrastCache = new Map();
  const cornerPendingUrls = new Set();
  const LANG_TO_CC = {
    es: 'ES', en: 'GB', pl: 'PL', fr: 'FR', de: 'DE', it: 'IT', pt: 'PT', nl: 'NL'
  };

  const SVG_FLAGS = {
    ES: '<svg viewBox="0 0 24 24"><rect width="24" height="24" fill="#c60b1e"/><rect y="6" width="24" height="12" fill="#ffc400"/></svg>',
    GB: '<svg viewBox="0 0 24 24"><rect width="24" height="24" fill="#012169"/><path d="M0 0L24 24M24 0L0 24" stroke="#fff" stroke-width="4"/><path d="M0 0L24 24M24 0L0 24" stroke="#c8102e" stroke-width="2"/><path d="M12 0V24M0 12H24" stroke="#fff" stroke-width="6"/><path d="M12 0V24M0 12H24" stroke="#c8102e" stroke-width="3.6"/></svg>',
    PL: '<svg viewBox="0 0 24 24"><rect width="24" height="12" fill="#fff"/><rect y="12" width="24" height="12" fill="#dc143c"/></svg>',
    FR: '<svg viewBox="0 0 24 24"><rect width="8" height="24" fill="#002395"/><rect x="8" width="8" height="24" fill="#fff"/><rect x="16" width="8" height="24" fill="#ed2939"/></svg>',
    DE: '<svg viewBox="0 0 24 24"><rect width="24" height="8" fill="#000"/><rect y="8" width="24" height="8" fill="#dd0000"/><rect y="16" width="24" height="8" fill="#ffce00"/></svg>',
    IT: '<svg viewBox="0 0 24 24"><rect width="8" height="24" fill="#009246"/><rect x="8" width="8" height="24" fill="#fff"/><rect x="16" width="8" height="24" fill="#ce2b37"/></svg>',
    PT: '<svg viewBox="0 0 24 24"><rect width="9" height="24" fill="#006600"/><rect x="9" width="15" height="24" fill="#ff0000"/><circle cx="9" cy="12" r="3.5" fill="#ffcc00"/></svg>',
    NL: '<svg viewBox="0 0 24 24"><rect width="24" height="8" fill="#ae1c28"/><rect y="8" width="24" height="8" fill="#fff"/><rect y="16" width="24" height="8" fill="#21468b"/></svg>',
    CZ: '<svg viewBox="0 0 24 24"><rect width="24" height="12" fill="#fff"/><rect y="12" width="24" height="12" fill="#d7141a"/><polygon points="0,0 12,12 0,24" fill="#11457e"/></svg>',
    BE: '<svg viewBox="0 0 24 24"><rect width="8" height="24" fill="#000"/><rect x="8" width="8" height="24" fill="#fae042"/><rect x="16" width="8" height="24" fill="#ed2939"/></svg>',
    AT: '<svg viewBox="0 0 24 24"><rect width="24" height="8" fill="#ed2939"/><rect y="8" width="24" height="8" fill="#fff"/><rect y="16" width="24" height="8" fill="#ed2939"/></svg>',
    HU: '<svg viewBox="0 0 24 24"><rect width="24" height="8" fill="#ce2939"/><rect y="8" width="24" height="8" fill="#fff"/><rect y="16" width="24" height="8" fill="#477050"/></svg>',
    IE: '<svg viewBox="0 0 24 24"><rect width="8" height="24" fill="#169b62"/><rect x="8" width="8" height="24" fill="#fff"/><rect x="16" width="8" height="24" fill="#ff883e"/></svg>',
    SE: '<svg viewBox="0 0 24 24"><rect width="24" height="24" fill="#006aa7"/><rect x="7" width="4" height="24" fill="#fecc00"/><rect y="10" width="24" height="4" fill="#fecc00"/></svg>',
    DK: '<svg viewBox="0 0 24 24"><rect width="24" height="24" fill="#c60c30"/><rect x="7" width="3.5" height="24" fill="#fff"/><rect y="10.2" width="24" height="3.5" fill="#fff"/></svg>',
    GR: '<svg viewBox="0 0 24 24"><rect width="24" height="24" fill="#0d5eaf"/><rect y="3" width="24" height="2.6" fill="#fff"/><rect y="8" width="24" height="2.6" fill="#fff"/><rect y="13" width="24" height="2.6" fill="#fff"/><rect y="18" width="24" height="2.6" fill="#fff"/><rect width="10" height="11" fill="#0d5eaf"/><rect x="4" width="2" height="11" fill="#fff"/><rect y="4.5" width="10" height="2" fill="#fff"/></svg>',
    CH: '<svg viewBox="0 0 24 24"><rect width="24" height="24" fill="#d52b1e"/><rect x="10" y="5" width="4" height="14" fill="#fff"/><rect x="5" y="10" width="14" height="4" fill="#fff"/></svg>',
    SI: '<svg viewBox="0 0 24 24"><rect width="24" height="8" fill="#fff"/><rect y="8" width="24" height="8" fill="#005da4"/><rect y="16" width="24" height="8" fill="#ed1c24"/></svg>',
    EE: '<svg viewBox="0 0 24 24"><rect width="24" height="8" fill="#0072ce"/><rect y="8" width="24" height="8" fill="#000"/><rect y="16" width="24" height="8" fill="#fff"/></svg>',
    LT: '<svg viewBox="0 0 24 24"><rect width="24" height="8" fill="#fdb913"/><rect y="8" width="24" height="8" fill="#006a44"/><rect y="16" width="24" height="8" fill="#c1272d"/></svg>',
    NO: '<svg viewBox="0 0 24 24"><rect width="24" height="24" fill="#ba0c2f"/><rect x="6" width="5" height="24" fill="#fff"/><rect y="9.5" width="24" height="5" fill="#fff"/><rect x="7.5" width="2" height="24" fill="#00205b"/><rect y="11" width="24" height="2" fill="#00205b"/></svg>',
    FI: '<svg viewBox="0 0 24 24"><rect width="24" height="24" fill="#fff"/><rect x="7" width="4" height="24" fill="#003580"/><rect y="10" width="24" height="4" fill="#003580"/></svg>',
    SK: '<svg viewBox="0 0 24 24"><rect width="24" height="8" fill="#fff"/><rect y="8" width="24" height="8" fill="#0b4ea2"/><rect y="16" width="24" height="8" fill="#ee1c25"/><path d="M5 7h5v5c0 2.6-2.5 4-2.5 4S5 14.6 5 12V7z" fill="#ee1c25" stroke="#fff" stroke-width="0.9"/></svg>',
    RO: '<svg viewBox="0 0 24 24"><rect width="8" height="24" fill="#002b7f"/><rect x="8" width="8" height="24" fill="#fcd116"/><rect x="16" width="8" height="24" fill="#ce1126"/></svg>',
    BG: '<svg viewBox="0 0 24 24"><rect width="24" height="8" fill="#fff"/><rect y="8" width="24" height="8" fill="#00966e"/><rect y="16" width="24" height="8" fill="#d62612"/></svg>',
    HR: '<svg viewBox="0 0 24 24"><rect width="24" height="8" fill="#ff0000"/><rect y="8" width="24" height="8" fill="#fff"/><rect y="16" width="24" height="8" fill="#171796"/><rect x="9.5" y="8" width="5" height="5.5" rx="1" fill="#ff0000" stroke="#fff" stroke-width="0.6"/></svg>',
    LV: '<svg viewBox="0 0 24 24"><rect width="24" height="24" fill="#9e3039"/><rect y="9.5" width="24" height="5" fill="#fff"/></svg>',
    LU: '<svg viewBox="0 0 24 24"><rect width="24" height="8" fill="#ef3340"/><rect y="8" width="24" height="8" fill="#fff"/><rect y="16" width="24" height="8" fill="#00a3e0"/></svg>',
    MT: '<svg viewBox="0 0 24 24"><rect width="12" height="24" fill="#fff"/><rect x="12" width="12" height="24" fill="#cf142b"/><path d="M5 4h2v2H5zM4 5h4v1H4z" fill="#cbd5e1"/></svg>',
    CY: '<svg viewBox="0 0 24 24"><rect width="24" height="24" fill="#fff"/><path d="M6 12.5l4-2.5 5 1 3.5-2.5-1.5 3.5-3.5 2-4.5.5-3-2z" fill="#d57800"/><path d="M7.5 16.5l3.5 1.2M16.5 16.5l-3.5 1.2" stroke="#4e5b31" stroke-width="1.2" stroke-linecap="round"/></svg>',
    IS: '<svg viewBox="0 0 24 24"><rect width="24" height="24" fill="#02529c"/><rect x="6" width="5" height="24" fill="#fff"/><rect y="9.5" width="24" height="5" fill="#fff"/><rect x="7.5" width="2" height="24" fill="#dc1e35"/><rect y="11" width="24" height="2" fill="#dc1e35"/></svg>',
    RS: '<svg viewBox="0 0 24 24"><rect width="24" height="8" fill="#c6363c"/><rect y="8" width="24" height="8" fill="#0c4076"/><rect y="16" width="24" height="8" fill="#fff"/><rect x="7.5" y="7.5" width="4" height="6" rx="1" fill="#c6363c" stroke="#edb92e" stroke-width="0.7"/></svg>',
    TR: '<svg viewBox="0 0 24 24"><rect width="24" height="24" fill="#e30a17"/><circle cx="10.2" cy="12" r="5" fill="#fff"/><circle cx="11.5" cy="12" r="4" fill="#e30a17"/><polygon points="15.8,10.2 16.4,11.6 18,11.6 16.7,12.5 17.2,14 15.8,13.1 14.5,14 15,12.5 13.7,11.6 15.2,11.6" fill="#fff"/></svg>',
    MK: '<svg viewBox="0 0 24 24"><rect width="24" height="24" fill="#d20000"/><path d="M0 0h4l8 12L0 0zM20 0h4L12 12 20 0zM0 24h4l8-12L0 24zM20 24h4L12 12l8 12zM10.5 0h3L12 12 10.5 0zM10.5 24h3L12 12l-1.5 12zM0 10.5v3L12 12 0 10.5zM24 10.5v3L12 12l12-1.5z" fill="#ffe600"/><circle cx="12" cy="12" r="3.2" fill="#ffe600" stroke="#d20000" stroke-width="0.9"/></svg>',
    AL: '<svg viewBox="0 0 24 24"><rect width="24" height="24" fill="#e41e20"/><path d="M12 6.5l1.8 2.2 2.5-.8-1.1 2.4 2 2-2.4.7.8 2.6-2.4-.9L12 17.5l-1.2-2.8-2.4.9.8-2.6-2.4-.7 2-2-1.1-2.4 2.5.8z" fill="#111"/></svg>',
    BA: '<svg viewBox="0 0 24 24"><rect width="24" height="24" fill="#002395"/><polygon points="6,0 20,0 20,24" fill="#fecb00"/><circle cx="5.2" cy="3" r="0.9" fill="#fff"/><circle cx="7.4" cy="6.2" r="0.9" fill="#fff"/><circle cx="9.6" cy="9.4" r="0.9" fill="#fff"/><circle cx="11.8" cy="12.6" r="0.9" fill="#fff"/><circle cx="14" cy="15.8" r="0.9" fill="#fff"/><circle cx="16.2" cy="19" r="0.9" fill="#fff"/></svg>',
    ME: '<svg viewBox="0 0 24 24"><rect width="24" height="24" fill="#c40308"/><rect x="1.2" y="1.2" width="21.6" height="21.6" fill="none" stroke="#d4af37" stroke-width="1.4"/><circle cx="12" cy="12" r="4.2" fill="#d4af37"/><rect x="10.4" y="10.6" width="3.2" height="3.2" rx="0.5" fill="#1f4788"/></svg>',
    UA: '<svg viewBox="0 0 24 24"><rect width="24" height="12" fill="#0057b7"/><rect y="12" width="24" height="12" fill="#ffd700"/></svg>'
  };
  SVG_FLAGS.UK = SVG_FLAGS.GB;

  const CORE_EU_PLATFORMS = ['HousingAnywhere', 'Pepe Housing', 'Spotahome', 'Uniplaces', 'Flatio'];
  const PLATFORMS = [...CORE_EU_PLATFORMS, 'Otodom', 'OLX', 'Adresowo', 'Morizon', 'Gratka', 'Gethome', 'Lento'];
  const POLISH_LIVE_CITIES = new Set(['warsaw', 'krakow', 'wroclaw', 'gdansk', 'poznan', 'lodz']);
  const DEFAULT_API_BASE = location.protocol.startsWith('http') ? '' : 'http://127.0.0.1:8765';

  function isStaticGitHubPages() {
    const host = (location.hostname || '').toLowerCase();
    return host.endsWith('github.io') || host.endsWith('pages.dev') || host.endsWith('netlify.app');
  }

  function getApiBase() {
    return (state && state.customApiBase) ? state.customApiBase : DEFAULT_API_BASE;
  }

  function hasLiveBackend() {
    return Boolean(state && state.customApiBase) || !isStaticGitHubPages();
  }

  function buildStaticPartnerLinks(city, maxEur, minRooms) {
    const cfg = city && city.portalConfig;
    const links = [];
    const rm = Math.max(1, parseInt(minRooms || 1, 10) || 1);
    const budget = (maxEur && maxEur > 0 && maxEur < 9000) ? Math.round(maxEur) : 0;

    if (cfg) {
      let haUrl = `https://housinganywhere.com/s/${cfg.ha}/apartment-for-rent`;
      if (budget > 0) haUrl += `?priceMax=${budget}`;
      links.push({ name: 'HousingAnywhere', url: haUrl });

      if (cfg.pepe) {
        links.push({ name: 'Pepe Housing', url: `https://pepehousing.com/${cfg.pepe}` });
      }
      if (cfg.spotahome) {
        links.push({ name: 'Spotahome', url: `https://www.spotahome.com/s/${cfg.spotahome}/for-rent:apartments` });
      }
      if (cfg.uniplaces) {
        links.push({ name: 'Uniplaces', url: `https://www.uniplaces.com/accommodation/${cfg.uniplaces}` });
      }
      if (cfg.flatio) {
        links.push({ name: 'Flatio', url: `https://www.flatio.com/rent/apartments-${cfg.flatio}` });
      }
      if (cfg.erasmusu) {
        links.push({ name: 'Erasmusu', url: `https://erasmusu.com/en/erasmus-${cfg.erasmusu}/student-housing` });
      }
      if (Array.isArray(cfg.localLinks)) {
        cfg.localLinks.forEach(([name, rawUrl]) => {
          let outUrl = rawUrl;
          if (String(name).startsWith('Idealista')) {
            const params = [];
            if (budget > 0) {
              params.push(
                name === 'Idealista' ? `maxPrecio=${budget}`
                  : name === 'Idealista IT' ? `prezzo-massimo=${budget}`
                  : `preco-maximo=${budget}`
              );
            }
            if (name === 'Idealista' && rm >= 3) {
              const roomSeg = rm >= 4
                ? 'con-cuatro-o-cinco-habitaciones-o-mas'
                : 'con-tres-dormitorios,cuatro-o-cinco-habitaciones-o-mas';
              outUrl = outUrl.replace(/\/+$/, '') + '/' + roomSeg + '/';
            }
            if (params.length) {
              outUrl += (outUrl.includes('?') ? '&' : '?') + params.join('&');
            }
          } else if (name === 'Fotocasa') {
            const fParams = [];
            if (rm >= 2) fParams.push(`minRooms=${rm}`);
            if (budget > 0) fParams.push(`maxPrice=${budget}`);
            if (fParams.length) {
              outUrl += (outUrl.includes('?') ? '&' : '?') + fParams.join('&');
            }
          }
          links.push({ name, url: outUrl });
        });
      }
      return links;
    }

    const slug = String((city && city.id) || 'europe').toLowerCase().replace(/[^a-z0-9-]+/g, '-').replace(/^-|-$/g, '') || 'europe';
    const titleSlug = slug.charAt(0).toUpperCase() + slug.slice(1);
    return [
      { name: 'HousingAnywhere', url: `https://housinganywhere.com/s/${titleSlug}` },
      { name: 'Spotahome', url: `https://www.spotahome.com/s/${slug}/for-rent:apartments` },
      { name: 'Uniplaces', url: `https://www.uniplaces.com/accommodation/${slug}` },
      { name: 'Flatio', url: `https://www.flatio.com/rent/apartments-${slug}` },
      { name: 'Erasmusu', url: `https://erasmusu.com/en/erasmus-${slug}/student-housing` }
    ];
  }

  function getActivePlatforms(cityFlats) {
    const set = new Set(CORE_EU_PLATFORMS);
    (cityFlats || []).forEach((a) => {
      if (a && a.platform_key) set.add(String(a.platform_key));
    });
    if (POLISH_LIVE_CITIES.has(state.cityId)) {
      ['Otodom', 'OLX', 'Adresowo', 'Morizon', 'Gratka', 'Gethome', 'Lento'].forEach((p) => set.add(p));
    }
    return Array.from(set);
  }

  const PROVIDER_BRANDS = {
    'Otodom':         { abbr: 'OT', color: '#00a878', text: '#041410' },
    'OLX':            { abbr: 'OLX', color: '#23e5db', text: '#031d1b' },
    'Adresowo':       { abbr: 'AD', color: '#3b82f6', text: '#ffffff' },
    'Gethome':        { abbr: 'GH', color: '#10b981', text: '#041410' },
    'Lento':          { abbr: 'LN', color: '#f97316', text: '#ffffff' },
    'Morizon':        { abbr: 'MZ', color: '#eab308', text: '#111111' },
    'Gratka':         { abbr: 'GR', color: '#22c55e', text: '#05140a' },
    'Idealista':      { abbr: 'ID', color: '#d9f99d', text: '#111827' },
    'Idealista PT':   { abbr: 'ID', color: '#d9f99d', text: '#111827' },
    'Idealista IT':   { abbr: 'ID', color: '#d9f99d', text: '#111827' },
    'Fotocasa':       { abbr: 'FC', color: '#2563eb', text: '#ffffff' },
    'Immobiliare.it': { abbr: 'IM', color: '#e11d48', text: '#ffffff' },
    'Subito':         { abbr: 'SB', color: '#ef4444', text: '#ffffff' },
    'WG-Gesucht':     { abbr: 'WG', color: '#f97316', text: '#ffffff' },
    'ImmoScout24':    { abbr: 'IS', color: '#38bdf8', text: '#04141e' },
    'Leboncoin':      { abbr: 'LB', color: '#f97316', text: '#ffffff' },
    'SeLoger':        { abbr: 'SL', color: '#ef4444', text: '#ffffff' },
    'Sreality':       { abbr: 'SR', color: '#dc2626', text: '#ffffff' },
    'Bezrealitky':    { abbr: 'BZ', color: '#10b981', text: '#04140e' },
    'Funda':          { abbr: 'FN', color: '#f59e0b', text: '#111111' },
    'Pararius':       { abbr: 'PR', color: '#0ea5e9', text: '#04141e' },
    'Kamernet':       { abbr: 'KM', color: '#8b5cf6', text: '#ffffff' },
    'Immoweb':        { abbr: 'IW', color: '#2563eb', text: '#ffffff' },
    'Willhaben':      { abbr: 'WH', color: '#0ea5e9', text: '#04141e' },
    'Ingatlan.com':   { abbr: 'IN', color: '#ef4444', text: '#ffffff' },
    'Daft.ie':        { abbr: 'DF', color: '#22c55e', text: '#04140a' },
    'Blocket Bostad': { abbr: 'BB', color: '#ef4444', text: '#ffffff' },
    'BoligPortal':    { abbr: 'BP', color: '#38bdf8', text: '#04141e' },
    'Spitogatos':     { abbr: 'SP', color: '#f97316', text: '#ffffff' },
    'Flatfox':        { abbr: 'FF', color: '#8b5cf6', text: '#ffffff' }
  };

  const PREFS_VERSION = 2;
  const savedPrefs = (() => {
    try { return JSON.parse(localStorage.getItem('flateu_prefs') || localStorage.getItem('euronest_prefs') || '{}'); } catch { return {}; }
  })();
  const savedFavs = (() => {
    try { return new Set(JSON.parse(localStorage.getItem('flateu_favs') || localStorage.getItem('euronest_favs') || '[]')); } catch { return new Set(); }
  })();
  const SEEN_KEY = 'flateu_seen_v1';
  const savedSeenUrls = (() => {
    try {
      const arr = JSON.parse(localStorage.getItem(SEEN_KEY) || '[]');
      return new Set(Array.isArray(arr) ? arr.slice(-1500) : []);
    } catch {
      return new Set();
    }
  })();

  function flatUrlKey(apt) {
    const raw = String((apt && apt.url) || '').trim();
    if (!raw) return apt ? `id:${apt.id}` : '';
    return raw.split('?')[0].split('#')[0].replace(/\/+$/, '').toLowerCase();
  }

  function markFlatSeen(apt) {
    const k = flatUrlKey(apt);
    if (!k) return;
    if (!state.seenUrls.has(k)) {
      state.seenUrls.add(k);
      if (state.seenUrls.size > 1500) {
        const arr = Array.from(state.seenUrls).slice(-1500);
        state.seenUrls = new Set(arr);
      }
      try { localStorage.setItem(SEEN_KEY, JSON.stringify(Array.from(state.seenUrls))); } catch {}
    }
    const cardEl = $('card-' + apt.id);
    if (cardEl) cardEl.classList.add('seen');
  }

  const defaultTransitModes = { metro: true, rail: false, tram: false, bus: false };
  const mergedTransitModes = (savedPrefs.transitModes && typeof savedPrefs.transitModes === 'object')
    ? {
        metro: savedPrefs.transitModes.metro !== undefined ? Boolean(savedPrefs.transitModes.metro) : true,
        rail: Boolean(savedPrefs.transitModes.rail),
        tram: Boolean(savedPrefs.transitModes.tram),
        bus: Boolean(savedPrefs.transitModes.bus)
      }
    : { ...defaultTransitModes };

  const state = {
    lang: savedPrefs.lang || 'es',
    curr: savedPrefs.curr || 'EUR',
    perPerson: savedPrefs.perPerson !== undefined ? savedPrefs.perPerson : true,
    areaUnit: savedPrefs.areaUnit || 'm2',
    theme: savedPrefs.theme === 'light' ? 'light' : 'dark',
    mapTheme: savedPrefs.mapTheme || 'auto',
    reducedMotion: Boolean(savedPrefs.reducedMotion),
    customApiBase: String(savedPrefs.customApiBase || '').trim().replace(/\/+$/, ''),
    transitModes: mergedTransitModes,
    showTransitStops: savedPrefs.showTransitStops !== undefined ? Boolean(savedPrefs.showTransitStops) : true,
    filterByMapBounds: Number(savedPrefs.prefsVersion || 0) >= PREFS_VERSION ? Boolean(savedPrefs.filterByMapBounds) : false,
    recentCities: Array.isArray(savedPrefs.recentCities) ? savedPrefs.recentCities.filter((x) => typeof x === 'string').slice(0, 4) : [],
    cityId: 'warsaw',
    cityQuery: '',
    checkIn: new Date(2027, 1, 20),
    checkOut: new Date(2027, 5, 15),
    selectingEnd: false,
    calMonth: new Date(2027, 1, 1),
    flexibility: '15',
    propertyType: 'entire',
    people: 3,
    filterSalon4r: false,
    filterNoComm: false,
    filterNearMetro: false,
    filterDishwasher: false,
    filterWasher: false,
    filterFurnished: false,
    filterHideSeen: false,
    filterOnlyNew: false,
    filterPriceDrop: false,
    bedroomsOnly: false,
    selectedCampus: null,
    maxCommuteMin: 0,
    filterFavsOnly: false,
    filterPlatforms: new Set(),
    minEur: 0,
    maxEur: 450,
    minRooms: 0,
    minArea: 0,
    maxArea: 0,
    sortBy: 'price_asc',
    viewMode: 'split',
    streetQuery: '',
    activeTransitLineKey: null,
    selectedTransitLines: new Set(),
    itineraryLineKey: null,
    transitLineSearch: '',
    walkRadiusOrigin: null,
    mapBounds: null,
    mapZoom: 12,
    totalCityFilteredCount: 0,
    isScraping: false,
    scrapedCount: null,
    liveNotice: '',
    partnerLinks: [],
    cardPhotoIdx: {},
    favs: savedFavs,
    seenUrls: savedSeenUrls,
    compareIds: [],
    activeListingId: null,
    lightboxIdx: 0,
    openPopover: null
  };

  let map = null;
  let mapHoverPopup = null;
  let mapActivePopup = null;
  let mapResizeObserver = null;
  let markers = {};
  let flatsById = new Map();
  let pendingMapFlats = [];
  let currentMapFeaturesById = new Map();
  let lastMapFlatsSig = '';
  let hoveredMapFlatId = null;
  let renderedCardList = [];
  let renderedCardCount = 0;
  let cardsSentinelObserver = null;
  const CARDS_BATCH_SIZE = 36;
  let lastExplorerScrollTop = 0;
  let forwardListingId = null;
  let openedListingFromCard = false;
  let isListingFlipActive = false;
  let pendingTranslatedTitle = null;
  let listingTransitionToken = 0;
  let listingBlobRafId = null;
  let listingMiniMapTimer = null;
  let listingDescReqSeq = 0;
  let listingFlipAnims = [];
  let listingRevealTimers = [];
  let transitDataByMode = { metro: null, rail: null, tram: null, bus: null };
  let transitLoadingModes = new Set();
  let transitAbortByMode = {};
  let lastTransitCityId = null;
  let isProgrammaticMapMove = false;
  let mapMoveTimer = null;
  let transitPreloadTimer = null;
  let transitPreloadSeq = 0;
  let cityGeoTimer = null;
  let cityGeoAbort = null;
  let liveCityResults = [];
  let lastCityGeoQuery = '';
  let lastMapCityId = null;
  let lastMapTheme = null;
  let lastMapLang = null;
  let isMap3D = false;
  let listingMiniMap = null;
  let listingMiniMarker = null;
  let listingMiniCampusMarker = null;
  let campusMapMarker = null;
  let campusGeoTimer = null;
  let campusGeoAbort = null;
  let lastCampusGeoResults = [];
  let globeRafId = null;
  let globePoints = null;
  let globeBeacons = null;
  let globeStartTs = 0;
  let transitionToken = 0;
  let activeSettingsTab = 'appearance';
  let nextClientFlatId = 90000;
  let lastFetchedParams = { cityId: '', maxPln: 0, minRooms: 99, propertyType: '' };
  let bgRefetchTimer = null;

  const SUN_SVG = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>';
  const MOON_SVG = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>';

  const $ = (id) => document.getElementById(id);
  const t = (key) => (LOCALES[state.lang] && LOCALES[state.lang][key]) || (LOCALES.es && LOCALES.es[key]) || key;
  const tFallback = (key, fallback) => {
    const val = (LOCALES[state.lang] && LOCALES[state.lang][key]) || (LOCALES.es && LOCALES.es[key]);
    return val || fallback;
  };

  function distanceMeters(lat1, lng1, lat2, lng2) {
    const R = 6371000;
    const toR = Math.PI / 180;
    const dLat = (lat2 - lat1) * toR;
    const dLng = (lng2 - lng1) * toR;
    const a = Math.sin(dLat / 2) ** 2 + Math.cos(lat1 * toR) * Math.cos(lat2 * toR) * Math.sin(dLng / 2) ** 2;
    return 2 * R * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  }

  function isLightColor(hex) {
    const c = String(hex || '').replace('#', '');
    if (c.length !== 6 && c.length !== 3) return false;
    const full = c.length === 3 ? c.split('').map((x) => x + x).join('') : c;
    const r = parseInt(full.slice(0, 2), 16);
    const g = parseInt(full.slice(2, 4), 16);
    const b = parseInt(full.slice(4, 6), 16);
    if (!isFinite(r + g + b)) return false;
    return (0.299 * r + 0.587 * g + 0.114 * b) > 180;
  }

  function recordRecentCity(cityId) {
    if (!cityId || !CITIES.some((c) => c.id === cityId)) return;
    state.recentCities = [cityId, ...state.recentCities.filter((id) => id !== cityId)].slice(0, 4);
    persistPrefs();
  }

  function buildShareableExploreHash() {
    const qs = new URLSearchParams();
    qs.set('city', state.cityId);
    if (state.maxEur > 0 && state.maxEur < 9000) qs.set('max', String(Math.round(state.maxEur)));
    if (state.people && state.people !== 3) qs.set('people', String(state.people));
    if (state.propertyType && state.propertyType !== 'entire') qs.set('type', state.propertyType);
    if (state.minRooms > 0) qs.set('rooms', String(state.minRooms));
    return `#/explore?${qs.toString()}`;
  }

  function parseExploreHash(rawHash) {
    const h = String(rawHash || '');
    if (!h.startsWith('#/explore')) return null;
    const qIdx = h.indexOf('?');
    if (qIdx < 0) return {};
    const qs = new URLSearchParams(h.slice(qIdx + 1));
    const out = {};
    const cityParam = (qs.get('city') || '').trim().toLowerCase();
    if (cityParam && CITIES.some((c) => c.id === cityParam)) out.cityId = cityParam;
    const maxParam = Number(qs.get('max'));
    if (isFinite(maxParam) && maxParam > 0) out.maxEur = maxParam;
    const pplParam = parseInt(qs.get('people') || '', 10);
    if (isFinite(pplParam) && pplParam >= 1 && pplParam <= 8) out.people = pplParam;
    const typeParam = (qs.get('type') || '').trim();
    if (['entire', 'privateRoom', 'studio', 'residence'].includes(typeParam)) out.propertyType = typeParam;
    const rmParam = parseInt(qs.get('rooms') || '', 10);
    if (isFinite(rmParam) && rmParam >= 0 && rmParam <= 6) out.minRooms = rmParam;
    return out;
  }

  function getEffectiveMapTheme() {
    if (state.mapTheme === 'dark' || state.mapTheme === 'light') return state.mapTheme;
    return state.theme === 'light' ? 'light' : 'dark';
  }

  function setDigitText(el, val) {
    if (!el) return;
    const next = String(val);
    if (el.textContent === next) return;
    el.textContent = next;
    if (!state.reducedMotion) {
      el.classList.remove('digit-swap');
      void el.offsetWidth;
      el.classList.add('digit-swap');
    }
  }

  function applyTheme() {
    const isLight = state.theme === 'light';
    document.documentElement.dataset.theme = isLight ? 'light' : 'dark';
    const metaTheme = document.querySelector('meta[name="theme-color"]');
    if (metaTheme) metaTheme.setAttribute('content', isLight ? '#F6F7FB' : '#05050A');

    ['landThemeBtn', 'appThemeBtn', 'listThemeBtn'].forEach((id) => {
      const btn = $(id);
      if (!btn) return;
      btn.innerHTML = isLight ? MOON_SVG : SUN_SVG;
      const lbl = isLight ? 'Cambiar a modo oscuro' : 'Cambiar a modo claro';
      btn.setAttribute('aria-label', lbl);
      btn.setAttribute('title', isLight ? 'Modo oscuro' : 'Modo claro');
    });

    if ($('themeDarkCard')) $('themeDarkCard').classList.toggle('active', !isLight);
    if ($('themeLightCard')) $('themeLightCard').classList.toggle('active', isLight);

    const effMap = getEffectiveMapTheme();
    if ($('setMapAutoBtn')) $('setMapAutoBtn').classList.toggle('active', state.mapTheme === 'auto');
    if ($('setMapDarkBtn')) $('setMapDarkBtn').classList.toggle('active', state.mapTheme === 'dark');
    if ($('setMapLightBtn')) $('setMapLightBtn').classList.toggle('active', state.mapTheme === 'light');

    if (typeof refreshMapStyleIfNeeded === 'function') refreshMapStyleIfNeeded();
  }

  function svgFlag(cc) {
    return `<span class="svg-flag" aria-hidden="true">${SVG_FLAGS[cc] || SVG_FLAGS.PL}</span>`;
  }

  function svgHeart(filled) {
    return filled
      ? '<svg width="19" height="19" viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="1.8"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/></svg>'
      : '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/></svg>';
  }

  function persistPrefs() {
    try {
      localStorage.setItem('flateu_prefs', JSON.stringify({
        prefsVersion: PREFS_VERSION,
        lang: state.lang, curr: state.curr, perPerson: state.perPerson,
        areaUnit: state.areaUnit, theme: state.theme, mapTheme: state.mapTheme,
        reducedMotion: state.reducedMotion, customApiBase: state.customApiBase,
        transitModes: state.transitModes, showTransitStops: state.showTransitStops,
        filterByMapBounds: state.filterByMapBounds, recentCities: state.recentCities
      }));
      localStorage.setItem('flateu_favs', JSON.stringify([...state.favs]));
    } catch {}
  }

  function normText(s) {
    return String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();
  }

  function stayMonthsAndDays() {
    const ms = Math.max(86400000, state.checkOut.getTime() - state.checkIn.getTime());
    const days = Math.round(ms / 86400000);
    return { days, months: Math.max(1.0, days / 30.4375) };
  }

  // Real Prorated Monthly Stay Cost: Rent + Czynsz/Bills + (Agency Commission / Booking / Protection Fee / Stay Months)
  function getBookingFeePln(apt) {
    if (!apt) return 0;
    const feePln = Number(apt.agency_fee_pln);
    if (Number.isFinite(feePln) && feePln > 0) return feePln;
    const commEur = Number(apt.commission_eur);
    if (Number.isFinite(commEur) && commEur > 0) return commEur / RATES_FROM_PLN.EUR;
    return 0;
  }

  function effectiveMonthlyPln(apt) {
    const { months } = stayMonthsAndDays();
    const base = Number(apt.total_pln) || ((Number(apt.rent_pln) || 0) + (Number(apt.bills_pln) || 0));
    return base + (getBookingFeePln(apt) / months);
  }

  function estTotalStayPln(apt) {
    const { months } = stayMonthsAndDays();
    const base = Number(apt.total_pln) || ((Number(apt.rent_pln) || 0) + (Number(apt.bills_pln) || 0));
    return Math.round(base * months + getBookingFeePln(apt));
  }

  function getCityNativeCurrency(cityObj) {
    const cc = String((cityObj && cityObj.cc) || '').toUpperCase();
    return CC_TO_NATIVE_CURR[cc] || 'EUR';
  }

  function fmtMoneyInCurrency(pln, targetCurr, forceSplit = null, exact = false) {
    const code = String(targetCurr || 'EUR').toUpperCase();
    const split = forceSplit !== null ? forceSplit : state.perPerson;
    const div = split ? state.people : 1;
    const rate = RATES_FROM_PLN[code] || RATES_FROM_PLN.EUR;
    const raw = (Number(pln || 0) / div) * rate;
    const locale = state.lang === 'en' ? 'en-GB' : 'es-ES';
    const digits = exact ? 2 : 0;
    const formatted = raw.toLocaleString(locale, {
      minimumFractionDigits: digits, maximumFractionDigits: digits
    });
    return `${formatted} ${CURR_SYMBOLS[code] || code}`;
  }

  function getPortalMonochromeLogoHTML(name, compact = false) {
    const fn = window.getFlatEULogoSVG || window.getEuroNestLogoSVG;
    const rawName = String(name || 'Portal').trim();
    if (typeof fn === 'function') {
      let svg = fn(rawName);
      if (svg && svg.includes('<svg')) {
        svg = svg.replace('<svg ', '<svg preserveAspectRatio="xMinYMid meet" ');
        if (compact && /^olx$/i.test(rawName)) {
          svg = svg.replace('viewBox="0 0 180 40"', 'viewBox="52 5 70 30"');
        }
        return svg;
      }
    }
    return `<span class="card-portal-logo-fallback">${escapeHtml(rawName)}</span>`;
  }

  function applyCornerContrastClasses(rootEl) {
    const scope = rootEl || document;
    scope.querySelectorAll('[data-corner-logo-img]').forEach((el) => {
      const u = el.getAttribute('data-corner-logo-img') || '';
      const hit = cornerContrastCache.get(u);
      if (!hit) return;
      el.classList.toggle('corner-on-light', Boolean(hit.tlLight));
      el.classList.toggle('corner-on-dark', !hit.tlLight);
    });
    scope.querySelectorAll('[data-corner-heart-img]').forEach((el) => {
      const u = el.getAttribute('data-corner-heart-img') || '';
      const hit = cornerContrastCache.get(u);
      if (!hit) return;
      el.classList.toggle('corner-on-light', Boolean(hit.trLight));
      el.classList.toggle('corner-on-dark', !hit.trLight);
    });
  }

  function hydrateCardCornerContrast(rootEl) {
    const scope = rootEl || $('cardsGrid');
    if (!scope) return;
    applyCornerContrastClasses(scope);
    if (!hasLiveBackend()) return;
    const toFetch = [];
    scope.querySelectorAll('[data-corner-logo-img]').forEach((el) => {
      const u = (el.getAttribute('data-corner-logo-img') || '').trim();
      if (u && /^https?:\/\//i.test(u) && !cornerContrastCache.has(u) && !cornerPendingUrls.has(u)) {
        toFetch.push(u);
      }
    });
    const uniq = Array.from(new Set(toFetch));
    if (!uniq.length) return;
    for (let i = 0; i < uniq.length; i += 24) {
      const batch = uniq.slice(i, i + 24);
      batch.forEach((u) => cornerPendingUrls.add(u));
      fetch(`${getApiBase()}/api/img_corners`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ urls: batch })
      })
        .then((r) => (r.ok ? r.json() : null))
        .then((data) => {
          batch.forEach((u) => cornerPendingUrls.delete(u));
          if (!data || !data.corners) return;
          Object.entries(data.corners).forEach(([u, val]) => {
            if (val && typeof val === 'object') cornerContrastCache.set(u, val);
          });
          applyCornerContrastClasses($('cardsGrid'));
        })
        .catch(() => {
          batch.forEach((u) => cornerPendingUrls.delete(u));
        });
    }
  }

  function loadLiveFxRates() {
    if (!hasLiveBackend()) return;
    fetch(`${getApiBase()}/api/fx/latest`)
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (!data || !data.rates_from_pln) return;
        const prevEur = RATES_FROM_PLN.EUR;
        Object.entries(data.rates_from_pln).forEach(([k, v]) => {
          const num = Number(v);
          if (Number.isFinite(num) && num > 0) RATES_FROM_PLN[k.toUpperCase()] = num;
        });
        fxLiveMeta = { live: Boolean(data.live), date: String(data.date || ''), source: String(data.source || 'ECB') };
        if (Math.abs((RATES_FROM_PLN.EUR || prevEur) - prevEur) / Math.max(prevEur, 1e-6) > 0.002) {
          if ($('appView') && !$('appView').classList.contains('hidden')) renderExplorer();
          if ($('listingView') && !$('listingView').classList.contains('hidden') && !isListingFlipActive) renderListingPage();
        }
      })
      .catch(() => {});
  }

  function fmtMoneyFromPln(pln, forceSplit = null) {
    const split = forceSplit !== null ? forceSplit : state.perPerson;
    const div = split ? state.people : 1;
    const raw = (pln / div) * (RATES_FROM_PLN[state.curr] || RATES_FROM_PLN.EUR);
    const formatted = Math.round(raw).toLocaleString(state.lang === 'en' ? 'en-GB' : 'es-ES', {
      minimumFractionDigits: 0, maximumFractionDigits: 0
    });
    return `${formatted} ${CURR_SYMBOLS[state.curr] || '€'}`;
  }

  function fmtMoneyExactFromPln(pln, forceSplit = null) {
    const split = forceSplit !== null ? forceSplit : state.perPerson;
    const div = split ? state.people : 1;
    const raw = (pln / div) * (RATES_FROM_PLN[state.curr] || RATES_FROM_PLN.EUR);
    const formatted = raw.toLocaleString(state.lang === 'en' ? 'en-GB' : 'es-ES', {
      minimumFractionDigits: 2, maximumFractionDigits: 2
    });
    return `${formatted} ${CURR_SYMBOLS[state.curr] || '€'}`;
  }

  function fmtMoneyPerM2(effMonthlyPln, areaM2) {
    const areaVal = state.areaUnit === 'ft2' ? areaM2 * 10.7639 : areaM2;
    const raw = (effMonthlyPln / Math.max(areaVal, 1)) * (RATES_FROM_PLN[state.curr] || RATES_FROM_PLN.EUR);
    const dec = state.curr === 'PLN' || state.curr === 'CZK' ? 1 : 1;
    const numStr = raw.toLocaleString(state.lang === 'en' ? 'en-GB' : 'es-ES', {
      minimumFractionDigits: dec, maximumFractionDigits: dec
    });
    return `${numStr} ${CURR_SYMBOLS[state.curr] || '€'}/${state.areaUnit === 'ft2' ? 'ft²' : 'm²'}`;
  }

  function fmtArea(m2) {
    return state.areaUnit === 'ft2' ? `${Math.round(m2 * 10.7639)} ft²` : `${m2} m²`;
  }

  function fmtShortDate(d) {
    try { return new Intl.DateTimeFormat(state.lang, { day: 'numeric', month: 'short' }).format(d); }
    catch { return `${d.getDate()}/${d.getMonth() + 1}`; }
  }

  function fmtIsoDate(d) {
    if (!(d instanceof Date) || Number.isNaN(d.getTime())) return '';
    const y = d.getFullYear();
    const m = String(d.getMonth() + 1).padStart(2, '0');
    const day = String(d.getDate()).padStart(2, '0');
    return `${y}-${m}-${day}`;
  }

  function escapeHtml(s) {
    return String(s || '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function getEffectiveMinRooms() {
    return state.minRooms > 0
      ? state.minRooms
      : (state.propertyType === 'entire' ? Math.max(1, state.people) : 1);
  }

  // Translation cache (in-memory + sessionStorage)
  const translationCache = new Map();
  try {
    const savedTrans = JSON.parse(sessionStorage.getItem('flateu_trans_cache') || sessionStorage.getItem('euronest_trans_cache') || '{}');
    Object.entries(savedTrans).forEach(([k, v]) => translationCache.set(k, v));
  } catch {}

  function saveTranslationCache() {
    try {
      const obj = {};
      for (const [k, v] of Array.from(translationCache.entries()).slice(-120)) {
        obj[k] = v;
      }
      sessionStorage.setItem('flateu_trans_cache', JSON.stringify(obj));
    } catch {}
  }

  function hashTextShort(s) {
    let h = 5381;
    for (let i = 0; i < s.length; i++) h = ((h << 5) + h) ^ s.charCodeAt(i);
    return (h >>> 0).toString(36);
  }

  async function fetchListingTranslation(text, targetLang) {
    const key = `v4:${targetLang}:${text.length}:${hashTextShort(text)}`;
    if (translationCache.has(key)) return translationCache.get(key);
    const res = await fetch(`${getApiBase()}/api/translate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text, target: targetLang })
    });
    if (!res.ok) throw new Error('translate_failed');
    const data = await res.json();
    if (data && data.ok === false) throw new Error('translate_provider_failed');
    const translated = (data && typeof data.translated === 'string' && data.translated.trim())
      ? data.translated.trim()
      : (data && typeof data.text === 'string' && data.text.trim() ? data.text.trim() : '');
    if (!translated) throw new Error('empty_translation');
    translationCache.set(key, translated);
    saveTranslationCache();
    return translated;
  }

  function getCityDisplayName(city) {
    return city ? ((city.names && city.names[state.lang]) || city.en) : 'Varsovia';
  }

  // ==================== FLAG & SYMBOL MENUS ====================
  function updateTopbarButtons() {
    const flagHtml = svgFlag(LANG_TO_CC[state.lang] || 'ES');
    const sym = CURR_SYMBOLS[state.curr] || '€';
    ['landLangBtn', 'appLangBtn', 'listLangBtn'].forEach((id) => { if ($(id)) $(id).innerHTML = flagHtml; });
    ['landCurrBtn', 'appCurrBtn', 'listCurrBtn'].forEach((id) => { if ($(id)) $(id).textContent = sym; });
  }

  function openMenu(menuId, anchorEl, htmlContent) {
    const menu = $(menuId);
    const wasOpen = !menu.classList.contains('hidden');
    closeFloatingMenus();
    if (wasOpen) return;
    menu.innerHTML = htmlContent;
    const rect = anchorEl.getBoundingClientRect();
    menu.style.top = `${rect.bottom + 8}px`;
    menu.style.right = `${Math.max(12, window.innerWidth - rect.right)}px`;
    menu.classList.remove('hidden');
  }

  function closeFloatingMenus() {
    $('langMenu').classList.add('hidden');
    $('currMenu').classList.add('hidden');
  }

  function showLangMenu(anchorEl) {
    openMenu('langMenu', anchorEl, Object.keys(LOCALES).map((code) => `
      <button type="button" class="drop-item ${state.lang === code ? 'active' : ''}" data-pick-lang="${code}">
        ${svgFlag(LANG_TO_CC[code])}
        <span>${LOCALES[code].langName}</span>
      </button>
    `).join(''));
  }

  function showCurrMenu(anchorEl) {
    openMenu('currMenu', anchorEl, Object.keys(CURR_SYMBOLS).map((c) => `
      <button type="button" class="drop-item ${state.curr === c ? 'active' : ''}" data-pick-curr="${c}">
        <span class="num" style="width:20px;font-weight:800;">${CURR_SYMBOLS[c]}</span>
        <span>${c}</span>
      </button>
    `).join(''));
  }

  // ==================== TRANSLATIONS & SETTINGS ====================
  function populateSettingsLangSelect() {
    $('setLangSelect').innerHTML = Object.keys(LOCALES).map((code) => (
      `<option value="${code}">${LOCALES[code].langName}</option>`
    )).join('');
  }

  function applyTranslations() {
    document.documentElement.lang = state.lang;
    document.body.classList.toggle('reduced-motion', state.reducedMotion);

    const keyMap = {
      skipLink: 'skipToMain', heroTitle: 'heroTitle', whereLbl: 'whereLabel',
      datesLbl: 'datesLabel', guestsLbl: 'guestsLabel', heroSearchTxt: 'searchBtn',
      popCitiesTitle: 'popularCities',
      popTypeTitle: 'propertyType', popPeopleTitle: 'peopleCount', splitPerPersonLbl: 'splitPerPerson',
      budgetSegLbl: 'budget', popBudgetTitle: 'budget', landMinPriceLbl: 'minPrice', landMaxPriceLbl: 'maxPrice',
      drawerMinLbl: 'minPrice', drawerMaxLbl: 'maxPrice', areaMinLbl: 'minPrice', areaMaxLbl: 'maxPrice',
      popRoomsTitle: 'roomsFilterLbl', drawerRoomsLbl: 'roomsFilterLbl', areaRangeLbl: 'areaRangeLbl',
      fDwTxt: 'dishwasherLbl', fWashTxt: 'washerLbl',
      filtersBtnTxt: 'filtersBtn', filtersHeading: 'filtersBtn', backToResultsTxt: 'backToResults',
      platformsLbl: 'platformsLbl', budgetFilterLbl: 'budget', f4rTxt: 'salonOr4',
      fNoCommTxt: 'noCommission', fNearMetroTxt: 'nearMetro', drawerResetFiltersBtn: 'resetFilters',
      optSortAsc: 'sortPriceAsc', optSortDesc: 'sortPriceDesc',
      optSortVal: 'sortBestValue', optSortArea: 'sortLargest', optSortMetro: 'sortNearestMetro',
      resultsCountLbl: 'resultsCount', liveScrapeTxt: 'liveRefresh',
      compareSelLbl: 'compare', openCompareBtn: 'compareSelected',
      setLangLbl: 'language', setCurrLbl: 'currency',
      exchangeInfoLbl: 'exchangeInfo', setPriceModeLbl: 'priceDisplay',
      setPerPersonBtn: 'perPerson', setEntireFlatBtn: 'entireFlat', setAreaUnitLbl: 'areaUnit',
      setMapThemeLbl: 'mapTheme', setMapDarkBtn: 'mapDark', setMapLightBtn: 'mapLight',
      setReducedMotionLbl: 'reducedMotion'
    };
    Object.entries(keyMap).forEach(([elId, key]) => { if ($(elId)) $(elId).textContent = t(key); });

    const viewMap = { vSplitBtn: 'viewSplit', vGridBtn: 'viewGrid', vMapBtn: 'viewMap' };
    Object.entries(viewMap).forEach(([elId, key]) => {
      const btn = $(elId);
      if (!btn) return;
      const lblTxt = t(key);
      const span = btn.querySelector('.seg-lbl');
      if (span) span.textContent = lblTxt;
      else btn.textContent = lblTxt;
      btn.setAttribute('aria-label', lblTxt);
      btn.setAttribute('title', lblTxt);
    });

    if ($('heroSearchBtn')) {
      const sTxt = t('searchBtn');
      $('heroSearchBtn').setAttribute('aria-label', sTxt);
      $('heroSearchBtn').setAttribute('title', sTxt);
    }

    const disclaimerText = tFallback(
      'comparatorDisclaimer',
      'FlatEU es únicamente un comparador de pisos. No gestiona reservas ni pagos y no se hace responsable de los anuncios de portales externos.'
    );
    ['landDisclaimer', 'appDisclaimer', 'listDisclaimer'].forEach((id) => {
      if ($(id)) $(id).textContent = disclaimerText;
    });

    if ($('partnerApisLbl')) $('partnerApisLbl').textContent = tFallback('partnerApisLbl', 'APIs oficiales (opcional)');
    if ($('idealistaNoteLbl')) $('idealistaNoteLbl').textContent = tFallback('idealistaBlockedNote', 'Idealista bloquea búsquedas automáticas (DataDome). Añade tu clave oficial gratuita de developers.idealista.com para activarlo aquí.');
    if ($('idealistaKeyLbl')) $('idealistaKeyLbl').textContent = tFallback('idealistaKeyLbl', 'Idealista API Key');
    if ($('idealistaSecretLbl')) $('idealistaSecretLbl').textContent = tFallback('idealistaSecretLbl', 'Idealista API Secret');
    if ($('savePartnerKeysBtn')) $('savePartnerKeysBtn').textContent = tFallback('saveKeysBtn', 'Guardar claves');
    if ($('guestsRoomsLbl')) $('guestsRoomsLbl').textContent = tFallback('minRoomsLbl', 'Habitaciones mínimas');
    if ($('guestsQuickFiltersLbl')) $('guestsQuickFiltersLbl').textContent = tFallback('quickFiltersLbl', 'Filtros rápidos');
    if ($('gNoCommTxt')) $('gNoCommTxt').textContent = t('noCommission');
    if ($('gDwTxt')) $('gDwTxt').textContent = t('dishwasherLbl');
    if ($('gWashTxt')) $('gWashTxt').textContent = t('washerLbl');
    if ($('popCitiesTitle')) $('popCitiesTitle').textContent = tFallback('citySearchHint', 'Busca cualquier ciudad de Europa en tiempo real');

    $('citySearchInput').placeholder = t('wherePlaceholder');
    $('streetFilterInput').placeholder = t('filterStreetPlaceholder');
    $('setLangSelect').value = state.lang;
    $('setCurrSelect').value = state.curr;
    $('splitToggleCheck').checked = state.perPerson;
    $('setReducedMotionCheck').checked = state.reducedMotion;
    $('setPerPersonBtn').classList.toggle('active', state.perPerson);
    $('setEntireFlatBtn').classList.toggle('active', !state.perPerson);
    $('setM2Btn').classList.toggle('active', state.areaUnit === 'm2');
    $('setFt2Btn').classList.toggle('active', state.areaUnit === 'ft2');
    if ($('setMapAutoBtn')) $('setMapAutoBtn').classList.toggle('active', state.mapTheme === 'auto');
    $('setMapDarkBtn').classList.toggle('active', state.mapTheme === 'dark');
    $('setMapLightBtn').classList.toggle('active', state.mapTheme === 'light');

    applyTheme();
    updateTopbarButtons();
    updateSearchSummaries();
    renderCityPopover();
    renderDatePopover();
    renderGuestsPopover();
    renderBudgetPopover();
    renderPlatformFilterGroup();
    syncBudgetInputs();
    syncFlatEUComboboxes();
    if (!$('appView').classList.contains('hidden')) renderExplorer();
    if (!$('listingView').classList.contains('hidden') && state.activeListingId) renderListingPage();
  }

  function eurToCurr(eurVal) {
    if (!eurVal || eurVal >= 9000) return eurVal;
    const pln = eurVal / RATES_FROM_PLN.EUR;
    return Math.round(pln * (RATES_FROM_PLN[state.curr] || RATES_FROM_PLN.EUR));
  }

  function currToEur(currVal) {
    if (!currVal || currVal <= 0) return 0;
    const pln = currVal / (RATES_FROM_PLN[state.curr] || RATES_FROM_PLN.EUR);
    return pln * RATES_FROM_PLN.EUR;
  }

  function syncBudgetInputs() {
    const minDisp = state.minEur > 0 ? eurToCurr(state.minEur) : 0;
    const maxDisp = state.maxEur < 9000 ? eurToCurr(state.maxEur) : '';
    ['landMinPrice', 'barMinPrice', 'drawerMinPrice'].forEach((id) => {
      if ($(id) && document.activeElement !== $(id)) $(id).value = String(minDisp);
    });
    ['landMaxPrice', 'barMaxPrice', 'drawerMaxPrice'].forEach((id) => {
      if ($(id) && document.activeElement !== $(id)) $(id).value = maxDisp === '' ? '' : String(maxDisp);
    });
    if ($('barPriceUnit')) $('barPriceUnit').textContent = CURR_SYMBOLS[state.curr] || '€';
    if ($('minAreaInput') && document.activeElement !== $('minAreaInput')) $('minAreaInput').value = String(state.minArea || 0);
    if ($('maxAreaInput') && document.activeElement !== $('maxAreaInput')) $('maxAreaInput').value = state.maxArea ? String(state.maxArea) : '';
  }

  const histogramCache = new Map();
  let activeExplorerInlinePop = null;

  function computeLocalHistogramData(cityId, currCode) {
    const rate = RATES_FROM_PLN[currCode] || RATES_FROM_PLN.EUR;
    const effMinRooms = getEffectiveMinRooms();
    const div = state.perPerson ? Math.max(1, state.people) : 1;
    const vals = [];
    FLATS.forEach((a) => {
      if ((a.city_id || 'warsaw') !== cityId) return;
      if (state.propertyType === 'entire' && ['privateRoom', 'studio', 'residence'].includes(a.property_type)) return;
      if (state.propertyType === 'privateRoom' && a.property_type && a.property_type !== 'privateRoom') return;
      if (state.propertyType === 'studio' && a.property_type && a.property_type !== 'studio') return;
      if (state.propertyType === 'entire' && effMinRooms > 1) {
        if (state.bedroomsOnly) {
          if (Number(a.bedrooms || 0) < effMinRooms || !a.bedrooms_verified) return;
        } else {
          if (Number(a.rooms) < effMinRooms) return;
        }
      }
      const v = Math.round((effectiveMonthlyPln(a) / div) * rate);
      if (v > 0) vals.push(v);
    });
    if (!vals.length) return { total_count: 0, min_val: 0, max_val: 1000, buckets: [], prices_sample: [] };
    vals.sort((a, b) => a - b);
    const p98 = vals[Math.min(vals.length - 1, Math.floor(vals.length * 0.98))];
    const lo = Math.max(0, Math.floor(vals[0] / 25) * 25);
    const hi = Math.max(lo + 100, Math.ceil(p98 / 25) * 25);
    const numB = 28;
    const step = Math.max(1, (hi - lo) / numB);
    const buckets = Array.from({ length: numB }, (_, i) => {
      const bLo = lo + i * step;
      const bHi = lo + (i + 1) * step;
      const count = vals.filter((v) => v >= bLo && (v < bHi || i === numB - 1)).length;
      return { lo: Math.round(bLo), hi: Math.round(bHi), count };
    });
    return { total_count: vals.length, min_val: lo, max_val: hi, buckets, prices_sample: vals };
  }

  function fetchCityPriceHistogram(cb) {
    const cityId = state.cityId || 'warsaw';
    const effRm = getEffectiveMinRooms();
    const key = `${cityId}:${state.propertyType}:${state.people}:${state.perPerson ? 1 : 0}:${effRm}:${state.bedroomsOnly ? 1 : 0}:${state.curr}`;
    const local = computeLocalHistogramData(cityId, state.curr);
    if (local.total_count >= 12) cb(local);
    if (histogramCache.has(key)) {
      cb(histogramCache.get(key));
      return;
    }
    if (!hasLiveBackend()) {
      cb(local);
      return;
    }
    const qs = new URLSearchParams({
      city: cityId,
      property_type: state.propertyType,
      people: String(state.people),
      per_person: state.perPerson ? '1' : '0',
      min_rooms: String(effRm),
      bedrooms_only: state.bedroomsOnly ? '1' : '0',
      curr: state.curr
    });
    fetch(`${getApiBase()}/api/price_histogram?${qs.toString()}`)
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (!data || !Array.isArray(data.buckets)) return;
        histogramCache.set(key, data);
        cb(data);
      })
      .catch(() => cb(local));
  }

  function mountHistogramBudgetWidget(mountId) {
    const mount = $(mountId);
    if (!mount) return;
    const renderWithData = (data) => {
      if (!$(mountId)) return;
      const buckets = (data && data.buckets) || [];
      const minBound = Number(data && data.min_val) || 0;
      const maxBound = Math.max(minBound + 100, Number(data && data.max_val) || 1000);
      const sample = (data && Array.isArray(data.prices_sample)) ? data.prices_sample : [];
      const sym = CURR_SYMBOLS[state.curr] || '€';
      const city = CITIES.find((c) => c.id === state.cityId) || CITIES[0];
      const cityName = getCityDisplayName(city);
      const curMin = Math.max(minBound, Math.min(maxBound, eurToCurr(state.minEur || 0)));
      const curMax = state.maxEur >= 9000 ? maxBound : Math.max(curMin, Math.min(maxBound, eurToCurr(state.maxEur)));

      if (!buckets.length) {
        mount.innerHTML = '';
        return;
      }
      const maxCnt = Math.max(1, ...buckets.map((b) => b.count || 0));
      const countInRange = (loV, hiV) => {
        if (!sample.length) return Number(data.total_count || 0);
        const hiEff = hiV >= maxBound ? Infinity : hiV;
        return sample.filter((v) => v >= loV && v <= hiEff).length;
      };
      const pct = (v) => Math.max(0, Math.min(100, ((v - minBound) / Math.max(1, maxBound - minBound)) * 100));

      mount.innerHTML = `
        <div class="hist-slider-box">
          <div class="hist-head-row">
            <span class="hist-count-badge num" data-hist-count>~${countInRange(curMin, curMax)} pisos en ${escapeHtml(cityName)}</span>
            <span class="hist-tooltip num" data-hist-tip></span>
          </div>
          <div class="hist-bars">
            ${buckets.map((b) => {
              const hPct = b.count > 0 ? Math.max(10, Math.round((b.count / maxCnt) * 100)) : 4;
              const inR = b.hi >= curMin && b.lo <= curMax;
              return `<span class="hist-bar ${inR ? 'in-range' : ''}" data-lo="${b.lo}" data-hi="${b.hi}" data-cnt="${b.count}" style="height:${hPct}%;"></span>`;
            }).join('')}
          </div>
          <div class="hist-range-wrap">
            <span class="hist-track-bg"></span>
            <span class="hist-track-fill" data-hist-fill style="left:${pct(curMin)}%;width:${Math.max(0, pct(curMax) - pct(curMin))}%;"></span>
            <input type="range" class="hist-range-input" data-hist-min min="${minBound}" max="${maxBound}" step="10" value="${curMin}" aria-label="Precio mínimo">
            <input type="range" class="hist-range-input" data-hist-max min="${minBound}" max="${maxBound}" step="10" value="${curMax}" aria-label="Precio máximo">
          </div>
        </div>
      `;

      const minEl = mount.querySelector('[data-hist-min]');
      const maxEl = mount.querySelector('[data-hist-max]');
      const fillEl = mount.querySelector('[data-hist-fill]');
      const countEl = mount.querySelector('[data-hist-count]');
      const tipEl = mount.querySelector('[data-hist-tip]');
      const barEls = Array.from(mount.querySelectorAll('.hist-bar'));

      const paintRange = (loV, hiV) => {
        if (fillEl) {
          fillEl.style.left = `${pct(loV)}%`;
          fillEl.style.width = `${Math.max(0, pct(hiV) - pct(loV))}%`;
        }
        barEls.forEach((b) => {
          const bLo = Number(b.getAttribute('data-lo'));
          const bHi = Number(b.getAttribute('data-hi'));
          b.classList.toggle('in-range', bHi >= loV && bLo <= hiV);
        });
        if (countEl) {
          const n = countInRange(loV, hiV);
          const cap = hiV >= maxBound ? '+' : '';
          countEl.textContent = `~${n} pisos${cap ? ' (' + cityName + ')' : ' en ' + cityName}`;
        }
      };

      const commitRange = (loV, hiV) => {
        state.minEur = loV <= minBound ? 0 : currToEur(loV);
        state.maxEur = hiV >= maxBound ? 9999 : currToEur(hiV);
        syncBudgetInputs();
        updateSearchSummaries();
        if (!$('appView').classList.contains('hidden')) renderExplorer();
      };

      if (minEl && maxEl) {
        minEl.addEventListener('input', () => {
          let lo = Number(minEl.value);
          const hi = Number(maxEl.value);
          if (lo > hi - 20) { lo = Math.max(minBound, hi - 20); minEl.value = String(lo); }
          paintRange(lo, hi);
          commitRange(lo, hi);
        });
        maxEl.addEventListener('input', () => {
          const lo = Number(minEl.value);
          let hi = Number(maxEl.value);
          if (hi < lo + 20) { hi = Math.min(maxBound, lo + 20); maxEl.value = String(hi); }
          paintRange(lo, hi);
          commitRange(lo, hi);
        });
      }
      barEls.forEach((b) => {
        b.addEventListener('mouseenter', () => {
          if (tipEl) tipEl.textContent = `${b.getAttribute('data-lo')}–${b.getAttribute('data-hi')} ${sym} · ${b.getAttribute('data-cnt')} pisos`;
        });
        b.addEventListener('mouseleave', () => { if (tipEl) tipEl.textContent = ''; });
      });
    };

    fetchCityPriceHistogram(renderWithData);
  }

  function renderBudgetPopover() {
    const presetsEur = [350, 450, 600, 9999];
    $('landBudgetPresets').innerHTML = presetsEur.map((val) => {
      const active = (val >= 9000 && state.maxEur >= 9000) || (Math.abs(state.maxEur - val) < 5);
      const label = val >= 9000 ? t('budgetNoLimit') : `≤ ${eurToCurr(val)} ${CURR_SYMBOLS[state.curr] || '€'}`;
      return `<button type="button" class="pill-btn ${active ? 'active' : ''}" data-budget-preset="${val}">${label}</button>`;
    }).join('');
    renderRoomsGroupHTML('landRoomsGroup');
    if ($('landBedroomsOnlyCheck')) $('landBedroomsOnlyCheck').checked = Boolean(state.bedroomsOnly);
    if ($('drawerBedroomsOnlyCheck')) $('drawerBedroomsOnlyCheck').checked = Boolean(state.bedroomsOnly);
    mountHistogramBudgetWidget('landBudgetHistMount');
  }

  function renderRoomsGroupHTML(targetId) {
    const el = $(targetId);
    if (!el) return;
    const isAutoPeople = state.propertyType === 'entire' && state.people >= 2;
    const autoLabel = isAutoPeople ? `Auto (${state.people}+)` : t('anyOpt');
    const autoHint = isAutoPeople ? ` title="${escapeHtml(tFallback('autoRoomsHint', 'Mín. automático según personas'))}"` : '';
    const opts = [
      { v: 0, l: autoLabel, extra: autoHint },
      { v: 1, l: '1+', extra: '' },
      { v: 2, l: '2+', extra: '' },
      { v: 3, l: '3+', extra: '' },
      { v: 4, l: '4+', extra: '' },
      { v: 5, l: '5+', extra: '' }
    ];
    el.innerHTML = opts.map((o) => `<button type="button" class="pill-btn ${state.minRooms === o.v ? 'active' : ''}" data-rooms-min="${o.v}"${o.extra}>${o.l}</button>`).join('');
  }

  function updateSearchSummaries() {
    const city = CITIES.find((c) => c.id === state.cityId) || CITIES[0];
    if (document.activeElement !== $('citySearchInput')) {
      $('citySearchInput').value = city ? `${getCityDisplayName(city)} (${city.native})` : 'Varsovia';
    }
    const flexLabel = state.flexibility === 'exact' ? t('flexExact') : t('flex' + state.flexibility);
    const flexCompact = state.flexibility === 'exact'
      ? (state.lang === 'en' ? 'Exact' : 'Exactas')
      : (state.flexibility === '30' ? '±1m' : `±${state.flexibility}d`);
    const rangeTxt = `${fmtShortDate(state.checkIn)} – ${fmtShortDate(state.checkOut)}`;
    $('dateSummaryText').textContent = rangeTxt;
    $('dateFlexBadge').textContent = flexCompact;
    const typeKey = 'type' + state.propertyType.charAt(0).toUpperCase() + state.propertyType.slice(1);
    $('guestsSummaryText').textContent = `${t(typeKey)} · ${state.people}`;

    const sym = CURR_SYMBOLS[state.curr] || '€';
    const minC = eurToCurr(state.minEur);
    const maxC = state.maxEur >= 9000 ? '∞' : eurToCurr(state.maxEur);
    const bTxt = (state.minEur <= 0 && state.maxEur >= 9000) ? t('budgetNoLimit') : `${minC} – ${maxC} ${sym}`;
    $('budgetSummaryText').textContent = bTxt;

    $('cspCityBtn').innerHTML = `${svgFlag(city ? city.cc : 'PL')}<span>${getCityDisplayName(city)}</span>`;
    $('cspDatesBtn').textContent = `${rangeTxt} · ${flexLabel}`;
    $('cspGuestsBtn').textContent = `${t(typeKey)} · ${state.people}p`;
    $('cspBudgetBtn').textContent = bTxt;

    if ($('mobileSearchTrigger')) {
      $('mobileSearchTrigger').innerHTML = `${svgFlag(city ? city.cc : 'PL')}<span class="mst-city">${escapeHtml(getCityDisplayName(city))}</span><span class="mst-meta num">${escapeHtml(rangeTxt)}</span>`;
    }
  }

  // ==================== POPOVERS ====================
  function setOpenPopover(name) {
    state.openPopover = state.openPopover === name ? null : name;
    ['city', 'date', 'guests', 'budget'].forEach((k) => {
      const pop = $(k + 'Popover');
      const seg = $(k + 'Seg');
      const isOpen = state.openPopover === k;
      if (pop) pop.classList.toggle('hidden', !isOpen);
      if (seg) { seg.classList.toggle('open', isOpen); seg.setAttribute('aria-expanded', String(isOpen)); }
    });
  }

  const COUNTRY_SEARCH_TERMS = {
    PL: ['polonia', 'poland', 'polska'],
    ES: ['espana', 'spain'],
    IT: ['italia', 'italy'],
    DE: ['alemania', 'germany', 'deutschland'],
    FR: ['francia', 'france'],
    PT: ['portugal'],
    CZ: ['chequia', 'republica checa', 'czech', 'czechia'],
    NL: ['paises bajos', 'holanda', 'netherlands', 'holland'],
    BE: ['belgica', 'belgium'],
    AT: ['austria', 'osterreich'],
    HU: ['hungria', 'hungary'],
    IE: ['irlanda', 'ireland'],
    SE: ['suecia', 'sweden'],
    DK: ['dinamarca', 'denmark'],
    GR: ['grecia', 'greece', 'hellas', 'ellada'],
    CH: ['suiza', 'switzerland'],
    SI: ['eslovenia', 'slovenia'],
    EE: ['estonia'],
    LT: ['lituania', 'lithuania'],
    LV: ['letonia', 'latvia'],
    GB: ['reino unido', 'uk', 'inglaterra', 'escocia', 'united kingdom'],
    NO: ['noruega', 'norway'],
    FI: ['finlandia', 'finland'],
    SK: ['eslovaquia', 'slovakia'],
    RO: ['rumania', 'romania'],
    BG: ['bulgaria'],
    HR: ['croacia', 'croatia', 'hrvatska'],
    LU: ['luxemburgo', 'luxembourg'],
    MT: ['malta'],
    CY: ['chipre', 'cyprus'],
    IS: ['islandia', 'iceland'],
    RS: ['serbia'],
    TR: ['turquia', 'turkey', 'turkiye'],
    MK: ['macedonia', 'north macedonia'],
    AL: ['albania'],
    BA: ['bosnia', 'bosnia herzegovina'],
    ME: ['montenegro'],
    UA: ['ucrania', 'ukraine']
  };

  function cityMatchesQuery(city, qNorm) {
    if (!qNorm) return true;
    const countryTerms = COUNTRY_SEARCH_TERMS[city.cc] || [];
    const pool = [city.en, city.native, city.cc, ...countryTerms, ...Object.values(city.names || {}), ...(city.aliases || [])];
    return pool.some((term) => normText(term).includes(qNorm));
  }

  function renderCityPopover() {
    const rawQ = String(state.cityQuery || '').trim();
    const qNorm = normText(rawQ);
    let matched;
    if (!qNorm) {
      const defaults = ['warsaw', 'madrid', 'barcelona', 'burgos', 'milan', 'lisbon', 'berlin', 'paris', 'prague'];
      const orderedIds = Array.from(new Set([...(state.recentCities || []), ...defaults]));
      matched = orderedIds.map((id) => CITIES.find((c) => c.id === id)).filter(Boolean).slice(0, 9);
      if (matched.length < 9) matched = CITIES.slice(0, 9);
      liveCityResults = [];
      lastCityGeoQuery = '';
    } else {
      matched = CITIES.filter((c) => cityMatchesQuery(c, qNorm)).slice(0, 12);
    }

    const existingIds = new Set(matched.map((c) => c.id));
    const knownNameCc = new Set();
    CITIES.forEach((c) => {
      const cc = String(c.cc || '').toUpperCase();
      [c.en, c.native, ...Object.values(c.names || {}), ...(c.aliases || [])].forEach((nm) => {
        const nk = normText(nm);
        if (nk) knownNameCc.add(`${nk}|${cc}`);
      });
    });
    const isNearKnownCity = (lat, lng, list) => list.some((c) => isFinite(c.lat) && isFinite(c.lng) && distanceMeters(lat, lng, c.lat, c.lng) < 25000);
    const extras = qNorm && liveCityResults.length
      ? liveCityResults.filter((c) => {
          if (existingIds.has(c.id)) return false;
          if (knownNameCc.has(`${normText(c.en)}|${String(c.cc || '').toUpperCase()}`)) return false;
          if (isNearKnownCity(c.lat, c.lng, matched)) return false;
          return true;
        })
      : [];

    const combined = matched.concat(extras);
    $('cityResultsList').innerHTML = combined.length ? combined.map((c) => `
      <button type="button" class="city-row ${c.id === state.cityId ? 'selected' : ''}" data-city-id="${escapeHtml(c.id)}" ${c._liveGeo ? 'data-live-geo="1"' : ''} title="${escapeHtml(c.native || c.en)}">
        <span class="city-row-left">
          ${svgFlag(c.cc)}
          <span class="city-primary">${escapeHtml(getCityDisplayName(c))}</span>
        </span>
        <span class="city-cc-tag">${escapeHtml(c.cc)}</span>
      </button>
    `).join('') : `<div style="padding:10px;color:var(--text-muted);font-size:0.82rem;grid-column:1/-1;">${t('noResults')}</div>`;

    // Only call Photon fallback if curated registry has NO exact match and fewer than 3 hits
    const hasExactCurated = matched.some((c) => [c.en, c.native, ...Object.values(c.names || {})].some((nm) => normText(nm) === qNorm));
    if (qNorm.length >= 3 && !hasExactCurated && matched.length < 3 && lastCityGeoQuery !== qNorm) {
      clearTimeout(cityGeoTimer);
      cityGeoTimer = setTimeout(() => {
        if (cityGeoAbort) { try { cityGeoAbort.abort(); } catch {} }
        cityGeoAbort = new AbortController();
        lastCityGeoQuery = qNorm;
        const lang = ['de', 'en', 'fr'].includes(state.lang) ? state.lang : 'en';
        const url = `https://photon.komoot.io/api/?q=${encodeURIComponent(rawQ)}&bbox=-25,34,45,72&limit=6&lang=${lang}`;
        fetch(url, { signal: cityGeoAbort.signal })
          .then((r) => r.ok ? r.json() : null)
          .then((data) => {
            if (normText(state.cityQuery) !== qNorm || !data || !Array.isArray(data.features)) return;
            const seen = new Set(CITIES.map((x) => x.id));
            const out = [];
            data.features.forEach((f) => {
              const p = f.properties || {};
              const coords = (f.geometry && f.geometry.coordinates) || [];
              if (coords.length < 2) return;
              const type = String(p.osm_value || p.type || '').toLowerCase();
              if (!['city', 'town', 'village', 'municipality', 'borough', 'administrative'].includes(type)) return;
              const name = String(p.name || '').trim();
              const cc = String(p.countrycode || 'EU').toUpperCase();
              if (!name || cc.length !== 2) return;
              const nKey = `${normText(name)}|${cc}`;
              if (knownNameCc.has(nKey)) return;
              const lat = Math.round(coords[1] * 10000) / 10000;
              const lng = Math.round(coords[0] * 10000) / 10000;
              if (isNearKnownCity(lat, lng, CITIES) || isNearKnownCity(lat, lng, out)) return;
              const slug = `${name}-${cc}`.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
              if (seen.has(slug)) return;
              seen.add(slug);
              out.push({
                id: slug, cc, lat, lng,
                active: true, flatCount: 0, avgPriceEur: 340, portals: CORE_EU_PLATFORMS,
                en: name, native: name,
                names: { es: name, en: name, pl: name, fr: name, de: name, it: name, pt: name, nl: name },
                aliases: [p.state || '', p.country || ''].filter(Boolean),
                _liveGeo: true
              });
            });
            liveCityResults = out;
            if (out.length) renderCityPopover();
          })
          .catch(() => {});
      }, 280);
    }
  }

  function renderPopularCities() {
    // Quick city pills removed in favor of ultra-minimalist landing hero
  }

  function sameDay(a, b) {
    return a && b && a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate();
  }

  function renderDatePopover() {
    const presets = [
      { id: 'sem', label: t('presetSemester') },
      { id: 'year', label: t('presetYear') },
      { id: '3m', label: t('preset3m') },
      { id: '6m', label: t('preset6m') }
    ];
    $('calPresets').innerHTML = presets.map((p) => `<button type="button" class="pill-btn" data-cal-preset="${p.id}">${p.label}</button>`).join('');

    const { days, months } = stayMonthsAndDays();
    $('calSelectionRangeLabel').textContent = `${fmtShortDate(state.checkIn)} → ${fmtShortDate(state.checkOut)} · ${months.toFixed(1)} ${t('months')} (${days} ${t('days')})`;

    const m1 = new Date(state.calMonth.getFullYear(), state.calMonth.getMonth(), 1);
    const m2 = new Date(state.calMonth.getFullYear(), state.calMonth.getMonth() + 1, 1);

    const dayHeaders = Array.from({ length: 7 }, (_, i) => {
      const ref = new Date(2024, 0, 1 + i);
      try { return `<span>${new Intl.DateTimeFormat(state.lang, { weekday: 'narrow' }).format(ref)}</span>`; }
      catch { return `<span>${['L','M','X','J','V','S','D'][i]}</span>`; }
    }).join('');

    const renderMonth = (baseDate) => {
      const y = baseDate.getFullYear(), m = baseDate.getMonth();
      let title = `${y}-${m + 1}`;
      try { title = new Intl.DateTimeFormat(state.lang, { month: 'long', year: 'numeric' }).format(baseDate); } catch {}
      const firstDow = (new Date(y, m, 1).getDay() + 6) % 7;
      const daysInMonth = new Date(y, m + 1, 0).getDate();
      let cells = '';
      for (let i = 0; i < firstDow; i++) cells += `<button type="button" class="cal-day" disabled aria-hidden="true"></button>`;
      for (let d = 1; d <= daysInMonth; d++) {
        const dt = new Date(y, m, d);
        const isEdge = sameDay(dt, state.checkIn) || sameDay(dt, state.checkOut);
        const inRange = dt > state.checkIn && dt < state.checkOut;
        cells += `<button type="button" class="cal-day ${isEdge ? 'edge' : (inRange ? 'in-range' : '')}" data-cal-date="${y}-${m}-${d}">${d}</button>`;
      }
      return `<div class="cal-month-box"><div class="cal-month-hdr">${title}</div><div class="cal-weekdays">${dayHeaders}</div><div class="cal-days">${cells}</div></div>`;
    };

    $('calMonthsContainer').innerHTML = renderMonth(m1) + renderMonth(m2);

    const flexOpts = [
      { id: 'exact', label: t('flexExact') },
      { id: '3', label: t('flex3') },
      { id: '7', label: t('flex7') },
      { id: '15', label: t('flex15') },
      { id: '30', label: t('flex30') }
    ];
    $('calFlexRow').innerHTML = `<span style="font-size:0.72rem;color:var(--text-muted);font-weight:700;margin-right:4px;">${t('flexibility')}:</span>` +
      flexOpts.map((f) => `<button type="button" class="pill-btn ${state.flexibility === f.id ? 'active' : ''}" data-flex-id="${f.id}">${f.label}</button>`).join('');
  }

  function renderGuestsPopover() {
    const types = [
      { id: 'entire', label: t('typeEntire'), ico: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M3 10l9-7 9 7v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></svg>' },
      { id: 'privateRoom', label: t('typePrivateRoom'), ico: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M2 17v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5"/><path d="M2 17h20"/><path d="M6 10V7a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v3"/></svg>' },
      { id: 'studio', label: t('typeStudio'), ico: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="3" width="18" height="18" rx="3"/><path d="M3 12h18"/></svg>' },
      { id: 'residence', label: t('typeResidence'), ico: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="4" y="2" width="16" height="20" rx="2"/><path d="M9 22v-4h6v4"/></svg>' }
    ];
    $('propertyTypeGrid').innerHTML = types.map((tp) => `
      <button type="button" class="type-card ${state.propertyType === tp.id ? 'active' : ''}" data-prop-type="${tp.id}">
        <span aria-hidden="true" style="display:grid;place-items:center;">${tp.ico}</span>
        <span>${tp.label}</span>
      </button>
    `).join('');
    setDigitText($('peopleStepperVal'), state.people);
    $('splitToggleCheck').checked = state.perPerson;
    renderRoomsGroupHTML('guestsRoomsGroup');
    if ($('gNoCommBtn')) $('gNoCommBtn').classList.toggle('active', state.filterNoComm);
    if ($('gDwBtn')) $('gDwBtn').classList.toggle('active', state.filterDishwasher);
    if ($('gWashBtn')) $('gWashBtn').classList.toggle('active', state.filterWasher);
    if ($('gFurnishedBtn')) $('gFurnishedBtn').classList.toggle('active', state.filterFurnished);
  }

  function renderPlatformFilterGroup() {
    const cityFlats = FLATS.filter((a) => (a.city_id || 'warsaw') === state.cityId);
    const activePlats = getActivePlatforms(cityFlats);
    $('platformFilterGroup').innerHTML = activePlats.map((p) => {
      const count = cityFlats.filter((a) => a.platform_key === p).length;
      const active = state.filterPlatforms.has(p);
      return `<button type="button" class="plat-logo-chip ${active ? 'active' : ''}" data-plat-toggle="${escapeHtml(p)}" title="${escapeHtml(p)}">${getPortalMonochromeLogoHTML(p, true)}<span class="num" style="opacity:0.75;">${count}</span></button>`;
    }).join('');
  }

  // ==================== IMAGE PRELOADER (SMOOTH ZERO-POP-IN REVEAL) ====================
  function preloadImageUrls(urls, timeoutMs = 2200) {
    const clean = [];
    const seen = new Set();
    for (const raw of (urls || [])) {
      const u = String(raw || '').trim();
      if (!/^https?:\/\//i.test(u) || seen.has(u)) continue;
      seen.add(u);
      clean.push(u);
      if (clean.length >= 14) break;
    }
    if (!clean.length) return Promise.resolve();
    const tasks = clean.map((u) => new Promise((resolve) => {
      const img = new Image();
      let settled = false;
      const done = () => {
        if (settled) return;
        settled = true;
        resolve();
      };
      img.decoding = 'async';
      try { img.fetchPriority = 'high'; } catch {}
      img.onload = () => {
        if (typeof img.decode === 'function') {
          img.decode().catch(() => {}).finally(done);
        } else {
          done();
        }
      };
      img.onerror = done;
      img.src = u;
      if (img.complete) {
        if (typeof img.decode === 'function') {
          img.decode().catch(() => {}).finally(done);
        } else {
          done();
        }
      }
    }));
    return Promise.race([
      Promise.all(tasks),
      new Promise((resolve) => setTimeout(resolve, timeoutMs))
    ]);
  }

  function waitForVisibleCardImages(container, limit = 12, timeoutMs = 600) {
    if (!container) return Promise.resolve();
    const imgs = Array.from(container.querySelectorAll('.apt-card img')).slice(0, limit);
    if (!imgs.length) return Promise.resolve();
    const tasks = imgs.map((img) => new Promise((resolve) => {
      let settled = false;
      const done = () => {
        if (settled) return;
        settled = true;
        resolve();
      };
      const settleDecoded = () => {
        if (typeof img.decode === 'function') {
          img.decode().catch(() => {}).finally(done);
        } else {
          done();
        }
      };
      if (img.complete) {
        settleDecoded();
        return;
      }
      img.addEventListener('load', settleDecoded, { once: true });
      img.addEventListener('error', done, { once: true });
    }));
    return Promise.race([
      Promise.all(tasks),
      new Promise((resolve) => setTimeout(resolve, timeoutMs))
    ]);
  }

  // ==================== APARTMENT CARD RENDERER ====================
  function renderAptCardHTML(apt, isAboveFold = false) {
    const idx = state.cardPhotoIdx[apt.id] || 0;
    const gal = apt.gallery && apt.gallery.length ? apt.gallery : [apt.cover];
    const photoUrl = gal[idx] || apt.cover;
    const isFav = state.favs.has(apt.id);
    const isSeen = state.seenUrls && state.seenUrls.has(flatUrlKey(apt));
    const dropPln = Number(apt.price_drop_pln || 0);
    const dotCount = Math.min(gal.length, 6);
    const activeDot = idx % dotCount;
    const dots = Array.from({ length: dotCount }, (_, i) => `<span class="car-dot ${i === activeDot ? 'active' : ''}"></span>`).join('');
    const effPln = effectiveMonthlyPln(apt);
    const stayPln = estTotalStayPln(apt);
    const title = apt.display_title || apt.name;

    return `
      <article class="apt-card${isSeen ? ' seen' : ''}" id="card-${apt.id}" data-apt-id="${apt.id}">
        <div class="card-carousel">
          <img src="${photoUrl}" alt="${title}" width="400" height="205" ${isAboveFold ? 'loading="eager" fetchpriority="high"' : 'loading="lazy"'} data-open-apt="${apt.id}">
          <div class="card-top-badges">
            <span class="card-portal-logo corner-on-dark" data-corner-logo-img="${escapeHtml(photoUrl)}" title="${escapeHtml(apt.platform_key || '')}">${getPortalMonochromeLogoHTML(apt.platform_key, true)}</span>
            <button type="button" class="heart-btn corner-on-dark" data-corner-heart-img="${escapeHtml(photoUrl)}" aria-label="${t('favorite')}" aria-pressed="${isFav}" data-fav-apt="${apt.id}">
              ${svgHeart(isFav)}
            </button>
          </div>
          ${gal.length > 1 ? `
            <button type="button" class="car-arrow car-prev" aria-label="${t('previousPhoto')}" data-car-step="-1" data-apt="${apt.id}">‹</button>
            <button type="button" class="car-arrow car-next" aria-label="${t('nextPhoto')}" data-car-step="1" data-apt="${apt.id}">›</button>
            <div class="car-dots" aria-hidden="true">${dots}</div>
          ` : ''}
        </div>

        <div class="card-body">
          <div class="card-line-1">
            <div>
              <span class="price-main num">${fmtMoneyFromPln(effPln)}</span>${dropPln >= 25 ? `<span class="price-drop-inline num">↓ -${fmtMoneyFromPln(dropPln)}</span>` : ''}
              <span class="price-unit">${state.perPerson ? t('perPerson') : t('entireFlat')} · incl. tasas</span>
            </div>
            <span class="price-alt num">
              ${state.perPerson ? `${fmtMoneyFromPln(effPln, false)} total` : `${fmtMoneyFromPln(effPln, true)} /p`}
            </span>
          </div>

          <button type="button" class="card-title-btn" data-open-apt="${apt.id}">${title}</button>
          <div class="card-line-2">${apt.district || ''}${(state.selectedCampus && apt._commute && apt._commute.campusId === state.selectedCampus.id) ? `<span class="card-commute-tag">${apt.district ? ' · ' : ''}🎓 ${apt._commute.minutes} min a ${escapeHtml(state.selectedCampus.short || state.selectedCampus.name)}${apt._commute.lineRef ? ` (${escapeHtml(apt._commute.lineRef)})` : ''}</span>` : ''}${apt.metro_station && apt.metro_walk_min ? ` · Metro ${apt.metro_station} (${apt.metro_walk_min} min)` : ''}</div>

          <div class="card-line-3 num">
            <span>${fmtArea(apt.area_m2)} · ${escapeHtml(apt.room_layout_label || `${apt.rooms} ${t('rooms')}`)} · ${fmtMoneyPerM2(effPln, apt.area_m2)}</span>
            <span class="card-stay-total">${fmtMoneyFromPln(stayPln)}</span>
          </div>
        </div>
      </article>
    `;
  }

  // ==================== FILTERING, PRORATED SORTING & LIVE SCRAPER ====================
  function enrichFlatsWithNearestTransit() {
    const stations = [];
    ['metro', 'rail', 'tram'].forEach((m) => {
      const d = transitDataByMode[m];
      if (d && Array.isArray(d.stops)) {
        d.stops.forEach((st) => {
          if (st && isFinite(st.lat) && isFinite(st.lng)) {
            stations.push({ name: st.name || '', lat: Number(st.lat), lng: Number(st.lng), mode: m });
          }
        });
      }
    });
    if (!stations.length) return false;
    let updated = false;
    FLATS.forEach((a) => {
      if ((a.city_id || 'warsaw') !== state.cityId) return;
      if (a.metro_walk_min && a.metro_walk_min > 0) return;
      if (!isFinite(a.lat) || !isFinite(a.lng)) return;
      let bestDist = Infinity;
      let bestSt = null;
      for (let i = 0; i < stations.length; i++) {
        const s = stations[i];
        const d = distanceMeters(a.lat, a.lng, s.lat, s.lng);
        if (d < bestDist) { bestDist = d; bestSt = s; }
      }
      if (bestSt && bestDist < 12000) {
        a.metro_station = bestSt.name;
        a.metro_walk_min = Math.max(1, Math.round(bestDist / 75));
        updated = true;
      }
    });
    return updated;
  }

  function scheduleBackgroundSearchIfWidened() {
    if (!hasLiveBackend() || state.isScraping) return;
    if ($('appView').classList.contains('hidden')) return;
    const city = CITIES.find((c) => c.id === state.cityId);
    if (!city) return;
    const mult = state.perPerson ? state.people : 1;
    const targetMaxPln = Math.round(((state.maxEur >= 9000 ? 7500 : state.maxEur) * mult) / RATES_FROM_PLN.EUR);
    const effMinRooms = getEffectiveMinRooms();
    const widened = (
      lastFetchedParams.cityId !== state.cityId ||
      lastFetchedParams.propertyType !== state.propertyType ||
      targetMaxPln > lastFetchedParams.maxPln + 50 ||
      effMinRooms < lastFetchedParams.minRooms
    );
    if (!widened) return;
    clearTimeout(bgRefetchTimer);
    bgRefetchTimer = setTimeout(async () => {
      if (!hasLiveBackend() || state.isScraping) return;
      try {
        const minPln = Math.max(0, Math.round((state.minEur * mult) / RATES_FROM_PLN.EUR));
        const checkInIso = fmtIsoDate(state.checkIn);
        const checkOutIso = fmtIsoDate(state.checkOut);
        const flexDays = state.flexibility === 'exact' ? 0 : (Number(state.flexibility) || 0);
        const qs = new URLSearchParams({
          city: city.id,
          min_pln: String(minPln),
          max_pln: String(targetMaxPln),
          min_rooms: String(effMinRooms),
          people: String(state.people),
          property_type: state.propertyType,
          check_in: checkInIso,
          check_out: checkOutIso,
          flex_days: String(flexDays)
        });
        if (city._liveGeo) {
          qs.set('lat', String(city.lat));
          qs.set('lng', String(city.lng));
          qs.set('cc', String(city.cc || 'EU'));
          qs.set('name', String(city.en || city.native || city.id));
        }
        const res = await fetch(`${getApiBase()}/api/search?${qs.toString()}`);
        if (!res.ok) return;
        const apiResult = await res.json();
        if (apiResult && Array.isArray(apiResult.flats)) {
          mergeIncomingFlats(apiResult.flats);
          lastFetchedParams = { cityId: city.id, maxPln: targetMaxPln, minRooms: effMinRooms, propertyType: state.propertyType };
          if (Array.isArray(apiResult.partner_links)) state.partnerLinks = apiResult.partner_links;
          enrichFlatsWithNearestTransit();
          if (!$('appView').classList.contains('hidden')) renderExplorer({ fromMapMove: true });
        }
      } catch {}
    }, 450);
  }

  function mergeIncomingFlats(incoming) {
    const byUrl = new Map();
    const usedIds = new Set();
    FLATS.forEach((f) => {
      const k = (f.url || String(f.id)).split('?')[0].replace(/\/$/, '').toLowerCase();
      byUrl.set(k, f);
      if (Number.isFinite(Number(f.id))) usedIds.add(Number(f.id));
    });
    (incoming || []).forEach((raw) => {
      if (!raw || typeof raw !== 'object') return;
      const k = (raw.url || String(raw.id)).split('?')[0].replace(/\/$/, '').toLowerCase();
      const existing = byUrl.get(k);
      const copy = { ...raw };
      if (existing && Number.isFinite(Number(existing.id))) {
        copy.id = existing.id;
      } else {
        const candId = Number(copy.id);
        if (!Number.isFinite(candId) || usedIds.has(candId)) {
          while (usedIds.has(nextClientFlatId)) nextClientFlatId++;
          copy.id = nextClientFlatId++;
        }
        usedIds.add(Number(copy.id));
      }
      byUrl.set(k, copy);
    });
    FLATS = Array.from(byUrl.values());
    if (state.selectedCampus) computeCityCommutesForCampus(state.selectedCampus);
  }

  function getFilteredFlats(opts = {}) {
    const q = normText(state.streetQuery);
    const ignoreMapBounds = Boolean(opts && opts.ignoreMapBounds);
    let list = FLATS.filter((a) => {
      if ((a.city_id || 'warsaw') !== state.cityId) return false;
      if (state.propertyType === 'entire' && (a.property_type === 'privateRoom' || a.property_type === 'studio' || a.property_type === 'residence')) return false;
      if (state.propertyType === 'privateRoom' && a.property_type && a.property_type !== 'privateRoom') return false;
      if (state.propertyType === 'studio' && a.property_type && a.property_type !== 'studio') return false;
      if (state.propertyType === 'residence' && a.property_type && !['residence', 'privateRoom', 'studio'].includes(a.property_type)) return false;
      const effPln = effectiveMonthlyPln(a);
      const eurCheck = ((effPln / (state.perPerson ? state.people : 1)) * RATES_FROM_PLN.EUR);
      if (state.minEur > 0 && eurCheck < state.minEur - 0.5) return false;
      if (state.maxEur < 9000 && eurCheck > state.maxEur + 0.5) return false;
      const effMinRooms = getEffectiveMinRooms();
      if ((state.propertyType === 'entire' || state.minRooms > 1) && effMinRooms > 1) {
        if (state.bedroomsOnly) {
          if (Number(a.bedrooms || 0) < effMinRooms || !a.bedrooms_verified) return false;
        } else {
          if (Number(a.rooms) < effMinRooms) return false;
        }
      }
      if (state.selectedCampus && state.maxCommuteMin > 0) {
        const cm = a._commute;
        if (!cm || cm.campusId !== state.selectedCampus.id || cm.minutes > state.maxCommuteMin) return false;
      }
      if (state.minArea > 0 && a.area_m2 < state.minArea) return false;
      if (state.maxArea > 0 && a.area_m2 > state.maxArea) return false;
      if (state.filterSalon4r && !(a.has_salon || a.rooms >= 4)) return false;
      if (state.filterNoComm && !a.no_commission) return false;
      if (state.filterNearMetro && !(a.metro_walk_min > 0 && a.metro_walk_min <= 10)) return false;
      if (state.filterDishwasher && !a.dishwasher) return false;
      if (state.filterWasher && !a.washer) return false;
      if (state.filterFurnished && (a.furnishing_status === 'unfurnished' || a.furnished === false || !a.furnished_verified)) return false;
      if (state.filterHideSeen && state.seenUrls.has(flatUrlKey(a))) return false;
      if (state.filterOnlyNew && !(a.is_recent === true || (a.first_seen_at === undefined && a.is_new))) return false;
      if (state.filterPriceDrop && !(Number(a.price_drop_pln || 0) >= 25)) return false;
      if (state.filterFavsOnly && !state.favs.has(a.id)) return false;
      if (state.filterPlatforms.size > 0 && !state.filterPlatforms.has(a.platform_key)) return false;
      if (state.walkRadiusOrigin && isFinite(a.lat) && isFinite(a.lng)) {
        const d = distanceMeters(state.walkRadiusOrigin.lat, state.walkRadiusOrigin.lng, a.lat, a.lng);
        if (d > (state.walkRadiusOrigin.radius || 800)) return false;
      }
      if (!ignoreMapBounds && state.filterByMapBounds && state.mapBounds && state.viewMode !== 'grid' && map && isFinite(a.lat) && isFinite(a.lng)) {
        if (!state.mapBounds.contains([a.lng, a.lat])) return false;
      }
      if (q) {
        const hay = normText(`${a.display_title || ''} ${a.name} ${a.address} ${a.district} ${a.metro_station} ${a.platform} ${a.description}`);
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    const cityMediansCache = new Map();
    const getCityMedians = (cid, pt) => {
      const k = `${cid}|${pt}`;
      if (cityMediansCache.has(k)) return cityMediansCache.get(k);
      const grp = FLATS.filter((f) => (f.city_id || 'warsaw') === cid && (!pt || f.property_type === pt));
      const sqmArr = grp.map((f) => effectiveMonthlyPln(f) / Math.max(Number(f.area_m2 || 40), 1)).sort((x, y) => x - y);
      const totArr = grp.map((f) => effectiveMonthlyPln(f)).sort((x, y) => x - y);
      const med = {
        sqm: sqmArr.length ? sqmArr[Math.floor(sqmArr.length / 2)] : 70,
        eff: totArr.length ? totArr[Math.floor(totArr.length / 2)] : 4200
      };
      cityMediansCache.set(k, med);
      return med;
    };

    list.sort((a, b) => {
      if (state.sortBy === 'campus' && state.selectedCampus) {
        const ca = (a._commute && a._commute.campusId === state.selectedCampus.id) ? a._commute.minutes : 999;
        const cb = (b._commute && b._commute.campusId === state.selectedCampus.id) ? b._commute.minutes : 999;
        if (ca !== cb) return ca - cb;
      }
      if (state.sortBy === 'score') {
        const mA = getCityMedians(a.city_id || 'warsaw', a.property_type);
        const mB = getCityMedians(b.city_id || 'warsaw', b.property_type);
        return computeErasmusIntelligence(b, mB).score - computeErasmusIntelligence(a, mA).score;
      }
      if (state.sortBy === 'price_desc') return effectiveMonthlyPln(b) - effectiveMonthlyPln(a);
      if (state.sortBy === 'value') return (effectiveMonthlyPln(a) / Math.max(a.area_m2, 1)) - (effectiveMonthlyPln(b) / Math.max(b.area_m2, 1));
      if (state.sortBy === 'largest') return b.area_m2 - a.area_m2;
      if (state.sortBy === 'metro') {
        if (state.walkRadiusOrigin && isFinite(a.lat) && isFinite(b.lat)) {
          const da = distanceMeters(state.walkRadiusOrigin.lat, state.walkRadiusOrigin.lng, a.lat, a.lng);
          const db = distanceMeters(state.walkRadiusOrigin.lat, state.walkRadiusOrigin.lng, b.lat, b.lng);
          return da - db;
        }
        return (a.metro_walk_min > 0 ? a.metro_walk_min : 999) - (b.metro_walk_min > 0 ? b.metro_walk_min : 999);
      }
      return effectiveMonthlyPln(a) - effectiveMonthlyPln(b);
    });
    return list;
  }

  // ==================== 3D FIBONACCI-SPHERE INDIGO DOT-MATRIX GLOBE ====================
  function ensureGlobeGeometry() {
    if (globePoints && globeBeacons) return;
    const N = 520;
    const goldenAngle = Math.PI * (3 - Math.sqrt(5));
    globePoints = [];
    for (let i = 0; i < N; i++) {
      const y = 1 - (i / (N - 1)) * 2;
      const r = Math.sqrt(Math.max(0, 1 - y * y));
      const theta = goldenAngle * i;
      const x = Math.cos(theta) * r;
      const z = Math.sin(theta) * r;
      const toneIdx = i % 3;
      const rgb = toneIdx === 0 ? [94, 98, 240] : (toneIdx === 1 ? [116, 120, 248] : [143, 146, 255]);
      globePoints.push({ x, y, z, rgb, phase: (i * 0.37) % (Math.PI * 2) });
    }

    // 6 European city beacons placed on sphere surface using lat/lng
    const euCities = [
      { lat: 52.23, lng: 21.01, phase: 0.0 },   // Warsaw
      { lat: 40.42, lng: -3.70, phase: 1.1 },   // Madrid
      { lat: 48.86, lng: 2.35, phase: 2.0 },    // Paris
      { lat: 52.52, lng: 13.40, phase: 2.9 },   // Berlin
      { lat: 45.46, lng: 9.19, phase: 3.8 },    // Milan
      { lat: 51.51, lng: -0.13, phase: 4.9 }    // London
    ];
    globeBeacons = euCities.map((c) => {
      const latR = (c.lat * Math.PI) / 180;
      const lngR = (c.lng * Math.PI) / 180;
      return {
        x: Math.cos(latR) * Math.cos(lngR),
        y: Math.sin(latR),
        z: Math.cos(latR) * Math.sin(lngR),
        phase: c.phase
      };
    });
  }

  function drawGlobeFrame(canvas, elapsedSec) {
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const cssSize = canvas.clientWidth > 0 ? canvas.clientWidth : 250;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const targetW = Math.round(cssSize * dpr);
    if (canvas.width !== targetW || canvas.height !== targetW) {
      canvas.width = targetW;
      canvas.height = targetW;
    }

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, cssSize, cssSize);

    const cx = cssSize / 2;
    const cy = cssSize / 2;
    const radius = cssSize * 0.41;
    const fov = 3.2;
    const tilt = (23 * Math.PI) / 180;
    const cosTilt = Math.cos(tilt);
    const sinTilt = Math.sin(tilt);
    const rotY = elapsedSec * 0.65;
    const cosY = Math.cos(rotY);
    const sinY = Math.sin(rotY);

    const isLight = state.theme === 'light';

    // Subtle atmosphere rim
    const rimGrad = ctx.createRadialGradient(cx, cy, radius * 0.72, cx, cy, radius * 1.12);
    rimGrad.addColorStop(0, 'rgba(94, 98, 240, 0.0)');
    rimGrad.addColorStop(0.76, isLight ? 'rgba(94, 98, 240, 0.14)' : 'rgba(143, 146, 255, 0.11)');
    rimGrad.addColorStop(1, 'rgba(94, 98, 240, 0.0)');
    ctx.fillStyle = rimGrad;
    ctx.beginPath();
    ctx.arc(cx, cy, radius * 1.12, 0, Math.PI * 2);
    ctx.fill();

    ctx.strokeStyle = isLight ? 'rgba(79, 70, 229, 0.22)' : 'rgba(143, 146, 255, 0.16)';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.arc(cx, cy, radius, 0, Math.PI * 2);
    ctx.stroke();

    const project = (p) => {
      // Rotate around Y axis
      const x1 = p.x * cosY + p.z * sinY;
      const z1 = -p.x * sinY + p.z * cosY;
      // Tilt around X axis (~23 deg)
      const y2 = p.y * cosTilt - z1 * sinTilt;
      const z2 = p.y * sinTilt + z1 * cosTilt;
      const scale = fov / (fov - z2);
      return {
        sx: cx + x1 * radius * scale,
        sy: cy - y2 * radius * scale,
        z: z2,
        scale
      };
    };

    const projected = globePoints.map((p) => {
      const pr = project(p);
      return { ...pr, rgb: p.rgb, phase: p.phase };
    });
    projected.sort((a, b) => a.z - b.z);

    for (let i = 0; i < projected.length; i++) {
      const d = projected[i];
      const depth = (d.z + 1) * 0.5; // 0 back -> 1 front
      const shimmer = 0.5 + 0.5 * Math.sin(elapsedSec * 2.2 + d.phase);
      const alpha = isLight
        ? 0.14 + Math.pow(depth, 1.45) * (0.62 + shimmer * 0.22)
        : 0.09 + Math.pow(depth, 1.55) * (0.64 + shimmer * 0.28);
      const size = (0.95 + Math.pow(depth, 1.35) * 1.65) * (0.92 + shimmer * 0.18);
      const dotRgb = isLight
        ? (d.rgb[0] === 94 ? [79, 70, 229] : (d.rgb[0] === 116 ? [94, 98, 240] : [99, 102, 241]))
        : d.rgb;
      ctx.fillStyle = `rgba(${dotRgb[0]},${dotRgb[1]},${dotRgb[2]},${alpha.toFixed(3)})`;
      ctx.beginPath();
      ctx.arc(d.sx, d.sy, size, 0, Math.PI * 2);
      ctx.fill();
    }

    // Pulsing European city beacons
    for (let i = 0; i < globeBeacons.length; i++) {
      const b = globeBeacons[i];
      const pr = project(b);
      if (pr.z < -0.15) continue;
      const depth = Math.max(0, (pr.z + 0.15) / 1.15);
      const pulse = 0.5 + 0.5 * Math.sin(elapsedSec * 3.1 + b.phase);
      const ringR = 4 + pulse * 8.5;
      ctx.strokeStyle = isLight
        ? `rgba(79, 70, 229, ${(depth * (0.68 - pulse * 0.36)).toFixed(3)})`
        : `rgba(143, 146, 255, ${(depth * (0.62 - pulse * 0.36)).toFixed(3)})`;
      ctx.lineWidth = 1.25;
      ctx.beginPath();
      ctx.arc(pr.sx, pr.sy, ringR, 0, Math.PI * 2);
      ctx.stroke();

      ctx.fillStyle = isLight
        ? `rgba(49, 46, 129, ${(0.6 + depth * 0.4).toFixed(3)})`
        : `rgba(238, 242, 255, ${(0.5 + depth * 0.5).toFixed(3)})`;
      ctx.beginPath();
      ctx.arc(pr.sx, pr.sy, 2.2 + depth * 1.1, 0, Math.PI * 2);
      ctx.fill();
    }

    // 3D Orbiting monochrome white SVG portal logos around the sphere
    const orbitRing = $('globeOrbitLogos');
    if (orbitRing && orbitRing.children.length > 0) {
      const items = orbitRing.children;
      const n = items.length;
      const stageW = orbitRing.clientWidth || 420;
      const compact = stageW < 360;
      const orbitRx = compact ? 132 : Math.min(182, stageW * 0.42);
      const orbitRy = compact ? 36 : 46;
      const ringTilt = (-12 * Math.PI) / 180;
      const cosRT = Math.cos(ringTilt);
      const sinRT = Math.sin(ringTilt);

      for (let i = 0; i < n; i++) {
        const el = items[i];
        const theta = elapsedSec * 0.58 + (i * Math.PI * 2) / n;
        const ox = Math.cos(theta) * orbitRx;
        const oz = Math.sin(theta); // -1 behind globe, +1 in front
        const oy0 = oz * orbitRy;
        const x = ox * cosRT - oy0 * sinRT;
        const y = ox * sinRT + oy0 * cosRT;
        const depth = (oz + 1) * 0.5;
        const scale = 0.72 + depth * 0.36;
        const opacity = oz < 0 ? (0.22 + (oz + 1) * 0.24) : (0.58 + oz * 0.37);
        el.style.transform = `translate3d(${x.toFixed(1)}px, ${y.toFixed(1)}px, 0) scale(${scale.toFixed(3)})`;
        el.style.opacity = opacity.toFixed(3);
        el.style.zIndex = oz < 0 ? '1' : '3';
      }
    }
  }

  let globeDiveState = { active: false, startTs: 0, durationMs: 780, originCx: 0, originCy: 0, baseRadius: 121.8 };

  function startGlobeAnimation(city) {
    stopGlobeAnimation();
    const canvas = $('scanGlobeCanvas');
    if (!canvas) return;
    const activeCity = city || CITIES.find((c) => c.id === state.cityId) || CITIES[0];
    const globeOpts = {
      isLight: state.theme === 'light',
      cc: activeCity ? activeCity.cc : 'PL',
      lat: activeCity && isFinite(activeCity.lat) ? activeCity.lat : 52.23,
      lng: activeCity && isFinite(activeCity.lng) ? activeCity.lng : 21.01,
      name: activeCity ? getCityDisplayName(activeCity) : 'Varsovia',
      diveT: 0
    };

    const renderTick = (elapsedSec) => {
      if (window.FlatEUGlobe && typeof window.FlatEUGlobe.drawFrame === 'function') {
        globeOpts.isLight = state.theme === 'light';
        if (globeDiveState.active) {
          globeOpts.diveT = Math.max(0, Math.min(1, (performance.now() - globeDiveState.startTs) / globeDiveState.durationMs));
          globeOpts.originCx = globeDiveState.originCx;
          globeOpts.originCy = globeDiveState.originCy;
          globeOpts.baseRadius = globeDiveState.baseRadius;
        } else {
          globeOpts.diveT = 0;
          delete globeOpts.originCx;
          delete globeOpts.originCy;
          delete globeOpts.baseRadius;
        }
        window.FlatEUGlobe.drawFrame(canvas, elapsedSec, globeOpts);
      } else {
        ensureGlobeGeometry();
        drawGlobeFrame(canvas, elapsedSec);
      }
      // 3D Orbiting monochrome white SVG portal logos around the sphere
      const orbitRing = $('globeOrbitLogos');
      if (orbitRing && orbitRing.children.length > 0 && !globeDiveState.active) {
        const items = orbitRing.children;
        const n = items.length;
        const stageW = orbitRing.clientWidth || 460;
        const compact = stageW < 360;
        const orbitRx = compact ? 148 : Math.min(208, stageW * 0.44);
        const orbitRy = compact ? 38 : 50;
        const ringTilt = (-12 * Math.PI) / 180;
        const cosRT = Math.cos(ringTilt);
        const sinRT = Math.sin(ringTilt);

        for (let i = 0; i < n; i++) {
          const el = items[i];
          const theta = elapsedSec * 0.56 + (i * Math.PI * 2) / n;
          const ox = Math.cos(theta) * orbitRx;
          const oz = Math.sin(theta);
          const oy0 = oz * orbitRy;
          const x = ox * cosRT - oy0 * sinRT;
          const y = ox * sinRT + oy0 * cosRT;
          const depth = (oz + 1) * 0.5;
          const scale = 0.72 + depth * 0.36;
          const opacity = oz < 0 ? (0.20 + (oz + 1) * 0.24) : (0.58 + oz * 0.37);
          el.style.transform = `translate3d(${x.toFixed(1)}px, ${y.toFixed(1)}px, 0) scale(${scale.toFixed(3)})`;
          el.style.opacity = opacity.toFixed(3);
          el.style.zIndex = oz < 0 ? '1' : '3';
        }
      }
    };

    if (state.reducedMotion) {
      renderTick(1.4);
      return;
    }

    globeStartTs = performance.now();
    renderTick(0);
    const tick = (now) => {
      const elapsed = (now - globeStartTs) / 1000;
      renderTick(elapsed);
      globeRafId = requestAnimationFrame(tick);
    };
    globeRafId = requestAnimationFrame(tick);
  }

  function playPillFloodToGlobeTransition(overlay, landingView, city, myToken) {
    const pill = landingView ? landingView.querySelector('.search-pill') : null;
    const stage = overlay ? overlay.querySelector('.scanner-stage') : null;
    const scanCanvas = $('scanGlobeCanvas');
    const orbitRing = $('globeOrbitLogos');
    const textBlk = overlay ? overlay.querySelector('.scanner-text-block') : null;
    const morphStage = $('morphGlobeStage');
    const morphOrb = $('morphGlobeOrb');
    const morphRing = $('morphPulseRing');
    if (!overlay || !landingView) return Promise.resolve();

    const cleanup = () => {
      if (pill) {
        pill.classList.remove('pill-flooding', 'pill-contracting', 'pill-handed-off');
        pill.style.removeProperty('--pill-clip-x');
      }
      landingView.classList.remove('pill-clearing');
      if (morphStage) morphStage.classList.add('hidden');
      if (morphOrb) { morphOrb.style.transition = ''; morphOrb.style.transform = ''; morphOrb.style.opacity = ''; }
      if (morphRing) { morphRing.style.transition = ''; morphRing.style.transform = ''; morphRing.style.opacity = ''; }
      if (scanCanvas) { scanCanvas.style.transition = ''; scanCanvas.style.transform = ''; scanCanvas.style.opacity = ''; }
      if (orbitRing) { orbitRing.style.transition = ''; orbitRing.style.transform = ''; orbitRing.style.opacity = ''; }
      if (textBlk) { textBlk.style.animation = ''; textBlk.style.transition = ''; textBlk.style.transform = ''; textBlk.style.opacity = ''; }
      if (stage) { stage.style.transition = ''; stage.style.transform = ''; }
      overlay.style.transition = '';
      overlay.style.opacity = '1';
    };

    return new Promise((resolve) => {
      // Beat 1 (0 -> 560ms): Lush organic liquid paint wave sweeps pill + hero text/marquee fade
      if (pill) pill.classList.add('pill-flooding');
      landingView.classList.add('pill-clearing');

      setTimeout(() => {
        if (myToken !== transitionToken) { cleanup(); resolve(); return; }
        // Beat 2 (540 -> 960ms): Symmetrical clip-path contraction into an EXACT HxH circle (zero mini-square!)
        let pillRect = null;
        if (pill) {
          pillRect = pill.getBoundingClientRect();
          const orbSize = Math.max(44, Math.min(pillRect.width, pillRect.height));
          const clipX = Math.max(0, (pillRect.width - orbSize) / 2);
          pill.style.setProperty('--pill-clip-x', `${clipX.toFixed(1)}px`);
          pill.classList.add('pill-contracting');
        }

        setTimeout(() => {
          if (myToken !== transitionToken) { cleanup(); resolve(); return; }
          // Beat 3 (940 -> 1500ms): Contracted circle hands off to 3D shaded indigo sphere -> glides & morphs into 3D Dotted Earth Globe!
          overlay.style.transition = 'none';
          overlay.style.opacity = '0';
          overlay.classList.remove('leaving', 'hidden');

          if (textBlk) {
            textBlk.style.animation = 'none';
            textBlk.style.transition = 'none';
            textBlk.style.opacity = '0';
            textBlk.style.transform = 'translate3d(0, 14px, 0)';
          }
          if (orbitRing) {
            orbitRing.style.transition = 'none';
            orbitRing.style.opacity = '0';
            orbitRing.style.transform = 'scale3d(0.75, 0.75, 1)';
          }

          const cRect = scanCanvas ? scanCanvas.getBoundingClientRect() : null;
          if (morphStage && morphOrb && morphRing && pillRect && cRect && cRect.width > 0) {
            const orbSize = Math.max(44, Math.min(pillRect.width, pillRect.height));
            const startCx = pillRect.left + pillRect.width * 0.5;
            const startCy = pillRect.top + pillRect.height * 0.5;
            const targetCx = cRect.left + cRect.width * 0.5;
            const targetCy = cRect.top + cRect.height * 0.5;
            const targetDiam = Math.min(cRect.width, cRect.height) * 0.84;
            const expandScale = targetDiam / orbSize;
            const dx = targetCx - startCx;
            const dy = targetCy - startCy;

            // Place exact sphere & energy pulse ring over the contracted pill circle
            morphOrb.style.transition = 'none';
            morphOrb.style.width = `${orbSize.toFixed(1)}px`;
            morphOrb.style.height = `${orbSize.toFixed(1)}px`;
            morphOrb.style.left = `${(startCx - orbSize * 0.5).toFixed(1)}px`;
            morphOrb.style.top = `${(startCy - orbSize * 0.5).toFixed(1)}px`;
            morphOrb.style.transform = 'translate3d(0, 0, 0) scale3d(1, 1, 1)';
            morphOrb.style.opacity = '1';

            morphRing.style.transition = 'none';
            morphRing.style.width = `${orbSize.toFixed(1)}px`;
            morphRing.style.height = `${orbSize.toFixed(1)}px`;
            morphRing.style.left = `${(startCx - orbSize * 0.5).toFixed(1)}px`;
            morphRing.style.top = `${(startCy - orbSize * 0.5).toFixed(1)}px`;
            morphRing.style.transform = 'translate3d(0, 0, 0) scale3d(1, 1, 1)';
            morphRing.style.opacity = '0.88';

            morphStage.classList.remove('hidden');
            if (pill) pill.classList.add('pill-handed-off');

            // Start 3D Dotted Earth Globe INSIDE the 3D indigo sphere
            scanCanvas.style.transition = 'none';
            scanCanvas.style.transform = `translate3d(${(-dx).toFixed(1)}px, ${(-dy).toFixed(1)}px, 0) scale3d(${(1 / expandScale).toFixed(4)}, ${(1 / expandScale).toFixed(4)}, 1)`;
            scanCanvas.style.opacity = '0';
            startGlobeAnimation(city);

            requestAnimationFrame(() => {
              requestAnimationFrame(() => {
                overlay.style.transition = 'opacity 280ms ease';
                overlay.style.opacity = '1';

                morphOrb.style.transition = 'transform 520ms cubic-bezier(0.16, 1, 0.3, 1), opacity 340ms ease 180ms';
                morphOrb.style.transform = `translate3d(${dx.toFixed(1)}px, ${dy.toFixed(1)}px, 0) scale3d(${expandScale.toFixed(4)}, ${expandScale.toFixed(4)}, 1)`;
                morphOrb.style.opacity = '0';

                morphRing.style.transition = 'transform 560ms cubic-bezier(0.16, 1, 0.3, 1), opacity 520ms ease-out';
                morphRing.style.transform = `translate3d(${dx.toFixed(1)}px, ${dy.toFixed(1)}px, 0) scale3d(${(expandScale * 1.48).toFixed(4)}, ${(expandScale * 1.48).toFixed(4)}, 1)`;
                morphRing.style.opacity = '0';

                scanCanvas.style.transition = 'transform 520ms cubic-bezier(0.16, 1, 0.3, 1), opacity 300ms ease 90ms';
                scanCanvas.style.transform = 'translate3d(0, 0, 0) scale3d(1, 1, 1)';
                scanCanvas.style.opacity = '1';

                if (orbitRing) {
                  orbitRing.style.transition = 'transform 380ms cubic-bezier(0.16, 1, 0.3, 1) 200ms, opacity 320ms ease 200ms';
                  orbitRing.style.transform = 'scale3d(1, 1, 1)';
                  orbitRing.style.opacity = '1';
                }
                if (textBlk) {
                  textBlk.style.transition = 'transform 360ms cubic-bezier(0.16, 1, 0.3, 1) 200ms, opacity 320ms ease 200ms';
                  textBlk.style.transform = 'translate3d(0, 0, 0)';
                  textBlk.style.opacity = '1';
                }
              });
            });

            setTimeout(() => {
              cleanup();
              resolve();
            }, 580);
          } else {
            startGlobeAnimation(city);
            overlay.style.transition = 'opacity 320ms ease';
            overlay.style.opacity = '1';
            setTimeout(() => { cleanup(); resolve(); }, 340);
          }
        }, 420);
      }, 550);
    });
  }

  function stopGlobeAnimation() {
    if (globeRafId !== null) {
      cancelAnimationFrame(globeRafId);
      globeRafId = null;
    }
  }

  // ==================== EMERGING MONOCHROME WHITE SVG LOGO STAGE ====================
  function getPortalLogoSVG(name) {
    const fn = window.getFlatEULogoSVG || window.getEuroNestLogoSVG;
    if (typeof fn === 'function') {
      try {
        const svg = fn(name);
        if (svg) return svg;
      } catch {}
    }
    const safe = String(name || '').replace(/[<>&"]/g, '');
    return `<svg viewBox="0 0 180 40" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${safe}"><text x="90" y="26" text-anchor="middle" fill="currentColor" font-family="Plus Jakarta Sans, Inter, sans-serif" font-weight="700" font-size="18" letter-spacing="-0.02em">${safe}</text></svg>`;
  }

  function initOrbitingLogos(portals) {
    const ring = $('globeOrbitLogos');
    if (!ring) return;
    const orbitList = (portals || []).slice(0, 8);
    ring.innerHTML = orbitList.map((pname) => (
      `<div class="globe-orbit-logo">${getPortalLogoSVG(pname)}</div>`
    )).join('');
  }

  function setScanPhaseSmooth(text) {
    const el = $('scanPhaseText');
    if (!el || el.textContent === text) return;
    el.classList.add('fading');
    setTimeout(() => {
      if ($('scanPhaseText')) {
        $('scanPhaseText').textContent = text;
        $('scanPhaseText').classList.remove('fading');
      }
    }, 180);
  }

  async function runSearchScanner(opts = {}) {
    if (state.isScraping) return;
    const fromLanding = Boolean(opts.fromLanding);
    const withLensHandoff = Boolean(opts.withLensHandoff);
    const forceRefresh = Boolean(opts.forceRefresh);
    const city = CITIES.find((c) => c.id === state.cityId) || CITIES[0];
    const portals = (city && city.portals && city.portals.length)
      ? city.portals
      : ['HousingAnywhere', 'Pepe Housing', 'Spotahome', 'Uniplaces', 'Flatio', 'Otodom', 'OLX', 'Adresowo'];

    const scanHeadlineBase = tFallback('scanningHeadline', 'Buscando pisos…').replace(/…+$/, '').replace(/\.+$/, '');
    const phrases = [
      tFallback('scanPhrase1', 'Conectando con portales europeos y locales…'),
      tFallback('scanPhrase2', 'Comparando comisiones, tasas y gastos reales…'),
      tFallback('scanPhrase3', 'Calculando el coste prorrateado para tu estancia…'),
      tFallback('scanPhrase4', 'Ordenando las mejores ofertas disponibles…')
    ];

    state.isScraping = true;
    state.liveNotice = '';
    const overlay = $('scannerOverlay');
    const appView = $('appView');
    const landingView = $('landingView');
    const stageEl = overlay.querySelector('.scanner-stage');
    const myToken = transitionToken;

    $('scanCityFlag').innerHTML = svgFlag(city ? city.cc : 'EU');
    $('scanTitle').textContent = `${scanHeadlineBase} · ${getCityDisplayName(city)}…`;
    $('scanPhaseText').classList.remove('fading');
    $('scanPhaseText').textContent = phrases[0];
    $('scanPercent').textContent = '10%';
    $('scanProgressBar').style.width = '10%';
    initOrbitingLogos(portals);
    let lensPromise = null;
    if (fromLanding && withLensHandoff && !state.reducedMotion) {
      overlay.classList.remove('cover-all');
      lensPromise = playPillFloodToGlobeTransition(overlay, landingView, city, myToken);
    } else {
      // Full-screen cover when triggered from Explorer ("Buscar nuevos") so header never peeks!
      if (!fromLanding) {
        overlay.classList.add('cover-all');
      } else {
        overlay.classList.remove('cover-all');
      }
      if (!state.reducedMotion) {
        overlay.style.opacity = '0';
        overlay.classList.remove('leaving', 'hidden');
        if (stageEl) {
          stageEl.style.transition = 'none';
          stageEl.style.transform = 'scale3d(0.86, 0.86, 1)';
        }
        startGlobeAnimation(city);
        requestAnimationFrame(() => {
          requestAnimationFrame(() => {
            overlay.style.transition = 'opacity 280ms cubic-bezier(0.22, 1, 0.36, 1)';
            overlay.style.opacity = '1';
            if (stageEl) {
              stageEl.style.transition = 'transform 340ms cubic-bezier(0.16, 1, 0.3, 1)';
              stageEl.style.transform = 'scale3d(1, 1, 1)';
            }
          });
        });
      } else {
        overlay.classList.remove('leaving', 'hidden');
        overlay.style.opacity = '1';
        startGlobeAnimation(city);
      }
    }

    let pct = 10;
    let phraseIdx = 0;
    const stepTimer = setInterval(() => {
      if (pct < 86) {
        pct = Math.min(86, pct + 14);
        $('scanPercent').textContent = `${pct}%`;
        $('scanProgressBar').style.width = `${pct}%`;
      }
    }, 240);

    const phraseTimer = setInterval(() => {
      phraseIdx = (phraseIdx + 1) % phrases.length;
      setScanPhaseSmooth(phrases[phraseIdx]);
    }, 850);

    let apiResult = null;
    let photoPreloadPromise = Promise.resolve();
    let reqMaxPln = 0;
    let reqEffRooms = getEffectiveMinRooms();
    try {
      const ctrl = new AbortController();
      const timeoutId = setTimeout(() => ctrl.abort(), 55000);
      const minWait = new Promise((r) => setTimeout(r, fromLanding ? 1500 : 1000));
      const fetchPromise = (async () => {
        if (!hasLiveBackend()) {
          clearTimeout(timeoutId);
          return;
        }
        try {
          const mult = state.perPerson ? state.people : 1;
          const minPln = Math.max(0, Math.round((state.minEur * mult) / RATES_FROM_PLN.EUR));
          reqMaxPln = Math.round(((state.maxEur >= 9000 ? 7500 : state.maxEur) * mult) / RATES_FROM_PLN.EUR);
          reqEffRooms = getEffectiveMinRooms();
          const checkInIso = fmtIsoDate(state.checkIn);
          const checkOutIso = fmtIsoDate(state.checkOut);
          const flexDays = state.flexibility === 'exact' ? 0 : (Number(state.flexibility) || 0);
          const qs = new URLSearchParams({
            city: city.id,
            min_pln: String(minPln),
            max_pln: String(reqMaxPln),
            min_rooms: String(reqEffRooms),
            people: String(state.people),
            property_type: state.propertyType,
            check_in: checkInIso,
            check_out: checkOutIso,
            flex_days: String(flexDays)
          });
          if (forceRefresh) qs.set('refresh', '1');
          if (city._liveGeo) {
            qs.set('lat', String(city.lat));
            qs.set('lng', String(city.lng));
            qs.set('cc', String(city.cc || 'EU'));
            qs.set('name', String(city.en || city.native || city.id));
          }
          const res = await fetch(`${getApiBase()}/api/search?${qs.toString()}`, { signal: ctrl.signal });
          if (res.ok) apiResult = await res.json();
        } catch {
          apiResult = null;
        } finally {
          clearTimeout(timeoutId);
        }
      })();
      await Promise.all([fetchPromise, minWait]);

      clearInterval(stepTimer);
      clearInterval(phraseTimer);

      if (apiResult && Array.isArray(apiResult.flats)) {
        state.partnerLinks = Array.isArray(apiResult.partner_links) ? apiResult.partner_links : [];
        mergeIncomingFlats(apiResult.flats);
        lastFetchedParams = { cityId: city.id, maxPln: reqMaxPln, minRooms: reqEffRooms, propertyType: state.propertyType };
        enrichFlatsWithNearestTransit();
        const availFlats = getFilteredFlats({ ignoreMapBounds: true });
        const availCount = availFlats.length;
        const preloadUrls = availFlats.slice(0, 12).map((a) => {
          const idx = state.cardPhotoIdx[a.id] || 0;
          const gal = a.gallery && a.gallery.length ? a.gallery : [a.cover];
          return gal[idx] || a.cover;
        }).filter(Boolean);
        photoPreloadPromise = preloadImageUrls(preloadUrls, 2400);
        state.liveNotice = `${getCityDisplayName(city)} · ${apiResult.scraped_count || availCount} anuncios revisados en vivo (${availCount} disponibles).`;
      } else {
        const effMinRooms = getEffectiveMinRooms();
        const maxPerSearch = state.maxEur >= 9000 ? 0 : Math.round(state.maxEur * (state.perPerson ? state.people : 1));
        state.partnerLinks = buildStaticPartnerLinks(city, maxPerSearch, effMinRooms);
        const cachedFlats = getFilteredFlats({ ignoreMapBounds: true });
        const preloadUrls = cachedFlats.slice(0, 12).map((a) => {
          const idx = state.cardPhotoIdx[a.id] || 0;
          const gal = a.gallery && a.gallery.length ? a.gallery : [a.cover];
          return gal[idx] || a.cover;
        }).filter(Boolean);
        photoPreloadPromise = preloadImageUrls(preloadUrls, 1800);
        state.liveNotice = '';
      }

      $('scanPercent').textContent = '100%';
      $('scanProgressBar').style.width = '100%';
      const foundFlats = getFilteredFlats({ ignoreMapBounds: true }).length;
      if (foundFlats > 0 || hasLiveBackend()) {
        setScanPhaseSmooth(`${foundFlats} ${t('resultsCount')}`);
      } else {
        setScanPhaseSmooth(`${state.partnerLinks.length} portales listos`);
      }

      await new Promise((r) => setTimeout(r, 220));
      if (lensPromise) await lensPromise;
    } finally {
      clearInterval(stepTimer);
      clearInterval(phraseTimer);
      state.isScraping = false;
      if (myToken === transitionToken) {
        if (!state.reducedMotion) {
          const canvas = $('scanGlobeCanvas');
          const orbitRing = $('globeOrbitLogos');
          const textBlk = overlay.querySelector('.scanner-text-block');
          const stage = overlay.querySelector('.scanner-stage');
          const cRect = canvas ? canvas.getBoundingClientRect() : null;
          if (stage) { stage.style.transition = ''; stage.style.transform = 'none'; }

          // Fade out orbiting logos & scanner text smoothly while globe prepares deep 26x dive
          if (orbitRing) {
            orbitRing.style.transition = 'transform 220ms ease, opacity 180ms ease';
            orbitRing.style.transform = 'scale3d(1.12, 1.12, 1)';
            orbitRing.style.opacity = '0';
          }
          if (textBlk) {
            textBlk.style.animation = 'none';
            textBlk.style.transition = 'transform 200ms ease, opacity 160ms ease';
            textBlk.style.transform = 'translate3d(0, 10px, 0)';
            textBlk.style.opacity = '0';
          }

          // Promote overlay to TRUE FULL-SCREEN and align canvas seamlessly -> ZERO jump!
          if (canvas && cRect) {
            globeDiveState = {
              active: true,
              startTs: performance.now(),
              durationMs: 740,
              originCx: cRect.left + cRect.width * 0.5,
              originCy: cRect.top + cRect.height * 0.5,
              baseRadius: Math.min(cRect.width, cRect.height) * 0.42
            };
            overlay.classList.add('diving-fullscreen');
            canvas.style.position = 'fixed';
            canvas.style.top = '0';
            canvas.style.left = '0';
            canvas.style.width = `${window.innerWidth}px`;
            canvas.style.height = `${window.innerHeight}px`;
            canvas.style.zIndex = '25';
          }

          // Wait for real 26x 3D zoom into city until smooth indigo fills 100% of the ENTIRE screen
          await new Promise((r) => setTimeout(r, 760));

          // SINGLE render behind 100% opaque full-screen indigo veil (zero double-render lag!)
          landingView.classList.add('hidden');
          $('listingView').classList.add('hidden');
          appView.classList.remove('hidden', 'view-entering');
          appView.classList.add('vision-focus-in');
          syncBudgetInputs();
          // Ensure stale bounds from a previous city don't clip the new city's cards
          if (lastMapCityId !== city.id) {
            state.mapBounds = null;
          }
          if (map) {
            try {
              isProgrammaticMapMove = true;
              map.resize();
              map.jumpTo({ center: [city.lng, city.lat], zoom: 11.0, pitch: isMap3D ? 48 : 0, bearing: 0 });
              state.mapBounds = map.getBounds();
              state.mapZoom = map.getZoom();
              setTimeout(() => { isProgrammaticMapMove = false; }, 280);
            } catch {
              isProgrammaticMapMove = false;
            }
          }
          renderExplorer();
          const cg = $('cardsGrid');
          // Wait behind opaque indigo veil so visible card photos are downloaded & decoded before reveal
          await Promise.race([photoPreloadPromise, new Promise((r) => setTimeout(r, 1400))]);
          await waitForVisibleCardImages(cg, 12, 800);
          if (cg) {
            cg.classList.remove('cards-stagger');
            void cg.offsetWidth;
            cg.classList.add('cards-stagger');
            setTimeout(() => cg.classList.remove('cards-stagger'), 680);
          }

          void appView.offsetWidth;
          overlay.style.transition = 'opacity 420ms cubic-bezier(0.22, 1, 0.36, 1)';
          overlay.style.opacity = '0';
          requestAnimationFrame(() => appView.classList.remove('vision-focus-in'));

          await new Promise((r) => setTimeout(r, 450));

          // Clean reset for next search
          globeDiveState.active = false;
          overlay.classList.remove('diving-fullscreen', 'cover-all');
          if (canvas) {
            canvas.style.position = '';
            canvas.style.top = '';
            canvas.style.left = '';
            canvas.style.width = '';
            canvas.style.height = '';
            canvas.style.zIndex = '';
            canvas.style.transform = '';
            canvas.style.opacity = '';
          }
          if (orbitRing) { orbitRing.style.transition = ''; orbitRing.style.transform = ''; orbitRing.style.opacity = ''; }
          if (textBlk) { textBlk.style.animation = ''; textBlk.style.transition = ''; textBlk.style.transform = ''; textBlk.style.opacity = ''; }
          if (stage) { stage.style.transition = ''; stage.style.transform = ''; }
          overlay.style.transition = '';
          overlay.style.opacity = '';
        } else {
          landingView.classList.add('hidden');
          $('listingView').classList.add('hidden');
          appView.classList.remove('hidden', 'view-entering', 'vision-focus-in');
          syncBudgetInputs();
          renderExplorer();
        }
        stopGlobeAnimation();
        overlay.classList.add('hidden');
        overlay.classList.remove('leaving', 'cover-all', 'diving-fullscreen');
        if (map && state.reducedMotion) setTimeout(() => map.resize(), 60);
      } else {
        stopGlobeAnimation();
        overlay.classList.add('hidden');
        overlay.classList.remove('leaving', 'cover-all', 'diving-fullscreen');
        appView.classList.remove('view-entering', 'vision-focus-in');
      }
    }
  }

  // ==================== CUSTOM FLATEU VECTOR MAP (MAPLIBRE + OPENFREEMAP) ====================
  function createGeodesicCircleCoords(lat, lng, radiusMeters, steps = 64) {
    const dLat = radiusMeters / 111320;
    const dLng = radiusMeters / (111320 * Math.max(0.2, Math.cos(lat * Math.PI / 180)));
    const ring = [];
    for (let i = 0; i <= steps; i++) {
      const a = (i / steps) * Math.PI * 2;
      ring.push([lng + Math.cos(a) * dLng, lat + Math.sin(a) * dLat]);
    }
    return ring;
  }

  function buildFlatEuMapStyle(effTheme, lang) {
    if (window.FLATEU_MAP_STYLE && typeof window.FLATEU_MAP_STYLE.createStyle === 'function') {
      return window.FLATEU_MAP_STYLE.createStyle(effTheme, lang || state.lang);
    }
    return {
      version: 8,
      sources: {},
      layers: [{ id: 'background', type: 'background', paint: { 'background-color': effTheme === 'light' ? '#F3F4F9' : '#0A0A0E' } }]
    };
  }

  function sync3dToggleBtn() {
    const btn = $('map3dToggleBtn');
    if (!btn) return;
    btn.classList.toggle('active', isMap3D);
    btn.setAttribute('aria-pressed', String(isMap3D));
  }

  function refreshMapStyleIfNeeded() {
    const effMap = getEffectiveMapTheme();
    const curLang = state.lang || 'es';
    if (map && (lastMapTheme !== effMap || lastMapLang !== curLang)) {
      lastMapTheme = effMap;
      lastMapLang = curLang;
      try {
        map.setStyle(buildFlatEuMapStyle(effMap, curLang));
      } catch {}
    }
    if (listingMiniMap && (listingMiniMap._fpTheme !== effMap || listingMiniMap._fpLang !== curLang)) {
      listingMiniMap._fpTheme = effMap;
      listingMiniMap._fpLang = curLang;
      try {
        listingMiniMap.setStyle(buildFlatEuMapStyle(effMap, curLang));
      } catch {}
    }
  }

  function clearTransitRequests() {
    clearTimeout(transitPreloadTimer);
    transitPreloadSeq++;
    Object.values(transitAbortByMode).forEach((ctrl) => {
      try { ctrl.abort(); } catch {}
    });
    transitAbortByMode = {};
    transitLoadingModes.clear();
  }

  function getActiveCityTransitProfile() {
    const city = CITIES.find((c) => c.id === state.cityId) || CITIES[0];
    if (window.FLATEU_TRANSIT && typeof window.FLATEU_TRANSIT.getCityTransitProfile === 'function') {
      return window.FLATEU_TRANSIT.getCityTransitProfile(city);
    }
    return {
      modes: ['metro', 'rail', 'tram', 'bus'],
      labels: { metro: 'Metro', rail: 'Cercanías', tram: 'Tranvía', bus: 'Bus' },
      defaultMode: 'metro'
    };
  }

  function formatModeLabel(mode) {
    const profile = getActiveCityTransitProfile();
    if (profile && profile.labels && profile.labels[mode]) {
      const lbl = profile.labels[mode];
      return typeof lbl === 'string' ? lbl : (lbl.label || mode);
    }
    const meta = (window.FLATEU_TRANSIT && window.FLATEU_TRANSIT.MODES && window.FLATEU_TRANSIT.MODES[mode]) || {};
    return meta.label || mode;
  }

  function hasTransitLineFilter() {
    return (state.selectedTransitLines && state.selectedTransitLines.size > 0) || Boolean(state.activeTransitLineKey);
  }

  function isTransitLineSelected(key) {
    if (state.selectedTransitLines && state.selectedTransitLines.size > 0) {
      return state.selectedTransitLines.has(key);
    }
    return state.activeTransitLineKey === key;
  }

  function getStopConnectionsMap(mode) {
    const mapByKey = new Map();
    const data = transitDataByMode[mode];
    if (!data || !Array.isArray(data.stops)) return mapByKey;
    data.stops.forEach((st) => {
      const k = normText(st.name);
      if (k) mapByKey.set(k, st.lines || []);
    });
    return mapByKey;
  }

  function renderTransitControls() {
    const profile = getActiveCityTransitProfile();
    const availableModes = new Set(profile.modes || ['bus']);
    const modes = ['metro', 'rail', 'tram', 'bus'];
    const btnMap = { metro: 'trMetroBtn', rail: 'trRailBtn', tram: 'trTramBtn', bus: 'trBusBtn' };
    const cntMap = { metro: 'trMetroCount', rail: 'trRailCount', tram: 'trTramCount', bus: 'trBusCount' };
    let totalActiveLines = 0;

    modes.forEach((mode) => {
      const btn = $(btnMap[mode]);
      const cnt = $(cntMap[mode]);
      const available = availableModes.has(mode);
      const active = available && Boolean(state.transitModes[mode]);
      const loading = transitLoadingModes.has(mode);
      const data = transitDataByMode[mode];
      const lineCount = data && Array.isArray(data.lines) ? data.lines.length : 0;
      if (active) totalActiveLines += lineCount;
      if (btn) {
        btn.classList.toggle('hidden', !available);
        btn.classList.toggle('active', active);
        btn.classList.toggle('loading', active && loading);
        btn.setAttribute('aria-pressed', String(active));
        const lblEl = btn.querySelector('.tr-mode-lbl');
        if (lblEl) lblEl.textContent = formatModeLabel(mode);
      }
      if (cnt) {
        cnt.textContent = (active && !loading && lineCount > 0) ? String(lineCount) : '';
      }
    });

    if ($('trStopsBtn')) {
      $('trStopsBtn').classList.toggle('active', state.showTransitStops);
      $('trStopsBtn').setAttribute('aria-pressed', String(state.showTransitStops));
    }
    if ($('trLinesBtn')) {
      $('trLinesBtn').classList.toggle('hidden', totalActiveLines === 0);
      const popOpen = $('transitLinesPopover') && !$('transitLinesPopover').classList.contains('hidden');
      $('trLinesBtn').classList.toggle('active', Boolean(popOpen || hasTransitLineFilter() || state.itineraryLineKey));
      $('trLinesBtn').setAttribute('aria-expanded', String(Boolean(popOpen)));
    }
    renderTransitLinesPopover();
  }

  function renderTransitLinesPopover() {
    const pop = $('transitLinesPopover');
    if (!pop) return;
    const profile = getActiveCityTransitProfile();
    const activeModes = (profile.modes || ['metro', 'rail', 'tram', 'bus']).filter((m) => state.transitModes[m] && transitDataByMode[m] && transitDataByMode[m].lines && transitDataByMode[m].lines.length > 0);
    if (!activeModes.length) {
      pop.innerHTML = '';
      pop.classList.add('hidden');
      return;
    }

    // Itinerary Viewer mode for a specific line
    if (state.itineraryLineKey) {
      const [iMode, ...iRest] = state.itineraryLineKey.split(':');
      const iId = iRest.join(':');
      const iData = transitDataByMode[iMode];
      const line = iData && Array.isArray(iData.lines) ? iData.lines.find((l) => l.id === iId) : null;
      if (line) {
        const stopsList = (Array.isArray(line.itinerary) && line.itinerary.length >= 2) ? line.itinerary : (line.stops || []);
        const connMap = getStopConnectionsMap(iMode);
        const inkCls = isLightColor(line.color) ? 'dark-ink' : '';
        const isIsolated = state.selectedTransitLines.size === 1 && state.selectedTransitLines.has(state.itineraryLineKey);
        const distTxt = line.distanceKm > 0 ? ` · ${line.distanceKm.toFixed(1)} km` : '';
        const stopsHtml = stopsList.length ? stopsList.map((st, idx) => {
          const isEnd = idx === 0 || idx === stopsList.length - 1;
          const allConns = (connMap.get(normText(st.name)) || []).filter((c) => c.id !== line.id).slice(0, 5);
          const badges = allConns.map((c) => {
            const cInk = isLightColor(c.color) ? 'dark-ink' : '';
            return `<span class="st-line-badge ${cInk}" style="background:${escapeHtml(c.color)};">${escapeHtml(c.id)}</span>`;
          }).join('');
          const encName = encodeURIComponent(st.name || '');
          return `
            <button type="button" class="itin-stop-row ${isEnd ? 'endpoint' : ''}" data-itin-stop-lat="${st.lat}" data-itin-stop-lng="${st.lng}" data-itin-stop-name="${escapeHtml(encName)}" style="--itin-color:${escapeHtml(line.color)};">
              <span class="itin-stop-rail" style="background:${escapeHtml(line.color)};"></span>
              <span class="itin-stop-dot"></span>
              <span class="itin-stop-body">
                <span class="itin-stop-name">${escapeHtml(st.name)}</span>
                ${badges ? `<span class="itin-stop-badges">${badges}</span>` : ''}
              </span>
            </button>
          `;
        }).join('') : `<div class="transit-line-hint" style="padding:8px 2px;">No hay paradas detalladas disponibles para esta línea en OpenStreetMap.</div>`;

        pop.innerHTML = `
          <div class="itin-hdr">
            <button type="button" class="itin-back-btn" data-itin-back="1">← Todas las líneas</button>
            <span class="transit-pop-title" style="margin-left:auto;">${escapeHtml(formatModeLabel(iMode))}</span>
          </div>
          <div class="itin-line-hero">
            <span class="itin-badge ${inkCls}" style="background:${escapeHtml(line.color)};">${escapeHtml(line.id)}</span>
            <div class="itin-line-info">
              <div class="itin-line-name">${escapeHtml(line.name || line.id)}</div>
              <div class="itin-line-meta num">${stopsList.length} paradas${distTxt}</div>
            </div>
          </div>
          <div class="itin-btns-row">
            <button type="button" class="transit-reset-btn primary" data-itin-fit="${escapeHtml(state.itineraryLineKey)}">Ver ruta completa</button>
            <button type="button" class="transit-reset-btn" data-itin-isolate="${escapeHtml(state.itineraryLineKey)}">${isIsolated ? 'Mostrar todas' : 'Solo esta línea'}</button>
          </div>
          <div class="itin-timeline">${stopsHtml}</div>
        `;
        return;
      }
      state.itineraryLineKey = null;
    }

    const q = normText(state.transitLineSearch || '');
    const filtering = hasTransitLineFilter();
    const groupsHtml = activeModes.map((mode) => {
      const data = transitDataByMode[mode];
      const matched = data.lines.filter((ln) => {
        if (!q) return true;
        return normText(`${ln.id} ${ln.name || ''}`).includes(q);
      });
      if (!matched.length) return '';
      const chips = matched.map((ln) => {
        const key = `${mode}:${ln.id}`;
        const selected = filtering && isTransitLineSelected(key);
        const dimmed = filtering && !selected;
        const inkCls = isLightColor(ln.color) ? 'dark-ink' : '';
        return `<button type="button" class="transit-line-chip ${inkCls} ${selected ? 'selected' : ''} ${dimmed ? 'dimmed' : ''}" data-transit-line="${escapeHtml(key)}" style="background:${escapeHtml(ln.color)};" title="${escapeHtml(ln.name)}">${escapeHtml(ln.id)}</button>`;
      }).join('');
      const srcTag = data.source === 'osm' ? ' · OSM' : '';
      return `
        <div class="transit-line-group">
          <div class="transit-line-group-lbl">${escapeHtml(formatModeLabel(mode))} (${matched.length}${srcTag})</div>
          <div class="transit-line-chips">${chips}</div>
        </div>
      `;
    }).filter(Boolean).join('');

    const selCount = state.selectedTransitLines.size;
    pop.innerHTML = `
      <div class="transit-pop-hdr">
        <span class="transit-pop-title">${selCount > 0 ? `${selCount} seleccionada${selCount > 1 ? 's' : ''}` : 'Líneas activas'}</span>
        <div class="transit-pop-actions">
          ${selCount > 0 ? `<button type="button" class="transit-reset-btn" data-transit-reset="1">Ver todas</button>` : ''}
        </div>
      </div>
      <input type="text" class="transit-line-search" id="transitLineSearchInput" placeholder="Buscar línea o destino…" value="${escapeHtml(state.transitLineSearch || '')}" autocomplete="off">
      <div class="transit-line-hint">Pulsa una línea para abrir su itinerario y paradas o aislarla en el mapa.</div>
      ${groupsHtml || `<div class="transit-line-hint">Sin líneas para "${escapeHtml(state.transitLineSearch)}".</div>`}
    `;

    const sInput = $('transitLineSearchInput');
    if (sInput && document.activeElement !== sInput && state.transitLineSearch) {
      // keep focus natural when typing
    }
  }

  function ensureTransitSourcesAndLayers() {
    if (!map || !map.getStyle()) return;
    const beforeId = (window.FLATEU_MAP_STYLE && map.getLayer(window.FLATEU_MAP_STYLE.TRANSIT_BEFORE_LAYER_ID))
      ? window.FLATEU_MAP_STYLE.TRANSIT_BEFORE_LAYER_ID
      : undefined;
    const isDark = getEffectiveMapTheme() === 'dark';
    const emptyFC = { type: 'FeatureCollection', features: [] };

    if (!map.getSource('flateu-walk-radius')) {
      map.addSource('flateu-walk-radius', { type: 'geojson', data: emptyFC });
    }
    if (!map.getSource('flateu-transit-lines')) {
      map.addSource('flateu-transit-lines', { type: 'geojson', data: emptyFC, buffer: 64, tolerance: 0.45 });
    }
    if (!map.getSource('flateu-transit-stops')) {
      map.addSource('flateu-transit-stops', { type: 'geojson', data: emptyFC, buffer: 64 });
    }

    const addLayerSafe = (def) => {
      if (!map.getLayer(def.id)) {
        map.addLayer(def, beforeId);
      }
    };

    addLayerSafe({
      id: 'flateu-walk-fill',
      type: 'fill',
      source: 'flateu-walk-radius',
      filter: ['==', ['geometry-type'], 'Polygon'],
      paint: { 'fill-color': '#5E62F0', 'fill-opacity': 0.13 }
    });
    addLayerSafe({
      id: 'flateu-walk-line',
      type: 'line',
      source: 'flateu-walk-radius',
      filter: ['==', ['geometry-type'], 'Polygon'],
      paint: { 'line-color': '#5E62F0', 'line-width': 1.6, 'line-dasharray': [4, 3] }
    });
    addLayerSafe({
      id: 'flateu-walk-center',
      type: 'circle',
      source: 'flateu-walk-radius',
      filter: ['==', ['geometry-type'], 'Point'],
      paint: {
        'circle-radius': 6.5,
        'circle-color': '#5E62F0',
        'circle-stroke-color': '#FFFFFF',
        'circle-stroke-width': 2
      }
    });
    const offsetExpr = [
      'interpolate', ['linear'], ['zoom'],
      10.5, ['*', ['coalesce', ['get', 'offsetPx'], 0], 0.35],
      13.0, ['*', ['coalesce', ['get', 'offsetPx'], 0], 0.90],
      15.5, ['*', ['coalesce', ['get', 'offsetPx'], 0], 1.35]
    ];

    addLayerSafe({
      id: 'flateu-transit-casing',
      type: 'line',
      source: 'flateu-transit-lines',
      filter: ['all', ['!', ['get', 'dimmed']], ['!', ['get', 'isSelected']]],
      layout: { 'line-cap': 'round', 'line-join': 'round' },
      paint: {
        'line-color': isDark ? '#08080D' : '#FFFFFF',
        'line-width': ['+', ['get', 'weight'], 2.2],
        'line-opacity': 0.78,
        'line-offset': offsetExpr
      }
    });
    addLayerSafe({
      id: 'flateu-transit-solid',
      type: 'line',
      source: 'flateu-transit-lines',
      filter: ['all', ['!', ['get', 'isDashed']], ['!', ['get', 'isSelected']]],
      layout: { 'line-cap': 'round', 'line-join': 'round' },
      paint: {
        'line-color': ['get', 'color'],
        'line-width': ['get', 'weight'],
        'line-opacity': ['get', 'opacity'],
        'line-offset': offsetExpr
      }
    });
    addLayerSafe({
      id: 'flateu-transit-rail',
      type: 'line',
      source: 'flateu-transit-lines',
      filter: ['all', ['==', ['get', 'mode'], 'rail'], ['!', ['get', 'isSelected']]],
      layout: { 'line-cap': 'round', 'line-join': 'round' },
      paint: {
        'line-color': ['get', 'color'],
        'line-width': ['get', 'weight'],
        'line-opacity': ['get', 'opacity'],
        'line-dasharray': [3.2, 1.8],
        'line-offset': offsetExpr
      }
    });
    addLayerSafe({
      id: 'flateu-transit-tram',
      type: 'line',
      source: 'flateu-transit-lines',
      filter: ['all', ['==', ['get', 'mode'], 'tram'], ['!', ['get', 'isSelected']]],
      layout: { 'line-cap': 'round', 'line-join': 'round' },
      paint: {
        'line-color': ['get', 'color'],
        'line-width': ['get', 'weight'],
        'line-opacity': ['get', 'opacity'],
        'line-dasharray': [2.0, 1.3],
        'line-offset': offsetExpr
      }
    });
    // Dedicated Focus Layers (crisp, NO glow!) rendered cleanly on top of dimmed lines
    addLayerSafe({
      id: 'flateu-transit-focus-casing',
      type: 'line',
      source: 'flateu-transit-lines',
      filter: ['==', ['get', 'isSelected'], true],
      layout: { 'line-cap': 'round', 'line-join': 'round' },
      paint: {
        'line-color': isDark ? '#08080D' : '#FFFFFF',
        'line-width': ['+', ['get', 'weight'], 2.4],
        'line-opacity': 0.88
      }
    });
    addLayerSafe({
      id: 'flateu-transit-focus-solid',
      type: 'line',
      source: 'flateu-transit-lines',
      filter: ['all', ['==', ['get', 'isSelected'], true], ['!', ['get', 'isDashed']]],
      layout: { 'line-cap': 'round', 'line-join': 'round' },
      paint: {
        'line-color': ['get', 'color'],
        'line-width': ['get', 'weight'],
        'line-opacity': 1
      }
    });
    addLayerSafe({
      id: 'flateu-transit-focus-dashed',
      type: 'line',
      source: 'flateu-transit-lines',
      filter: ['all', ['==', ['get', 'isSelected'], true], ['get', 'isDashed']],
      layout: { 'line-cap': 'round', 'line-join': 'round' },
      paint: {
        'line-color': ['get', 'color'],
        'line-width': ['get', 'weight'],
        'line-opacity': 1,
        'line-dasharray': [3.0, 1.6]
      }
    });
    // Wide invisible hit layer for effortless click/hover line selection on the map
    addLayerSafe({
      id: 'flateu-transit-hit',
      type: 'line',
      source: 'flateu-transit-lines',
      layout: { 'line-cap': 'round', 'line-join': 'round' },
      paint: {
        'line-color': '#000000',
        'line-width': 14,
        'line-opacity': 0,
        'line-offset': offsetExpr
      }
    });
    addLayerSafe({
      id: 'flateu-transit-line-labels',
      type: 'symbol',
      source: 'flateu-transit-lines',
      minzoom: 9.5,
      filter: [
        'all',
        ['!', ['get', 'dimmed']],
        ['>=', ['zoom'], ['get', 'labelMinZoom']]
      ],
      layout: {
        'symbol-placement': 'line',
        'symbol-spacing': 210,
        'text-field': ['get', 'id'],
        'text-font': ['Noto Sans Bold'],
        'text-size': ['case', ['get', 'isSelected'], 12, 10.5],
        'text-keep-upright': true,
        'text-rotation-alignment': 'map'
      },
      paint: {
        'text-color': '#FFFFFF',
        'text-halo-color': ['get', 'color'],
        'text-halo-width': 2.2
      }
    });
    addLayerSafe({
      id: 'flateu-stops-circle',
      type: 'circle',
      source: 'flateu-transit-stops',
      filter: ['>=', ['zoom'], ['get', 'stopMinZoom']],
      paint: {
        'circle-radius': [
          'interpolate', ['linear'], ['zoom'],
          10.5, ['*', ['coalesce', ['get', 'baseR'], 3.5], 0.72],
          13.0, ['coalesce', ['get', 'baseR'], 3.5],
          15.5, ['*', ['coalesce', ['get', 'baseR'], 3.5], 1.32]
        ],
        'circle-color': ['case', ['get', 'isInterchange'], isDark ? '#FFFFFF' : '#111116', ['get', 'color']],
        'circle-stroke-color': isDark ? '#0A0A0E' : '#FFFFFF',
        'circle-stroke-width': ['get', 'strokeWidth'],
        'circle-opacity': 0.96
      }
    });
    addLayerSafe({
      id: 'flateu-stop-labels',
      type: 'symbol',
      source: 'flateu-transit-stops',
      minzoom: 11.8,
      filter: ['>=', ['zoom'], ['get', 'labelMinZoom']],
      layout: {
        'text-field': ['get', 'name'],
        'text-font': ['Noto Sans Regular'],
        'text-size': 10.5,
        'text-offset': [0, 1.05],
        'text-anchor': 'top',
        'text-optional': true
      },
      paint: {
        'text-color': isDark ? '#E5E7EB' : '#111827',
        'text-halo-color': isDark ? '#0A0A0E' : '#FFFFFF',
        'text-halo-width': 1.6
      }
    });

    applyTransitStopsVisibility();
    renderActiveLineFocusChip();
    syncCampusMapMarker();

    if (window.FLATEU_VEHICLES_3D) {
      window.FLATEU_VEHICLES_3D.attach(map);
    }
  }

  function applyTransitStopsVisibility() {
    if (!map) return;
    const vis = state.showTransitStops ? 'visible' : 'none';
    if (map.getLayer('flateu-stops-circle')) {
      map.setLayoutProperty('flateu-stops-circle', 'visibility', vis);
    }
    if (map.getLayer('flateu-stop-labels')) {
      map.setLayoutProperty('flateu-stop-labels', 'visibility', vis);
    }
  }

  function clearTransitFocus() {
    state.selectedTransitLines.clear();
    state.activeTransitLineKey = null;
    state.itineraryLineKey = null;
    if ($('transitLinesPopover')) $('transitLinesPopover').classList.add('hidden');
    if (mapActivePopup) mapActivePopup.remove();
    renderActiveLineFocusChip();
    renderTransitControls();
    renderTransitOnMap();
  }

  function renderActiveLineFocusChip() {
    const chip = $('activeLineFocusChip');
    if (!chip) return;
    const focusKey = state.activeTransitLineKey || (state.selectedTransitLines.size === 1 ? Array.from(state.selectedTransitLines)[0] : null);
    if (!focusKey) {
      chip.classList.add('hidden');
      chip.innerHTML = '';
      return;
    }
    const [fMode, ...fRest] = focusKey.split(':');
    const fId = fRest.join(':');
    const data = transitDataByMode[fMode];
    const ln = data && Array.isArray(data.lines) ? data.lines.find((l) => l.id === fId) : null;
    const color = (ln && ln.color) || '#5E62F0';
    const label = ln ? `${ln.id}` : fId;
    let sub = '';
    if (ln && ln.name && ln.name !== ln.id) {
      const parts = String(ln.name).split(/[:–—-]/).map((s) => s.trim()).filter(Boolean);
      const best = parts.find((p) => p.toUpperCase() !== String(ln.id).toUpperCase() && !/^l[íi]nea\s+\S+$/i.test(p));
      if (best) sub = ` · ${best.slice(0, 22)}`;
    }
    chip.innerHTML = `<span class="alf-dot" style="background:${escapeHtml(color)};"></span><span class="alf-label">${escapeHtml(label)}${escapeHtml(sub)}</span><span class="alf-close" aria-hidden="true">✕</span>`;
    chip.classList.remove('hidden');
  }

  function computeCorridorFeatures(items, hasLineFilter) {
    const emitLineSegs = (it, targetArr, color, isReturn, offsetVal) => {
      const segs = isReturn ? (it.returnSegments || []) : (it.segments || []);
      if (!segs.length) return;
      const baseProps = {
        mode: it.mode,
        id: it.id,
        name: it.name,
        color,
        weight: it.weight,
        opacity: it.opacity,
        isDashed: it.isDashed,
        dimmed: it.dimmed,
        isSelected: it.isSelected,
        isReturn,
        labelMinZoom: it.labelMinZoom,
        offsetPx: offsetVal
      };
      segs.forEach((pts) => {
        if (!pts || pts.length < 2) return;
        targetArr.push({
          type: 'Feature',
          geometry: { type: 'LineString', coordinates: pts.map((p) => [p[1], p[0]]) },
          properties: baseProps
        });
      });
    };

    // Fast path when focusing a line: skip edge-splitting so click-to-focus is instant
    if (hasLineFilter) {
      const normalFeatures = [];
      const selectedFeatures = [];
      items.forEach((it) => {
        const targetArr = it.isSelected ? selectedFeatures : normalFeatures;
        emitLineSegs(it, targetArr, it.color, false, 0);
        emitLineSegs(it, targetArr, it.returnColor || it.color, true, 0);
      });
      return normalFeatures.concat(selectedFeatures);
    }

    const GRID = 4000; // ~25m grid for shared road corridors
    const gridKey = (pt) => `${Math.round(pt[0] * GRID)},${Math.round(pt[1] * GRID)}`;
    const edgeKey = (a, b) => (a < b ? `${a}|${b}` : `${b}|${a}`);

    // Stitch contiguous OSM way-segments (~8m tolerance) into continuous polylines so intersections don't pinch
    const stitchSegments = (segs) => {
      if (!Array.isArray(segs) || segs.length <= 1) return segs || [];
      const ptKey = (p) => `${Math.round(p[0] * 12500)},${Math.round(p[1] * 12500)}`;
      const pool = segs.filter((s) => Array.isArray(s) && s.length >= 2).map((s) => s.slice());
      const out = [];
      while (pool.length) {
        let cur = pool.pop();
        let extended = true;
        while (extended) {
          extended = false;
          const tailK = ptKey(cur[cur.length - 1]);
          const headK = ptKey(cur[0]);
          for (let i = pool.length - 1; i >= 0; i--) {
            const cand = pool[i];
            const cHeadK = ptKey(cand[0]);
            const cTailK = ptKey(cand[cand.length - 1]);
            if (cHeadK === tailK) {
              cur = cur.concat(cand.slice(1));
              pool.splice(i, 1); extended = true; break;
            } else if (cTailK === tailK) {
              cur = cur.concat(cand.slice(0, -1).reverse());
              pool.splice(i, 1); extended = true; break;
            } else if (cTailK === headK) {
              cur = cand.slice(0, -1).concat(cur);
              pool.splice(i, 1); extended = true; break;
            } else if (cHeadK === headK) {
              cur = cand.slice(1).reverse().concat(cur);
              pool.splice(i, 1); extended = true; break;
            }
          }
        }
        out.push(cur);
      }
      return out;
    };

    const stitchedByKey = new Map();
    items.forEach((it) => {
      stitchedByKey.set(it.key, {
        ida: stitchSegments(it.segments || []),
        ret: stitchSegments(it.returnSegments || [])
      });
    });

    // Build undirected corridor -> Set(ribbonKey) counting Ida & divergent Vuelta separately
    const corridorSets = new Map();
    const addToCorridors = (segs, rKey) => {
      (segs || []).forEach((pts) => {
        if (!pts || pts.length < 2) return;
        for (let i = 1; i < pts.length; i++) {
          const cA = gridKey(pts[i - 1]);
          const cB = gridKey(pts[i]);
          if (cA === cB) continue;
          const ck = edgeKey(cA, cB);
          let set = corridorSets.get(ck);
          if (!set) { set = new Set(); corridorSets.set(ck, set); }
          set.add(rKey);
        }
      });
    };
    items.forEach((it) => {
      if (it.dimmed) return;
      const st = stitchedByKey.get(it.key);
      addToCorridors(st.ida, `${it.key}|0`);
      addToCorridors(st.ret, `${it.key}|1`);
    });

    const corridorLists = new Map();
    corridorSets.forEach((set, ck) => {
      if (set.size >= 2) {
        corridorLists.set(ck, Array.from(set).sort());
      }
    });

    const normalFeatures = [];
    const selectedFeatures = [];
    const sortedItems = items.slice().sort((a, b) => a.key.localeCompare(b.key));

    const emitSplit = (it, segs, color, isReturn, rKey) => {
      const targetArr = it.isSelected ? selectedFeatures : normalFeatures;
      const baseProps = {
        mode: it.mode,
        id: it.id,
        name: it.name,
        color,
        weight: it.weight,
        opacity: it.opacity,
        isDashed: it.isDashed,
        dimmed: it.dimmed,
        isSelected: it.isSelected,
        isReturn,
        labelMinZoom: it.labelMinZoom
      };

      (segs || []).forEach((pts) => {
        if (!pts || pts.length < 2) return;
        if (it.isSelected) {
          targetArr.push({
            type: 'Feature',
            geometry: { type: 'LineString', coordinates: pts.map((p) => [p[1], p[0]]) },
            properties: Object.assign({ offsetPx: 0 }, baseProps)
          });
          return;
        }

        // Compute raw per-edge offsets using a STABLE geometric axis sign (never flips on diagonals!)
        const rawOffs = [];
        for (let i = 1; i < pts.length; i++) {
          const p0 = pts[i - 1];
          const p1 = pts[i];
          const cA = gridKey(p0);
          const cB = gridKey(p1);
          let off = 0;
          if (cA !== cB) {
            const list = corridorLists.get(edgeKey(cA, cB));
            if (list && list.length >= 2) {
              const idx = list.indexOf(rKey);
              if (idx >= 0) {
                const n = list.length;
                const slot = idx - (n - 1) * 0.5;
                const stepPx = Math.min(2.8, 11.5 / Math.max(2, n));
                const dLng = p1[1] - p0[1];
                const dLat = p1[0] - p0[0];
                const dirSign = Math.abs(dLng) >= Math.abs(dLat) ? (dLng >= 0 ? 1 : -1) : (dLat >= 0 ? 1 : -1);
                off = Math.round(slot * stepPx * dirSign * 100) / 100;
              }
            }
          } else if (rawOffs.length > 0) {
            off = rawOffs[rawOffs.length - 1];
          }
          rawOffs.push(off);
        }

        // Smooth out 1-edge and 2-edge intersection blips so parallel ribbons don't pinch/flicker
        for (let i = 1; i < rawOffs.length - 1; i++) {
          if (rawOffs[i] !== rawOffs[i - 1] && rawOffs[i - 1] === rawOffs[i + 1]) {
            rawOffs[i] = rawOffs[i - 1];
          } else if (i < rawOffs.length - 2 && rawOffs[i] !== rawOffs[i - 1] && rawOffs[i - 1] === rawOffs[i + 2]) {
            rawOffs[i] = rawOffs[i - 1];
            rawOffs[i + 1] = rawOffs[i - 1];
          }
        }

        let runOffset = rawOffs[0] || 0;
        let runCoords = [[pts[0][1], pts[0][0]], [pts[1][1], pts[1][0]]];
        const flushRun = () => {
          if (runCoords.length >= 2) {
            targetArr.push({
              type: 'Feature',
              geometry: { type: 'LineString', coordinates: runCoords },
              properties: Object.assign({ offsetPx: runOffset }, baseProps)
            });
          }
        };
        for (let i = 1; i < rawOffs.length; i++) {
          if (rawOffs[i] === runOffset) {
            runCoords.push([pts[i + 1][1], pts[i + 1][0]]);
          } else {
            flushRun();
            runOffset = rawOffs[i];
            runCoords = [[pts[i][1], pts[i][0]], [pts[i + 1][1], pts[i + 1][0]]];
          }
        }
        flushRun();
      });
    };

    sortedItems.forEach((it) => {
      const st = stitchedByKey.get(it.key);
      emitSplit(it, st.ida, it.color, false, `${it.key}|0`);
      emitSplit(it, st.ret, it.returnColor || it.color, true, `${it.key}|1`);
    });

    return normalFeatures.concat(selectedFeatures);
  }

  function renderTransitOnMap() {
    if (!map) return;
    const lineSrc = map.getSource('flateu-transit-lines');
    const stopSrc = map.getSource('flateu-transit-stops');
    const walkSrc = map.getSource('flateu-walk-radius');
    if (!lineSrc || !stopSrc || !walkSrc) return;

    const zoom = map.getZoom();
    const profile = getActiveCityTransitProfile();
    const availableModes = new Set(profile.modes || ['bus']);
    const hasLineFilter = hasTransitLineFilter();
    const drawOrder = ['bus', 'tram', 'rail', 'metro'];
    const lineItems = [];
    const stopFeatures = [];
    const vehicleLines = [];

    drawOrder.forEach((mode) => {
      if (!availableModes.has(mode) || !state.transitModes[mode]) return;
      const data = transitDataByMode[mode];
      if (!data || !Array.isArray(data.lines)) return;

      data.lines.forEach((ln) => {
        const key = `${mode}:${ln.id}`;
        const isSelected = hasLineFilter && isTransitLineSelected(key);
        const dimmed = hasLineFilter && !isSelected;
        const baseWeight = mode === 'metro' ? 3.8 : mode === 'rail' ? 3.2 : mode === 'tram' ? 2.9 : 2.7;
        const weight = isSelected ? baseWeight + 1.0 : (dimmed ? Math.max(1.6, baseWeight * 0.72) : baseWeight);
        const opacity = dimmed ? 0.18 : (isSelected ? 1 : (mode === 'bus' ? 0.90 : 0.95));
        const isDashed = mode === 'rail' || mode === 'tram';
        const labelMinZoom = isSelected ? 9.5 : (mode === 'metro' || mode === 'rail' ? 11.4 : mode === 'tram' ? 12.2 : 12.8);
        const hasSegs = (Array.isArray(ln.segments) && ln.segments.length) || (Array.isArray(ln.returnSegments) && ln.returnSegments.length);
        const retColor = ln.returnColor || ((window.FLATEU_TRANSIT && window.FLATEU_TRANSIT.darkenHex) ? window.FLATEU_TRANSIT.darkenHex(ln.color || '#5E62F0', 0.34) : (ln.color || '#334155'));

        if (!dimmed && Array.isArray(ln.segments) && ln.segments.length) {
          vehicleLines.push({
            mode,
            id: ln.id,
            color: ln.color || '#5E62F0',
            segments: ln.segments,
            stops: ln.stops || [],
            itinerary: ln.itinerary || [],
            isolated: isSelected
          });
        }

        if (hasSegs) {
          lineItems.push({
            key,
            mode,
            id: ln.id,
            name: ln.name || ln.id,
            color: ln.color || '#5E62F0',
            returnColor: retColor,
            weight,
            opacity,
            isDashed,
            dimmed,
            isSelected,
            labelMinZoom,
            segments: ln.segments || [],
            returnSegments: ln.returnSegments || []
          });
        }
      });

      if (Array.isArray(data.stops)) {
        const stopMinZoom = hasLineFilter
          ? 9.5
          : (mode === 'metro' || mode === 'rail')
            ? 10.2
            : mode === 'tram'
              ? 11.0
              : (data.stops.length <= 60 ? 10.4 : 11.4);
        const maxStops = mode === 'bus' ? 1500 : 1200;
        const drawn = Math.min(data.stops.length, maxStops);
        for (let i = 0; i < drawn; i++) {
          const st = data.stops[i];
          if (hasLineFilter) {
            const matchesLine = (st.lines || []).some((l) => isTransitLineSelected(`${mode}:${l.id}`));
            if (!matchesLine) continue;
          }
          const lineCount = (st.lines || []).length;
          const isInterchange = lineCount >= 2;
          const mainColor = (st.lines && st.lines[0] && st.lines[0].color) || (window.FLATEU_TRANSIT && window.FLATEU_TRANSIT.MODES[mode].defaultColor) || '#5E62F0';
          const baseR = isInterchange ? 5.2 : (mode === 'bus' ? 3.2 : 4.0);
          const stopLabelMinZoom = hasLineFilter ? 11.8 : (mode === 'bus' ? 14.5 : 13.6);

          stopFeatures.push({
            type: 'Feature',
            geometry: { type: 'Point', coordinates: [st.lng, st.lat] },
            properties: {
              mode,
              name: st.name,
              isInterchange,
              color: mainColor,
              baseR,
              stopMinZoom,
              strokeWidth: isInterchange ? 2.1 : 1.4,
              labelMinZoom: stopLabelMinZoom,
              linesJson: JSON.stringify((st.lines || []).slice(0, 12))
            }
          });
        }
      }
    });

    const walkFeatures = [];
    if (state.walkRadiusOrigin) {
      const o = state.walkRadiusOrigin;
      walkFeatures.push({
        type: 'Feature',
        geometry: {
          type: 'Polygon',
          coordinates: [createGeodesicCircleCoords(o.lat, o.lng, o.radius || 800, 64)]
        },
        properties: { name: o.name || 'Parada' }
      });
      walkFeatures.push({
        type: 'Feature',
        geometry: { type: 'Point', coordinates: [o.lng, o.lat] },
        properties: { name: o.name || 'Parada' }
      });
    }

    const allLineFeatures = computeCorridorFeatures(lineItems, hasLineFilter);
    lineSrc.setData({ type: 'FeatureCollection', features: allLineFeatures });
    stopSrc.setData({ type: 'FeatureCollection', features: stopFeatures });
    walkSrc.setData({ type: 'FeatureCollection', features: walkFeatures });
    applyTransitStopsVisibility();
    renderActiveLineFocusChip();
    syncCampusMapMarker();

    if (window.FLATEU_VEHICLES_3D) {
      window.FLATEU_VEHICLES_3D.syncRoutes(vehicleLines, { reducedMotion: state.reducedMotion });
      window.FLATEU_VEHICLES_3D.setEnabled(isMap3D);
    }
  }

  function ensureTransitModeLoaded(city, mode, opts = {}) {
    if (!window.FLATEU_TRANSIT || !city) return Promise.resolve();
    const forceRefresh = typeof opts === 'boolean' ? opts : Boolean(opts.forceRefresh);
    const silent = typeof opts === 'object' && Boolean(opts.silent);
    if (!silent && !state.transitModes[mode]) return Promise.resolve();

    if (!forceRefresh && transitDataByMode[mode] && transitDataByMode[mode].source === 'osm') {
      if (!silent) {
        renderTransitControls();
        renderTransitOnMap();
      }
      return Promise.resolve();
    }

    if (!transitDataByMode[mode]) {
      const fb = window.FLATEU_TRANSIT.getFallbackData(city.id, mode);
      if (fb) transitDataByMode[mode] = fb;
    }

    // If a silent preload is already in flight for this mode, don't abort it; just surface loading UI
    if (!forceRefresh && transitAbortByMode[mode]) {
      if (!silent && state.transitModes[mode]) {
        transitLoadingModes.add(mode);
        renderTransitControls();
        renderTransitOnMap();
      }
      return Promise.resolve();
    }

    const ctrl = new AbortController();
    transitAbortByMode[mode] = ctrl;
    const reqCityId = city.id;
    if (!silent) {
      transitLoadingModes.add(mode);
      renderTransitControls();
      renderTransitOnMap();
    }

    const apiBase = hasLiveBackend() ? getApiBase() : '';
    return window.FLATEU_TRANSIT.fetchTransitLayer(city, mode, apiBase, ctrl.signal)
      .then((res) => {
        if (lastTransitCityId !== reqCityId) return;
        if (res && ((res.lines && res.lines.length > 0) || (res.stops && res.stops.length > 0) || !transitDataByMode[mode])) {
          transitDataByMode[mode] = res;
          if (enrichFlatsWithNearestTransit() && (state.filterNearMetro || state.sortBy === 'metro') && !$('appView').classList.contains('hidden')) {
            renderExplorer({ fromMapMove: true });
          }
        }
      })
      .catch(() => {})
      .finally(() => {
        if (transitAbortByMode[mode] === ctrl) delete transitAbortByMode[mode];
        const wasLoading = transitLoadingModes.delete(mode);
        if (lastTransitCityId === reqCityId && state.selectedCampus) {
          computeCityCommutesForCampus(state.selectedCampus);
          if (!$('appView').classList.contains('hidden')) renderExplorer({ fromMapMove: true });
          if (!$('listingView').classList.contains('hidden') && state.activeListingId != null) {
            renderListingPage({ deferMiniMapMs: 0 });
          }
        }
        if (lastTransitCityId === reqCityId && (wasLoading || state.transitModes[mode])) {
          renderTransitControls();
          renderTransitOnMap();
        }
      });
  }

  function scheduleBackgroundTransitPreload(city, availableModes) {
    clearTimeout(transitPreloadTimer);
    const mySeq = ++transitPreloadSeq;
    const queue = availableModes.filter((m) => !transitDataByMode[m] && !transitAbortByMode[m]);
    if (!queue.length) return;

    const runNext = () => {
      if (mySeq !== transitPreloadSeq || lastTransitCityId !== city.id) return;
      const nextMode = queue.shift();
      if (!nextMode) return;
      if (transitDataByMode[nextMode] && transitDataByMode[nextMode].source === 'osm') {
        transitPreloadTimer = setTimeout(runNext, 60);
        return;
      }
      ensureTransitModeLoaded(city, nextMode, { silent: !state.transitModes[nextMode] }).finally(() => {
        if (mySeq !== transitPreloadSeq || lastTransitCityId !== city.id) return;
        transitPreloadTimer = setTimeout(runNext, 350);
      });
    };
    transitPreloadTimer = setTimeout(runNext, 180);
  }

  function syncTransitLayers(city) {
    if (!city) return;
    const profile = getActiveCityTransitProfile();
    const availableModes = profile.modes || ['bus'];
    const available = new Set(availableModes);

    if (lastTransitCityId !== city.id) {
      clearTransitRequests();
      transitDataByMode = { metro: null, rail: null, tram: null, bus: null };
      state.activeTransitLineKey = null;
      state.selectedTransitLines.clear();
      state.itineraryLineKey = null;
      state.transitLineSearch = '';
      lastTransitCityId = city.id;

      // Auto-activate city's primary mode (e.g., bus in Burgos!) if no available mode is active
      const hasAnyActiveAvailable = availableModes.some((m) => state.transitModes[m]);
      if (!hasAnyActiveAvailable && profile.defaultMode) {
        state.transitModes[profile.defaultMode] = true;
      }
    }
    ['metro', 'rail', 'tram', 'bus'].forEach((mode) => {
      if (available.has(mode) && state.transitModes[mode]) {
        if (!transitDataByMode[mode] && !transitLoadingModes.has(mode)) {
          ensureTransitModeLoaded(city, mode);
        }
      }
    });
    renderTransitControls();
    renderTransitOnMap();

    // Silently preload remaining modes for instant 0ms toggling
    scheduleBackgroundTransitPreload(city, availableModes);
  }

  function openLineItinerary(lineKey, isolate = false) {
    if (!lineKey) return;
    state.itineraryLineKey = lineKey;
    if (isolate) {
      state.selectedTransitLines = new Set([lineKey]);
      state.activeTransitLineKey = lineKey;
    }
    const pop = $('transitLinesPopover');
    if (pop) pop.classList.remove('hidden');
    renderTransitControls();
    renderTransitOnMap();
    fitMapToActiveTransitLine(lineKey);
  }

  function fitMapToActiveTransitLine(lineKey) {
    if (!map || !lineKey || typeof maplibregl === 'undefined') return;
    const [mode, ...rest] = lineKey.split(':');
    const lineId = rest.join(':');
    const data = transitDataByMode[mode];
    const line = data && data.lines ? data.lines.find((l) => l.id === lineId) : null;
    if (!line || !line.segments || !line.segments.length) return;
    const bounds = new maplibregl.LngLatBounds();
    let count = 0;
    line.segments.forEach((seg) => seg.forEach((p) => { bounds.extend([p[1], p[0]]); count++; }));
    if (count >= 2) {
      isProgrammaticMapMove = true;
      const padLeft = (typeof window !== 'undefined' && window.innerWidth > 900) ? 415 : 44;
      map.fitBounds(bounds, {
        padding: { top: 64, right: 56, bottom: 76, left: padLeft },
        maxZoom: 13.8,
        duration: 450
      });
      setTimeout(() => { isProgrammaticMapMove = false; }, 520);
    }
  }

  window.__fpSetWalkRadius = (lat, lng, encodedName) => {
    let name = '';
    try { name = decodeURIComponent(encodedName || ''); } catch { name = String(encodedName || ''); }
    state.walkRadiusOrigin = { lat: Number(lat), lng: Number(lng), radius: 800, name: name || 'Parada' };
    if (mapActivePopup) mapActivePopup.remove();
    if (map) {
      isProgrammaticMapMove = true;
      map.easeTo({ center: [Number(lng), Number(lat)], zoom: Math.max(map.getZoom(), 13.8), duration: 420 });
      setTimeout(() => { isProgrammaticMapMove = false; }, 500);
    }
    renderExplorer({ fromMapMove: true });
  };

  window.__fpFilterStation = (encodedName) => {
    let name = '';
    try { name = decodeURIComponent(encodedName || ''); } catch { name = String(encodedName || ''); }
    state.streetQuery = name;
    if ($('streetFilterInput')) $('streetFilterInput').value = name;
    if (mapActivePopup) mapActivePopup.remove();
    renderExplorer({ fromMapMove: true });
  };

  function makeFlatPinSprite(isDark, isActive) {
    const w = 56;
    const h = 36;
    const cv = document.createElement('canvas');
    cv.width = w;
    cv.height = h;
    const ctx = cv.getContext('2d');
    if (!ctx) return null;

    const x = 3;
    const y = 3;
    const rw = w - 6;
    const rh = h - 6;
    const r = rh / 2;

    ctx.save();
    ctx.shadowColor = isActive ? 'rgba(94, 98, 240, 0.48)' : (isDark ? 'rgba(0, 0, 0, 0.55)' : 'rgba(15, 23, 42, 0.2)');
    ctx.shadowBlur = 4;
    ctx.shadowOffsetY = 1.5;

    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.lineTo(x + rw - r, y);
    ctx.arc(x + rw - r, y + r, r, -Math.PI / 2, Math.PI / 2);
    ctx.lineTo(x + r, y + rh);
    ctx.arc(x + r, y + r, r, Math.PI / 2, -Math.PI / 2);
    ctx.closePath();

    ctx.fillStyle = isActive ? '#5E62F0' : (isDark ? '#1A1A22' : '#FFFFFF');
    ctx.fill();
    ctx.restore();

    ctx.beginPath();
    ctx.moveTo(x + r, y + 0.5);
    ctx.lineTo(x + rw - r, y + 0.5);
    ctx.arc(x + rw - r, y + r, r - 0.5, -Math.PI / 2, Math.PI / 2);
    ctx.lineTo(x + r, y + rh - 0.5);
    ctx.arc(x + r, y + r, r - 0.5, Math.PI / 2, -Math.PI / 2);
    ctx.closePath();
    ctx.lineWidth = 1.25;
    ctx.strokeStyle = isActive ? 'rgba(255, 255, 255, 0.35)' : (isDark ? 'rgba(255, 255, 255, 0.14)' : 'rgba(15, 23, 42, 0.14)');
    ctx.stroke();

    return ctx.getImageData(0, 0, w, h);
  }

  function ensureFlatPinImages(mapInst, isDark) {
    if (!mapInst || !mapInst.getStyle()) return;
    const stretchOpts = {
      pixelRatio: 2,
      stretchX: [[20, 36]],
      stretchY: [[15, 21]],
      content: [12, 6, 44, 30]
    };
    const bgData = makeFlatPinSprite(isDark, false);
    const actData = makeFlatPinSprite(isDark, true);
    if (bgData) {
      try { if (mapInst.hasImage('flateu-pin-bg')) mapInst.removeImage('flateu-pin-bg'); } catch {}
      try { mapInst.addImage('flateu-pin-bg', bgData, stretchOpts); } catch {}
    }
    if (actData) {
      try { if (mapInst.hasImage('flateu-pin-active')) mapInst.removeImage('flateu-pin-active'); } catch {}
      try { mapInst.addImage('flateu-pin-active', actData, stretchOpts); } catch {}
    }
  }

  function ensureFlatPinLayers(forceThemeRefresh = false) {
    if (!map || !map.getStyle()) return;
    const isDark = getEffectiveMapTheme() === 'dark';
    if (forceThemeRefresh || !map.hasImage('flateu-pin-bg') || !map.hasImage('flateu-pin-active')) {
      ensureFlatPinImages(map, isDark);
    }
    const emptyFC = { type: 'FeatureCollection', features: [] };
    if (!map.getSource('flateu-flats-src')) {
      map.addSource('flateu-flats-src', { type: 'geojson', data: emptyFC, tolerance: 0.375 });
    }
    if (!map.getSource('flateu-flat-hover-src')) {
      map.addSource('flateu-flat-hover-src', { type: 'geojson', data: emptyFC });
    }
    if (!map.getLayer('flateu-flats-dots')) {
      map.addLayer({
        id: 'flateu-flats-dots',
        type: 'circle',
        source: 'flateu-flats-src',
        paint: {
          'circle-radius': ['interpolate', ['linear'], ['zoom'], 9, 3, 12, 4.2, 15, 5.5],
          'circle-color': isDark ? '#23232E' : '#FFFFFF',
          'circle-stroke-color': '#5E62F0',
          'circle-stroke-width': 1.6,
          'circle-opacity': 0.95
        }
      });
    } else if (forceThemeRefresh) {
      map.setPaintProperty('flateu-flats-dots', 'circle-color', isDark ? '#23232E' : '#FFFFFF');
    }

    if (!map.getLayer('flateu-flats-pills')) {
      map.addLayer({
        id: 'flateu-flats-pills',
        type: 'symbol',
        source: 'flateu-flats-src',
        layout: {
          'icon-image': 'flateu-pin-bg',
          'icon-text-fit': 'both',
          'icon-text-fit-padding': [3, 8, 3, 8],
          'text-field': ['get', 'priceText'],
          'text-font': ['Noto Sans Bold'],
          'text-size': ['interpolate', ['linear'], ['zoom'], 10, 10.5, 13, 11.5],
          'symbol-sort-key': ['get', 'priceNum'],
          'icon-allow-overlap': false,
          'text-allow-overlap': false,
          'icon-padding': 2
        },
        paint: {
          'text-color': isDark ? '#F5F5F7' : '#0F172A'
        }
      });
    } else if (forceThemeRefresh) {
      map.setPaintProperty('flateu-flats-pills', 'text-color', isDark ? '#F5F5F7' : '#0F172A');
    }

    if (!map.getLayer('flateu-flat-hover-pill')) {
      map.addLayer({
        id: 'flateu-flat-hover-pill',
        type: 'symbol',
        source: 'flateu-flat-hover-src',
        layout: {
          'icon-image': 'flateu-pin-active',
          'icon-text-fit': 'both',
          'icon-text-fit-padding': [4, 10, 4, 10],
          'text-field': ['get', 'priceText'],
          'text-font': ['Noto Sans Bold'],
          'text-size': 12,
          'icon-allow-overlap': true,
          'text-allow-overlap': true
        },
        paint: {
          'text-color': '#FFFFFF'
        }
      });
    }
  }

  function setMapHoveredFlat(aptId) {
    const nextId = (aptId !== null && aptId !== undefined && Number.isFinite(Number(aptId))) ? Number(aptId) : null;
    if (hoveredMapFlatId === nextId) return;
    hoveredMapFlatId = nextId;
    if (!map || !map.getSource('flateu-flat-hover-src')) return;
    const src = map.getSource('flateu-flat-hover-src');
    if (nextId === null) {
      src.setData({ type: 'FeatureCollection', features: [] });
      return;
    }
    const feat = currentMapFeaturesById.get(nextId);
    src.setData({
      type: 'FeatureCollection',
      features: feat ? [feat] : []
    });
  }

  function openFlatMapPopup(aptId) {
    if (!map || !mapActivePopup) return;
    const a = flatsById.get(Number(aptId));
    if (!a) return;
    const effPln = effectiveMonthlyPln(a);
    const title = a.display_title || a.name;
    const html = `
      <div>
        <img class="map-pop-img" src="${escapeHtml(a.cover || '')}" alt="${escapeHtml(title)}">
        <div style="font-weight:700;font-size:0.84rem;margin-bottom:4px;">${escapeHtml(title)}</div>
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
          <span class="num" style="color:var(--emerald);font-weight:800;">${fmtMoneyFromPln(effPln)}</span>
          <span class="num" style="font-size:0.74rem;color:var(--text-secondary);">${fmtArea(a.area_m2)} · ${escapeHtml(a.platform_key || '')}</span>
        </div>
        <button type="button" class="pill-btn primary-solid" style="width:100%;justify-content:center;" onclick="window.__fpOpenListing(${a.id})">${t('viewDetails')}</button>
      </div>
    `;
    if (mapHoverPopup) mapHoverPopup.remove();
    mapActivePopup.setLngLat([a.lng, a.lat]).setHTML(html).addTo(map);
  }

  function syncFlatPinsOnMap(allCityList) {
    const list = Array.isArray(allCityList) ? allCityList : pendingMapFlats;
    pendingMapFlats = list;
    const nextMap = new Map();
    for (let i = 0; i < list.length; i++) {
      const a = list[i];
      if (a && isFinite(a.lat) && isFinite(a.lng)) nextMap.set(a.id, a);
    }
    flatsById = nextMap;

    if (!map || !map.getStyle()) return;
    ensureFlatPinLayers(false);
    const src = map.getSource('flateu-flats-src');
    if (!src) return;
    const n = list.length;
    const sample = n ? [
      `${list[0].id}:${effectiveMonthlyPln(list[0])}`,
      `${list[n >> 1].id}:${effectiveMonthlyPln(list[n >> 1])}`,
      `${list[n - 1].id}:${effectiveMonthlyPln(list[n - 1])}`
    ].join(',') : '';
    const sig = `${state.cityId}|${state.curr}|${state.perPerson ? 1 : 0}|${state.people}|${fmtIsoDate(state.checkIn)}|${fmtIsoDate(state.checkOut)}|${getEffectiveMapTheme()}|${n}|${sample}`;
    if (sig === lastMapFlatsSig && currentMapFeaturesById.size === nextMap.size && nextMap.size > 0) return;
    lastMapFlatsSig = sig;

    currentMapFeaturesById = new Map();
    const features = [];
    for (let i = 0; i < n; i++) {
      const a = list[i];
      if (!a || !isFinite(a.lat) || !isFinite(a.lng)) continue;
      const effPln = effectiveMonthlyPln(a);
      const feat = {
        type: 'Feature',
        geometry: { type: 'Point', coordinates: [a.lng, a.lat] },
        properties: {
          aptId: a.id,
          priceText: fmtMoneyFromPln(effPln),
          priceNum: effPln
        }
      };
      currentMapFeaturesById.set(a.id, feat);
      features.push(feat);
    }
    src.setData({ type: 'FeatureCollection', features });
    if (hoveredMapFlatId !== null) {
      const hFeat = currentMapFeaturesById.get(hoveredMapFlatId);
      const hSrc = map.getSource('flateu-flat-hover-src');
      if (hSrc) hSrc.setData({ type: 'FeatureCollection', features: hFeat ? [hFeat] : [] });
    }
  }

  function initOrUpdateMap(allCityList, opts = {}) {
    const mapEl = $('map');
    if (!mapEl || typeof maplibregl === 'undefined') return;
    const city = CITIES.find((c) => c.id === state.cityId) || CITIES[0];
    const effMapTheme = getEffectiveMapTheme();

    if (!map) {
      try {
        map = new maplibregl.Map({
          container: 'map',
          style: buildFlatEuMapStyle(effMapTheme, state.lang),
          center: [city.lng, city.lat],
          zoom: 11.0,
          minZoom: 2,
          maxZoom: 19,
          pixelRatio: Math.min(window.devicePixelRatio || 1, 1.5),
          fadeDuration: 100,
          maxTileCacheSize: 48,
          antialias: false,
          attributionControl: false
        });
      } catch (err) {
        console.error('FlatEU map init error:', err);
        return;
      }

      map.addControl(new maplibregl.AttributionControl({ compact: true, customAttribution: 'FlatEU' }), 'bottom-right');
      map.addControl(new maplibregl.NavigationControl({ showCompass: false, showZoom: true }), 'bottom-right');
      const collapseAttrib = () => {
        const attr = mapEl.querySelector('.maplibregl-ctrl-attrib');
        if (attr) {
          attr.classList.remove('maplibregl-compact-show');
          if (attr.tagName === 'DETAILS') attr.removeAttribute('open');
        }
      };
      setTimeout(collapseAttrib, 0);
      map.once('load', collapseAttrib);

      mapHoverPopup = new maplibregl.Popup({
        closeButton: false,
        closeOnClick: false,
        className: 'flateu-tip-popup',
        offset: 12
      });
      mapActivePopup = new maplibregl.Popup({
        closeButton: true,
        closeOnClick: true,
        className: 'flateu-card-popup',
        offset: 14,
        maxWidth: '260px'
      });

      lastMapTheme = effMapTheme;
      lastMapLang = state.lang;
      lastMapCityId = city.id;
      state.mapBounds = map.getBounds();
      state.mapZoom = map.getZoom();

      map.on('style.load', () => {
        ensureTransitSourcesAndLayers();
        renderTransitOnMap();
        lastMapFlatsSig = '';
        ensureFlatPinLayers(true);
        syncFlatPinsOnMap(pendingMapFlats);
      });

      let hoveringStop = false;
      let hoveringFlat = false;
      let lastCardHoverEl = null;
      const clearFlatHover = () => {
        hoveringFlat = false;
        setMapHoveredFlat(null);
        if (lastCardHoverEl) { lastCardHoverEl.classList.remove('hovered'); lastCardHoverEl = null; }
        if (!hoveringStop) map.getCanvas().style.cursor = '';
      };

      ['flateu-flats-pills', 'flateu-flats-dots'].forEach((layerId) => {
        map.on('mousemove', layerId, (e) => {
          if (!e.features || !e.features.length) return;
          const aid = Number((e.features[0].properties || {}).aptId);
          if (!Number.isFinite(aid)) return;
          hoveringFlat = true;
          map.getCanvas().style.cursor = 'pointer';
          if (mapHoverPopup) mapHoverPopup.remove();
          setMapHoveredFlat(aid);
          const cardEl = $('card-' + aid);
          if (lastCardHoverEl && lastCardHoverEl !== cardEl) lastCardHoverEl.classList.remove('hovered');
          if (cardEl) { cardEl.classList.add('hovered'); lastCardHoverEl = cardEl; }
        });
        map.on('mouseleave', layerId, clearFlatHover);
        map.on('click', layerId, (e) => {
          if (!e.features || !e.features.length) return;
          const aid = Number((e.features[0].properties || {}).aptId);
          if (Number.isFinite(aid)) openFlatMapPopup(aid);
        });
      });

      map.on('mousemove', 'flateu-stops-circle', (e) => {
        if (hoveringFlat || !e.features || !e.features.length) return;
        hoveringStop = true;
        map.getCanvas().style.cursor = 'pointer';
        const feat = e.features[0];
        const props = feat.properties || {};
        let lines = [];
        try { lines = JSON.parse(props.linesJson || '[]'); } catch {}
        const badgesHtml = lines.map((l) => {
          const ink = isLightColor(l.color) ? 'dark-ink' : '';
          return `<span class="st-line-badge ${ink}" style="background:${escapeHtml(l.color)};">${escapeHtml(l.id)}</span>`;
        }).join('');
        const html = `<div class="st-tip-name">${escapeHtml(props.name || '')}</div>${badgesHtml ? `<div style="display:flex;flex-wrap:wrap;gap:3px;">${badgesHtml}</div>` : ''}`;
        mapHoverPopup.setLngLat(feat.geometry.coordinates).setHTML(html).addTo(map);
      });
      map.on('mouseleave', 'flateu-stops-circle', () => {
        hoveringStop = false;
        map.getCanvas().style.cursor = '';
        mapHoverPopup.remove();
      });
      map.on('click', 'flateu-stops-circle', (e) => {
        if (!e.features || !e.features.length) return;
        const feat = e.features[0];
        const props = feat.properties || {};
        const coords = feat.geometry.coordinates;
        const lng = coords[0];
        const lat = coords[1];
        let lines = [];
        try { lines = JSON.parse(props.linesJson || '[]'); } catch {}
        const isInterchange = props.isInterchange === true || props.isInterchange === 'true';
        const badgesHtml = lines.map((l) => {
          const ink = isLightColor(l.color) ? 'dark-ink' : '';
          return `<span class="st-line-badge ${ink}" style="background:${escapeHtml(l.color)};">${escapeHtml(l.id)}</span>`;
        }).join('');
        const safeNameJs = encodeURIComponent(props.name || '');
        const popupHtml = `
          <div>
            <div class="st-pop-hdr">${escapeHtml(props.name || '')}</div>
            <div class="st-pop-sub">${escapeHtml(formatModeLabel(props.mode || 'metro'))}${isInterchange ? ' · Intercambiador' : ''}</div>
            ${badgesHtml ? `<div class="st-pop-badges">${badgesHtml}</div>` : ''}
            <div class="st-pop-actions">
              <button type="button" class="st-pop-btn primary" onclick="window.__fpSetWalkRadius(${lat}, ${lng}, '${safeNameJs}')">Radio 10 min</button>
              <button type="button" class="st-pop-btn" onclick="window.__fpFilterStation('${safeNameJs}')">Filtrar</button>
            </div>
          </div>
        `;
        mapHoverPopup.remove();
        mapActivePopup.setLngLat(coords).setHTML(popupHtml).addTo(map);
      });

      window.__fpPickLine = (encodedKey) => {
        let key = '';
        try { key = decodeURIComponent(encodedKey || ''); } catch { key = String(encodedKey || ''); }
        if (mapActivePopup) mapActivePopup.remove();
        if (!key) return;
        if (state.selectedTransitLines.size === 1 && state.selectedTransitLines.has(key)) {
          clearTransitFocus();
        } else {
          openLineItinerary(key, true);
        }
      };

      const lineHitLayers = [
        'flateu-transit-hit',
        'flateu-transit-line-labels',
        'flateu-transit-solid',
        'flateu-transit-rail',
        'flateu-transit-tram',
        'flateu-transit-focus-solid',
        'flateu-transit-focus-dashed'
      ];
      lineHitLayers.forEach((layerId) => {
        map.on('mousemove', layerId, (e) => {
          if (hoveringStop || !e.features || !e.features.length) return;
          const props = e.features[0].properties || {};
          map.getCanvas().style.cursor = 'pointer';
          const isRet = props.isReturn === true || props.isReturn === 'true';
          const isDimmed = props.dimmed === true || props.dimmed === 'true';
          const hintTxt = isDimmed ? 'Click para enfocar esta línea' : (props.isSelected === true || props.isSelected === 'true') ? 'Click para mostrar todas' : 'Click para enfocar y ver itinerario';
          const retTag = isRet ? ' · Vuelta' : '';
          const html = `<div class="st-tip-name">${escapeHtml(formatModeLabel(props.mode || 'metro'))} ${escapeHtml(props.id || '')}${retTag}</div><div style="font-size:0.69rem;color:var(--text-secondary);">${escapeHtml(props.name || '')}</div><div style="font-size:0.65rem;color:var(--brand-indigo-light);margin-top:2px;">${hintTxt}</div>`;
          mapHoverPopup.setLngLat(e.lngLat).setHTML(html).addTo(map);
        });
        map.on('mouseleave', layerId, () => {
          if (!hoveringStop) {
            map.getCanvas().style.cursor = '';
            mapHoverPopup.remove();
          }
        });
      });

      map.on('click', (e) => {
        const flatLayers = ['flateu-flats-pills', 'flateu-flats-dots'].filter((id) => map.getLayer(id));
        if (flatLayers.length && map.queryRenderedFeatures(e.point, { layers: flatLayers }).length > 0) return;

        const stopLayers = map.getLayer('flateu-stops-circle') ? ['flateu-stops-circle'] : [];
        if (stopLayers.length && map.queryRenderedFeatures(e.point, { layers: stopLayers }).length > 0) return;

        const qLayers = lineHitLayers.filter((id) => map.getLayer(id));
        const box = [[e.point.x - 10, e.point.y - 10], [e.point.x + 10, e.point.y + 10]];
        const hits = qLayers.length ? map.queryRenderedFeatures(box, { layers: qLayers }) : [];
        if (!hits.length) {
          if (hasTransitLineFilter()) clearTransitFocus();
          return;
        }
        const seen = new Map();
        hits.forEach((f) => {
          const p = f.properties || {};
          if (!p.id) return;
          const k = `${p.mode || 'metro'}:${p.id}`;
          if (!seen.has(k)) {
            seen.set(k, { key: k, id: p.id, mode: p.mode || 'metro', color: p.color || '#5E62F0', name: p.name || p.id });
          }
        });
        const unique = Array.from(seen.values());
        if (unique.length === 1) {
          const k = unique[0].key;
          if (state.selectedTransitLines.size === 1 && state.selectedTransitLines.has(k)) {
            clearTransitFocus();
          } else {
            openLineItinerary(k, true);
          }
        } else if (unique.length >= 2 && mapActivePopup) {
          const chipsHtml = unique.slice(0, 12).map((ln) => {
            const ink = isLightColor(ln.color) ? 'dark-ink' : '';
            return `<button type="button" class="transit-line-chip ${ink}" style="background:${escapeHtml(ln.color)};" onclick="window.__fpPickLine('${encodeURIComponent(ln.key)}')" title="${escapeHtml(ln.name)}">${escapeHtml(ln.id)}</button>`;
          }).join('');
          mapHoverPopup.remove();
          mapActivePopup.setLngLat(e.lngLat).setHTML(`<div class="line-picker-pop"><div class="line-picker-title">Elige una línea</div><div class="line-picker-grid">${chipsHtml}</div></div>`).addTo(map);
        }
      });

      const onMapViewportChange = () => {
        if (!map) return;
        state.mapBounds = map.getBounds();
        state.mapZoom = map.getZoom();
        isMap3D = map.getPitch() > 10;
        sync3dToggleBtn();
        if (window.FLATEU_VEHICLES_3D) {
          window.FLATEU_VEHICLES_3D.setEnabled(isMap3D && state.viewMode !== 'grid' && !$('appView').classList.contains('hidden'));
        }
        if (state.filterByMapBounds && $('mapBoundsLabel') && !$('mapBoundsToggleBtn').classList.contains('narrowed')) {
          $('mapBoundsLabel').textContent = `Filtrar zona · Z${Math.round(state.mapZoom || 12)}`;
        }
        // Transit lines & stops are native GPU-tiled MapLibre layers — never rebuild on pan/zoom!

        if (!isProgrammaticMapMove && state.filterByMapBounds && !$('appView').classList.contains('hidden')) {
          clearTimeout(mapMoveTimer);
          mapMoveTimer = setTimeout(() => {
            renderExplorer({ fromMapMove: true });
          }, 180);
        }
      };
      map.on('moveend', onMapViewportChange);
      map.on('zoomend', onMapViewportChange);

      if (typeof ResizeObserver !== 'undefined') {
        if (mapResizeObserver) mapResizeObserver.disconnect();
        mapResizeObserver = new ResizeObserver(() => {
          if (map) map.resize();
        });
        mapResizeObserver.observe(mapEl);
      }
    }

    refreshMapStyleIfNeeded();

    if (lastMapCityId !== city.id && !opts.fromMapMove) {
      state.mapBounds = null;
      state.walkRadiusOrigin = null;
      state.activeTransitLineKey = null;
      state.selectedTransitLines.clear();
      state.itineraryLineKey = null;
      isMap3D = false;
      sync3dToggleBtn();
      if (window.FLATEU_VEHICLES_3D) window.FLATEU_VEHICLES_3D.setEnabled(false);
      isProgrammaticMapMove = true;
      map.jumpTo({ center: [city.lng, city.lat], zoom: 11.0, pitch: 0, bearing: 0 });
      lastMapCityId = city.id;
      state.mapBounds = map.getBounds();
      state.mapZoom = map.getZoom();
      setTimeout(() => { isProgrammaticMapMove = false; }, 350);
    }

    syncTransitLayers(city);
    syncFlatPinsOnMap(allCityList);
  }

  function syncFilterButtons() {
    $('f4rBtn').classList.toggle('active', state.filterSalon4r);
    $('fNoCommBtn').classList.toggle('active', state.filterNoComm);
    $('fNearMetroBtn').classList.toggle('active', state.filterNearMetro);
    $('fDwBtn').classList.toggle('active', state.filterDishwasher);
    $('fWashBtn').classList.toggle('active', state.filterWasher);
    if ($('fFurnishedBtn')) $('fFurnishedBtn').classList.toggle('active', state.filterFurnished);
    if ($('fHideSeenBtn')) $('fHideSeenBtn').classList.toggle('active', state.filterHideSeen);
    if ($('fOnlyNewBtn')) $('fOnlyNewBtn').classList.toggle('active', state.filterOnlyNew);
    if ($('fPriceDropBtn')) $('fPriceDropBtn').classList.toggle('active', state.filterPriceDrop);
    if ($('gNoCommBtn')) $('gNoCommBtn').classList.toggle('active', state.filterNoComm);
    if ($('gDwBtn')) $('gDwBtn').classList.toggle('active', state.filterDishwasher);
    if ($('gWashBtn')) $('gWashBtn').classList.toggle('active', state.filterWasher);
    if ($('gFurnishedBtn')) $('gFurnishedBtn').classList.toggle('active', state.filterFurnished);
    renderPlatformFilterGroup();
    renderRoomsGroupHTML('drawerRoomsGroup');
    renderRoomsGroupHTML('guestsRoomsGroup');
    syncBudgetInputs();
    updateSearchSummaries();

    const activeCount = [
      state.filterSalon4r, state.filterNoComm, state.filterNearMetro,
      state.filterDishwasher, state.filterWasher, state.filterFurnished,
      state.filterHideSeen, state.filterOnlyNew, state.filterPriceDrop,
      state.bedroomsOnly, Boolean(state.selectedCampus),
      state.minRooms > 0, state.minArea > 0, state.maxArea > 0
    ].filter(Boolean).length + state.filterPlatforms.size;

    if ($('drawerBedroomsOnlyCheck')) $('drawerBedroomsOnlyCheck').checked = Boolean(state.bedroomsOnly);
    if ($('landBedroomsOnlyCheck')) $('landBedroomsOnlyCheck').checked = Boolean(state.bedroomsOnly);
    if ($('drawerApplyFiltersBtn')) {
      const cnt = getFilteredFlats({ ignoreMapBounds: true }).length;
      $('drawerApplyFiltersBtn').textContent = `Mostrar ${cnt} pisos`;
    }

    $('activeFilterCount').textContent = String(activeCount);
    $('activeFilterCount').classList.toggle('hidden', activeCount === 0);
    $('openFiltersBtn').classList.toggle('active', activeCount > 0);
  }

  function renderExplorer(opts = {}) {
    $('favCountBadge').textContent = String(state.favs.size);
    $('favFilterBtn').setAttribute('aria-pressed', String(state.filterFavsOnly));
    syncFilterButtons();

    const city = CITIES.find((c) => c.id === state.cityId) || CITIES[0];
    const banner = $('upcomingCityBanner');
    if (banner) banner.classList.add('hidden');

    const effMinRooms = getEffectiveMinRooms();
    const maxPerSearch = state.maxEur >= 9000 ? 0 : Math.round(state.maxEur * (state.perPerson ? state.people : 1));
    if (!state.partnerLinks || !state.partnerLinks.length || !hasLiveBackend()) {
      state.partnerLinks = buildStaticPartnerLinks(city, maxPerSearch, effMinRooms);
    }

    const layout = $('explorerLayout');
    layout.classList.toggle('view-grid', state.viewMode === 'grid');
    layout.classList.toggle('view-map', state.viewMode === 'map');
    ['Split', 'Grid', 'Map'].forEach((v) => $('v' + v + 'Btn').classList.toggle('active', state.viewMode === v.toLowerCase()));

    const baseList = getFilteredFlats({ ignoreMapBounds: true });
    state.totalCityFilteredCount = baseList.length;
    const list = getFilteredFlats();
    const narrowed = Boolean(state.filterByMapBounds && baseList.length > 0 && list.length < baseList.length);

    if ($('mapBoundsToggleBtn')) {
      $('mapBoundsToggleBtn').classList.toggle('active', state.filterByMapBounds);
      $('mapBoundsToggleBtn').classList.toggle('narrowed', narrowed);
      $('mapBoundsToggleBtn').setAttribute('aria-pressed', String(state.filterByMapBounds));
    }
    if ($('mapBoundsLabel')) {
      if (!state.filterByMapBounds) {
        $('mapBoundsLabel').textContent = 'Toda la ciudad';
      } else if (narrowed) {
        $('mapBoundsLabel').textContent = `${list.length} / ${baseList.length} en zona`;
      } else {
        $('mapBoundsLabel').textContent = `Filtrar zona · Z${Math.round(state.mapZoom || 12)}`;
      }
    }
    if ($('walkRadiusChip')) {
      if (state.walkRadiusOrigin) {
        $('walkRadiusChip').classList.remove('hidden');
        $('walkRadiusChip').textContent = `≤10 min · ${state.walkRadiusOrigin.name} ✕`;
      } else {
        $('walkRadiusChip').classList.add('hidden');
        $('walkRadiusChip').textContent = '';
      }
    }
    if ($('setMapBoundsFilterCheck')) $('setMapBoundsFilterCheck').checked = state.filterByMapBounds;
    if ($('setShowTransitStopsCheck')) $('setShowTransitStopsCheck').checked = state.showTransitStops;

    const showPortalList = !state.isScraping && baseList.length === 0 && !state.walkRadiusOrigin && state.partnerLinks && state.partnerLinks.length > 0;
    const partnerStrip = $('partnerLinksStrip');

    if (showPortalList) {
      setDigitText($('resultsCountVal'), state.partnerLinks.length);
      if ($('resultsCountLbl')) $('resultsCountLbl').textContent = 'portales';
      if (partnerStrip) {
        partnerStrip.classList.add('hidden');
        partnerStrip.innerHTML = '';
      }
      const budgetTag = maxPerSearch > 0 ? `≤ ${eurToCurr(maxPerSearch)} ${CURR_SYMBOLS[state.curr] || '€'}/mes` : 'Sin límite';
      const roomTag = effMinRooms >= 2 ? `${effMinRooms}+ hab.` : '1+ hab.';
      const typeKey = 'type' + state.propertyType.charAt(0).toUpperCase() + state.propertyType.slice(1);
      const cityName = getCityDisplayName(city);
      const noteHtml = !hasLiveBackend()
        ? `${escapeHtml(t(typeKey))} · ${escapeHtml(budgetTag)} · ${escapeHtml(roomTag)} · Modo estático · <button type="button" class="inline-link-btn" id="openServerSettingsBtn">Conectar servidor</button>`
        : `${escapeHtml(t(typeKey))} · ${escapeHtml(budgetTag)} · ${escapeHtml(roomTag)} · <button type="button" class="inline-link-btn" id="openServerSettingsBtn">Configurar servidor</button>`;

      $('cardsGrid').innerHTML = `
        <div class="static-portals-wrap">
          <div class="static-portals-hdr">
            <h2 class="static-portals-title">${svgFlag(city ? city.cc : 'EU')}<span>Portales en ${escapeHtml(cityName)}</span></h2>
            <div style="display:flex;gap:6px;flex-wrap:wrap;">
              <button type="button" class="pill-btn" id="shareSearchBtn">Compartir</button>
              <button type="button" class="pill-btn" id="copyPortalLinksBtn">Copiar enlaces</button>
            </div>
          </div>
          <p class="static-portals-note">${noteHtml}</p>
          <div class="portal-list">
            ${state.partnerLinks.map((lnk) => {
              const isEu = CORE_EU_PLATFORMS.includes(lnk.name) || lnk.name === 'Erasmusu';
              const cat = isEu ? 'Erasmus / media estancia' : 'Portal local';
              return `
                <a class="portal-row" href="${escapeHtml(lnk.url)}" target="_blank" rel="noopener noreferrer">
                  <span class="portal-row-left">
                    <span class="portal-row-logo">${getPortalLogoSVG(lnk.name)}</span>
                    <span class="portal-row-meta num">${cat} · ${escapeHtml(budgetTag)} · ${escapeHtml(roomTag)}</span>
                  </span>
                  <span class="portal-row-arrow" aria-hidden="true">↗</span>
                </a>
              `;
            }).join('')}
          </div>
        </div>
      `;
      if ($('openServerSettingsBtn')) {
        $('openServerSettingsBtn').onclick = () => {
          if ($('appSettingsBtn')) $('appSettingsBtn').click();
          const srvTab = document.querySelector('[data-settings-tab="server"]');
          if (srvTab) srvTab.click();
        };
      }
      if ($('shareSearchBtn')) {
        $('shareSearchBtn').onclick = async (ev) => {
          const btn = ev.currentTarget;
          const shareUrl = `${location.origin}${location.pathname}${buildShareableExploreHash()}`;
          try { await navigator.clipboard.writeText(shareUrl); } catch {
            const ta = document.createElement('textarea');
            ta.value = shareUrl;
            ta.style.position = 'fixed';
            ta.style.opacity = '0';
            document.body.appendChild(ta);
            ta.select();
            try { document.execCommand('copy'); } catch {}
            document.body.removeChild(ta);
          }
          btn.classList.add('active');
          btn.textContent = '¡Enlace copiado!';
          setTimeout(() => { btn.classList.remove('active'); btn.textContent = 'Compartir'; }, 1600);
        };
      }
      if ($('copyPortalLinksBtn')) {
        $('copyPortalLinksBtn').onclick = async (ev) => {
          const btn = ev.currentTarget;
          const text = `FlatEU · ${cityName} (${budgetTag}, ${roomTag})\n` +
            state.partnerLinks.map((l) => `• ${l.name}: ${l.url}`).join('\n');
          try {
            await navigator.clipboard.writeText(text);
          } catch {
            const ta = document.createElement('textarea');
            ta.value = text;
            ta.style.position = 'fixed';
            ta.style.opacity = '0';
            document.body.appendChild(ta);
            ta.select();
            try { document.execCommand('copy'); } catch {}
            document.body.removeChild(ta);
          }
          btn.classList.add('active');
          btn.textContent = '¡Copiado!';
          setTimeout(() => {
            btn.classList.remove('active');
            btn.textContent = 'Copiar enlaces';
          }, 1600);
        };
      }
    } else {
      setDigitText($('resultsCountVal'), list.length);
      if ($('resultsCountLbl')) $('resultsCountLbl').textContent = narrowed ? `de ${baseList.length}` : t('resultsCount');

      if (partnerStrip) {
        if (state.partnerLinks && state.partnerLinks.length > 0 && !state.isScraping) {
          partnerStrip.classList.remove('hidden');
          partnerStrip.innerHTML = `
            <span class="partner-links-label">${tFallback('partnerLinksTitle', 'Buscar también directamente en portales locales')}</span>
            <div class="partner-links-row">
              ${state.partnerLinks.map((lnk) => `
                <a class="partner-link-chip" href="${lnk.url}" target="_blank" rel="noopener noreferrer" title="${lnk.name}">
                  <span class="partner-link-logo">${getPortalLogoSVG(lnk.name)}</span>
                  <span class="partner-link-ext" aria-hidden="true">↗</span>
                </a>
              `).join('')}
            </div>
          `;
        } else {
          partnerStrip.classList.add('hidden');
          partnerStrip.innerHTML = '';
        }
      }

      if (state.isScraping) {
        $('cardsGrid').innerHTML = Array.from({ length: 6 }, () => `
          <div class="skeleton-card">
            <div class="skel-box" style="height:205px;"></div>
            <div style="padding:14px;display:flex;flex-direction:column;gap:10px;">
              <div class="skel-box" style="height:22px;width:55%;border-radius:6px;"></div>
              <div class="skel-box" style="height:16px;width:85%;border-radius:6px;"></div>
              <div class="skel-box" style="height:14px;width:65%;border-radius:6px;"></div>
            </div>
          </div>
        `).join('');
      } else if (list.length === 0 && baseList.length > 0) {
        $('cardsGrid').innerHTML = `
          <div class="map-zone-empty-card">
            <h3>No hay pisos en esta zona</h3>
            <p>Hay <strong class="num">${baseList.length}</strong> pisos que cumplen tus filtros en el resto de ${escapeHtml(getCityDisplayName(city))}.</p>
            <button type="button" class="pill-btn primary-solid" id="zoomOutCityBtn">Ver toda la ciudad</button>
          </div>
        `;
        if ($('zoomOutCityBtn')) {
          $('zoomOutCityBtn').onclick = () => {
            state.walkRadiusOrigin = null;
            isMap3D = false;
            sync3dToggleBtn();
            if (map) {
              isProgrammaticMapMove = true;
              map.easeTo({ center: [city.lng, city.lat], zoom: 11.5, pitch: 0, bearing: 0, duration: 350 });
              state.mapBounds = map.getBounds();
              state.mapZoom = map.getZoom();
              setTimeout(() => { isProgrammaticMapMove = false; }, 420);
            }
            renderExplorer();
          };
        }
      } else if (list.length === 0) {
        $('cardsGrid').innerHTML = `
          <div style="grid-column:1/-1;padding:40px 20px;text-align:center;background:var(--bg-card);border-radius:16px;">
            <p style="color:var(--text-secondary);margin-bottom:14px;">${t('noResults')}</p>
            <button type="button" class="pill-btn primary-solid" id="resetAllBtn">${t('resetFilters')}</button>
          </div>
        `;
        if ($('resetAllBtn')) $('resetAllBtn').onclick = resetFilters;
      } else {
        renderCardsBatchInitial(list);
      }
    }

    updateCompareDock();
    initOrUpdateMap(baseList, opts);
    if (map && !opts.fromMapMove) setTimeout(() => map.resize(), 60);
  }

  function disconnectCardsObserver() {
    if (cardsSentinelObserver) {
      cardsSentinelObserver.disconnect();
      cardsSentinelObserver = null;
    }
  }

  function appendNextCardBatch() {
    const grid = $('cardsGrid');
    if (!grid || renderedCardCount >= renderedCardList.length) {
      disconnectCardsObserver();
      const s = $('cardsLoadMoreSentinel');
      if (s) s.remove();
      return;
    }
    const nextEnd = Math.min(renderedCardList.length, renderedCardCount + CARDS_BATCH_SIZE);
    const chunkHtml = renderedCardList.slice(renderedCardCount, nextEnd).map((a) => renderAptCardHTML(a, false)).join('');
    renderedCardCount = nextEnd;
    const sentinel = $('cardsLoadMoreSentinel');
    if (sentinel) {
      sentinel.insertAdjacentHTML('beforebegin', chunkHtml);
      if (renderedCardCount >= renderedCardList.length) {
        sentinel.remove();
        disconnectCardsObserver();
      }
    } else {
      grid.insertAdjacentHTML('beforeend', chunkHtml);
      disconnectCardsObserver();
    }
    hydrateCardCornerContrast(grid);
  }

  function renderCardsBatchInitial(list) {
    const grid = $('cardsGrid');
    if (!grid) return;
    disconnectCardsObserver();
    renderedCardList = list || [];
    const firstEnd = Math.min(renderedCardList.length, CARDS_BATCH_SIZE);
    renderedCardCount = firstEnd;
    const html = renderedCardList.slice(0, firstEnd).map((a, idx) => renderAptCardHTML(a, idx < 12)).join('');
    const hasMore = renderedCardCount < renderedCardList.length;
    grid.innerHTML = hasMore
      ? `${html}<div id="cardsLoadMoreSentinel" style="grid-column:1/-1;height:1px;" aria-hidden="true"></div>`
      : html;
    hydrateCardCornerContrast(grid);
    if (hasMore && typeof IntersectionObserver !== 'undefined') {
      const sentinel = $('cardsLoadMoreSentinel');
      if (sentinel) {
        cardsSentinelObserver = new IntersectionObserver((entries) => {
          if (entries.some((en) => en.isIntersecting)) {
            appendNextCardBatch();
          }
        }, {
          root: $('cardsPane') || null,
          rootMargin: '650px'
        });
        cardsSentinelObserver.observe(sentinel);
      }
    }
  }

  function applyViewMode(nextMode) {
    const prevMode = state.viewMode;
    if (prevMode === nextMode) return;
    state.viewMode = nextMode;
    const layout = $('explorerLayout');
    if (layout) {
      layout.classList.toggle('view-grid', nextMode === 'grid');
      layout.classList.toggle('view-map', nextMode === 'map');
    }
    ['Split', 'Grid', 'Map'].forEach((v) => {
      const btn = $('v' + v + 'Btn');
      if (btn) btn.classList.toggle('active', nextMode === v.toLowerCase());
    });
    if (nextMode === 'grid') {
      if (window.FLATEU_VEHICLES_3D) window.FLATEU_VEHICLES_3D.setEnabled(false);
    } else {
      requestAnimationFrame(() => {
        if (map) {
          try { map.resize(); } catch {}
        }
        if (window.FLATEU_VEHICLES_3D) {
          window.FLATEU_VEHICLES_3D.setEnabled(isMap3D && !$('appView').classList.contains('hidden'));
        }
      });
    }
    // Only re-render cards if map bounds filtering toggles between grid (unbounded) and split (bounded)
    if (state.filterByMapBounds && (prevMode === 'grid' || nextMode === 'grid') && nextMode !== 'map') {
      renderExplorer();
    }
  }

  function resetFilters() {
    state.filterSalon4r = false;
    state.filterNoComm = false;
    state.filterNearMetro = false;
    state.filterDishwasher = false;
    state.filterWasher = false;
    state.filterFurnished = false;
    state.filterHideSeen = false;
    state.filterOnlyNew = false;
    state.filterPriceDrop = false;
    state.bedroomsOnly = false;
    state.selectedCampus = null;
    state.maxCommuteMin = 0;
    saveCampusForCity(state.cityId, null);
    if (state.sortBy === 'campus') {
      state.sortBy = 'price_asc';
      if ($('sortFilterSelect')) $('sortFilterSelect').value = 'price_asc';
      syncFlatEUComboboxes();
    }
    syncCampusMapMarker();
    renderCampusSelector();
    state.filterFavsOnly = false;
    state.filterPlatforms.clear();
    state.minEur = 0;
    state.maxEur = 9999;
    state.minRooms = 0;
    state.minArea = 0;
    state.maxArea = 0;
    state.streetQuery = '';
    $('streetFilterInput').value = '';
    syncBudgetInputs();
    renderBudgetPopover();
    renderExplorer();
    scheduleBackgroundSearchIfWidened();
  }

  // ==================== BLOCK 3: CAMPUS SELECTOR & MULTI-MODAL COMMUTE ENGINE ====================
  const CAMPUS_STORAGE_KEY = 'flateu_campus_by_city_v1';
  const GRAD_CAP_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M22 10L12 5 2 10l10 5 10-5z"/><path d="M6 12v5c0 1.66 2.69 3 6 3s6-1.34 6-3v-5"/></svg>';

  function loadCampusMapFromStorage() {
    try {
      const raw = localStorage.getItem(CAMPUS_STORAGE_KEY);
      const obj = raw ? JSON.parse(raw) : {};
      return (obj && typeof obj === 'object') ? obj : {};
    } catch { return {}; }
  }

  function loadCampusForCity(cityId) {
    const m = loadCampusMapFromStorage();
    const saved = m[String(cityId || '').toLowerCase()];
    if (saved && isFinite(saved.lat) && isFinite(saved.lng) && saved.name) return saved;
    return null;
  }

  function saveCampusForCity(cityId, campus) {
    try {
      const m = loadCampusMapFromStorage();
      const k = String(cityId || '').toLowerCase();
      if (campus) m[k] = campus;
      else delete m[k];
      localStorage.setItem(CAMPUS_STORAGE_KEY, JSON.stringify(m));
    } catch {}
  }

  function getTransitModeLabel(mode) {
    if (mode === 'metro') return 'Metro';
    if (mode === 'rail') return 'Tren';
    if (mode === 'tram') return 'Tranvía';
    if (mode === 'bus') return 'Bus';
    return 'Transporte';
  }

  function flattenLineSegments(segments) {
    const out = [];
    if (!Array.isArray(segments)) return out;
    segments.forEach((seg) => {
      if (!Array.isArray(seg)) return;
      seg.forEach((pt) => {
        if (Array.isArray(pt) && pt.length >= 2 && isFinite(pt[0]) && isFinite(pt[1])) {
          out.push([Number(pt[0]), Number(pt[1])]);
        }
      });
    });
    return out;
  }

  function sliceLineCoordsBetweenStops(lineObj, stopA, stopB) {
    if (!lineObj || !stopA || !stopB) return [[stopA.lng, stopA.lat], [stopB.lng, stopB.lat]];
    const segs = Array.isArray(lineObj.segments) ? lineObj.segments : [];
    let bestSlice = null;
    let bestErr = Infinity;
    segs.forEach((seg) => {
      if (!Array.isArray(seg) || seg.length < 2) return;
      let iA = 0; let dA = Infinity;
      let iB = 0; let dB = Infinity;
      for (let i = 0; i < seg.length; i++) {
        const pt = seg[i];
        if (!Array.isArray(pt) || pt.length < 2) continue;
        const da = distanceMeters(stopA.lat, stopA.lng, pt[1], pt[0]);
        if (da < dA) { dA = da; iA = i; }
        const db = distanceMeters(stopB.lat, stopB.lng, pt[1], pt[0]);
        if (db < dB) { dB = db; iB = i; }
      }
      if (dA < 450 && dB < 450 && (dA + dB) < bestErr) {
        bestErr = dA + dB;
        const lo = Math.min(iA, iB);
        const hi = Math.max(iA, iB);
        const sliced = seg.slice(lo, hi + 1);
        if (iA > iB) sliced.reverse();
        if (sliced.length >= 2) bestSlice = sliced;
      }
    });
    return bestSlice || [[stopA.lng, stopA.lat], [stopB.lng, stopB.lat]];
  }

  function computeCityCommutesForCampus(campus) {
    const cityId = state.cityId;
    const cityFlats = FLATS.filter((f) => (f.city_id || 'warsaw') === cityId);
    if (!campus || !isFinite(campus.lat) || !isFinite(campus.lng)) {
      cityFlats.forEach((f) => { f._commute = null; });
      return;
    }

    const SPEED_M_PER_MIN = { metro: 530, rail: 650, tram: 320, bus: 280 };
    const WAIT_MIN = { metro: 3, rail: 5, tram: 4, bus: 5 };
    const WALK_M_PER_MIN = 77;
    const CELL = 0.0028;

    const nodes = [];
    const adj = [];
    const grid = new Map();
    const cellKey = (la, ln) => `${Math.floor(la / CELL)},${Math.floor(ln / CELL)}`;
    const addToGrid = (idx, la, ln) => {
      const ck = cellKey(la, ln);
      let arr = grid.get(ck);
      if (!arr) { arr = []; grid.set(ck, arr); }
      arr.push(idx);
    };
    const nearbyNodes = (la, ln, radiusCells = 2) => {
      const r0 = Math.floor(la / CELL);
      const c0 = Math.floor(ln / CELL);
      const res = [];
      for (let dr = -radiusCells; dr <= radiusCells; dr++) {
        for (let dc = -radiusCells; dc <= radiusCells; dc++) {
          const arr = grid.get(`${r0 + dr},${c0 + dc}`);
          if (arr) for (let k = 0; k < arr.length; k++) res.push(arr[k]);
        }
      }
      return res;
    };

    const modeOrder = ['metro', 'rail', 'tram', 'bus'];
    const linesWithStops = [];
    modeOrder.forEach((mode) => {
      const d = transitDataByMode[mode];
      if (!d || !Array.isArray(d.lines)) return;
      d.lines.forEach((ln) => {
        const stops = Array.isArray(ln.stops) ? ln.stops : [];
        if (stops.length < 2) return;
        const speed = SPEED_M_PER_MIN[mode] || 300;
        const lineEntry = {
          mode,
          id: ln.id,
          name: ln.name || ln.id,
          color: ln.color || ((window.FLATEU_TRANSIT && window.FLATEU_TRANSIT.MODES[mode] && window.FLATEU_TRANSIT.MODES[mode].defaultColor) || '#6366f1'),
          segments: ln.segments || []
        };
        linesWithStops.push(lineEntry);
        let prevIdx = -1;
        let prevStop = null;
        for (let i = 0; i < stops.length; i++) {
          const st = stops[i];
          if (!st || !isFinite(st.lat) || !isFinite(st.lng)) continue;
          const idx = nodes.length;
          nodes.push({
            mode,
            lineEntry,
            name: String(st.name || ln.id || 'Parada'),
            lat: Number(st.lat),
            lng: Number(st.lng)
          });
          adj.push([]);
          addToGrid(idx, Number(st.lat), Number(st.lng));
          if (prevIdx >= 0 && prevStop) {
            const distM = distanceMeters(prevStop.lat, prevStop.lng, Number(st.lat), Number(st.lng));
            const dt = Math.max(0.8, distM / speed + 0.45);
            adj[idx].push({ to: prevIdx, w: dt, transfer: false });
            adj[prevIdx].push({ to: idx, w: dt, transfer: false });
          }
          prevIdx = idx;
          prevStop = st;
        }
      });
    });

    // Also index standalone mode stops if a line had no embedded stops array
    modeOrder.forEach((mode) => {
      const d = transitDataByMode[mode];
      if (!d || !Array.isArray(d.stops) || nodes.length > 0) return;
      d.stops.slice(0, 600).forEach((st) => {
        if (!st || !isFinite(st.lat) || !isFinite(st.lng)) return;
        const l0 = (Array.isArray(st.lines) && st.lines[0]) || { id: mode, color: '#6366f1' };
        const idx = nodes.length;
        nodes.push({
          mode,
          lineEntry: { mode, id: l0.id || mode, name: l0.id || mode, color: l0.color || '#6366f1', segments: [] },
          name: String(st.name || 'Parada'),
          lat: Number(st.lat),
          lng: Number(st.lng)
        });
        adj.push([]);
        addToGrid(idx, Number(st.lat), Number(st.lng));
      });
    });

    // Connect transfers between close stops (spatial grid O(N))
    if (nodes.length > 0) {
      for (let i = 0; i < nodes.length; i++) {
        const ni = nodes[i];
        const cand = nearbyNodes(ni.lat, ni.lng, 1);
        for (let k = 0; k < cand.length; k++) {
          const j = cand[k];
          if (j <= i) continue;
          const nj = nodes[j];
          if (ni.lineEntry === nj.lineEntry) continue;
          const d = distanceMeters(ni.lat, ni.lng, nj.lat, nj.lng);
          if (d <= 220) {
            const w = 3.5 + (d / WALK_M_PER_MIN);
            adj[i].push({ to: j, w, transfer: true });
            adj[j].push({ to: i, w, transfer: true });
          }
        }
      }
    }

    // Reverse Dijkstra from campus
    const N = nodes.length;
    const dist = new Float64Array(N);
    const parent = new Int32Array(N);
    const alightIdx = new Int32Array(N);
    dist.fill(1e9);
    parent.fill(-1);
    alightIdx.fill(-1);

    // Simple binary min-heap for fast < 5ms execution
    const heapIdx = [];
    const heapCost = [];
    const heapPush = (id, cost) => {
      let i = heapIdx.length;
      heapIdx.push(id); heapCost.push(cost);
      while (i > 0) {
        const p = (i - 1) >> 1;
        if (heapCost[p] <= heapCost[i]) break;
        const ti = heapIdx[p]; heapIdx[p] = heapIdx[i]; heapIdx[i] = ti;
        const tc = heapCost[p]; heapCost[p] = heapCost[i]; heapCost[i] = tc;
        i = p;
      }
    };
    const heapPop = () => {
      const top = heapIdx[0];
      const topC = heapCost[0];
      const lastI = heapIdx.pop();
      const lastC = heapCost.pop();
      if (heapIdx.length > 0) {
        heapIdx[0] = lastI; heapCost[0] = lastC;
        let i = 0;
        const len = heapIdx.length;
        while (true) {
          let l = i * 2 + 1;
          let r = l + 1;
          let sm = i;
          if (l < len && heapCost[l] < heapCost[sm]) sm = l;
          if (r < len && heapCost[r] < heapCost[sm]) sm = r;
          if (sm === i) break;
          const ti = heapIdx[i]; heapIdx[i] = heapIdx[sm]; heapIdx[sm] = ti;
          const tc = heapCost[i]; heapCost[i] = heapCost[sm]; heapCost[sm] = tc;
          i = sm;
        }
      }
      return [top, topC];
    };

    const campusCandidates = nearbyNodes(campus.lat, campus.lng, 4);
    for (let k = 0; k < campusCandidates.length; k++) {
      const idx = campusCandidates[k];
      const nd = nodes[idx];
      const d = distanceMeters(campus.lat, campus.lng, nd.lat, nd.lng);
      if (d <= 1250) {
        const c = (d * 1.18) / WALK_M_PER_MIN + (WAIT_MIN[nd.mode] || 4);
        if (c < dist[idx]) {
          dist[idx] = c;
          alightIdx[idx] = idx;
          heapPush(idx, c);
        }
      }
    }

    while (heapIdx.length > 0) {
      const [u, du] = heapPop();
      if (du > dist[u] + 1e-6) continue;
      const edges = adj[u];
      for (let e = 0; e < edges.length; e++) {
        const ed = edges[e];
        const nd = du + ed.w;
        if (nd < dist[ed.to]) {
          dist[ed.to] = nd;
          parent[ed.to] = u;
          alightIdx[ed.to] = alightIdx[u];
          heapPush(ed.to, nd);
        }
      }
    }

    cityFlats.forEach((apt) => {
      if (!isFinite(apt.lat) || !isFinite(apt.lng)) {
        apt._commute = null;
        return;
      }
      const straightM = distanceMeters(apt.lat, apt.lng, campus.lat, campus.lng);
      const directWalkMin = Math.max(1, Math.round((straightM * 1.22) / WALK_M_PER_MIN));
      let bestCost = Infinity;
      let bestBoard = -1;
      let bestWalkTo = 0;

      if (N > 0) {
        const cands = nearbyNodes(apt.lat, apt.lng, 4);
        for (let k = 0; k < cands.length; k++) {
          const idx = cands[k];
          if (dist[idx] >= 1e8) continue;
          const nd = nodes[idx];
          const dm = distanceMeters(apt.lat, apt.lng, nd.lat, nd.lng);
          if (dm > 1200) continue;
          const walkTo = (dm * 1.18) / WALK_M_PER_MIN;
          const tot = walkTo + dist[idx];
          if (tot < bestCost) {
            bestCost = tot;
            bestBoard = idx;
            bestWalkTo = walkTo;
          }
        }
      }

      if (directWalkMin <= 14 || (bestBoard >= 0 && directWalkMin <= Math.round(bestCost) + 2)) {
        apt._commute = {
          campusId: campus.id,
          minutes: directWalkMin,
          mode: 'walk',
          lineRef: '',
          lineColor: '#94a3b8',
          boardStop: null,
          alightStop: null,
          walkToMin: directWalkMin,
          walkFromMin: 0,
          transitCoords: [],
          directWalk: true,
          estimated: false
        };
      } else if (bestBoard >= 0 && isFinite(bestCost)) {
        const bNode = nodes[bestBoard];
        const aNode = nodes[alightIdx[bestBoard] >= 0 ? alightIdx[bestBoard] : bestBoard];
        // Build multi-leg transit geometry along the Dijkstra path
        const pathNodes = [];
        let cur = bestBoard;
        let guard = 0;
        while (cur >= 0 && guard < 120) {
          pathNodes.push(nodes[cur]);
          cur = parent[cur];
          guard++;
        }
        const transitCoords = [];
        const hasTransfer = pathNodes.some((pn) => pn.lineEntry !== bNode.lineEntry);
        if (!hasTransfer && bNode.lineEntry.segments && bNode.lineEntry.segments.length) {
          transitCoords.push(...sliceLineCoordsBetweenStops(bNode.lineEntry, bNode, aNode));
        } else {
          for (let i = 0; i < pathNodes.length; i++) {
            transitCoords.push([pathNodes[i].lng, pathNodes[i].lat]);
          }
        }
        const walkFromMin = Math.max(1, Math.round((distanceMeters(aNode.lat, aNode.lng, campus.lat, campus.lng) * 1.18) / WALK_M_PER_MIN));
        apt._commute = {
          campusId: campus.id,
          minutes: Math.max(3, Math.round(bestCost)),
          mode: bNode.mode,
          lineRef: String(bNode.lineEntry.id || ''),
          lineColor: bNode.lineEntry.color || '#6366f1',
          boardStop: { name: bNode.name, lat: bNode.lat, lng: bNode.lng },
          alightStop: { name: aNode.name, lat: aNode.lat, lng: aNode.lng },
          walkToMin: Math.max(1, Math.round(bestWalkTo)),
          walkFromMin,
          transitCoords,
          directWalk: false,
          hasTransfer,
          estimated: false
        };
      } else {
        const estMin = Math.max(8, Math.round(5 + (straightM * 1.25) / 380));
        apt._commute = {
          campusId: campus.id,
          minutes: estMin,
          mode: 'transit',
          lineRef: '',
          lineColor: '#6366f1',
          boardStop: null,
          alightStop: null,
          walkToMin: 0,
          walkFromMin: 0,
          transitCoords: [],
          directWalk: false,
          estimated: true
        };
      }
    });
  }

  function syncCampusMapMarker() {
    if (!map || typeof maplibregl === 'undefined') return;
    const c = state.selectedCampus;
    if (!c || !isFinite(c.lat) || !isFinite(c.lng) || (c.cityId && c.cityId !== state.cityId)) {
      if (campusMapMarker) { campusMapMarker.remove(); campusMapMarker = null; }
      return;
    }
    const el = document.createElement('div');
    el.className = 'campus-map-marker';
    el.innerHTML = `${GRAD_CAP_SVG}<span class="campus-map-label">${escapeHtml(c.short || c.name)}</span>`;
    if (campusMapMarker) {
      campusMapMarker.setLngLat([c.lng, c.lat]);
      campusMapMarker.getElement().innerHTML = el.innerHTML;
    } else {
      campusMapMarker = new maplibregl.Marker({ element: el, anchor: 'center' })
        .setLngLat([c.lng, c.lat])
        .addTo(map);
    }
  }

  function renderCampusSelector() {
    const grid = $('campusPresetGrid');
    const clearBtn = $('campusClearBtn');
    const maxWrap = $('campusMaxTimeWrap');
    if (!grid) return;
    const presets = (window.getFlatEuUniversities ? window.getFlatEuUniversities(state.cityId) : []);
    const activeId = state.selectedCampus ? state.selectedCampus.id : '';
    let html = presets.map((u) => `
      <button type="button" class="campus-chip ${activeId === u.id ? 'active' : ''}" data-campus-preset="${escapeHtml(u.id)}">
        <span>🎓</span><span>${escapeHtml(u.short || u.name)}</span>
      </button>
    `).join('');
    if (state.selectedCampus && !presets.some((u) => u.id === activeId)) {
      html = `<button type="button" class="campus-chip active" data-campus-preset="${escapeHtml(activeId)}"><span>🎓</span><span>${escapeHtml(state.selectedCampus.short || state.selectedCampus.name)}</span></button>` + html;
    }
    grid.innerHTML = html || `<span style="font-size:0.75rem;color:var(--text-muted);">Busca cualquier campus o facultad de tu ciudad abajo.</span>`;
    if (clearBtn) clearBtn.classList.toggle('hidden', !state.selectedCampus);
    if (maxWrap) maxWrap.classList.toggle('hidden', !state.selectedCampus);
    document.querySelectorAll('#campusMaxRow .campus-time-pill').forEach((btn) => {
      btn.classList.toggle('active', Number(btn.getAttribute('data-max-commute')) === Number(state.maxCommuteMin || 0));
    });
  }

  function setSelectedCampus(campus) {
    if (!campus) {
      state.selectedCampus = null;
      state.maxCommuteMin = 0;
      saveCampusForCity(state.cityId, null);
      if (state.sortBy === 'campus') {
        state.sortBy = 'price_asc';
        if ($('sortFilterSelect')) $('sortFilterSelect').value = 'price_asc';
        syncFlatEUComboboxes();
      }
      computeCityCommutesForCampus(null);
    } else {
      const normalized = {
        id: String(campus.id || `custom-${Date.now()}`),
        name: String(campus.name || campus.short || 'Campus'),
        short: String(campus.short || campus.name || 'Campus').slice(0, 18),
        lat: Number(campus.lat),
        lng: Number(campus.lng),
        cityId: state.cityId
      };
      state.selectedCampus = normalized;
      saveCampusForCity(state.cityId, normalized);
      computeCityCommutesForCampus(normalized);
      const city = CITIES.find((c) => c.id === state.cityId);
      if (city) {
        const profile = getActiveCityTransitProfile();
        (profile.modes || ['metro', 'tram', 'rail']).forEach((m) => {
          if (m !== 'bus' && !transitDataByMode[m] && !transitAbortByMode[m]) {
            ensureTransitModeLoaded(city, m, { silent: true });
          }
        });
      }
    }
    renderCampusSelector();
    syncCampusMapMarker();
    if (!$('appView').classList.contains('hidden')) renderExplorer();
    if (!$('listingView').classList.contains('hidden') && state.activeListingId != null) {
      renderListingPage({ deferMiniMapMs: 0 });
    }
  }

  // ==================== DEDICATED FULL LISTING PAGE + ORGANIC BLOB FLIP ====================
  function buildOrganicBlobPath(cx, cy, hw, hh, maxR, t, seed) {
    const p = 1 - Math.pow(1 - Math.max(0, Math.min(1, t)), 2.35);
    const rx = hw + (maxR - hw) * p;
    const ry = hh + (maxR - hh) * p;
    const count = 10;
    const wobbleAmp = Math.sin(Math.min(1, t) * Math.PI) * (1 - t * 0.35);
    const pts = [];
    for (let i = 0; i < count; i++) {
      const ang = (i / count) * Math.PI * 2;
      const wave = (
        Math.sin(ang * 3 + t * 4.8 + seed) * 0.16 +
        Math.cos(ang * 2 - t * 3.4 + seed * 1.7) * 0.11 +
        Math.sin(ang * 5 + t * 2.2 - seed * 0.6) * 0.05
      ) * wobbleAmp;
      const rScale = 1 + wave;
      pts.push([cx + Math.cos(ang) * rx * rScale, cy + Math.sin(ang) * ry * rScale]);
    }
    const n = pts.length;
    let d = `M ${pts[0][0].toFixed(1)} ${pts[0][1].toFixed(1)}`;
    for (let i = 0; i < n; i++) {
      const p0 = pts[(i - 1 + n) % n];
      const p1 = pts[i];
      const p2 = pts[(i + 1) % n];
      const p3 = pts[(i + 2) % n];
      const cp1x = p1[0] + (p2[0] - p0[0]) / 6;
      const cp1y = p1[1] + (p2[1] - p0[1]) / 6;
      const cp2x = p2[0] - (p3[0] - p1[0]) / 6;
      const cp2y = p2[1] - (p3[1] - p1[1]) / 6;
      d += ` C ${cp1x.toFixed(1)} ${cp1y.toFixed(1)}, ${cp2x.toFixed(1)} ${cp2y.toFixed(1)}, ${p2[0].toFixed(1)} ${p2[1].toFixed(1)}`;
    }
    return d + ' Z';
  }

  function syncNavChevrons() {
    const canFwd = Boolean(forwardListingId && FLATS.some((a) => a.id === forwardListingId));
    if ($('expForwardBtn')) $('expForwardBtn').disabled = !canFwd;
    if ($('listForwardBtn')) $('listForwardBtn').disabled = !canFwd || forwardListingId === state.activeListingId;
  }

  function cleanupListingTransitionStage() {
    isListingFlipActive = false;
    if (listingBlobRafId !== null) {
      cancelAnimationFrame(listingBlobRafId);
      listingBlobRafId = null;
    }
    listingFlipAnims.forEach((an) => { try { an.cancel(); } catch {} });
    listingFlipAnims = [];
    listingRevealTimers.forEach((tm) => clearTimeout(tm));
    listingRevealTimers = [];
    const stage = $('cardExpandStage');
    if (stage) {
      stage.querySelectorAll('.flip-clone-photo, .flip-clone-price, .flip-clone-title').forEach((el) => el.remove());
      const svgEl = $('cardExpandSvg');
      if (svgEl) svgEl.style.display = '';
      stage.classList.add('hidden');
      stage.style.opacity = '';
      stage.style.transition = '';
      stage.style.clipPath = '';
    }
    const listingView = $('listingView');
    if (listingView) {
      listingView.classList.remove(
        'listing-fade-out', 'listing-exit-left', 'listing-exit-right', 'listing-exit-up',
        'listing-reveal-item', 'listing-reveal-in', 'listing-from-left', 'listing-from-right'
      );
      listingView.style.position = '';
      listingView.style.inset = '';
      listingView.style.zIndex = '';
      listingView.style.opacity = '';
      listingView.style.pointerEvents = '';
      listingView.style.overflow = '';
      listingView.querySelectorAll(
        '.listing-reveal-item, .listing-reveal-in, .listing-from-left, .listing-from-right, .listing-topbar-enter, .mosaic-tile-fan, .mosaic-tile-fan-in, .listing-exit-left, .listing-exit-right, .listing-exit-up, .mosaic-tile-tuck, .listing-fade-out'
      ).forEach((el) => {
        el.classList.remove(
          'listing-reveal-item', 'listing-reveal-in', 'listing-from-left', 'listing-from-right',
          'listing-topbar-enter', 'mosaic-tile-fan', 'mosaic-tile-fan-in',
          'listing-exit-left', 'listing-exit-right', 'listing-exit-up', 'mosaic-tile-tuck', 'listing-fade-out'
        );
      });
      listingView.querySelectorAll('.mosaic-subgrid .mosaic-tile').forEach((el) => {
        el.style.transform = '';
      });
      const ctxP = $('listingContextPill');
      if (ctxP) { ctxP.style.opacity = ''; ctxP.style.transition = ''; }
      listingView.querySelectorAll('.mosaic-main img, #listingHeroPrice, #listingTitleHeading').forEach((el) => {
        el.style.opacity = '';
        el.style.visibility = '';
      });
    }
  }

  function getListingPermalinkHash(apt) {
    if (!apt) return '#/';
    const citySlug = encodeURIComponent(String(apt.city_id || state.cityId || 'warsaw').toLowerCase());
    const idSlug = encodeURIComponent(String(apt.slug_id || apt.id));
    return `#/listing/${citySlug}/${idSlug}`;
  }

  function openListingPage(id, pushHash = true, sourceCardEl = null) {
    const apt = FLATS.find((a) => a.id === id);
    if (!apt) return;
    const myTok = ++listingTransitionToken;
    cleanupListingTransitionStage();
    const lv = $('listingView');
    if (lv) {
      lv.classList.remove('listing-fade-out');
      lv.style.opacity = '';
      lv.style.pointerEvents = '';
    }

    const cardsPane = $('cardsPane');
    if (cardsPane && !$('appView').classList.contains('hidden')) {
      lastExplorerScrollTop = cardsPane.scrollTop;
    }

    state.activeListingId = id;
    markFlatSeen(apt);
    state.lightboxIdx = state.cardPhotoIdx[id] || 0;
    setOpenPopover(null);
    closeFloatingMenus();
    if (mapActivePopup) mapActivePopup.remove();
    if (mapHoverPopup) mapHoverPopup.remove();

    if (pushHash) {
      // Opening a listing resets forward pointer unless re-opening the forward target itself
      if (forwardListingId === id) forwardListingId = null;
    }
    syncNavChevrons();

    openedListingFromCard = Boolean(sourceCardEl) && state.viewMode !== 'map';

    const canAnimate = Boolean(
      openedListingFromCard &&
      !state.reducedMotion &&
      !$('appView').classList.contains('hidden') &&
      $('cardExpandStage') &&
      $('cardExpandBlob')
    );

    if (!canAnimate) {
      $('landingView').classList.add('hidden');
      $('appView').classList.add('hidden');
      if (window.FLATEU_VEHICLES_3D) window.FLATEU_VEHICLES_3D.setEnabled(false);
      $('listingView').classList.remove('hidden');
      if (pushHash) {
        const permHash = getListingPermalinkHash(apt);
        try { history.pushState(null, '', permHash); } catch { try { location.hash = permHash; } catch {} }
      }
      window.scrollTo({ top: 0, behavior: 'auto' });
      renderListingPage();
      return;
    }

    isListingFlipActive = true;
    pendingTranslatedTitle = null;

    // 0ms: Snapshot exact source card geometry & typography
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    const cardRect = sourceCardEl.getBoundingClientRect();
    const srcImg = sourceCardEl.querySelector('.card-carousel img');
    const srcPrice = sourceCardEl.querySelector('.price-main');
    const srcTitle = sourceCardEl.querySelector('.card-title-btn');
    const imgRect = srcImg ? srcImg.getBoundingClientRect() : null;
    const priceRect = srcPrice ? srcPrice.getBoundingClientRect() : null;
    const titleRect = srcTitle ? srcTitle.getBoundingClientRect() : null;
    const srcPriceCS = srcPrice ? getComputedStyle(srcPrice) : null;
    const srcTitleCS = srcTitle ? getComputedStyle(srcTitle) : null;
    const srcImgUrl = srcImg ? (srcImg.currentSrc || srcImg.src) : apt.cover;

    // Measure persistent header height so transition stage NEVER covers header!
    const expHdrEl = document.querySelector('#appView .app-topbar');
    const hdrH = Math.max(54, Math.round((expHdrEl ? expHdrEl.getBoundingClientRect().height : 64) || 64));

    // Render #listingView silently behind a fixed measurement layer (defer WebGL mini-map so transition stays 60fps!)
    const listingView = $('listingView');
    listingView.style.position = 'fixed';
    listingView.style.inset = '0';
    listingView.style.zIndex = '890';
    listingView.style.opacity = '0';
    listingView.style.pointerEvents = 'none';
    listingView.style.overflow = 'hidden';
    listingView.classList.remove('hidden');
    renderListingPage({ deferMiniMapMs: 880 });
    void listingView.offsetHeight;

    const destImg = listingView.querySelector('.mosaic-main img');
    const destPrice = $('listingHeroPrice');
    const destTitle = $('listingTitleHeading');
    const destImgRect = destImg ? destImg.getBoundingClientRect() : null;
    const destPriceRect = destPrice ? destPrice.getBoundingClientRect() : null;
    const destTitleRect = destTitle ? destTitle.getBoundingClientRect() : null;
    const destPriceCS = destPrice ? getComputedStyle(destPrice) : null;
    const destTitleCS = destTitle ? getComputedStyle(destTitle) : null;

    // Hide real hero nodes until shared-element clones land seamlessly (ZERO double-ghost!)
    if (destImg) destImg.style.visibility = 'hidden';
    if (destPrice) destPrice.style.visibility = 'hidden';
    if (destTitle) destTitle.style.visibility = 'hidden';

    // Keep header rock-solid & persistent; fade only context pill subtly
    const ctxPillEl = $('listingContextPill');
    if (ctxPillEl) { ctxPillEl.style.opacity = '0'; }

    // Physically tuck secondary mosaic tiles directly behind .mosaic-main (exact start bounds, opacity: 1!)
    const fanTiles = Array.from(listingView.querySelectorAll('.mosaic-subgrid .mosaic-tile'));
    if (destImgRect) {
      const mCx = destImgRect.left + destImgRect.width * 0.5;
      const mCy = destImgRect.top + destImgRect.height * 0.5;
      fanTiles.forEach((tile) => {
        const tr = tile.getBoundingClientRect();
        const tCx = tr.left + tr.width * 0.5;
        const tCy = tr.top + tr.height * 0.5;
        const dx = mCx - tCx;
        const dy = mCy - tCy;
        const sx = Math.max(0.7, Math.min(1, (destImgRect.width * 0.65) / Math.max(tr.width, 1)));
        const sy = Math.max(0.7, Math.min(1, (destImgRect.height * 0.65) / Math.max(tr.height, 1)));
        tile.style.transform = `translate3d(${dx.toFixed(1)}px, ${dy.toFixed(1)}px, 0) scale(${sx.toFixed(3)}, ${sy.toFixed(3)})`;
        tile.classList.add('mosaic-tile-fan');
        tile.classList.remove('mosaic-tile-fan-in');
      });
    }

    // Prepare directional side assembly: left column from completely off-screen left, right from off-screen right
    const leftEls = [];
    [
      listingView.querySelector('.listing-sub-plain'),
      ...Array.from(listingView.querySelectorAll('.features-grid .feat-item')),
      ...Array.from(listingView.querySelectorAll('.also-on-card')),
      ...Array.from(listingView.querySelectorAll('.desc-card')),
      ...Array.from(listingView.querySelectorAll('.listing-map-sec'))
    ].forEach((el) => {
      if (el) { el.classList.add('listing-from-left'); el.classList.remove('listing-reveal-in'); leftEls.push(el); }
    });
    const rightEls = [];
    [
      listingView.querySelector('.all-photos-btn'),
      listingView.querySelector('.listing-price-hero-card > .listing-price-toggle-row'),
      listingView.querySelector('.listing-price-hero-card > .listing-hero-cta'),
      listingView.querySelector('.listing-breakdown-card')
    ].forEach((el) => {
      if (el) { el.classList.add('listing-from-right'); el.classList.remove('listing-reveal-in'); rightEls.push(el); }
    });

    // Mount organic SVG blob stage clipped cleanly BELOW the persistent header!
    const stage = $('cardExpandStage');
    const svg = $('cardExpandSvg');
    const blob = $('cardExpandBlob');
    svg.setAttribute('viewBox', `0 0 ${vw} ${vh}`);
    const cx = cardRect.left + cardRect.width * 0.5;
    const cy = cardRect.top + cardRect.height * 0.5;
    const hw = Math.max(40, cardRect.width * 0.5);
    const hh = Math.max(40, cardRect.height * 0.5);
    const maxR = Math.hypot(Math.max(cx, vw - cx), Math.max(cy, vh - cy)) * 1.24;
    const seed = (Number(id) % 17) * 0.73;

    stage.style.clipPath = `inset(${hdrH}px 0 0 0)`;
    svg.style.display = '';
    blob.setAttribute('d', buildOrganicBlobPath(cx, cy, hw, hh, maxR, 0, seed));
    stage.style.opacity = '1';
    stage.style.transition = '';
    stage.classList.remove('hidden');

    // 0ms -> 340ms: Organic irregular gray card blob floods viewport below persistent header
    const blobStart = performance.now();
    const blobDur = 340;
    const tickBlob = (now) => {
      if (myTok !== listingTransitionToken) return;
      const t = Math.min(1, (now - blobStart) / blobDur);
      blob.setAttribute('d', buildOrganicBlobPath(cx, cy, hw, hh, maxR, t, seed));
      if (t < 1) {
        listingBlobRafId = requestAnimationFrame(tickBlob);
      } else {
        listingBlobRafId = null;
      }
    };
    listingBlobRafId = requestAnimationFrame(tickBlob);

    // 30ms -> 590ms: Crisp cohesive glide for hero photo, price & title
    const ease = 'cubic-bezier(0.16, 1, 0.3, 1)';
    const destPhotoRadius = fanTiles.length > 0 ? '18px 0 0 18px' : '18px';
    if (imgRect && destImgRect && srcImgUrl) {
      const pClone = document.createElement('img');
      pClone.className = 'flip-clone-photo';
      pClone.src = srcImgUrl;
      pClone.alt = '';
      pClone.style.left = `${imgRect.left}px`;
      pClone.style.top = `${imgRect.top}px`;
      pClone.style.width = `${imgRect.width}px`;
      pClone.style.height = `${imgRect.height}px`;
      pClone.style.borderRadius = '14px 14px 0 0';
      stage.appendChild(pClone);
      const anim = pClone.animate([
        { left: `${imgRect.left}px`, top: `${imgRect.top}px`, width: `${imgRect.width}px`, height: `${imgRect.height}px`, borderRadius: '14px 14px 0 0' },
        { left: `${destImgRect.left}px`, top: `${destImgRect.top}px`, width: `${destImgRect.width}px`, height: `${destImgRect.height}px`, borderRadius: destPhotoRadius }
      ], { duration: 560, delay: 30, easing: ease, fill: 'both' });
      listingFlipAnims.push(anim);
    }

    if (priceRect && destPriceRect && srcPriceCS && destPriceCS) {
      const prClone = document.createElement('div');
      prClone.className = 'flip-clone-price num';
      prClone.textContent = destPrice.textContent.trim() || srcPrice.textContent.trim();
      const srcFs = parseFloat(srcPriceCS.fontSize) || 19;
      const destFs = parseFloat(destPriceCS.fontSize) || 28;
      const invScale = Math.max(0.45, Math.min(1.0, srcFs / destFs));
      prClone.style.left = `${destPriceRect.left}px`;
      prClone.style.top = `${destPriceRect.top}px`;
      prClone.style.fontFamily = destPriceCS.fontFamily;
      prClone.style.fontSize = destPriceCS.fontSize;
      prClone.style.fontWeight = destPriceCS.fontWeight;
      prClone.style.color = destPriceCS.color;
      prClone.style.letterSpacing = destPriceCS.letterSpacing;
      const sx = priceRect.left - destPriceRect.left;
      const sy = priceRect.top - destPriceRect.top;
      stage.appendChild(prClone);
      const anim = prClone.animate([
        { transform: `translate3d(${sx}px, ${sy}px, 0) scale(${invScale})`, opacity: 1 },
        { transform: 'translate3d(0, 0, 0) scale(1)', opacity: 1 }
      ], { duration: 560, delay: 30, easing: ease, fill: 'both' });
      listingFlipAnims.push(anim);
    }

    if (titleRect && destTitleRect && srcTitleCS && destTitleCS) {
      const tClone = document.createElement('div');
      tClone.className = 'flip-clone-title';
      tClone.textContent = destTitle.textContent.trim() || srcTitle.textContent.trim();
      const srcFs = parseFloat(srcTitleCS.fontSize) || 15;
      const destFs = parseFloat(destTitleCS.fontSize) || 28;
      const invScale = Math.max(0.35, Math.min(1.0, srcFs / destFs));
      tClone.style.left = `${destTitleRect.left}px`;
      tClone.style.top = `${destTitleRect.top}px`;
      tClone.style.width = `${destTitleRect.width}px`;
      tClone.style.fontFamily = destTitleCS.fontFamily;
      tClone.style.fontSize = destTitleCS.fontSize;
      tClone.style.fontWeight = destTitleCS.fontWeight;
      tClone.style.lineHeight = destTitleCS.lineHeight;
      tClone.style.letterSpacing = destTitleCS.letterSpacing;
      tClone.style.color = destTitleCS.color;
      const sx = titleRect.left - destTitleRect.left;
      const sy = titleRect.top - destTitleRect.top;
      stage.appendChild(tClone);
      const anim = tClone.animate([
        { transform: `translate3d(${sx}px, ${sy}px, 0) scale(${invScale})`, opacity: 0.98 },
        { transform: 'translate3d(0, 0, 0) scale(1)', opacity: 1 }
      ], { duration: 560, delay: 30, easing: ease, fill: 'both' });
      listingFlipAnims.push(anim);
    }

    // 340ms: INVISIBLE SEAM SWAP — blob is 100% full-screen gray matching #listingView!
    // Hide ONLY svg blob so every sliding mosaic tile & side card is 100% VISIBLE in motion!
    listingRevealTimers.push(setTimeout(() => {
      if (myTok !== listingTransitionToken) return;
      $('landingView').classList.add('hidden');
      $('appView').classList.add('hidden');
      if (window.FLATEU_VEHICLES_3D) window.FLATEU_VEHICLES_3D.setEnabled(false);
      listingView.style.position = '';
      listingView.style.inset = '';
      listingView.style.zIndex = '';
      listingView.style.opacity = '1';
      listingView.style.pointerEvents = '';
      listingView.style.overflow = '';
      svg.style.display = 'none';
      window.scrollTo({ top: 0, behavior: 'auto' });
      if (ctxPillEl) {
        ctxPillEl.style.transition = 'opacity 220ms ease';
        ctxPillEl.style.opacity = '1';
      }
      if (pushHash) {
        const permHash = getListingPermalinkHash(apt);
        try { history.pushState(null, '', permHash); } catch {}
      }
    }, 340));

    // 350ms+: Secondary mosaic tiles VISIBLY glide out from underneath main photo clone!
    fanTiles.forEach((tile, idx) => {
      listingRevealTimers.push(setTimeout(() => {
        if (myTok !== listingTransitionToken) return;
        tile.classList.add('mosaic-tile-fan-in');
      }, 350 + idx * 38));
    });

    // 355ms+: Left column VISIBLY glides from completely off-screen left
    leftEls.forEach((el, idx) => {
      listingRevealTimers.push(setTimeout(() => {
        if (myTok !== listingTransitionToken) return;
        el.classList.add('listing-reveal-in');
      }, 355 + idx * 30));
    });
    // 365ms+: Right column VISIBLY glides from completely off-screen right
    rightEls.forEach((el, idx) => {
      listingRevealTimers.push(setTimeout(() => {
        if (myTok !== listingTransitionToken) return;
        el.classList.add('listing-reveal-in');
      }, 365 + idx * 42));
    });

    // 595ms: Exact pixel-locked clone handoff (ZERO double-ghost!) while side cards finish settling
    listingRevealTimers.push(setTimeout(() => {
      if (myTok !== listingTransitionToken) return;
      if (destImg) destImg.style.visibility = '';
      if (destPrice) destPrice.style.visibility = '';
      if (destTitle) destTitle.style.visibility = '';
      stage.querySelectorAll('.flip-clone-photo, .flip-clone-price, .flip-clone-title').forEach((el) => el.remove());
      isListingFlipActive = false;
      if (pendingTranslatedTitle && $('listingTitleHeading')) {
        $('listingTitleHeading').textContent = pendingTranslatedTitle;
        pendingTranslatedTitle = null;
      }
    }, 595));

    // 900ms: Full clean teardown
    listingRevealTimers.push(setTimeout(() => {
      if (myTok !== listingTransitionToken) return;
      cleanupListingTransitionStage();
    }, 900));
  }

  function closeListingWithTransition() {
    const aptId = state.activeListingId;
    if (aptId) forwardListingId = aptId;
    syncNavChevrons();

    const listingView = $('listingView');
    const appView = $('appView');
    const stage = $('cardExpandStage');
    const svg = $('cardExpandSvg');
    const blob = $('cardExpandBlob');
    const canReverseFlip = Boolean(
      aptId &&
      openedListingFromCard &&
      state.viewMode !== 'map' &&
      !state.reducedMotion &&
      !listingView.classList.contains('hidden') &&
      stage && blob && svg &&
      Boolean($('card-' + aptId))
    );

    if (!canReverseFlip) {
      const myTok = ++listingTransitionToken;
      if (!state.reducedMotion && !listingView.classList.contains('hidden')) {
        listingView.classList.add('listing-fade-out');
        listingRevealTimers.push(setTimeout(() => {
          if (myTok !== listingTransitionToken) return;
          cleanupListingTransitionStage();
          listingView.classList.remove('listing-fade-out');
          listingView.style.opacity = '';
          listingView.style.pointerEvents = '';
          listingView.classList.add('hidden');
          $('landingView').classList.add('hidden');
          appView.classList.remove('hidden', 'view-entering');
          if (map) { try { map.resize(); } catch {} }
          const cp = $('cardsPane');
          if (cp && lastExplorerScrollTop > 0) cp.scrollTop = lastExplorerScrollTop;
          try { history.pushState(null, '', buildShareableExploreHash()); } catch {}
          syncNavChevrons();
          if (window.FLATEU_VEHICLES_3D && isMap3D && state.viewMode !== 'grid') {
            window.FLATEU_VEHICLES_3D.setEnabled(true);
          }
        }, 185));
        return;
      }
      cleanupListingTransitionStage();
      enterExplorer(true, false);
      requestAnimationFrame(() => {
        const cp = $('cardsPane');
        if (cp && lastExplorerScrollTop > 0) cp.scrollTop = lastExplorerScrollTop;
        if (window.FLATEU_VEHICLES_3D && isMap3D && state.viewMode !== 'grid') {
          window.FLATEU_VEHICLES_3D.setEnabled(true);
        }
      });
      return;
    }

    const myTok = ++listingTransitionToken;
    cleanupListingTransitionStage();
    const vw = window.innerWidth;
    const vh = window.innerHeight;

    // 0ms: Snapshot Listing hero elements
    const srcImg = listingView.querySelector('.mosaic-main img');
    const srcPrice = $('listingHeroPrice');
    const srcTitle = $('listingTitleHeading');
    const srcImgRect = srcImg ? srcImg.getBoundingClientRect() : null;
    const srcPriceRect = srcPrice ? srcPrice.getBoundingClientRect() : null;
    const srcTitleRect = srcTitle ? srcTitle.getBoundingClientRect() : null;
    const srcPriceCS = srcPrice ? getComputedStyle(srcPrice) : null;
    const srcTitleCS = srcTitle ? getComputedStyle(srcTitle) : null;
    const srcImgUrl = srcImg ? (srcImg.currentSrc || srcImg.src) : '';

    // Mount full-screen gray blob clipped cleanly BELOW persistent header + hero clones
    const listHdrEl = listingView.querySelector('.listing-topbar');
    const hdrH = Math.max(54, Math.round((listHdrEl ? listHdrEl.getBoundingClientRect().height : 64) || 64));
    svg.setAttribute('viewBox', `0 0 ${vw} ${vh}`);
    const fullCx = vw * 0.5;
    const fullCy = vh * 0.5;
    const fullMaxR = Math.hypot(vw, vh) * 0.9;
    // Mount stage with svg HIDDEN during 0ms->240ms so side cards & mosaic tiles VISIBLY retract!
    stage.style.clipPath = `inset(${hdrH}px 0 0 0)`;
    svg.style.display = 'none';
    blob.setAttribute('d', buildOrganicBlobPath(fullCx, fullCy, fullMaxR, fullMaxR, fullMaxR, 1, 0));
    stage.style.opacity = '1';
    stage.style.transition = '';
    stage.classList.remove('hidden');

    // Outward retract of secondary elements while header stays pinned & persistent
    if (srcImgRect) {
      const mCx = srcImgRect.left + srcImgRect.width * 0.5;
      const mCy = srcImgRect.top + srcImgRect.height * 0.5;
      listingView.querySelectorAll('.mosaic-subgrid .mosaic-tile').forEach((el) => {
        const tr = el.getBoundingClientRect();
        const dx = mCx - (tr.left + tr.width * 0.5);
        const dy = mCy - (tr.top + tr.height * 0.5);
        el.classList.add('mosaic-tile-tuck');
        el.style.transform = `translate3d(${dx.toFixed(1)}px, ${dy.toFixed(1)}px, 0) scale(0.72)`;
      });
    }
    listingView.querySelectorAll('.listing-sub-plain, .features-grid .feat-item, .also-on-card, .desc-card, .listing-map-sec').forEach((el) => el.classList.add('listing-exit-left'));
    listingView.querySelectorAll('.all-photos-btn, .listing-price-hero-card > .listing-price-toggle-row, .listing-price-hero-card > .listing-hero-cta, .listing-breakdown-card').forEach((el) => el.classList.add('listing-exit-right'));

    let pClone = null;
    let prClone = null;
    let tClone = null;
    if (srcImgRect && srcImgUrl) {
      pClone = document.createElement('img');
      pClone.className = 'flip-clone-photo';
      pClone.src = srcImgUrl;
      pClone.alt = '';
      pClone.style.left = `${srcImgRect.left}px`;
      pClone.style.top = `${srcImgRect.top}px`;
      pClone.style.width = `${srcImgRect.width}px`;
      pClone.style.height = `${srcImgRect.height}px`;
      pClone.style.borderRadius = '20px';
      stage.appendChild(pClone);
      if (srcImg) srcImg.style.visibility = 'hidden';
    }
    if (srcPriceRect && srcPriceCS) {
      prClone = document.createElement('div');
      prClone.className = 'flip-clone-price num';
      prClone.textContent = srcPrice.textContent.trim();
      prClone.style.left = `${srcPriceRect.left}px`;
      prClone.style.top = `${srcPriceRect.top}px`;
      prClone.style.fontFamily = srcPriceCS.fontFamily;
      prClone.style.fontSize = srcPriceCS.fontSize;
      prClone.style.fontWeight = srcPriceCS.fontWeight;
      prClone.style.color = srcPriceCS.color;
      prClone.style.letterSpacing = srcPriceCS.letterSpacing;
      stage.appendChild(prClone);
      if (srcPrice) srcPrice.style.visibility = 'hidden';
    }
    if (srcTitleRect && srcTitleCS) {
      tClone = document.createElement('div');
      tClone.className = 'flip-clone-title';
      tClone.textContent = srcTitle.textContent.trim();
      tClone.style.left = `${srcTitleRect.left}px`;
      tClone.style.top = `${srcTitleRect.top}px`;
      tClone.style.width = `${srcTitleRect.width}px`;
      tClone.style.fontFamily = srcTitleCS.fontFamily;
      tClone.style.fontSize = srcTitleCS.fontSize;
      tClone.style.fontWeight = srcTitleCS.fontWeight;
      tClone.style.lineHeight = srcTitleCS.lineHeight;
      tClone.style.letterSpacing = srcTitleCS.letterSpacing;
      tClone.style.color = srcTitleCS.color;
      stage.appendChild(tClone);
      if (srcTitle) srcTitle.style.visibility = 'hidden';
    }

    // 240ms: Turn SVG blob ON (invisible seam matching #listingView --bg-card), reveal Explorer underneath & contract!
    listingRevealTimers.push(setTimeout(() => {
      if (myTok !== listingTransitionToken) return;
      svg.style.display = '';
      listingView.classList.add('hidden');
      $('landingView').classList.add('hidden');
      appView.classList.remove('hidden', 'view-entering');
      if (map) { try { map.resize(); } catch {} }
      const cp = $('cardsPane');
      if (cp && lastExplorerScrollTop > 0) cp.scrollTop = lastExplorerScrollTop;
      try { history.pushState(null, '', buildShareableExploreHash()); } catch {}
      syncNavChevrons();

      const cardEl = $('card-' + aptId);
      const fallbackRect = cp ? cp.getBoundingClientRect() : { left: 40, top: 180, width: 320, height: 320 };
      const targetCardRect = cardEl
        ? cardEl.getBoundingClientRect()
        : { left: fallbackRect.left + 24, top: fallbackRect.top + 24, width: 320, height: 320 };
      const destImg = cardEl ? cardEl.querySelector('.card-carousel img') : null;
      const destPrice = cardEl ? cardEl.querySelector('.price-main') : null;
      const destTitle = cardEl ? cardEl.querySelector('.card-title-btn') : null;
      const dImgRect = destImg ? destImg.getBoundingClientRect() : targetCardRect;
      const dPriceRect = destPrice ? destPrice.getBoundingClientRect() : null;
      const dTitleRect = destTitle ? destTitle.getBoundingClientRect() : null;
      const dPriceCS = destPrice ? getComputedStyle(destPrice) : null;
      const dTitleCS = destTitle ? getComputedStyle(destTitle) : null;

      const cx = targetCardRect.left + targetCardRect.width * 0.5;
      const cy = targetCardRect.top + targetCardRect.height * 0.5;
      const hw = Math.max(40, targetCardRect.width * 0.5);
      const hh = Math.max(40, targetCardRect.height * 0.5);
      const maxR = Math.hypot(Math.max(cx, vw - cx), Math.max(cy, vh - cy)) * 1.24;
      const seed = (Number(aptId) % 17) * 0.73;

      const bStart = performance.now();
      const bDur = 510;
      const tickRevBlob = (now) => {
        if (myTok !== listingTransitionToken) return;
        const p = Math.min(1, (now - bStart) / bDur);
        blob.setAttribute('d', buildOrganicBlobPath(cx, cy, hw, hh, maxR, 1 - p, seed));
        if (p < 1) {
          listingBlobRafId = requestAnimationFrame(tickRevBlob);
        } else {
          listingBlobRafId = null;
        }
      };
      listingBlobRafId = requestAnimationFrame(tickRevBlob);

      const revEase = 'cubic-bezier(0.22, 1, 0.36, 1)';
      if (pClone && srcImgRect) {
        listingFlipAnims.push(pClone.animate([
          { left: `${srcImgRect.left}px`, top: `${srcImgRect.top}px`, width: `${srcImgRect.width}px`, height: `${srcImgRect.height}px`, borderRadius: '20px', opacity: 1 },
          { left: `${dImgRect.left}px`, top: `${dImgRect.top}px`, width: `${dImgRect.width}px`, height: `${dImgRect.height}px`, borderRadius: '14px 14px 0 0', opacity: cardEl ? 1 : 0.2 }
        ], { duration: 480, easing: revEase, fill: 'both' }));
      }
      if (prClone && srcPriceRect && dPriceRect && dPriceCS) {
        const sFs = parseFloat(srcPriceCS.fontSize) || 30;
        const dFs = parseFloat(dPriceCS.fontSize) || 19;
        const sc = Math.max(0.45, Math.min(1.2, dFs / sFs));
        listingFlipAnims.push(prClone.animate([
          { transform: 'translate3d(0, 0, 0) scale(1)', opacity: 1 },
          { transform: `translate3d(${dPriceRect.left - srcPriceRect.left}px, ${dPriceRect.top - srcPriceRect.top}px, 0) scale(${sc})`, opacity: 0.9 }
        ], { duration: 440, easing: revEase, fill: 'both' }));
      } else if (prClone) {
        listingFlipAnims.push(prClone.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 220, fill: 'both' }));
      }
      if (tClone && srcTitleRect && dTitleRect && dTitleCS) {
        const sFs = parseFloat(srcTitleCS.fontSize) || 30;
        const dFs = parseFloat(dTitleCS.fontSize) || 15;
        const sc = Math.max(0.4, Math.min(1.1, dFs / sFs));
        listingFlipAnims.push(tClone.animate([
          { transform: 'translate3d(0, 0, 0) scale(1)', opacity: 1 },
          { transform: `translate3d(${dTitleRect.left - srcTitleRect.left}px, ${dTitleRect.top - srcTitleRect.top}px, 0) scale(${sc})`, opacity: 0.85 }
        ], { duration: 420, easing: revEase, fill: 'both' }));
      } else if (tClone) {
        listingFlipAnims.push(tClone.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 200, fill: 'both' }));
      }
    }, 240));

    // 670ms: Fade stage cleanly into live Explorer
    listingRevealTimers.push(setTimeout(() => {
      if (myTok !== listingTransitionToken) return;
      stage.style.transition = 'opacity 130ms ease-out';
      stage.style.opacity = '0';
    }, 670));

    // 820ms: Full teardown & re-enable 3D vehicles if active
    listingRevealTimers.push(setTimeout(() => {
      if (myTok !== listingTransitionToken) return;
      cleanupListingTransitionStage();
      if (window.FLATEU_VEHICLES_3D && isMap3D && state.viewMode !== 'grid') {
        window.FLATEU_VEHICLES_3D.setEnabled(true);
      }
    }, 820));
  }
  function renderListingLoadingOrMissing(mode, cityHint) {
    const lv = $('listingView');
    $('landingView').classList.add('hidden');
    $('appView').classList.add('hidden');
    if (lv) {
      lv.classList.remove('hidden', 'listing-fade-out');
      lv.style.opacity = '';
      lv.style.pointerEvents = '';
    }
    const cityObj = CITIES.find((c) => c.id === (cityHint || state.cityId)) || CITIES[0];
    const cityLabel = getCityDisplayName(cityObj);
    const mc = $('listingMainContent');
    if (!mc) return;
    if (mode === 'loading') {
      mc.innerHTML = `
        <div style="padding:80px 24px;text-align:center;color:var(--text-secondary);">
          <div style="font-size:1.05rem;font-weight:700;color:var(--text-primary);margin-bottom:8px;">Cargando piso…</div>
          <div style="font-size:0.86rem;">Recuperando datos y disponibilidad actualizada en ${escapeHtml(cityLabel)}</div>
        </div>
      `;
    } else {
      mc.innerHTML = `
        <div style="padding:90px 24px;text-align:center;max-width:480px;margin:0 auto;">
          <div style="font-size:1.25rem;font-weight:800;color:var(--text-primary);margin-bottom:10px;">Este anuncio ya no está disponible</div>
          <div style="font-size:0.9rem;color:var(--text-secondary);margin-bottom:22px;line-height:1.5;">Puede que el propietario haya retirado el piso o que el enlace haya expirado.</div>
          <button type="button" class="pill-btn primary-solid" id="missingListingBackBtn" style="padding:11px 22px;font-size:0.88rem;">Ver pisos en ${escapeHtml(cityLabel)}</button>
        </div>
      `;
      if ($('missingListingBackBtn')) {
        $('missingListingBackBtn').onclick = () => {
          if (cityHint) state.cityId = cityHint;
          enterExplorer(true, true);
        };
      }
    }
  }

  async function openListingByHash(rawHash) {
    const h = String(rawHash || '');
    const mNew = h.match(/^#\/listing\/([^/?#]+)\/([^/?#]+)/);
    const mOld = !mNew ? h.match(/^#\/listing\/([^/?#]+)/) : null;
    if (!mNew && !mOld) return false;
    const cityHint = mNew ? decodeURIComponent(mNew[1]).toLowerCase() : '';
    const token = decodeURIComponent((mNew ? mNew[2] : mOld[1]) || '').trim();
    if (!token) return false;

    const matchLocal = FLATS.find((a) => String(a.slug_id || '').toLowerCase() === token.toLowerCase() || String(a.id) === token);
    if (matchLocal) {
      if (matchLocal.city_id) state.cityId = matchLocal.city_id;
      openListingPage(matchLocal.id, false, null);
      return true;
    }

    if (cityHint) state.cityId = cityHint;
    renderListingLoadingOrMissing('loading', cityHint);
    if (!hasLiveBackend()) {
      renderListingLoadingOrMissing('missing', cityHint);
      return true;
    }
    try {
      const res = await fetch(`${getApiBase()}/api/listing?id=${encodeURIComponent(token)}`);
      if (!res.ok) throw new Error('not_found');
      const data = await res.json();
      if (!data || !data.flat) throw new Error('empty_flat');
      const flat = data.flat;
      if (flat.city_id) state.cityId = flat.city_id;
      mergeIncomingFlats([flat]);
      updateSearchSummaries();
      const loaded = FLATS.find((a) =>
        (flat.slug_id && String(a.slug_id || '') === String(flat.slug_id)) ||
        (flat.url && flatUrlKey(a) === flatUrlKey(flat))
      );
      if (loaded) {
        openListingPage(loaded.id, false, null);
        // Quietly warm up explorer city cache in background so clicking < works cleanly
        fetch(`${getApiBase()}/api/search?city=${encodeURIComponent(state.cityId)}&min_pln=0&max_pln=6000&min_rooms=3&people=${state.people}&property_type=${encodeURIComponent(state.propertyType)}`)
          .then((r) => (r.ok ? r.json() : null))
          .then((d) => { if (d && Array.isArray(d.flats)) mergeIncomingFlats(d.flats); })
          .catch(() => {});
        return true;
      }
      throw new Error('merge_failed');
    } catch {
      renderListingLoadingOrMissing('missing', cityHint);
      return true;
    }
  }
  window.__fpOpenListingByHash = openListingByHash;

  window.__fpOpenListing = (id, pushHash = true) => openListingPage(id, pushHash, null);

  function dedupeGalleryUrls(rawList, fallbackCover) {
    const out = [];
    const seen = new Set();
    const list = Array.isArray(rawList) ? rawList.slice() : [];
    if (fallbackCover && !list.length) list.push(fallbackCover);
    list.forEach((u) => {
      const cu = String(u || '').trim();
      if (!cu || !/^https?:\/\//i.test(cu)) return;
      if (seen.has(cu)) return;
      seen.add(cu);
      out.push(cu);
    });
    return out;
  }

  function renderListingMosaicHTML(apt, rawGal, title, singleInline = false) {
    const gal = dedupeGalleryUrls(rawGal, apt.cover);
    const mosaicCount = gal.length >= 7 ? 7 : Math.min(gal.length, 5);
    const subPhotos = gal.slice(1, mosaicCount);
    const remaining = Math.max(0, gal.length - mosaicCount);
    const showGatePill = gal.length <= 1 && Boolean(apt._photosLoginGated);
    const wrapClass = singleInline
      ? 'mosaic-wrap mosaic-single-inline'
      : `mosaic-wrap mosaic-count-${Math.max(1, mosaicCount)}`;
    return `
      <div class="${wrapClass}">
        <div class="mosaic-main" data-open-lightbox="0">
          <img src="${gal[0] || apt.cover}" alt="${escapeHtml(title)}">
        </div>
        ${(!singleInline && subPhotos.length > 0) ? `
          <div class="mosaic-subgrid">
            ${subPhotos.map((src, i) => {
              const isLast = i === subPhotos.length - 1;
              return `
                <div class="mosaic-tile" data-open-lightbox="${isLast && remaining > 0 ? 0 : i + 1}">
                  <img src="${src}" alt="" loading="lazy">
                  ${isLast ? `
                    <div class="mosaic-more-overlay">
                      ${remaining > 0
                        ? `<span class="mosaic-more-count num">+${remaining} fotos</span><span class="mosaic-more-sub">Ver todas</span>`
                        : `<span class="mosaic-more-count num">Ver todas</span><span class="mosaic-more-sub">${gal.length} fotos</span>`}
                    </div>
                  ` : ''}
                </div>
              `;
            }).join('')}
          </div>
        ` : ''}
        ${showGatePill ? `
          <a href="${escapeHtml(apt.url || '#')}" target="_blank" rel="noopener noreferrer" class="photo-login-gate-pill">
            <span>🔒 Más fotos en ${escapeHtml(apt.platform_key || 'el portal')} (requiere iniciar sesión) ↗</span>
          </a>
        ` : ''}
        ${singleInline ? `
          <button type="button" class="all-photos-btn" data-open-lightbox="0">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="M21 15l-5-5L5 21"/></svg>
            <span>Ver foto (1)</span>
          </button>
        ` : ''}
      </div>
    `;
  }

  function cleanDescNewlinesClient(txt) {
    const lines = String(txt || '').replace(/\r\n/g, '\n').replace(/\r/g, '\n').split('\n').map((l) => l.replace(/[ \t]+/g, ' ').trim());
    const out = [];
    const isBullet = (s) => /^\s*(?:[•\-*–—▪‣▸→✓✔]|\d+[.)])\s+/.test(s);
    const isHead = (s) => s.length > 0 && s.length <= 48 && !isBullet(s) && (s.endsWith(':') || (/[A-ZĄĆĘŁŃÓŚŹŻ]{4}/.test(s) && s === s.toUpperCase()));
    const nonEmpty = lines.filter(Boolean).length;
    const blanks = lines.filter((l, i) => !l && i > 0 && i < lines.length - 1 && lines[i - 1] && lines[i + 1]).length;
    const heavy = nonEmpty >= 6 && (blanks / Math.max(1, nonEmpty - 1)) >= 0.55;
    for (let i = 0; i < lines.length; i++) {
      const ln = lines[i];
      if (ln) { out.push(ln); continue; }
      if (!out.length || i + 1 >= lines.length) continue;
      const prev = out[out.length - 1];
      const next = lines[i + 1];
      if (!next) continue;
      if (isBullet(prev) && isBullet(next)) continue;
      if (heavy && !isHead(next) && !(isBullet(prev) && !isBullet(next))) continue;
      if (out[out.length - 1]) out.push('');
    }
    return out.join('\n').trim();
  }

  function renderFxSparklineHTML(data, baseCurr, targetCurr) {
    const series = (data && Array.isArray(data.series)) ? data.series : [];
    const latest = data && data.latest ? Number(data.latest) : ((RATES_FROM_PLN[targetCurr] || 1) / (RATES_FROM_PLN[baseCurr] || 1));
    const chg = Number((data && data.change_pct) || 0);
    const chgClass = chg > 0.05 ? 'up' : (chg < -0.05 ? 'down' : 'flat');
    const chgSign = chg > 0 ? '+' : '';
    const dec = latest < 1 ? 4 : (latest < 20 ? 3 : 2);
    const fmtRate = (v) => Number(v).toLocaleString('es-ES', { minimumFractionDigits: dec, maximumFractionDigits: dec });

    let chartHtml = '';
    if (series.length >= 2) {
      const W = 260;
      const H = 36;
      const pad = 3;
      const vals = series.map((p) => Number(p.rate));
      const minV = Math.min(...vals);
      const maxV = Math.max(...vals);
      const span = Math.max(maxV - minV, minV * 0.001, 1e-6);
      const pts = series.map((p, idx) => {
        const x = pad + (idx / Math.max(series.length - 1, 1)) * (W - pad * 2);
        const y = H - pad - ((Number(p.rate) - minV) / span) * (H - pad * 2);
        return { x, y, date: p.date, rate: Number(p.rate) };
      });
      const lineD = pts.map((p, idx) => `${idx === 0 ? 'M' : 'L'} ${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join(' ');
      const areaD = `${lineD} L ${pts[pts.length - 1].x.toFixed(1)} ${H} L ${pts[0].x.toFixed(1)} ${H} Z`;
      const lastPt = pts[pts.length - 1];
      chartHtml = `
        <div class="fx-spark-wrap" data-fx-series='${escapeHtml(JSON.stringify(pts))}'>
          <svg class="fx-spark-svg" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" aria-label="Evolución 30 días ${baseCurr}/${targetCurr}">
            <defs>
              <linearGradient id="fxAreaGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stop-color="#5E62F0" stop-opacity="0.34"/>
                <stop offset="100%" stop-color="#5E62F0" stop-opacity="0.02"/>
              </linearGradient>
            </defs>
            <path d="${areaD}" fill="url(#fxAreaGrad)"/>
            <path d="${lineD}" fill="none" stroke="#8588FF" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
            <circle class="fx-hover-dot" cx="${lastPt.x.toFixed(1)}" cy="${lastPt.y.toFixed(1)}" r="3" fill="#FFFFFF" stroke="#5E62F0" stroke-width="1.8"/>
          </svg>
        </div>
        <div class="fx-spark-bounds num">
          <span>Mín ${fmtRate(minV)}</span>
          <span>30d · ECB</span>
          <span>Máx ${fmtRate(maxV)}</span>
        </div>
      `;
    }

    return `
      <div class="fx-live-hdr">
        <span class="fx-live-rate-inline num" id="fxHoverReadout">1 ${escapeHtml(baseCurr)} = ${fmtRate(latest)} ${escapeHtml(targetCurr)}</span>
        ${series.length >= 2 ? `<span class="fx-live-delta ${chgClass} num">${chgSign}${chg.toLocaleString('es-ES', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}%</span>` : ''}
      </div>
      ${chartHtml}
    `;
  }

  function hydrateListingFxChart(baseCurr, targetCurr) {
    const box = $('listingFxBox');
    if (!box || !baseCurr || !targetCurr || baseCurr === targetCurr) return;
    const wireHover = (data) => {
      const wrap = box.querySelector('.fx-spark-wrap');
      const readout = box.querySelector('#fxHoverReadout');
      const dot = box.querySelector('.fx-hover-dot');
      if (!wrap || !readout || !dot) return;
      let pts = [];
      try { pts = JSON.parse(wrap.getAttribute('data-fx-series') || '[]'); } catch { pts = []; }
      if (!pts.length) return;
      const latest = Number(data && data.latest) || pts[pts.length - 1].rate;
      const dec = latest < 1 ? 4 : (latest < 20 ? 3 : 2);
      const defaultTxt = `1 ${baseCurr} = ${Number(latest).toLocaleString('es-ES', { minimumFractionDigits: dec, maximumFractionDigits: dec })} ${targetCurr}`;
      const showPoint = (pt, withDate = true) => {
        dot.setAttribute('cx', pt.x.toFixed(1));
        dot.setAttribute('cy', pt.y.toFixed(1));
        if (!withDate) { readout.textContent = defaultTxt; return; }
        const dStr = pt.date ? new Date(pt.date + 'T00:00:00').toLocaleDateString('es-ES', { day: 'numeric', month: 'short' }) : '';
        readout.textContent = `${dStr} · 1 ${baseCurr} = ${Number(pt.rate).toLocaleString('es-ES', { minimumFractionDigits: dec, maximumFractionDigits: dec })} ${targetCurr}`;
      };
      wrap.addEventListener('pointermove', (ev) => {
        const r = wrap.getBoundingClientRect();
        const frac = Math.max(0, Math.min(1, (ev.clientX - r.left) / Math.max(r.width, 1)));
        const idx = Math.round(frac * (pts.length - 1));
        if (pts[idx]) showPoint(pts[idx], true);
      });
      wrap.addEventListener('pointerleave', () => showPoint(pts[pts.length - 1], false));
    };

    const key = `${baseCurr}:${targetCurr}:30`;
    if (fxSeriesCache.has(key)) {
      const cached = fxSeriesCache.get(key);
      box.innerHTML = renderFxSparklineHTML(cached, baseCurr, targetCurr);
      wireHover(cached);
      return;
    }
    if (!hasLiveBackend()) return;
    fetch(`${getApiBase()}/api/fx?base=${encodeURIComponent(baseCurr)}&target=${encodeURIComponent(targetCurr)}&days=30`)
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (!data) return;
        fxSeriesCache.set(key, data);
        const curBox = $('listingFxBox');
        if (!curBox) return;
        curBox.innerHTML = renderFxSparklineHTML(data, baseCurr, targetCurr);
        wireHover(data);
      })
      .catch(() => {});
  }

  function computeErasmusIntelligence(apt, medians) {
    const effPln = effectiveMonthlyPln(apt);
    const area = Math.max(Number(apt.area_m2 || 40), 1);
    const sqm = effPln / area;
    const medSqm = (medians && medians.sqm) || sqm;
    const medEff = (medians && medians.eff) || effPln;
    const ratio = sqm / Math.max(medSqm, 1);
    const priceScore = ratio <= 0.72 ? 35 : (ratio <= 0.88 ? 31 : (ratio <= 1.02 ? 25 : (ratio <= 1.18 ? 18 : (ratio <= 1.38 ? 12 : 7))));
    const walk = Number(apt.metro_walk_min || 0);
    const transitScore = walk <= 0 ? 12 : (walk <= 5 ? 25 : (walk <= 10 ? 20 : (walk <= 15 ? 15 : (walk <= 25 ? 9 : 4))));
    const termsBase = (apt.no_commission ? 15 : 0) + (apt.washer ? 5 : 0) + (apt.dishwasher ? 5 : 0);
    let termsAdj = 0;
    const ppl = Math.max(1, state.people || 1);
    const perPersArea = area / ppl;
    const beds = Number(apt.bedrooms || apt.rooms || 1);
    const spaceScore = (perPersArea >= 18 ? 10 : (perPersArea >= 14 ? 7 : 4)) + (beds >= ppl ? 5 : 1);

    const txt = `${apt.name || ''}\n${apt.description || ''}`;
    const flags = [];
    const fee = getBookingFeePln(apt);
    const rent = Number(apt.rent_pln || 2000);
    const bills = Number(apt.bills_pln || 0);
    const dep = Number(apt.deposit_pln || 0);
    const totalMo = Number(apt.total_pln || (rent + bills));

    if (fee >= rent * 0.85 && fee > 100) {
      flags.push({ level: 'danger', title: 'Comisión de agencia alta', detail: `Aprox. ${fmtMoneyFromPln(fee, false)} (≈ 1 mensualidad o más).` });
    }
    if (apt.commission_status === 'agency_unknown' || (/umow[aęy]\s+po[śs]rednictwa|contrato\s+de\s+agencia/i.test(txt) && !apt.no_commission && fee <= 0)) {
      flags.push({ level: 'warn', title: 'Gestionado por agencia', detail: 'El portal no cobra comisión, pero esta agencia puede aplicar honorarios (confirmar).' });
      termsAdj -= 3;
    }
    if (/min(?:imum|\.)?\s*12\s*(?:mies|m-cy|month|mes|monat)|na\s+minimum\s+rok|roczna\s+umowa|mindestmietdauer\s*12/i.test(txt)) {
      flags.push({ level: 'warn', title: 'Contrato mínimo de 12 meses', detail: 'Puede complicar estancias Erasmus de 1 solo semestre.' });
    }
    if (/najem\s+okazjonalny|umowa\s+najmu\s+okazjonalnego|alquiler\s+ocasional|occasional\s+lease/i.test(txt)) {
      flags.push({ level: 'warn', title: 'Sólo alquiler ocasional (notario)', detail: 'En Polonia requiere firmar ante notario una dirección aval en el país.' });
      termsAdj -= 5;
    }
    if (dep > 0 && apt.deposit_verified !== false && rent > 500) {
      const mult = dep / rent;
      if (mult >= 1.8) {
        flags.push({ level: 'danger', title: 'Fianza muy alta', detail: `${fmtMoneyFromPln(dep, false)} (${mult.toFixed(1)}× alquiler base).` });
        termsAdj -= 8;
      } else if (mult >= 1.25 || (totalMo > 0 && dep > totalMo * 1.02)) {
        flags.push({ level: 'warn', title: 'Fianza elevada', detail: `${fmtMoneyFromPln(dep, false)} de depósito inicial (${mult.toFixed(1)}× alquiler base).` });
        termsAdj -= 4;
      }
    }
    if (apt.bills_missing) {
      flags.push({ level: 'warn', title: 'Comunidad / gastos sin especificar', detail: 'Consulta el importe exacto de comunidad (czynsz) antes de reservar.' });
      termsAdj -= 4;
    } else if (bills >= 1000 || (rent > 0 && bills / rent >= 0.25)) {
      flags.push({ level: 'warn', title: 'Comunidad / gastos elevados', detail: `${fmtMoneyFromPln(bills, false)}/mes (${Math.round(bills / Math.max(rent, 1) * 100)}% sobre el alquiler base).` });
      termsAdj -= 5;
    }
    const utilsArr = Array.isArray(apt.utilities_extra) ? apt.utilities_extra : [];
    if (utilsArr.length > 0 || /pr[ąa]d\s*(?:wg|wed[łl]ug|dodatkowo|p[łl]atny)|electricidad\s*(?:adicional|aparte|seg[úu]n\s+consumo)|electricity\s*(?:extra|not\s+included)/i.test(txt)) {
      flags.push({ level: 'warn', title: 'Suministros aparte', detail: `${utilsArr.length ? utilsArr.join(' + ') : 'Electricidad/consumos'} pagados aparte según contador.` });
      termsAdj -= 3;
    }
    if (apt.furnishing_status === 'unfurnished' || apt.furnished === false || /wymagane\s+w[łl]asne\s+meble|nieumeblowan|bez\s+mebli|sin\s+amueblar|unfurnished/i.test(txt)) {
      flags.push({ level: 'danger', title: 'Piso sin amueblar / uso oficina', detail: 'El anuncio indica que no tiene muebles o exige muebles propios.' });
      termsAdj -= 10;
    } else if (apt.furnished_verified && apt.beds_mentioned) {
      termsAdj += 2;
    }
    if (/bez\s+windy|ohne\s+aufzug|sin\s+ascensor/i.test(txt) && /(?:[4-9]|1\d)\s*(?:p\.|pi[ęe]tr|planta|floor|og)/i.test(txt)) {
      flags.push({ level: 'warn', title: 'Sin ascensor en piso alto', detail: 'Comprueba la planta exacta antes de reservar.' });
    }
    if (beds < Number(apt.rooms || 1) && state.propertyType === 'entire' && ppl > beds) {
      flags.push({ level: 'warn', title: 'Salón contado como habitación', detail: `Anunciado como ${apt.rooms} hab., pero tiene ${beds} ${beds === 1 ? 'dormitorio real' : 'dormitorios reales'} + salón.` });
    }
    if (effPln < medEff * 0.48) {
      flags.push({ level: 'danger', title: 'Precio inusualmente bajo', detail: 'Revisa que no sea una habitación suelta o falten gastos por sumar.' });
    }

    const termsScore = Math.max(0, Math.min(25, termsBase + termsAdj));
    const score = Math.max(0, Math.min(100, Math.round(priceScore + transitScore + termsScore + spaceScore)));

    const tone = score >= 80 ? 'good' : (score >= 64 ? 'mid' : 'warn');
    const verdict = score >= 80 ? 'Excelente relación calidad/precio' : (score >= 64 ? 'Buena opción Erasmus' : 'Revisar condiciones');
    return { score, priceScore, transitScore, termsScore, spaceScore, tone, verdict, flags };
  }

  function renderErasmusIntelHTML(apt) {
    const grp = FLATS.filter((f) => (f.city_id || 'warsaw') === (apt.city_id || state.cityId) && (!apt.property_type || f.property_type === apt.property_type));
    const sqmArr = grp.map((f) => effectiveMonthlyPln(f) / Math.max(Number(f.area_m2 || 40), 1)).sort((x, y) => x - y);
    const effArr = grp.map((f) => effectiveMonthlyPln(f)).sort((x, y) => x - y);
    const intel = computeErasmusIntelligence(apt, {
      sqm: sqmArr.length ? sqmArr[Math.floor(sqmArr.length / 2)] : 70,
      eff: effArr.length ? effArr[Math.floor(effArr.length / 2)] : 4200
    });
    const r = 27;
    const circ = 2 * Math.PI * r;
    const dash = circ * (1 - intel.score / 100);
    const strokeCol = intel.tone === 'good' ? '#34D399' : (intel.tone === 'mid' ? '#8588FF' : '#F59E0B');

    return `
      <section class="listing-sec" id="listingErasmusMount">
        <h2 class="listing-sec-title">Análisis Erasmus</h2>
        <div class="erasmus-intel-card">
          <div class="erasmus-intel-top">
            <div class="erasmus-ring-wrap">
              <svg viewBox="0 0 66 66" aria-hidden="true">
                <circle cx="33" cy="33" r="${r}" fill="none" stroke="rgba(142,142,155,0.18)" stroke-width="5.5"/>
                <circle cx="33" cy="33" r="${r}" fill="none" stroke="${strokeCol}" stroke-width="5.5" stroke-linecap="round" stroke-dasharray="${circ.toFixed(1)}" stroke-dashoffset="${dash.toFixed(1)}"/>
              </svg>
              <div class="erasmus-ring-num num">${intel.score}</div>
            </div>
            <div class="erasmus-intel-meta">
              <div class="erasmus-verdict ${intel.tone}">${intel.verdict}</div>
              <div class="erasmus-intel-sub">Puntuación calculada sobre precio/m², transporte, condiciones y dormitorios reales</div>
            </div>
          </div>
          <div class="erasmus-subbars">
            <div class="erasmus-bar-item"><div class="erasmus-bar-lbl"><span>Precio/m²</span><span class="num">${intel.priceScore}/35</span></div><div class="erasmus-bar-track"><div class="erasmus-bar-fill" style="width:${Math.round(intel.priceScore / 35 * 100)}%;"></div></div></div>
            <div class="erasmus-bar-item"><div class="erasmus-bar-lbl"><span>Transporte</span><span class="num">${intel.transitScore}/25</span></div><div class="erasmus-bar-track"><div class="erasmus-bar-fill" style="width:${Math.round(intel.transitScore / 25 * 100)}%;"></div></div></div>
            <div class="erasmus-bar-item"><div class="erasmus-bar-lbl"><span>Condiciones</span><span class="num">${intel.termsScore}/25</span></div><div class="erasmus-bar-track"><div class="erasmus-bar-fill" style="width:${Math.round(intel.termsScore / 25 * 100)}%;"></div></div></div>
            <div class="erasmus-bar-item"><div class="erasmus-bar-lbl"><span>Espacio</span><span class="num">${intel.spaceScore}/15</span></div><div class="erasmus-bar-track"><div class="erasmus-bar-fill" style="width:${Math.round(intel.spaceScore / 15 * 100)}%;"></div></div></div>
          </div>
          <div class="erasmus-flags-list">
            ${intel.flags.length ? intel.flags.map((fl) => `
              <div class="erasmus-flag-row ${fl.level}">
                <span class="erasmus-flag-dot" aria-hidden="true"></span>
                <div><strong>${escapeHtml(fl.title)}</strong><span>${escapeHtml(fl.detail)}</span></div>
              </div>
            `).join('') : `<div class="erasmus-flag-row clean">✓ Sin alertas ni cláusulas problemáticas detectadas</div>`}
          </div>
        </div>
      </section>
    `;
  }

  function renderListingPage(opts = {}) {
    const apt = FLATS.find((a) => a.id === state.activeListingId);
    if (!apt) return;
    const gal = dedupeGalleryUrls(apt.gallery, apt.cover);
    if (gal.length) apt.gallery = gal;
    const isSinglePhoto = gal.length <= 1;
    const { days } = stayMonthsAndDays();
    const effPln = effectiveMonthlyPln(apt);
    const stayPln = estTotalStayPln(apt);
    const streetUrl = `https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=${apt.lat},${apt.lng}`;
    const isFav = state.favs.has(apt.id);
    const isComp = state.compareIds.includes(apt.id);
    const flexLabel = state.flexibility === 'exact' ? t('flexExact') : t('flex' + state.flexibility);
    const title = apt.display_title || apt.name;
    const cityObj = CITIES.find((c) => c.id === state.cityId) || CITIES[0];
    const nativeCurr = getCityNativeCurrency(cityObj);
    const showNative = nativeCurr !== state.curr;

    const ctxPill = $('listingContextPill');
    if (ctxPill) {
      ctxPill.innerHTML = `${svgFlag(cityObj.cc)}<span>${escapeHtml(getCityDisplayName(cityObj))}</span>${apt.district ? `<span class="listing-context-dot"></span><span>${escapeHtml(apt.district)}</span>` : ''}<span class="listing-context-plat">${escapeHtml(apt.platform_key || '')}</span>`;
    }

    const feePln = getBookingFeePln(apt);
    const feeDisplayText = feePln > 0
      ? (state.curr === 'EUR' && Number(apt.commission_eur) > 0
          ? `${Number(apt.commission_eur).toLocaleString('es-ES', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} €`
          : fmtMoneyFromPln(feePln, false))
      : (apt.commission_status === 'agency_unknown' ? 'Agencia (consultar)' : 'Sin comisión');
    const isZeroFee = feePln <= 0 && apt.commission_status !== 'agency_unknown';
    const isAgencyUnknown = feePln <= 0 && apt.commission_status === 'agency_unknown';
    const utilsExtraList = Array.isArray(apt.utilities_extra) ? apt.utilities_extra : [];
    const heroSubSuffix = utilsExtraList.length
      ? `+ ${utilsExtraList.map((u) => String(u).replace(/\s*seg[úu]n\s+consumo\s*/gi, '').trim()).filter(Boolean).join(', ')} según consumo`
      : (apt.bills_missing
          ? 'comunidad/gastos sin especificar'
          : (isAgencyUnknown ? 'comunidad incluida' : 'Todo incluido'));

    const ico = {
      area: '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M21 3H3v18h18V3z"/><path d="M3 9h18M9 21V9"/></svg>',
      rooms: '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M3 10v9M21 10v9M3 15h18M7 10V7a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2v3"/></svg>',
      metro: '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="3" width="16" height="14" rx="3"/><path d="M4 11h16M8 17l-2 4M16 17l2 4"/><circle cx="8.5" cy="14" r="1"/><circle cx="15.5" cy="14" r="1"/></svg>',
      appl: '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="3" width="16" height="18" rx="2"/><circle cx="12" cy="13" r="4"/><path d="M8 7h2M14 7h2"/></svg>',
      fee: '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/></svg>',
      cal: '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/></svg>',
      sqm: '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M3 17l6-6 4 4 8-8"/><path d="M17 7h4v4"/></svg>'
    };

    const headBlockHTML = `
      <div class="listing-head-block">
        <h1 class="listing-title" id="listingTitleHeading">${escapeHtml(title)}</h1>
        <div class="listing-sub-plain">${[
          apt.address || apt.district || '',
          apt.platform_key || ''
        ].filter(Boolean).map((p) => escapeHtml(p)).join(' · ')}</div>
      </div>
    `;

    const featuresGridHTML = `
      <div class="features-grid">
        <div class="feat-item"><span class="feat-icon">${ico.area}</span><div class="feat-txt"><div class="feat-k">Superficie</div><div class="feat-v num">${fmtArea(apt.area_m2)}</div></div></div>
        <div class="feat-item"><span class="feat-icon">${ico.rooms}</span><div class="feat-txt"><div class="feat-k">Distribución</div><div class="feat-v">${escapeHtml(
          apt.room_layout_label
            ? `${apt.room_layout_label}${apt.bedrooms_verified ? ' ✓' : ''}`
            : `${apt.rooms} ${apt.rooms === 1 ? 'habitación' : 'habitaciones'}${apt.has_salon ? ' + salón' : ''}`
        )}</div></div></div>
        ${(apt.metro_station && apt.metro_walk_min) ? `<div class="feat-item"><span class="feat-icon">${ico.metro}</span><div class="feat-txt"><div class="feat-k">Metro cercano</div><div class="feat-v num">${apt.metro_walk_min} min · ${escapeHtml(apt.metro_station)}</div></div></div>` : ''}
        ${(apt.dishwasher || apt.washer) ? `<div class="feat-item"><span class="feat-icon">${ico.appl}</span><div class="feat-txt"><div class="feat-k">Equipamiento</div><div class="feat-v">${[apt.dishwasher ? 'Lavavajillas' : '', apt.washer ? 'Lavadora' : ''].filter(Boolean).join(' y ')}</div></div></div>` : ''}
        <div class="feat-item" id="listingFurnFeatItem"><span class="feat-icon">${ico.rooms}</span><div class="feat-txt"><div class="feat-k">Mobiliario</div><div class="feat-v">${escapeHtml(apt.furnishing_label || (apt.furnished === false ? 'Sin amueblar' : 'Mobiliario sin confirmar'))}</div></div></div>
        <div class="feat-item" id="listingFeeFeatItem"><span class="feat-icon">${ico.fee}</span><div class="feat-txt"><div class="feat-k">Comisión</div><div class="feat-v">${isZeroFee ? 'Sin comisión' : escapeHtml(feeDisplayText)}</div></div></div>
        <div class="feat-item"><span class="feat-icon">${ico.cal}</span><div class="feat-txt"><div class="feat-k">Disponibilidad</div><div class="feat-v num">${apt.available_from ? escapeHtml(apt.available_from) : 'Inmediata'}</div></div></div>
        <div class="feat-item"><span class="feat-icon">${ico.sqm}</span><div class="feat-txt"><div class="feat-k">Precio por m²</div><div class="feat-v num">${fmtMoneyPerM2(effPln, apt.area_m2)}</div></div></div>
      </div>
    `;

    const priceHeroHTML = `
      <div class="listing-price-hero-card">
        <div class="listing-price-hdr" style="display:flex;justify-content:space-between;align-items:flex-start;gap:10px;">
          <div style="min-width:0;">
            <div class="listing-price-top-line">
              <div id="listingHeroPrice" class="num" style="font-size:1.72rem;font-weight:800;color:var(--emerald);letter-spacing:-0.03em;line-height:1.08;">
                ${fmtMoneyExactFromPln(effPln, state.perPerson)}
              </div>
              ${showNative ? `<span class="native-price-inline num">≈ ${fmtMoneyInCurrency(effPln, nativeCurr, state.perPerson, false)}</span>` : ''}
            </div>
            <div class="listing-price-sub">
              <span class="fee-included-dot" aria-hidden="true"></span>
              <span>${state.perPerson ? t('perPerson') : t('entireFlat')} · ${escapeHtml(heroSubSuffix)}</span>
            </div>
          </div>
          <button type="button" class="heart-btn" aria-label="${t('favorite')}" aria-pressed="${isFav}" data-fav-apt="${apt.id}">${svgHeart(isFav)}</button>
        </div>

        <div class="listing-price-toggle-row" role="group" aria-label="Modo de precio">
          <button type="button" class="listing-price-toggle-btn ${state.perPerson ? 'active' : ''}" data-list-per-person="1">${t('perPerson')}</button>
          <button type="button" class="listing-price-toggle-btn ${!state.perPerson ? 'active' : ''}" data-list-per-person="0">${t('entireFlat')}</button>
        </div>

        <a href="${apt.url}" target="_blank" rel="noopener noreferrer" class="sp-cta listing-hero-cta" style="width:100%;margin-left:0;text-decoration:none;justify-content:center;">
          ${t('openListing')} (${escapeHtml(apt.platform_key || '')}) ↗
        </a>
      </div>
    `;

    const costValHTML = (plnAmt, splitFlag, highlight = false) => `
      <div class="cost-val-inline">
        ${showNative ? `<span class="cost-val-inline-native num">${fmtMoneyInCurrency(plnAmt, nativeCurr, splitFlag, false)}</span>` : ''}
        <strong class="num"${highlight ? ' style="color:var(--emerald);"' : ''}>${fmtMoneyFromPln(plnAmt, splitFlag)}</strong>
      </div>
    `;

    const breakdownHTML = `
      <div class="listing-breakdown-card">
        <div class="listing-bd-hdr">
          <div class="listing-bd-title">Desglose de costes</div>
          <span class="listing-bd-mode-pill">${state.perPerson ? `Por persona (÷ ${state.people})` : 'Piso entero'}</span>
        </div>
        <div class="listing-stay-box">
          <span style="color:var(--text-muted);">${t('stayDuration')}:</span>
          <strong class="num" style="margin-left:6px;">${fmtShortDate(state.checkIn)} – ${fmtShortDate(state.checkOut)} (${flexLabel})</strong>
        </div>
        <div>
          <div class="cost-row"><span>${t('baseRent')}</span>${costValHTML(apt.rent_pln, state.perPerson)}</div>
          <div class="cost-row"><span>${t('bills')}</span>${apt.bills_missing ? '<strong class="num cost-muted">Sin especificar</strong>' : (Number(apt.bills_pln || 0) === 0 ? '<strong class="num">Incluida</strong>' : costValHTML(apt.bills_pln, state.perPerson))}</div>
          ${Number(apt.parking_extra_pln || 0) > 0 ? `<div class="cost-row"><span>Garaje / parking (opc.)</span>${costValHTML(apt.parking_extra_pln, state.perPerson)}</div>` : ''}
          <div class="cost-row cost-row-total"><span>Total mensual${state.perPerson ? ' / pers.' : ''}</span>${costValHTML(apt.total_pln, state.perPerson)}</div>
          ${state.perPerson ? `<div class="cost-sub-note num">Piso entero: ${fmtMoneyFromPln(apt.total_pln, false)}/mes${showNative ? ` ≈ ${fmtMoneyInCurrency(apt.total_pln, nativeCurr, false, false)}` : ''}</div>` : ''}
          ${utilsExtraList.length ? `<div class="cost-row"><span>Suministros aparte</span><span class="cost-warn-val">${escapeHtml(utilsExtraList.map((u) => String(u).replace(/\s*seg[úu]n\s+consumo\s*/gi, '').trim()).filter(Boolean).join(' + '))} (según consumo)</span></div>` : ''}
          <div class="cost-row"><span>${t('deposit')} (reembolsable)</span>${(apt.deposit_verified === false || !Number(apt.deposit_pln || 0)) ? '<strong class="num cost-muted">Sin especificar</strong>' : costValHTML(apt.deposit_pln, state.perPerson)}</div>
          <div class="cost-row"><span>${t('commission')}</span>${feePln > 0 ? costValHTML(feePln, state.perPerson) : (isAgencyUnknown ? '<strong class="cost-warn-val">Agencia (consultar)</strong>' : '<strong class="num">0,00 € (Sin comisión)</strong>')}</div>
          <div class="cost-row"><span>${t('estTotalStay')} (${days} ${t('days')})</span>${costValHTML(stayPln, state.perPerson, true)}</div>
        </div>
        ${showNative ? `<div class="fx-live-box" id="listingFxBox">${renderFxSparklineHTML(fxSeriesCache.get(`${state.curr}:${nativeCurr}:30`) || null, state.curr, nativeCurr)}</div>` : ''}
        ${(Array.isArray(apt.price_history) && apt.price_history.length >= 2) ? `
          <div class="price-history-box">
            <div class="price-history-title">Historial de precio</div>
            ${apt.price_history.slice(-4).reverse().map((pt) => {
              const dStr = pt.ts ? new Date(pt.ts * 1000).toLocaleDateString('es-ES', { day: '2-digit', month: 'short' }) : '';
              return `<div class="price-history-row"><span>${escapeHtml(dStr)}</span><strong class="num">${fmtMoneyFromPln(pt.pln, state.perPerson)}</strong></div>`;
            }).join('')}
            ${Number(apt.price_drop_pln || 0) >= 25 ? `<div class="price-history-drop num">↓ Bajó ${fmtMoneyFromPln(apt.price_drop_pln, state.perPerson)} desde el registro anterior</div>` : ''}
          </div>
        ` : ''}
        <button type="button" class="pill-btn ${isComp ? 'active' : ''}" data-comp-apt="${apt.id}" style="width:100%;justify-content:center;">
          ${t('compare')}
        </button>
      </div>
    `;

    const alsoOnHTML = (Array.isArray(apt.also_on) && apt.also_on.length > 0) ? `
      <section class="listing-sec">
        <h2 class="listing-sec-title">También en otros portales</h2>
        <div class="also-on-card">
          <a href="${escapeHtml(apt.url || '#')}" target="_blank" rel="noopener noreferrer" class="also-on-row best">
            <div class="also-on-left">
              <div class="also-on-plat-wrap">
                <span class="also-on-logo" title="${escapeHtml(apt.platform_key || '')}">${getPortalMonochromeLogoHTML(apt.platform_key, true)}</span>
                <span class="also-on-best-tag">Mejor opción</span>
              </div>
              <span class="also-on-fee">${isZeroFee ? 'Sin comisión' : escapeHtml(feeDisplayText)}</span>
            </div>
            <div class="also-on-right">
              <div class="also-on-price-stack">
                <span class="also-on-price num">${fmtMoneyFromPln(apt.total_pln, state.perPerson)}</span>
                ${showNative ? `<span class="also-on-native num">${fmtMoneyInCurrency(apt.total_pln, nativeCurr, state.perPerson, false)}</span>` : ''}
              </div>
              <span class="also-on-arrow" aria-hidden="true">↗</span>
            </div>
          </a>
          ${apt.also_on.map((alt) => {
            const diffPln = Number(alt.diff_pln || 0);
            const diffLbl = diffPln > 0 ? `+${fmtMoneyFromPln(diffPln, state.perPerson)}` : (diffPln < 0 ? `-${fmtMoneyFromPln(Math.abs(diffPln), state.perPerson)}` : 'Igual');
            return `
              <a href="${escapeHtml(alt.url || '#')}" target="_blank" rel="noopener noreferrer" class="also-on-row">
                <div class="also-on-left">
                  <div class="also-on-plat-wrap">
                    <span class="also-on-logo" title="${escapeHtml(alt.platform_key || '')}">${getPortalMonochromeLogoHTML(alt.platform_key, true)}</span>
                  </div>
                  <span class="also-on-fee">${alt.no_commission ? 'Sin comisión' : escapeHtml(alt.fee_label || 'Agencia')}</span>
                </div>
                <div class="also-on-right">
                  <span class="also-on-diff num">${diffLbl}</span>
                  <div class="also-on-price-stack">
                    <span class="also-on-price num">${fmtMoneyFromPln(alt.total_pln, state.perPerson)}</span>
                    ${showNative ? `<span class="also-on-native num">${fmtMoneyInCurrency(alt.total_pln, nativeCurr, state.perPerson, false)}</span>` : ''}
                  </div>
                  <span class="also-on-arrow" aria-hidden="true">↗</span>
                </div>
              </a>
            `;
          }).join('')}
        </div>
      </section>
    ` : '';

    const descAndMapHTML = `
      <section class="listing-sec">
        <div class="desc-dual-stack">
          <div class="desc-card desc-card-translated" id="listingDescTranslated">
            <div class="desc-card-hdr">
              <span class="desc-card-title">${tFallback('descTranslatedTitle', 'Descripción traducida')}</span>
              <span class="desc-lang-pill">${state.lang.toUpperCase()}</span>
            </div>
            ${(apt._translatedDesc && apt._translatedLang === state.lang)
              ? `<p class="desc-body" id="listingDescTranslatedBody">${escapeHtml(apt._translatedDesc)}</p>`
              : `<p class="desc-body desc-body-loading" id="listingDescTranslatedBody">${tFallback('translatingMsg', 'Traduciendo descripción…')}</p>`}
          </div>
          <div class="desc-card desc-card-original" id="listingDescOriginal">
            <div class="desc-card-hdr">
              <span class="desc-card-title">${tFallback('descOriginalTitle', 'Texto original')}</span>
            </div>
            <p class="desc-body" id="listingDescOriginalBody">${escapeHtml(cleanDescNewlinesClient(apt.description || ''))}</p>
          </div>
        </div>
      </section>

      <section class="listing-sec listing-map-sec">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:14px;">
          <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
            <h2 class="listing-sec-title" style="margin-bottom:0;">${t('locationTitle')}</h2>
            ${Number(apt.location_radius_m || 0) >= 60 ? `<span class="loc-radius-pill num">Zona aproximada · radio ~${Math.round(Number(apt.location_radius_m))} m</span>` : ''}
          </div>
          <a href="${streetUrl}" target="_blank" rel="noopener noreferrer" class="pill-btn" style="text-decoration:none;">🌍 ${t('streetView')}</a>
        </div>
        ${(state.selectedCampus && apt._commute && apt._commute.campusId === state.selectedCampus.id) ? (() => {
          const cm = apt._commute;
          const mLbl = getTransitModeLabel(cm.mode);
          let legsHtml = '';
          if (cm.directWalk) {
            legsHtml = `<span>${cm.minutes} min a pie directo</span>`;
          } else if (cm.estimated) {
            legsHtml = `<span>~${cm.minutes} min en transporte público</span>`;
          } else {
            legsHtml = `<span>${cm.walkToMin} min a pie</span><span>→</span><span class="commute-line-pill" style="background:${escapeHtml(cm.lineColor || '#6366f1')};">${escapeHtml(mLbl)}${cm.lineRef ? ` ${escapeHtml(cm.lineRef)}` : ''}</span><span>${escapeHtml(cm.boardStop ? cm.boardStop.name : '')} → ${escapeHtml(cm.alightStop ? cm.alightStop.name : '')}</span><span>→</span><span>${cm.walkFromMin} min a pie</span>`;
          }
          return `<div class="commute-route-bar"><div class="commute-route-main"><span>🎓</span><span>${cm.minutes} min a ${escapeHtml(state.selectedCampus.name)}</span></div><div class="commute-route-legs">${legsHtml}</div></div>`;
        })() : ''}
        <div id="listingMiniMap"></div>
      </section>
    `;

    if (isSinglePhoto) {
      $('listingMainContent').innerHTML = `
        <div class="listing-grid">
          <div class="listing-left-col">
            <div id="listingMosaicMount">${renderListingMosaicHTML(apt, gal, title, true)}</div>
            ${headBlockHTML}
            <div class="listing-body-sections">
              <section class="listing-sec">
                <h2 class="listing-sec-title">${t('featuresTitle')}</h2>
                ${featuresGridHTML}
              </section>
              ${renderErasmusIntelHTML(apt)}
              ${alsoOnHTML}
              ${descAndMapHTML}
            </div>
          </div>
          <aside class="listing-right-col">
            ${priceHeroHTML}
            ${breakdownHTML}
          </aside>
        </div>
      `;
    } else {
      $('listingMainContent').innerHTML = `
        <div id="listingMosaicMount">${renderListingMosaicHTML(apt, gal, title, false)}</div>
        <div class="listing-grid">
          <div class="listing-left-col">
            ${headBlockHTML}
            <div class="listing-body-sections">
              <section class="listing-sec">
                <h2 class="listing-sec-title">${t('featuresTitle')}</h2>
                ${featuresGridHTML}
              </section>
              ${renderErasmusIntelHTML(apt)}
              ${alsoOnHTML}
              ${descAndMapHTML}
            </div>
          </div>
          <aside class="listing-right-col">
            ${priceHeroHTML}
            ${breakdownHTML}
          </aside>
        </div>
      `;
    }

    if (showNative) {
      hydrateListingFxChart(state.curr, nativeCurr);
    }

    if (listingMiniMapTimer) clearTimeout(listingMiniMapTimer);
    listingMiniMapTimer = setTimeout(() => {
      if (state.activeListingId !== apt.id || $('listingView').classList.contains('hidden')) return;
      if (listingMiniMap) {
        if (listingMiniMarker) { listingMiniMarker.remove(); listingMiniMarker = null; }
        if (listingMiniCampusMarker) { listingMiniCampusMarker.remove(); listingMiniCampusMarker = null; }
        listingMiniMap.remove();
        listingMiniMap = null;
      }
      const el = $('listingMiniMap');
      if (el && typeof maplibregl !== 'undefined') {
        const effTheme = getEffectiveMapTheme();
        listingMiniMap = new maplibregl.Map({
          container: el,
          style: buildFlatEuMapStyle(effTheme, state.lang),
          center: [apt.lng, apt.lat],
          zoom: 14.5,
          scrollZoom: false,
          attributionControl: false
        });
        listingMiniMap._fpTheme = effTheme;
        listingMiniMap._fpLang = state.lang;
        listingMiniMap.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'bottom-right');
        const pinEl = document.createElement('div');
        pinEl.className = 'price-pin active';
        pinEl.textContent = fmtMoneyFromPln(effPln);
        listingMiniMarker = new maplibregl.Marker({ element: pinEl })
          .setLngLat([apt.lng, apt.lat])
          .addTo(listingMiniMap);

        const camp = state.selectedCampus;
        const cm = apt._commute;
        const hasCampus = Boolean(camp && isFinite(camp.lat) && isFinite(camp.lng) && cm && cm.campusId === camp.id);
        const radiusM = Number(apt.location_radius_m || 0);
        const hasRadius = radiusM >= 60 && isFinite(apt.lat) && isFinite(apt.lng);

        if (hasCampus) {
          const cEl = document.createElement('div');
          cEl.className = 'campus-map-marker';
          cEl.innerHTML = `${GRAD_CAP_SVG}<span class="campus-map-label">${escapeHtml(camp.short || camp.name)}</span>`;
          listingMiniCampusMarker = new maplibregl.Marker({ element: cEl, anchor: 'center' })
            .setLngLat([camp.lng, camp.lat])
            .addTo(listingMiniMap);
        }

        if (hasRadius || hasCampus) {
          const drawMiniMapOverlays = () => {
            if (!listingMiniMap || state.activeListingId !== apt.id) return;
            try {
              const b = new maplibregl.LngLatBounds();
              b.extend([apt.lng, apt.lat]);

              if (hasRadius) {
                const circleCoords = createGeodesicCircleCoords(apt.lat, apt.lng, radiusM, 64);
                circleCoords.forEach((p) => { if (Array.isArray(p) && p.length >= 2) b.extend([p[0], p[1]]); });
                if (!listingMiniMap.getSource('flat-radius-src')) {
                  listingMiniMap.addSource('flat-radius-src', {
                    type: 'geojson',
                    data: { type: 'Feature', geometry: { type: 'Polygon', coordinates: [circleCoords] } }
                  });
                  listingMiniMap.addLayer({
                    id: 'flat-radius-fill',
                    type: 'fill',
                    source: 'flat-radius-src',
                    paint: {
                      'fill-color': '#6366f1',
                      'fill-opacity': 0.16
                    }
                  });
                  listingMiniMap.addLayer({
                    id: 'flat-radius-line',
                    type: 'line',
                    source: 'flat-radius-src',
                    paint: {
                      'line-color': '#818cf8',
                      'line-width': 2,
                      'line-opacity': 0.85,
                      'line-dasharray': [3, 2]
                    }
                  });
                }
              }

              if (hasCampus) {
                const walkFeatures = [];
                if (cm.directWalk || cm.estimated || !cm.boardStop || !cm.alightStop) {
                  walkFeatures.push({
                    type: 'Feature',
                    geometry: { type: 'LineString', coordinates: [[apt.lng, apt.lat], [camp.lng, camp.lat]] }
                  });
                } else {
                  walkFeatures.push({
                    type: 'Feature',
                    geometry: { type: 'LineString', coordinates: [[apt.lng, apt.lat], [cm.boardStop.lng, cm.boardStop.lat]] }
                  });
                  walkFeatures.push({
                    type: 'Feature',
                    geometry: { type: 'LineString', coordinates: [[cm.alightStop.lng, cm.alightStop.lat], [camp.lng, camp.lat]] }
                  });
                }
                if (!listingMiniMap.getSource('commute-walk-src')) {
                  listingMiniMap.addSource('commute-walk-src', {
                    type: 'geojson',
                    data: { type: 'FeatureCollection', features: walkFeatures }
                  });
                  listingMiniMap.addLayer({
                    id: 'commute-walk-line',
                    type: 'line',
                    source: 'commute-walk-src',
                    paint: {
                      'line-color': '#a5b4fc',
                      'line-width': 3,
                      'line-dasharray': [2, 2],
                      'line-opacity': 0.92
                    }
                  });
                }
                if (!cm.directWalk && !cm.estimated && Array.isArray(cm.transitCoords) && cm.transitCoords.length >= 2) {
                  if (!listingMiniMap.getSource('commute-transit-src')) {
                    listingMiniMap.addSource('commute-transit-src', {
                      type: 'geojson',
                      data: { type: 'Feature', geometry: { type: 'LineString', coordinates: cm.transitCoords } }
                    });
                    listingMiniMap.addLayer({
                      id: 'commute-transit-line',
                      type: 'line',
                      source: 'commute-transit-src',
                      layout: { 'line-cap': 'round', 'line-join': 'round' },
                      paint: {
                        'line-color': cm.lineColor || '#6366f1',
                        'line-width': 4.5,
                        'line-opacity': 0.96
                      }
                    });
                  }
                  const stopPts = [];
                  if (cm.boardStop) stopPts.push({ type: 'Feature', geometry: { type: 'Point', coordinates: [cm.boardStop.lng, cm.boardStop.lat] } });
                  if (cm.alightStop) stopPts.push({ type: 'Feature', geometry: { type: 'Point', coordinates: [cm.alightStop.lng, cm.alightStop.lat] } });
                  if (stopPts.length && !listingMiniMap.getSource('commute-stops-src')) {
                    listingMiniMap.addSource('commute-stops-src', {
                      type: 'geojson',
                      data: { type: 'FeatureCollection', features: stopPts }
                    });
                    listingMiniMap.addLayer({
                      id: 'commute-stops-circle',
                      type: 'circle',
                      source: 'commute-stops-src',
                      paint: {
                        'circle-radius': 5.5,
                        'circle-color': '#ffffff',
                        'circle-stroke-width': 2.5,
                        'circle-stroke-color': cm.lineColor || '#6366f1'
                      }
                    });
                  }
                }
                b.extend([camp.lng, camp.lat]);
                if (Array.isArray(cm.transitCoords)) {
                  cm.transitCoords.forEach((p) => { if (Array.isArray(p) && p.length >= 2) b.extend([p[0], p[1]]); });
                }
              }

              listingMiniMap.fitBounds(b, { padding: 44, maxZoom: hasRadius ? 15.2 : 14.8, duration: 0 });
            } catch {}
          };

          if (listingMiniMap.isStyleLoaded()) drawMiniMapOverlays();
          else listingMiniMap.once('load', drawMiniMapOverlays);
        }
      }
    }, opts.deferMiniMapMs || 30);

    // Async full description fetch (for truncated texts) + auto-translation (cached + race-safe)
    const rawDesc = String(apt.description || '').trim();
    const targetLang = state.lang;
    const reqAptId = apt.id;
    const needsFullDetail = Boolean(apt.url) && hasLiveBackend() && !apt._fullDescLoaded;
    const transBody = $('listingDescTranslatedBody');
    if (transBody) {
      if (apt._fullDescLoaded && apt._translatedDesc && apt._translatedLang === targetLang) {
        if (apt._translatedTitle && $('listingTitleHeading') && !isListingFlipActive) {
          $('listingTitleHeading').textContent = apt._translatedTitle;
        }
        return;
      }
      const detailKey = `detail_v7:${targetLang}:${apt.url || reqAptId}`;
      const applyGeoEnrichment = (geoObj) => {
        if (!geoObj || !isFinite(Number(geoObj.lat)) || !isFinite(Number(geoObj.lng))) return false;
        const nLat = Number(geoObj.lat);
        const nLng = Number(geoObj.lng);
        const nRad = Math.max(0, Math.round(Number(geoObj.location_radius_m || 0)));
        const moved = distanceMeters(apt.lat, apt.lng, nLat, nLng) > 15;
        const radChanged = Number(apt.location_radius_m || 0) !== nRad;
        if (moved || radChanged) {
          apt.lat = nLat;
          apt.lng = nLng;
          apt.location_radius_m = nRad;
          apt.location_exact = Boolean(nRad < 60);
          if (geoObj.metro_station) apt.metro_station = geoObj.metro_station;
          if (geoObj.metro_line) apt.metro_line = geoObj.metro_line;
          if (Number(geoObj.metro_walk_min || 0) > 0) apt.metro_walk_min = Number(geoObj.metro_walk_min);
          if (state.selectedCampus) computeCityCommutesForCampus(state.selectedCampus);
          if (map && typeof syncFlatPinsOnMap === 'function') {
            try { syncFlatPinsOnMap(getFilteredFlats({ ignoreMapBounds: true })); } catch {}
          }
          return true;
        }
        return false;
      };
      const applyFinancialEnrichment = (finObj, skipRender = false) => {
        if (!finObj || typeof finObj !== 'object' || finObj.bills_pln === undefined) return false;
        const fields = [
          'bills_pln', 'bills_verified', 'bills_missing', 'parking_extra_pln',
          'deposit_pln', 'deposit_verified', 'utilities_extra',
          'agency_fee_pln', 'commission_eur', 'no_commission', 'commission_status',
          'fee_label', 'total_pln'
        ];
        let changed = false;
        fields.forEach((k) => {
          if (finObj[k] === undefined) return;
          const prev = JSON.stringify(apt[k]);
          const next = JSON.stringify(finObj[k]);
          if (prev !== next) {
            apt[k] = finObj[k];
            changed = true;
          }
        });
        if (changed && Number(apt.area_m2 || 0) > 0 && Number(apt.total_pln || 0) > 0) {
          apt.price_per_m2_pln = Math.round((Number(apt.total_pln) / Number(apt.area_m2)) * 10) / 10;
        }
        if (changed && !skipRender && !isListingFlipActive && state.activeListingId === reqAptId) {
          renderListingPage({ deferMiniMapMs: 0 });
        }
        return changed;
      };
      const applyFurnishingEnrichment = (furnObj) => {
        if (!furnObj || typeof furnObj !== 'object' || furnObj.furnishing_status === undefined) return false;
        let changed = false;
        ['furnished', 'furnished_verified', 'beds_mentioned', 'furnishing_status', 'furnishing_label'].forEach((k) => {
          if (furnObj[k] === undefined) return;
          if (apt[k] !== furnObj[k]) { apt[k] = furnObj[k]; changed = true; }
        });
        return changed;
      };
      const applyGalleryEnrichment = (newGal, gatedFlag, skipRender = false) => {
        const merged = dedupeGalleryUrls([...(apt.gallery || []), ...(Array.isArray(newGal) ? newGal : [])], apt.cover);
        const prevLen = (apt.gallery || []).length;
        const prevGate = Boolean(apt._photosLoginGated);
        if (merged.length > prevLen) apt.gallery = merged;
        if (gatedFlag && apt.gallery.length <= 1) apt._photosLoginGated = true;
        else if (apt.gallery.length > 1) apt._photosLoginGated = false;
        if (prevLen <= 1 && apt.gallery.length > 1 && !skipRender && !isListingFlipActive) {
          renderListingPage({ deferMiniMapMs: 0 });
          return true;
        }
        if ((apt.gallery.length !== prevLen || Boolean(apt._photosLoginGated) !== prevGate) && !skipRender && $('listingMosaicMount')) {
          $('listingMosaicMount').innerHTML = renderListingMosaicHTML(apt, apt.gallery, title, apt.gallery.length <= 1);
        }
        return prevLen <= 1 && apt.gallery.length > 1;
      };

      if (needsFullDetail && translationCache.has(detailKey)) {
        try {
          const cached = JSON.parse(translationCache.get(detailKey));
          apt._fullDescLoaded = true;
          if (cached.original) apt.description = cached.original;
          if (cached.translated) {
            apt._translatedDesc = cached.translated;
            apt._translatedLang = targetLang;
          }
          if (cached.title) apt._translatedTitle = cached.title;
          const finCh = cached.fin ? applyFinancialEnrichment(cached.fin, true) : false;
          const furnCh = cached.furn ? applyFurnishingEnrichment(cached.furn) : false;
          const geoCh = cached.geo ? applyGeoEnrichment(cached.geo) : false;
          const galCh = applyGalleryEnrichment(cached.gallery, cached.photos_login_gated, true);
          if ((finCh || furnCh || geoCh || galCh) && !isListingFlipActive) {
            renderListingPage({ deferMiniMapMs: 0 });
            return;
          }
          if (cached.translated && $('listingDescTranslatedBody')) {
            $('listingDescTranslatedBody').classList.remove('desc-body-loading');
            $('listingDescTranslatedBody').textContent = cached.translated;
          }
          if (cached.original && $('listingDescOriginalBody')) {
            $('listingDescOriginalBody').textContent = cached.original;
          }
          if (cached.title && $('listingTitleHeading')) {
            $('listingTitleHeading').textContent = cached.title;
          }
          return;
        } catch {}
      }

      if (needsFullDetail) {
        const mySeq = ++listingDescReqSeq;
        const qs = new URLSearchParams({
          url: apt.url,
          target: targetLang,
          title: title
        });
        fetch(`${getApiBase()}/api/listing_detail?${qs.toString()}`)
          .then((r) => { if (!r.ok) throw new Error('detail_http'); return r.json(); })
          .then((data) => {
            if (state.activeListingId !== reqAptId || state.lang !== targetLang || mySeq !== listingDescReqSeq) return;
            const fullOrig = (data && typeof data.original_description === 'string' && data.original_description.trim())
              ? data.original_description.trim()
              : (data && typeof data.description === 'string' && data.description.trim()
                ? data.description.trim()
                : (data && typeof data.original === 'string' && data.original.trim() ? data.original.trim() : rawDesc));
            const fullTrans = (data && typeof data.translated_description === 'string' && data.translated_description.trim())
              ? data.translated_description.trim()
              : (data && typeof data.translated === 'string' && data.translated.trim() ? data.translated.trim() : '');
            const transTitle = (data && typeof data.translated_title === 'string' && data.translated_title.trim())
              ? data.translated_title.trim() : '';
            const detGallery = (data && Array.isArray(data.gallery)) ? data.gallery : [];
            const detGated = Boolean(data && data.photos_login_gated);
            const bestOrig = (fullOrig && fullOrig.length >= rawDesc.length) ? fullOrig : rawDesc;

            // 1. Mutate ALL fields in memory FIRST so any re-render sees FULL desc & FULL translation!
            apt._fullDescLoaded = true;
            if (bestOrig && bestOrig.length >= rawDesc.length) apt.description = bestOrig;
            if (fullTrans) {
              apt._translatedDesc = fullTrans;
              apt._translatedLang = targetLang;
            }
            if (transTitle) apt._translatedTitle = transTitle;
            if (data && data.bedrooms !== undefined) {
              apt.rooms = Number(data.rooms || apt.rooms);
              apt.bedrooms = Number(data.bedrooms || apt.bedrooms);
              apt.bedrooms_verified = Boolean(data.bedrooms_verified);
              apt.has_salon = Boolean(data.has_salon);
              if (data.room_layout_label) apt.room_layout_label = data.room_layout_label;
            }
            const finCh = (data && data.bills_pln !== undefined) ? applyFinancialEnrichment(data, true) : false;
            const furnCh = (data && data.furnishing_status !== undefined) ? applyFurnishingEnrichment(data) : false;
            const geoCh = (data && data.lat !== undefined && data.lng !== undefined) ? applyGeoEnrichment(data) : false;
            const galCh = applyGalleryEnrichment(detGallery, detGated, true);

            if (fullTrans && fullOrig.length >= rawDesc.length) {
              translationCache.set(detailKey, JSON.stringify({
                original: bestOrig,
                translated: fullTrans,
                title: transTitle,
                gallery: apt.gallery || [],
                photos_login_gated: Boolean(apt._photosLoginGated),
                fin: (data && data.bills_pln !== undefined) ? {
                  bills_pln: apt.bills_pln,
                  bills_verified: apt.bills_verified,
                  bills_missing: apt.bills_missing,
                  parking_extra_pln: apt.parking_extra_pln,
                  deposit_pln: apt.deposit_pln,
                  deposit_verified: apt.deposit_verified,
                  utilities_extra: apt.utilities_extra,
                  agency_fee_pln: apt.agency_fee_pln,
                  commission_eur: apt.commission_eur,
                  no_commission: apt.no_commission,
                  commission_status: apt.commission_status,
                  fee_label: apt.fee_label,
                  total_pln: apt.total_pln
                } : null,
                furn: (data && data.furnishing_status !== undefined) ? {
                  furnished: apt.furnished,
                  furnished_verified: apt.furnished_verified,
                  beds_mentioned: apt.beds_mentioned,
                  furnishing_status: apt.furnishing_status,
                  furnishing_label: apt.furnishing_label
                } : null,
                geo: (data && data.lat !== undefined && data.lng !== undefined) ? {
                  lat: apt.lat,
                  lng: apt.lng,
                  location_radius_m: apt.location_radius_m,
                  location_exact: apt.location_exact,
                  metro_station: apt.metro_station,
                  metro_line: apt.metro_line,
                  metro_walk_min: apt.metro_walk_min
                } : null
              }));
              saveTranslationCache();
            }

            // 2. Re-render ONCE if structure/financials/furnishing/geo changed; else patch DOM nodes in place
            if ((finCh || furnCh || geoCh || galCh) && !isListingFlipActive) {
              renderListingPage({ deferMiniMapMs: 0 });
              if (!fullTrans) throw new Error('detail_no_translation');
              return;
            }
            if (bestOrig && $('listingDescOriginalBody')) {
              $('listingDescOriginalBody').textContent = bestOrig;
            }
            if (apt.room_layout_label) {
              const layoutEl = document.querySelector('#listingMainContent .features-grid .feat-item:nth-child(2) .feat-v');
              if (layoutEl) layoutEl.textContent = `${apt.room_layout_label}${apt.bedrooms_verified ? ' ✓' : ''}`;
            }
            if (transTitle && $('listingTitleHeading')) {
              if (isListingFlipActive) pendingTranslatedTitle = transTitle;
              else $('listingTitleHeading').textContent = transTitle;
            }
            if (fullTrans && fullOrig.length >= rawDesc.length && $('listingDescTranslatedBody')) {
              const node = $('listingDescTranslatedBody');
              node.classList.remove('desc-body-loading');
              node.textContent = fullTrans;
              return;
            }
            throw new Error('detail_no_translation');
          })
          .catch(() => {
            if (state.activeListingId !== reqAptId || state.lang !== targetLang || mySeq !== listingDescReqSeq) return;
            const fallbackText = String(apt.description || rawDesc).trim();
            if (!fallbackText) {
              if ($('listingDescTranslatedBody')) {
                $('listingDescTranslatedBody').classList.remove('desc-body-loading');
                $('listingDescTranslatedBody').textContent = '—';
              }
              return;
            }
            fetchListingTranslation(fallbackText, targetLang)
              .then((translated) => {
                if (state.activeListingId !== reqAptId || state.lang !== targetLang || mySeq !== listingDescReqSeq) return;
                apt._translatedDesc = translated;
                apt._translatedLang = targetLang;
                const node = $('listingDescTranslatedBody');
                if (!node) return;
                node.classList.remove('desc-body-loading');
                node.textContent = translated;
              })
              .catch(() => {
                if (state.activeListingId !== reqAptId || state.lang !== targetLang || mySeq !== listingDescReqSeq) return;
                const node = $('listingDescTranslatedBody');
                if (!node) return;
                node.classList.remove('desc-body-loading');
                node.textContent = fallbackText;
              });
          });
      } else if (!rawDesc) {
        transBody.classList.remove('desc-body-loading');
        transBody.textContent = '—';
      } else {
        const mySeq = ++listingDescReqSeq;
        const cacheKey = `${targetLang}:${rawDesc.length}:${hashTextShort(rawDesc)}`;
        if (translationCache.has(cacheKey)) {
          const cachedT = translationCache.get(cacheKey);
          apt._translatedDesc = cachedT;
          apt._translatedLang = targetLang;
          transBody.classList.remove('desc-body-loading');
          transBody.textContent = cachedT;
        } else {
          fetchListingTranslation(rawDesc, targetLang)
            .then((translated) => {
              if (state.activeListingId !== reqAptId || state.lang !== targetLang || mySeq !== listingDescReqSeq) return;
              apt._translatedDesc = translated;
              apt._translatedLang = targetLang;
              const node = $('listingDescTranslatedBody');
              if (!node) return;
              node.classList.remove('desc-body-loading');
              node.textContent = translated;
            })
            .catch(() => {
              if (state.activeListingId !== reqAptId || state.lang !== targetLang || mySeq !== listingDescReqSeq) return;
              const node = $('listingDescTranslatedBody');
              if (!node) return;
              node.classList.remove('desc-body-loading');
              node.textContent = rawDesc;
            });
        }
      }
    }
  }

  // ==================== TRUE FULLSCREEN PHOTO LIGHTBOX (ZERO ROOM LABELS) ====================
  function openLightbox(idx = 0) {
    state.lightboxIdx = idx;
    renderLightbox();
    $('lightboxModal').classList.remove('hidden');
  }

  function renderLightbox() {
    const apt = FLATS.find((a) => a.id === state.activeListingId);
    if (!apt) return;
    const gal = apt.gallery && apt.gallery.length ? apt.gallery : [apt.cover];
    const title = apt.display_title || apt.name;

    $('lightboxContent').innerHTML = `
      <div class="lightbox-hdr">
        <strong style="font-size:0.96rem;">${title}</strong>
        <button type="button" class="icon-btn" id="closeLightboxBtn" aria-label="${t('close')}">✕</button>
      </div>
      <div class="lightbox-stage" id="lbStage">
        <img id="lbMainImg" src="${gal[state.lightboxIdx]}" alt="${title}">
        <button type="button" class="car-arrow car-prev" style="opacity:1;width:40px;height:40px;left:16px;" id="lbPrevBtn" aria-label="${t('previousPhoto')}">‹</button>
        <button type="button" class="car-arrow car-next" style="opacity:1;width:40px;height:40px;right:16px;" id="lbNextBtn" aria-label="${t('nextPhoto')}">›</button>
        <button type="button" class="lightbox-zoom-pill hidden num" id="lbZoomPill" aria-label="Restablecer zoom">100% · Restablecer</button>
        <span class="lightbox-counter num">${state.lightboxIdx + 1} / ${gal.length}</span>
      </div>
      <div class="thumb-strip">
        ${gal.map((url, idx) => `
          <button type="button" class="thumb-btn ${idx === state.lightboxIdx ? 'active' : ''}" data-lb-thumb="${idx}" aria-label="Photo ${idx + 1}">
            <img src="${url}" alt="" loading="lazy">
          </button>
        `).join('')}
      </div>
    `;
    $('closeLightboxBtn').onclick = () => $('lightboxModal').classList.add('hidden');
    $('lbPrevBtn').onclick = () => stepLightbox(-1);
    $('lbNextBtn').onclick = () => stepLightbox(1);

    // Interactive wheel zoom + drag-to-pan + double-click toggle
    const stageEl = $('lbStage');
    const imgEl = $('lbMainImg');
    const zoomPill = $('lbZoomPill');
    if (stageEl && imgEl) {
      let scale = 1;
      let tx = 0;
      let ty = 0;
      let dragging = false;
      let startX = 0;
      let startY = 0;
      let baseTx = 0;
      let baseTy = 0;

      const clampPan = () => {
        if (scale <= 1.02) { scale = 1; tx = 0; ty = 0; return; }
        const maxX = Math.max(0, (imgEl.clientWidth * (scale - 1)) * 0.5 + 80);
        const maxY = Math.max(0, (imgEl.clientHeight * (scale - 1)) * 0.5 + 80);
        tx = Math.max(-maxX, Math.min(maxX, tx));
        ty = Math.max(-maxY, Math.min(maxY, ty));
      };
      const applyTransform = () => {
        clampPan();
        imgEl.style.transform = `translate3d(${tx.toFixed(1)}px, ${ty.toFixed(1)}px, 0) scale(${scale.toFixed(3)})`;
        stageEl.classList.toggle('is-zoomed', scale > 1.02);
        if (zoomPill) {
          if (scale > 1.02) {
            zoomPill.classList.remove('hidden');
            zoomPill.textContent = `${Math.round(scale * 100)}% · Restablecer`;
          } else {
            zoomPill.classList.add('hidden');
          }
        }
      };

      stageEl.addEventListener('wheel', (e) => {
        e.preventDefault();
        e.stopPropagation();
        const rect = stageEl.getBoundingClientRect();
        const cx = e.clientX - (rect.left + rect.width * 0.5);
        const cy = e.clientY - (rect.top + rect.height * 0.5);
        const prevScale = scale;
        const factor = e.deltaY < 0 ? 1.18 : (1 / 1.18);
        scale = Math.max(1, Math.min(4, scale * factor));
        if (scale > 1.02 && prevScale > 0) {
          const ratio = scale / prevScale;
          tx = cx - (cx - tx) * ratio;
          ty = cy - (cy - ty) * ratio;
        }
        applyTransform();
      }, { passive: false });

      imgEl.addEventListener('dblclick', (e) => {
        e.preventDefault();
        if (scale > 1.1) {
          scale = 1; tx = 0; ty = 0;
        } else {
          const rect = stageEl.getBoundingClientRect();
          const cx = e.clientX - (rect.left + rect.width * 0.5);
          const cy = e.clientY - (rect.top + rect.height * 0.5);
          scale = 2.3;
          tx = -cx * 0.85;
          ty = -cy * 0.85;
        }
        applyTransform();
      });

      imgEl.addEventListener('pointerdown', (e) => {
        if (scale <= 1.02) return;
        dragging = true;
        startX = e.clientX;
        startY = e.clientY;
        baseTx = tx;
        baseTy = ty;
        stageEl.classList.add('is-dragging');
        try { imgEl.setPointerCapture(e.pointerId); } catch {}
      });
      imgEl.addEventListener('pointermove', (e) => {
        if (!dragging) return;
        tx = baseTx + (e.clientX - startX);
        ty = baseTy + (e.clientY - startY);
        applyTransform();
      });
      const endDrag = () => {
        if (!dragging) return;
        dragging = false;
        stageEl.classList.remove('is-dragging');
      };
      imgEl.addEventListener('pointerup', endDrag);
      imgEl.addEventListener('pointercancel', endDrag);
      if (zoomPill) {
        zoomPill.onclick = () => { scale = 1; tx = 0; ty = 0; applyTransform(); };
      }
    }
  }

  function stepLightbox(delta) {
    const apt = FLATS.find((a) => a.id === state.activeListingId);
    if (!apt || !apt.gallery.length) return;
    state.lightboxIdx = (state.lightboxIdx + delta + apt.gallery.length) % apt.gallery.length;
    renderLightbox();
  }

  function updateCompareDock() {
    $('compareCountVal').textContent = String(state.compareIds.length);
    $('compareDock').classList.toggle('hidden', state.compareIds.length === 0);
  }

  function openCompareModal() {
    const items = state.compareIds.map((id) => FLATS.find((a) => a.id === id)).filter(Boolean);
    if (!items.length) return;
    $('compareModalContent').innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <h2 style="font-family:var(--font-display);font-size:1.2rem;font-weight:800;">${t('compareSelected')}</h2>
        <button type="button" class="icon-btn" id="closeCompareBtn" aria-label="${t('close')}">✕</button>
      </div>
      <div style="overflow-x:auto;">
        <table class="compare-table">
          <thead>
            <tr>
              <th></th>
              ${items.map((a) => `<td><img src="${a.cover}" alt="" style="width:160px;height:95px;object-fit:cover;border-radius:10px;margin-bottom:6px;"><div style="font-weight:700;">${a.display_title || a.name}</div></td>`).join('')}
            </tr>
          </thead>
          <tbody>
            <tr><th>${t('perPerson')}</th>${items.map((a) => `<td class="num" style="color:var(--emerald);font-weight:800;">${fmtMoneyExactFromPln(effectiveMonthlyPln(a), true)}</td>`).join('')}</tr>
            <tr><th>${t('entireFlat')}</th>${items.map((a) => `<td class="num">${fmtMoneyFromPln(effectiveMonthlyPln(a), false)}</td>`).join('')}</tr>
            <tr><th>${t('areaUnit')}</th>${items.map((a) => `<td class="num">${fmtArea(a.area_m2)} (${fmtMoneyPerM2(effectiveMonthlyPln(a), a.area_m2)})</td>`).join('')}</tr>
            <tr><th>${t('metroWalk')}</th>${items.map((a) => `<td class="num">${a.metro_walk_min} min (${a.metro_station})</td>`).join('')}</tr>
            <tr><th>${t('platformsLbl')}</th>${items.map((a) => `<td>${a.platform_key}</td>`).join('')}</tr>
            <tr><th>${t('commission')}</th>${items.map((a) => `<td>${a.fee_label}</td>`).join('')}</tr>
          </tbody>
        </table>
      </div>
    `;
    $('closeCompareBtn').onclick = () => $('compareModal').classList.add('hidden');
    $('compareModal').classList.remove('hidden');
  }

  // ==================== NAVIGATION ====================
  async function enterExplorer(pushHash = true, triggerScan = true) {
    const myToken = ++transitionToken;
    setOpenPopover(null);
    closeFloatingMenus();
    const landingView = $('landingView');
    const appView = $('appView');
    const listingView = $('listingView');
    const fromLanding = !landingView.classList.contains('hidden');

    recordRecentCity(state.cityId);
    if (pushHash) {
      const nextHash = buildShareableExploreHash();
      if (location.hash !== nextHash) {
        try { history.pushState(null, '', nextHash); } catch { try { location.hash = nextHash; } catch {} }
      }
    }

    if (triggerScan && fromLanding && !state.reducedMotion) {
      const btn = $('heroSearchBtn');
      const originRect = btn ? btn.getBoundingClientRect() : null;
      runSearchScanner({ fromLanding: true, withLensHandoff: true, originRect });
      return;
    }

    landingView.classList.add('hidden');
    landingView.classList.remove('view-leaving', 'view-entering');
    listingView.classList.add('hidden');
    appView.classList.remove('hidden', 'view-entering');
    syncBudgetInputs();
    renderExplorer();
    if (triggerScan) {
      runSearchScanner({ fromLanding: false });
    }
  }

  function closeExplorerInlinePopover() {
    if (!activeExplorerInlinePop) return;
    const pop = $(`${activeExplorerInlinePop}Popover`);
    const shell = $('searchPillShell');
    if (pop && shell) {
      const inlineInp = pop.querySelector('#expCityInlineInput');
      if (inlineInp) inlineInp.remove();
      pop.classList.add('hidden');
      shell.appendChild(pop);
    }
    if ($('explorerPopHost')) $('explorerPopHost').classList.add('hidden');
    if ($('explorerPopBackdrop')) $('explorerPopBackdrop').classList.add('hidden');
    activeExplorerInlinePop = null;
  }

  function openExplorerInlinePopover(which, anchorEl) {
    if (activeExplorerInlinePop === which) { closeExplorerInlinePopover(); return; }
    closeExplorerInlinePopover();
    const pop = $(`${which}Popover`);
    const host = $('explorerPopHost');
    const bd = $('explorerPopBackdrop');
    if (!pop || !host || !bd) return;
    if (which === 'budget') renderBudgetPopover();
    if (which === 'guests') renderGuestsPopover();
    if (which === 'date') renderDatePopover();
    if (which === 'city') {
      if (!pop.querySelector('#expCityInlineInput')) {
        const inp = document.createElement('input');
        inp.id = 'expCityInlineInput';
        inp.type = 'text';
        inp.placeholder = 'Buscar ciudad de Europa…';
        inp.className = 'search-filter-input';
        inp.style.cssText = 'width:100%;margin-bottom:10px;padding:10px 14px;border-radius:12px;background:var(--surface-btn);border:none;color:var(--text-primary);';
        inp.addEventListener('input', (ev) => { state.cityQuery = ev.target.value; renderCityPopover(); });
        pop.insertBefore(inp, pop.firstChild);
      }
      const inp = pop.querySelector('#expCityInlineInput');
      if (inp) { inp.value = ''; state.cityQuery = ''; setTimeout(() => inp.focus(), 40); }
      renderCityPopover();
    }
    host.appendChild(pop);
    pop.classList.remove('hidden');
    host.classList.remove('hidden');
    bd.classList.remove('hidden');
    if (anchorEl) {
      const r = anchorEl.getBoundingClientRect();
      host.style.top = `${Math.max(58, Math.round(r.bottom + 8))}px`;
    }
    activeExplorerInlinePop = which;
  }

  function closeFiltersModal() {
    if ($('filtersDrawer')) $('filtersDrawer').classList.add('hidden');
    if ($('filtersDrawerBackdrop')) $('filtersDrawerBackdrop').classList.add('hidden');
  }

  function openFiltersModal() {
    closeExplorerInlinePopover();
    syncFilterButtons();
    renderCampusSelector();
    mountHistogramBudgetWidget('drawerBudgetHistMount');
    if ($('filtersDrawerBackdrop')) $('filtersDrawerBackdrop').classList.remove('hidden');
    if ($('filtersDrawer')) $('filtersDrawer').classList.remove('hidden');
  }

  function backToLanding(pushHash = true) {
    closeExplorerInlinePopover();
    closeFiltersModal();
    ++transitionToken;
    setOpenPopover(null);
    closeFloatingMenus();
    stopGlobeAnimation();
    const overlay = $('scannerOverlay');
    if (overlay) {
      overlay.classList.add('hidden', 'leaving');
      overlay.classList.remove('lens-masked', 'diving-fullscreen', 'cover-all');
      overlay.style.clipPath = '';
      overlay.style.transition = '';
      overlay.style.opacity = '';
    }
    const landingView = $('landingView');
    if (landingView) {
      landingView.classList.remove('lens-receding', 'lens-wiping', 'pill-clearing', 'pill-dissolving');
      landingView.style.clipPath = '';
      const pill = landingView.querySelector('.search-pill');
      if (pill) {
        pill.classList.remove('pill-flooding', 'pill-contracting', 'pill-handed-off', 'pill-compressing');
        pill.style.removeProperty('--pill-clip-x');
      }
    }
    const morphStage = $('morphGlobeStage');
    if (morphStage) morphStage.classList.add('hidden');
    if ($('morphGlobeOrb')) { $('morphGlobeOrb').style.transition = ''; $('morphGlobeOrb').style.transform = ''; $('morphGlobeOrb').style.opacity = ''; }
    if ($('morphPulseRing')) { $('morphPulseRing').style.transition = ''; $('morphPulseRing').style.transform = ''; $('morphPulseRing').style.opacity = ''; }
    const heroWrap = $('mainContent');
    if (heroWrap) {
      heroWrap.style.mask = '';
      heroWrap.style.webkitMask = '';
      heroWrap.style.maskImage = '';
      heroWrap.style.webkitMaskImage = '';
      heroWrap.style.opacity = '';
      heroWrap.style.transform = '';
    }
    globeDiveState.active = false;
    const scanCanvas = $('scanGlobeCanvas');
    if (scanCanvas) {
      scanCanvas.style.position = '';
      scanCanvas.style.top = '';
      scanCanvas.style.left = '';
      scanCanvas.style.width = '';
      scanCanvas.style.height = '';
      scanCanvas.style.zIndex = '';
    }
    const appView = $('appView');
    appView.classList.add('hidden');
    appView.classList.remove('view-entering', 'vision-focus-in');
    $('listingView').classList.add('hidden');
    landingView.classList.remove('hidden', 'view-leaving');
    if (!state.reducedMotion) {
      landingView.classList.remove('view-entering');
      void landingView.offsetWidth;
      landingView.classList.add('view-entering');
      setTimeout(() => landingView.classList.remove('view-entering'), 280);
    }
    if (pushHash) { try { location.hash = '#/'; } catch {} }
  }

  // ==================== EVENTS ====================
  function bindEvents() {
    $('landBrandBtn').onclick = () => backToLanding();
    $('appBrandBtn').onclick = () => backToLanding();
    if ($('listBrandBtn')) $('listBrandBtn').onclick = () => backToLanding();
    $('heroSearchBtn').onclick = () => enterExplorer(true, true);
    $('backToResultsBtn').onclick = () => closeListingWithTransition();
    if ($('expBackBtn')) $('expBackBtn').onclick = () => backToLanding();
    if ($('expForwardBtn')) {
      $('expForwardBtn').onclick = () => {
        if (!forwardListingId) return;
        const targetId = forwardListingId;
        openListingPage(targetId, true, $('card-' + targetId));
      };
    }
    if ($('listForwardBtn')) {
      $('listForwardBtn').onclick = () => {
        if (!forwardListingId || forwardListingId === state.activeListingId) return;
        const targetId = forwardListingId;
        openListingPage(targetId, true, null);
      };
    }
    $('liveScrapeBtn').onclick = () => runSearchScanner({ fromLanding: false, forceRefresh: true });

    $('cspCityBtn').onclick = (e) => { e.stopPropagation(); openExplorerInlinePopover('city', $('cspCityBtn')); };
    $('cspDatesBtn').onclick = (e) => { e.stopPropagation(); openExplorerInlinePopover('date', $('cspDatesBtn')); };
    $('cspGuestsBtn').onclick = (e) => { e.stopPropagation(); openExplorerInlinePopover('guests', $('cspGuestsBtn')); };
    $('cspBudgetBtn').onclick = (e) => { e.stopPropagation(); openExplorerInlinePopover('budget', $('cspBudgetBtn')); };
    if ($('explorerPopBackdrop')) $('explorerPopBackdrop').onclick = () => closeExplorerInlinePopover();
    if ($('filtersDrawerBackdrop')) $('filtersDrawerBackdrop').onclick = () => closeFiltersModal();
    if ($('drawerApplyFiltersBtn')) $('drawerApplyFiltersBtn').onclick = () => { closeFiltersModal(); renderExplorer(); };
    if ($('landBedroomsOnlyCheck')) {
      $('landBedroomsOnlyCheck').onchange = (e) => {
        state.bedroomsOnly = Boolean(e.target.checked);
        persistPrefs();
        renderBudgetPopover();
        if (!$('appView').classList.contains('hidden')) renderExplorer();
      };
    }
    if ($('drawerBedroomsOnlyCheck')) {
      $('drawerBedroomsOnlyCheck').onchange = (e) => {
        state.bedroomsOnly = Boolean(e.target.checked);
        persistPrefs();
        syncFilterButtons();
        mountHistogramBudgetWidget('drawerBudgetHistMount');
        renderExplorer();
      };
    }
    if ($('mobileSearchTrigger')) {
      $('mobileSearchTrigger').onclick = () => { backToLanding(); setOpenPopover('city'); $('citySearchInput').focus(); };
    }

    ['landThemeBtn', 'appThemeBtn', 'listThemeBtn'].forEach((id) => {
      if ($(id)) {
        $(id).onclick = () => {
          state.theme = state.theme === 'light' ? 'dark' : 'light';
          persistPrefs();
          applyTheme();
        };
      }
    });

    ['landLangBtn', 'appLangBtn', 'listLangBtn'].forEach((id) => {
      $(id).onclick = (e) => { e.stopPropagation(); showLangMenu($(id)); };
    });
    ['landCurrBtn', 'appCurrBtn', 'listCurrBtn'].forEach((id) => {
      $(id).onclick = (e) => { e.stopPropagation(); showCurrMenu($(id)); };
    });

    $('citySeg').onclick = (e) => {
      if (e.target.id === 'citySearchInput') { if (state.openPopover !== 'city') setOpenPopover('city'); return; }
      setOpenPopover('city'); $('citySearchInput').focus();
    };
    $('citySearchInput').addEventListener('focus', () => { state.cityQuery = ''; renderCityPopover(); if (state.openPopover !== 'city') setOpenPopover('city'); });
    $('citySearchInput').addEventListener('input', (e) => { state.cityQuery = e.target.value; renderCityPopover(); if (state.openPopover !== 'city') setOpenPopover('city'); });
    $('citySearchInput').addEventListener('blur', () => setTimeout(() => updateSearchSummaries(), 160));
    $('dateSeg').onclick = () => setOpenPopover('date');
    $('guestsSeg').onclick = () => setOpenPopover('guests');
    $('budgetSeg').onclick = () => setOpenPopover('budget');

    document.addEventListener('click', (e) => {
      const langPick = e.target.closest('[data-pick-lang]');
      if (langPick) { state.lang = langPick.getAttribute('data-pick-lang'); closeFloatingMenus(); persistPrefs(); applyTranslations(); return; }
      const currPick = e.target.closest('[data-pick-curr]');
      if (currPick) { state.curr = currPick.getAttribute('data-pick-curr'); closeFloatingMenus(); persistPrefs(); applyTranslations(); return; }
      if (!e.target.closest('.menu-anchor') && !e.target.closest('.dropdown-menu')) closeFloatingMenus();
      if (state.openPopover && !$('searchPillShell').contains(e.target) && !activeExplorerInlinePop) setOpenPopover(null);
      const filtersPop = $('filtersDrawer');
      if (filtersPop && !filtersPop.classList.contains('hidden') && e.target.isConnected && !filtersPop.contains(e.target) && !e.target.closest('#openFiltersBtn')) {
        closeFiltersModal();
      }
      const transitPop = $('transitLinesPopover');
      if (transitPop && !transitPop.classList.contains('hidden') && !transitPop.contains(e.target) && !e.target.closest('#trLinesBtn')) {
        transitPop.classList.add('hidden');
        if ($('trLinesBtn')) {
          $('trLinesBtn').classList.toggle('active', Boolean(state.activeTransitLineKey));
          $('trLinesBtn').setAttribute('aria-expanded', 'false');
        }
      }

      const cityBtn = e.target.closest('[data-city-id], [data-pick-city]');
      if (cityBtn) {
        const nextCityId = cityBtn.getAttribute('data-city-id') || cityBtn.getAttribute('data-pick-city');
        if (cityBtn.hasAttribute('data-live-geo')) {
          const liveObj = liveCityResults.find((c) => c.id === nextCityId);
          if (liveObj && !CITIES.some((c) => c.id === nextCityId)) {
            CITIES.push(liveObj);
          }
        }
        if (nextCityId !== state.cityId) {
          state.partnerLinks = [];
          state.filterPlatforms.clear();
          state.walkRadiusOrigin = null;
          state.mapBounds = null;
          state.activeTransitLineKey = null;
          state.selectedTransitLines.clear();
          state.itineraryLineKey = null;
          state.transitLineSearch = '';
          state.maxCommuteMin = 0;
          state.selectedCampus = loadCampusForCity(nextCityId);
          if (!state.selectedCampus && state.sortBy === 'campus') {
            state.sortBy = 'price_asc';
            if ($('sortFilterSelect')) $('sortFilterSelect').value = 'price_asc';
            syncFlatEUComboboxes();
          }
          computeCityCommutesForCampus(state.selectedCampus);
          syncCampusMapMarker();
        }
        state.cityId = nextCityId;
        state.cityQuery = '';
        updateSearchSummaries(); renderCityPopover();
        if (activeExplorerInlinePop === 'city') {
          closeExplorerInlinePopover();
          runSearchScanner({ fromLanding: false });
        } else if (cityBtn.hasAttribute('data-pick-city')) {
          enterExplorer();
        } else {
          setOpenPopover('date');
        }
        return;
      }

      const prevBtn = e.target.closest('[data-preview-apt]');
      if (prevBtn) { openListingPage(Number(prevBtn.getAttribute('data-preview-apt'))); return; }

      const presetBtn = e.target.closest('[data-cal-preset]');
      if (presetBtn) {
        const presets = { sem: [[2027,1,20],[2027,5,15]], year: [[2027,8,1],[2028,5,30]], '3m': [[2027,2,1],[2027,4,31]], '6m': [[2027,1,1],[2027,6,31]] };
        const p = presets[presetBtn.getAttribute('data-cal-preset')];
        if (p) {
          state.checkIn = new Date(...p[0]); state.checkOut = new Date(...p[1]);
          state.calMonth = new Date(state.checkIn.getFullYear(), state.checkIn.getMonth(), 1);
          state.selectingEnd = false;
          renderDatePopover(); updateSearchSummaries();
        }
        return;
      }

      const dayBtn = e.target.closest('[data-cal-date]');
      if (dayBtn) {
        const [y, m, d] = dayBtn.getAttribute('data-cal-date').split('-').map(Number);
        const picked = new Date(y, m, d);
        if (!state.selectingEnd || picked <= state.checkIn) { state.checkIn = picked; state.checkOut = new Date(y, m + 1, d); state.selectingEnd = true; }
        else { state.checkOut = picked; state.selectingEnd = false; }
        renderDatePopover(); updateSearchSummaries();
        return;
      }

      const flexBtn = e.target.closest('[data-flex-id]');
      if (flexBtn) { state.flexibility = flexBtn.getAttribute('data-flex-id'); renderDatePopover(); updateSearchSummaries(); return; }

      const ptBtn = e.target.closest('[data-prop-type]');
      if (ptBtn) {
        state.propertyType = ptBtn.getAttribute('data-prop-type');
        renderGuestsPopover();
        updateSearchSummaries();
        if (!$('appView').classList.contains('hidden')) renderExplorer();
        return;
      }

      const bPresetBtn = e.target.closest('[data-budget-preset]');
      if (bPresetBtn) {
        state.maxEur = Number(bPresetBtn.getAttribute('data-budget-preset'));
        syncBudgetInputs();
        renderBudgetPopover();
        updateSearchSummaries();
        if (!$('appView').classList.contains('hidden')) renderExplorer();
        return;
      }

      const rmBtn = e.target.closest('[data-rooms-min]');
      if (rmBtn) {
        state.minRooms = Number(rmBtn.getAttribute('data-rooms-min'));
        renderBudgetPopover();
        renderGuestsPopover();
        if (!$('appView').classList.contains('hidden')) {
          renderExplorer();
          scheduleBackgroundSearchIfWidened();
        }
        return;
      }

      const platBtn = e.target.closest('[data-plat-toggle]');
      if (platBtn) {
        const p = platBtn.getAttribute('data-plat-toggle');
        if (state.filterPlatforms.has(p)) state.filterPlatforms.delete(p); else state.filterPlatforms.add(p);
        renderExplorer();
        return;
      }

      const carBtn = e.target.closest('[data-car-step]');
      if (carBtn) {
        e.stopPropagation();
        const aid = Number(carBtn.getAttribute('data-apt'));
        const step = Number(carBtn.getAttribute('data-car-step'));
        const apt = FLATS.find((x) => x.id === aid);
        if (apt && apt.gallery.length) {
          const cur = state.cardPhotoIdx[aid] || 0;
          state.cardPhotoIdx[aid] = (cur + step + apt.gallery.length) % apt.gallery.length;
          if (!$('appView').classList.contains('hidden')) renderExplorer();
        }
        return;
      }

      const favBtn = e.target.closest('[data-fav-apt]');
      if (favBtn) {
        e.stopPropagation();
        const aid = Number(favBtn.getAttribute('data-fav-apt'));
        if (state.favs.has(aid)) state.favs.delete(aid); else state.favs.add(aid);
        persistPrefs();
        if (!$('appView').classList.contains('hidden')) renderExplorer();
        if (!$('listingView').classList.contains('hidden')) renderListingPage();
        return;
      }

      const ppToggle = e.target.closest('[data-list-per-person]');
      if (ppToggle) {
        state.perPerson = ppToggle.getAttribute('data-list-per-person') === '1';
        persistPrefs();
        applyTranslations();
        return;
      }

      const compBtn = e.target.closest('[data-comp-apt]');
      if (compBtn) {
        e.stopPropagation();
        const aid = Number(compBtn.getAttribute('data-comp-apt'));
        const idx = state.compareIds.indexOf(aid);
        if (idx >= 0) state.compareIds.splice(idx, 1);
        else if (state.compareIds.length < 3) state.compareIds.push(aid);
        if (!$('listingView').classList.contains('hidden')) renderListingPage();
        if (!$('appView').classList.contains('hidden')) renderExplorer();
        return;
      }

      const openBtn = e.target.closest('[data-open-apt]');
      if (openBtn) {
        const aid = Number(openBtn.getAttribute('data-open-apt'));
        const srcCard = openBtn.closest('.apt-card');
        openListingPage(aid, true, srcCard);
        return;
      }

      const lbBtn = e.target.closest('[data-open-lightbox]');
      if (lbBtn) { openLightbox(Number(lbBtn.getAttribute('data-open-lightbox'))); return; }

      const thumbBtn = e.target.closest('[data-lb-thumb]');
      if (thumbBtn) { state.lightboxIdx = Number(thumbBtn.getAttribute('data-lb-thumb')); renderLightbox(); }
    });

    $('cardsGrid').addEventListener('mouseover', (e) => {
      const card = e.target.closest('[data-apt-id]');
      if (card) setMapHoveredFlat(Number(card.getAttribute('data-apt-id')));
    });
    $('cardsGrid').addEventListener('mouseout', (e) => {
      const card = e.target.closest('[data-apt-id]');
      if (card && (!e.relatedTarget || !card.contains(e.relatedTarget))) {
        setMapHoveredFlat(null);
      }
    });

    $('calPrevMonth').onclick = () => { state.calMonth = new Date(state.calMonth.getFullYear(), state.calMonth.getMonth() - 1, 1); renderDatePopover(); };
    $('calNextMonth').onclick = () => { state.calMonth = new Date(state.calMonth.getFullYear(), state.calMonth.getMonth() + 1, 1); renderDatePopover(); };
    $('peopleMinusBtn').onclick = () => { state.people = Math.max(1, state.people - 1); applyTranslations(); };
    $('peoplePlusBtn').onclick = () => { state.people = Math.min(8, state.people + 1); applyTranslations(); };
    $('splitToggleCheck').onchange = (e) => { state.perPerson = e.target.checked; persistPrefs(); applyTranslations(); };

    if ($('gNoCommBtn')) $('gNoCommBtn').onclick = () => { state.filterNoComm = !state.filterNoComm; syncFilterButtons(); if (!$('appView').classList.contains('hidden')) renderExplorer(); };
    if ($('gDwBtn')) $('gDwBtn').onclick = () => { state.filterDishwasher = !state.filterDishwasher; syncFilterButtons(); if (!$('appView').classList.contains('hidden')) renderExplorer(); };
    if ($('gWashBtn')) $('gWashBtn').onclick = () => { state.filterWasher = !state.filterWasher; syncFilterButtons(); if (!$('appView').classList.contains('hidden')) renderExplorer(); };
    if ($('gFurnishedBtn')) $('gFurnishedBtn').onclick = () => { state.filterFurnished = !state.filterFurnished; syncFilterButtons(); if (!$('appView').classList.contains('hidden')) renderExplorer(); };

    const positionFiltersPopover = () => {
      const btn = $('openFiltersBtn');
      const pop = $('filtersDrawer');
      if (!btn || !pop) return;
      const rect = btn.getBoundingClientRect();
      const popW = Math.min(340, window.innerWidth - 24);
      const left = Math.max(12, Math.min(rect.left, window.innerWidth - popW - 12));
      const top = Math.min(rect.bottom + 8, window.innerHeight - 120);
      pop.style.width = `${popW}px`;
      pop.style.left = `${left}px`;
      pop.style.top = `${Math.max(12, top)}px`;
    };

    $('streetFilterInput').oninput = (e) => { state.streetQuery = e.target.value; renderExplorer(); };
    $('openFiltersBtn').onclick = (e) => {
      e.stopPropagation();
      const pop = $('filtersDrawer');
      if (pop.classList.contains('hidden')) openFiltersModal();
      else closeFiltersModal();
    };
    $('closeFiltersBtn').onclick = () => closeFiltersModal();
    window.addEventListener('resize', () => {
      if ($('filtersDrawer') && !$('filtersDrawer').classList.contains('hidden')) positionFiltersPopover();
    });
    $('f4rBtn').onclick = () => { state.filterSalon4r = !state.filterSalon4r; renderExplorer(); };
    $('fNoCommBtn').onclick = () => { state.filterNoComm = !state.filterNoComm; renderExplorer(); };
    $('fNearMetroBtn').onclick = () => {
      state.filterNearMetro = !state.filterNearMetro;
      if (state.filterNearMetro) {
        const city = CITIES.find((c) => c.id === state.cityId);
        if (city && !transitDataByMode.metro) {
          state.transitModes.metro = true;
          ensureTransitModeLoaded(city, 'metro');
        }
        enrichFlatsWithNearestTransit();
      }
      renderExplorer();
    };
    $('fDwBtn').onclick = () => { state.filterDishwasher = !state.filterDishwasher; renderExplorer(); };
    $('fWashBtn').onclick = () => { state.filterWasher = !state.filterWasher; renderExplorer(); };
    if ($('fFurnishedBtn')) $('fFurnishedBtn').onclick = () => { state.filterFurnished = !state.filterFurnished; renderExplorer(); };
    if ($('fHideSeenBtn')) $('fHideSeenBtn').onclick = () => { state.filterHideSeen = !state.filterHideSeen; renderExplorer(); };
    if ($('fOnlyNewBtn')) $('fOnlyNewBtn').onclick = () => { state.filterOnlyNew = !state.filterOnlyNew; renderExplorer(); };
    if ($('fPriceDropBtn')) $('fPriceDropBtn').onclick = () => { state.filterPriceDrop = !state.filterPriceDrop; renderExplorer(); };
    $('drawerResetFiltersBtn').onclick = resetFilters;
    if ($('campusClearBtn')) $('campusClearBtn').onclick = (e) => { e.stopPropagation(); setSelectedCampus(null); };
    if ($('campusPresetGrid')) {
      $('campusPresetGrid').onclick = (e) => {
        e.stopPropagation();
        const btn = e.target.closest('[data-campus-preset]');
        if (!btn) return;
        const cid = btn.getAttribute('data-campus-preset');
        if (state.selectedCampus && state.selectedCampus.id === cid) {
          setSelectedCampus(null);
          return;
        }
        const presets = window.getFlatEuUniversities ? window.getFlatEuUniversities(state.cityId) : [];
        const match = presets.find((u) => u.id === cid);
        if (match) setSelectedCampus(match);
      };
    }
    if ($('campusMaxRow')) {
      $('campusMaxRow').onclick = (e) => {
        e.stopPropagation();
        const btn = e.target.closest('[data-max-commute]');
        if (!btn) return;
        state.maxCommuteMin = Number(btn.getAttribute('data-max-commute') || 0);
        renderCampusSelector();
        renderExplorer();
      };
    }
    if ($('campusSearchInput')) {
      const dd = $('campusSearchDropdown');
      $('campusSearchInput').oninput = (e) => {
        const q = e.target.value.trim();
        clearTimeout(campusGeoTimer);
        if (campusGeoAbort) { try { campusGeoAbort.abort(); } catch {} campusGeoAbort = null; }
        if (q.length < 2) {
          if (dd) { dd.innerHTML = ''; dd.classList.add('hidden'); }
          return;
        }
        const city = CITIES.find((c) => c.id === state.cityId) || CITIES[0];
        campusGeoTimer = setTimeout(() => {
          const ctrl = new AbortController();
          campusGeoAbort = ctrl;
          const url = `https://photon.komoot.io/api/?q=${encodeURIComponent(q)}&lat=${city.lat}&lon=${city.lng}&limit=6`;
          fetch(url, { signal: ctrl.signal })
            .then((r) => r.json())
            .then((data) => {
              const feats = (data && Array.isArray(data.features)) ? data.features : [];
              lastCampusGeoResults = feats.map((f, i) => {
                const p = f.properties || {};
                const coords = (f.geometry && f.geometry.coordinates) || [0, 0];
                const d = distanceMeters(city.lat, city.lng, coords[1], coords[0]);
                const name = p.name || p.street || q;
                const sub = [p.district || p.suburb || '', p.city || ''].filter(Boolean).join(', ');
                return { id: `photon-${p.osm_id || i}`, name, short: name.slice(0, 18), sub, lat: coords[1], lng: coords[0], dist: d };
              }).filter((r) => isFinite(r.lat) && isFinite(r.lng) && r.dist <= 35000).slice(0, 5);
              if (!dd) return;
              if (!lastCampusGeoResults.length) {
                dd.innerHTML = `<div class="campus-search-item" style="cursor:default;color:var(--text-muted);">Sin resultados cerca de ${escapeHtml(city.name)}</div>`;
              } else {
                dd.innerHTML = lastCampusGeoResults.map((r, idx) => `
                  <button type="button" class="campus-search-item" data-campus-geo-idx="${idx}">
                    <strong>${escapeHtml(r.name)}</strong>
                    ${r.sub ? `<small>${escapeHtml(r.sub)}</small>` : ''}
                  </button>
                `).join('');
              }
              dd.classList.remove('hidden');
            })
            .catch(() => {});
        }, 260);
      };
      if (dd) {
        dd.onclick = (e) => {
          e.stopPropagation();
          const item = e.target.closest('[data-campus-geo-idx]');
          if (!item) return;
          const r = lastCampusGeoResults[Number(item.getAttribute('data-campus-geo-idx'))];
          if (r) {
            setSelectedCampus(r);
            $('campusSearchInput').value = '';
            dd.innerHTML = '';
            dd.classList.add('hidden');
          }
        };
      }
    }

    ['landMinPrice', 'barMinPrice', 'drawerMinPrice'].forEach((id) => {
      $(id).oninput = (e) => {
        const raw = e.target.value.trim();
        const val = raw === '' ? 0 : Number(raw);
        state.minEur = Number.isFinite(val) && val > 0 ? currToEur(val) : 0;
        syncBudgetInputs();
        updateSearchSummaries();
        if (!$('appView').classList.contains('hidden')) renderExplorer();
      };
    });
    ['landMaxPrice', 'barMaxPrice', 'drawerMaxPrice'].forEach((id) => {
      $(id).oninput = (e) => {
        const raw = e.target.value.trim();
        const val = Number(raw);
        state.maxEur = (raw === '' || !Number.isFinite(val) || val < 0) ? 9999 : currToEur(val);
        syncBudgetInputs();
        renderBudgetPopover();
        updateSearchSummaries();
        if (!$('appView').classList.contains('hidden')) {
          renderExplorer();
          scheduleBackgroundSearchIfWidened();
        }
      };
    });
    $('minAreaInput').oninput = (e) => { state.minArea = Math.max(0, Number(e.target.value) || 0); renderExplorer(); };
    $('maxAreaInput').oninput = (e) => { state.maxArea = Math.max(0, Number(e.target.value) || 0); renderExplorer(); };

    $('favFilterBtn').onclick = () => { state.filterFavsOnly = !state.filterFavsOnly; renderExplorer(); };
    $('sortFilterSelect').onchange = (e) => { state.sortBy = e.target.value; syncFlatEUComboboxes(); renderExplorer(); };
    $('vSplitBtn').onclick = () => applyViewMode('split');
    $('vGridBtn').onclick = () => applyViewMode('grid');
    $('vMapBtn').onclick = () => applyViewMode('map');
    document.querySelectorAll('[data-transit-mode]').forEach((btn) => {
      btn.onclick = (e) => {
        e.stopPropagation();
        const mode = btn.getAttribute('data-transit-mode');
        if (!mode || !(mode in state.transitModes)) return;
        const nextVal = !state.transitModes[mode];
        state.transitModes[mode] = nextVal;
        if (!nextVal) {
          if (state.activeTransitLineKey && state.activeTransitLineKey.startsWith(`${mode}:`)) {
            state.activeTransitLineKey = null;
          }
          if (state.itineraryLineKey && state.itineraryLineKey.startsWith(`${mode}:`)) {
            state.itineraryLineKey = null;
          }
          Array.from(state.selectedTransitLines).forEach((k) => {
            if (k.startsWith(`${mode}:`)) state.selectedTransitLines.delete(k);
          });
        }
        persistPrefs();
        const city = CITIES.find((c) => c.id === state.cityId) || CITIES[0];
        if (nextVal && city) {
          ensureTransitModeLoaded(city, mode);
        }
        renderTransitControls();
        renderTransitOnMap();
      };
    });
    if ($('trStopsBtn')) {
      $('trStopsBtn').onclick = (e) => {
        e.stopPropagation();
        state.showTransitStops = !state.showTransitStops;
        persistPrefs();
        if ($('setShowTransitStopsCheck')) $('setShowTransitStopsCheck').checked = state.showTransitStops;
        renderTransitControls();
        applyTransitStopsVisibility();
      };
    }
    if ($('trLinesBtn')) {
      $('trLinesBtn').onclick = (e) => {
        e.stopPropagation();
        const pop = $('transitLinesPopover');
        if (!pop) return;
        pop.classList.toggle('hidden');
        renderTransitControls();
      };
    }
    if ($('transitLinesPopover')) {
      $('transitLinesPopover').addEventListener('input', (e) => {
        if (e.target && e.target.id === 'transitLineSearchInput') {
          state.transitLineSearch = e.target.value;
          const pos = e.target.selectionStart;
          renderTransitLinesPopover();
          const newInp = $('transitLineSearchInput');
          if (newInp) {
            newInp.focus();
            try { newInp.setSelectionRange(pos, pos); } catch {}
          }
        }
      });
      $('transitLinesPopover').onclick = (e) => {
        e.stopPropagation();
        if (e.target.closest('[data-itin-back]')) {
          state.itineraryLineKey = null;
          state.selectedTransitLines.clear();
          state.activeTransitLineKey = null;
          renderTransitControls();
          renderTransitOnMap();
          return;
        }
        const fitBtn = e.target.closest('[data-itin-fit]');
        if (fitBtn) {
          fitMapToActiveTransitLine(fitBtn.getAttribute('data-itin-fit'));
          return;
        }
        const isoBtn = e.target.closest('[data-itin-isolate]');
        if (isoBtn) {
          const key = isoBtn.getAttribute('data-itin-isolate');
          if (state.selectedTransitLines.size === 1 && state.selectedTransitLines.has(key)) {
            state.selectedTransitLines.clear();
            state.activeTransitLineKey = null;
          } else {
            state.selectedTransitLines = new Set([key]);
            state.activeTransitLineKey = key;
          }
          renderTransitControls();
          renderTransitOnMap();
          return;
        }
        const stopRow = e.target.closest('[data-itin-stop-lat]');
        if (stopRow) {
          const lat = Number(stopRow.getAttribute('data-itin-stop-lat'));
          const lng = Number(stopRow.getAttribute('data-itin-stop-lng'));
          const encName = stopRow.getAttribute('data-itin-stop-name') || '';
          let sName = '';
          try { sName = decodeURIComponent(encName); } catch { sName = encName; }
          if (map && isFinite(lat) && isFinite(lng)) {
            isProgrammaticMapMove = true;
            map.easeTo({ center: [lng, lat], zoom: Math.max(map.getZoom(), 15.2), duration: 480 });
            setTimeout(() => { isProgrammaticMapMove = false; }, 540);
            if (mapActivePopup) {
              const safeEnc = encodeURIComponent(sName);
              mapActivePopup.setLngLat([lng, lat]).setHTML(`
                <div>
                  <div class="st-pop-hdr">${escapeHtml(sName)}</div>
                  <div class="st-pop-actions">
                    <button type="button" class="st-pop-btn primary" onclick="window.__fpSetWalkRadius(${lat}, ${lng}, '${safeEnc}')">Radio 10 min</button>
                    <button type="button" class="st-pop-btn" onclick="window.__fpFilterStation('${safeEnc}')">Filtrar</button>
                  </div>
                </div>
              `).addTo(map);
            }
          }
          return;
        }
        const resetBtn = e.target.closest('[data-transit-reset]');
        if (resetBtn) {
          state.activeTransitLineKey = null;
          state.selectedTransitLines.clear();
          state.itineraryLineKey = null;
          renderTransitControls();
          renderTransitOnMap();
          return;
        }
        const chip = e.target.closest('[data-transit-line]');
        if (chip) {
          const key = chip.getAttribute('data-transit-line');
          state.selectedTransitLines = new Set([key]);
          state.activeTransitLineKey = key;
          state.itineraryLineKey = key;
          renderTransitControls();
          renderTransitOnMap();
          fitMapToActiveTransitLine(key);
        }
      };
    }
    if ($('mapBoundsToggleBtn')) {
      $('mapBoundsToggleBtn').onclick = (e) => {
        e.stopPropagation();
        state.filterByMapBounds = !state.filterByMapBounds;
        persistPrefs();
        if ($('setMapBoundsFilterCheck')) $('setMapBoundsFilterCheck').checked = state.filterByMapBounds;
        renderExplorer({ fromMapMove: true });
      };
    }
    if ($('walkRadiusChip')) {
      $('walkRadiusChip').onclick = (e) => {
        e.stopPropagation();
        state.walkRadiusOrigin = null;
        renderExplorer({ fromMapMove: true });
      };
    }
    if ($('activeLineFocusChip')) {
      $('activeLineFocusChip').onclick = (e) => {
        e.stopPropagation();
        clearTransitFocus();
      };
    }
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && hasTransitLineFilter() && !$('appView').classList.contains('hidden')) {
        clearTransitFocus();
      }
    });
    if ($('map3dToggleBtn')) {
      $('map3dToggleBtn').onclick = (e) => {
        e.stopPropagation();
        isMap3D = !isMap3D;
        sync3dToggleBtn();
        if (window.FLATEU_VEHICLES_3D) {
          window.FLATEU_VEHICLES_3D.setEnabled(isMap3D && state.viewMode !== 'grid' && !$('appView').classList.contains('hidden'));
        }
        if (!map) return;
        isProgrammaticMapMove = true;
        if (isMap3D) {
          map.easeTo({ pitch: 48, bearing: -16, zoom: Math.max(map.getZoom(), 14.2), duration: 500 });
        } else {
          map.easeTo({ pitch: 0, bearing: 0, duration: 420 });
        }
        setTimeout(() => { isProgrammaticMapMove = false; }, 560);
      };
    }

    $('openCompareBtn').onclick = openCompareModal;
    $('clearCompareBtn').onclick = () => { state.compareIds = []; renderExplorer(); };

    async function refreshPartnerKeysStatus() {
      const apiInput = $('setApiBaseInput');
      const apiStatusEl = $('apiBaseStatus');
      if (apiInput && document.activeElement !== apiInput) apiInput.value = state.customApiBase || '';
      if (apiStatusEl) {
        apiStatusEl.classList.remove('ok', 'err');
        if (state.customApiBase) {
          try {
            const hRes = await fetch(`${state.customApiBase}/api/health`);
            if (!hRes.ok) throw new Error('health_http');
            apiStatusEl.classList.add('ok');
            apiStatusEl.textContent = 'Conectado ✓';
          } catch {
            apiStatusEl.classList.add('err');
            apiStatusEl.textContent = 'No responde';
          }
        } else if (isStaticGitHubPages()) {
          apiStatusEl.textContent = 'Modo estático (GitHub Pages)';
        } else {
          apiStatusEl.textContent = 'Usando servidor local por defecto';
        }
      }

      const statusEl = $('partnerKeysStatus');
      if (!statusEl) return;
      statusEl.classList.remove('ok', 'err');
      if (!hasLiveBackend()) {
        statusEl.textContent = 'Modo web estático (GitHub Pages)';
        return;
      }
      try {
        const res = await fetch(`${getApiBase()}/api/config`);
        if (!res.ok) throw new Error('config_http');
        const cfg = await res.json();
        const active = Boolean(cfg && cfg.idealista_configured);
        statusEl.classList.toggle('ok', active);
        statusEl.textContent = active
          ? 'Idealista API: ✓ activa'
          : 'Idealista API: no configurada';
      } catch {
        statusEl.classList.add('err');
        statusEl.textContent = 'Servidor desconectado';
      }
    }

    if ($('saveApiBaseBtn')) {
      $('saveApiBaseBtn').onclick = async () => {
        const apiInput = $('setApiBaseInput');
        const apiStatusEl = $('apiBaseStatus');
        const rawVal = apiInput ? apiInput.value.trim().replace(/\/+$/, '') : '';
        if (rawVal && !/^https?:\/\//i.test(rawVal)) {
          if (apiStatusEl) {
            apiStatusEl.classList.remove('ok');
            apiStatusEl.classList.add('err');
            apiStatusEl.textContent = 'Usa una URL válida (https:// o http://)';
          }
          return;
        }
        state.customApiBase = rawVal;
        persistPrefs();
        await refreshPartnerKeysStatus();
        if (!$('appView').classList.contains('hidden')) renderExplorer();
      };
    }

    const SETTINGS_TITLES = {
      appearance: 'Apariencia',
      region: 'Idioma y región',
      search: 'Preferencias',
      server: 'Servidor en vivo',
      apis: 'APIs oficiales',
      about: 'Acerca de'
    };

    const setSettingsTab = (tabId) => {
      activeSettingsTab = SETTINGS_TITLES[tabId] ? tabId : 'appearance';
      const searchEl = $('settingsSearchInput');
      if (searchEl && searchEl.value) searchEl.value = '';
      document.querySelectorAll('.settings-nav-btn').forEach((btn) => {
        btn.classList.toggle('active', btn.getAttribute('data-settings-tab') === activeSettingsTab);
      });
      document.querySelectorAll('.settings-section-pane').forEach((pane) => {
        pane.classList.remove('search-visible');
        pane.classList.toggle('active', pane.getAttribute('data-settings-pane') === activeSettingsTab);
        pane.querySelectorAll('.settings-card').forEach((card) => card.classList.remove('hidden'));
      });
      if ($('settingsHeading')) $('settingsHeading').textContent = SETTINGS_TITLES[activeSettingsTab];
    };

    document.querySelectorAll('[data-settings-tab]').forEach((btn) => {
      btn.onclick = () => setSettingsTab(btn.getAttribute('data-settings-tab'));
    });

    if ($('settingsSearchInput')) {
      $('settingsSearchInput').oninput = (e) => {
        const q = normText(e.target.value);
        if (!q) { setSettingsTab(activeSettingsTab); return; }
        document.querySelectorAll('.settings-nav-btn').forEach((btn) => btn.classList.remove('active'));
        document.querySelectorAll('.settings-section-pane').forEach((pane) => {
          pane.classList.remove('active');
          let anyMatch = false;
          pane.querySelectorAll('.settings-card').forEach((card) => {
            const hay = normText(`${card.getAttribute('data-search-terms') || ''} ${card.textContent || ''}`);
            const matched = hay.includes(q);
            card.classList.toggle('hidden', !matched);
            if (matched) anyMatch = true;
          });
          pane.classList.toggle('search-visible', anyMatch);
        });
        if ($('settingsHeading')) $('settingsHeading').textContent = 'Resultados de búsqueda';
      };
    }

    ['landSettingsBtn', 'appSettingsBtn', 'listSettingsBtn'].forEach((id) => {
      $(id).onclick = () => {
        setSettingsTab(activeSettingsTab);
        syncFlatEUComboboxes();
        $('settingsDrawer').classList.remove('hidden');
        refreshPartnerKeysStatus();
      };
    });

    if ($('savePartnerKeysBtn')) {
      $('savePartnerKeysBtn').onclick = async () => {
        const keyInput = $('setIdealistaKey');
        const secInput = $('setIdealistaSecret');
        const statusEl = $('partnerKeysStatus');
        const idealista_key = keyInput ? keyInput.value.trim() : '';
        const idealista_secret = secInput ? secInput.value.trim() : '';
        if (!statusEl) return;
        statusEl.classList.remove('ok', 'err');
        if (!hasLiveBackend()) {
          statusEl.textContent = 'Configura un servidor arriba o ejecuta server.py en local.';
          return;
        }
        try {
          const res = await fetch(`${getApiBase()}/api/config`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ idealista_key, idealista_secret })
          });
          if (!res.ok) throw new Error('save_failed');
          const cfg = await res.json();
          if (keyInput) keyInput.value = '';
          if (secInput) secInput.value = '';
          statusEl.classList.add('ok');
          const savedMsg = tFallback('keysSavedMsg', 'Claves guardadas en servidor');
          const badge = (cfg && cfg.idealista_configured) ? ' · Idealista API: ✓ activa' : ' · Idealista API: no configurada';
          statusEl.textContent = savedMsg + badge;
        } catch {
          statusEl.classList.add('err');
          statusEl.textContent = 'No se pudieron guardar las claves (servidor no accesible)';
        }
      };
    }
    $('closeSettingsBtn').onclick = () => $('settingsDrawer').classList.add('hidden');
    $('settingsDrawer').onclick = (e) => { if (e.target === $('settingsDrawer')) $('settingsDrawer').classList.add('hidden'); };
    $('lightboxModal').onclick = (e) => { if (e.target === $('lightboxModal')) $('lightboxModal').classList.add('hidden'); };
    $('compareModal').onclick = (e) => { if (e.target === $('compareModal')) $('compareModal').classList.add('hidden'); };

    if ($('themeDarkCard')) {
      $('themeDarkCard').onclick = () => { state.theme = 'dark'; persistPrefs(); applyTheme(); };
    }
    if ($('themeLightCard')) {
      $('themeLightCard').onclick = () => { state.theme = 'light'; persistPrefs(); applyTheme(); };
    }

    $('setLangSelect').onchange = (e) => { state.lang = e.target.value; persistPrefs(); applyTranslations(); };
    $('setCurrSelect').onchange = (e) => { state.curr = e.target.value; persistPrefs(); applyTranslations(); };
    $('setPerPersonBtn').onclick = () => { state.perPerson = true; persistPrefs(); applyTranslations(); };
    $('setEntireFlatBtn').onclick = () => { state.perPerson = false; persistPrefs(); applyTranslations(); };
    $('setM2Btn').onclick = () => { state.areaUnit = 'm2'; persistPrefs(); applyTranslations(); };
    $('setFt2Btn').onclick = () => { state.areaUnit = 'ft2'; persistPrefs(); applyTranslations(); };
    if ($('setMapAutoBtn')) {
      $('setMapAutoBtn').onclick = () => { state.mapTheme = 'auto'; persistPrefs(); applyTranslations(); };
    }
    $('setMapDarkBtn').onclick = () => { state.mapTheme = 'dark'; persistPrefs(); applyTranslations(); };
    $('setMapLightBtn').onclick = () => { state.mapTheme = 'light'; persistPrefs(); applyTranslations(); };
    $('setReducedMotionCheck').onchange = (e) => { state.reducedMotion = e.target.checked; persistPrefs(); applyTranslations(); };
    if ($('setMapBoundsFilterCheck')) {
      $('setMapBoundsFilterCheck').onchange = (e) => {
        state.filterByMapBounds = Boolean(e.target.checked);
        persistPrefs();
        if (!$('appView').classList.contains('hidden')) renderExplorer({ fromMapMove: true });
      };
    }
    if ($('setShowTransitStopsCheck')) {
      $('setShowTransitStopsCheck').onchange = (e) => {
        state.showTransitStops = Boolean(e.target.checked);
        persistPrefs();
        renderTransitControls();
        renderTransitOnMap();
      };
    }

    const applyExploreHashParams = (rawHash) => {
      const parsed = parseExploreHash(rawHash);
      if (!parsed) return false;
      const prevCity = state.cityId;
      if (parsed.cityId) state.cityId = parsed.cityId;
      if (parsed.cityId && parsed.cityId !== prevCity) {
        state.partnerLinks = [];
        state.filterPlatforms.clear();
        state.walkRadiusOrigin = null;
        state.mapBounds = null;
        state.activeTransitLineKey = null;
        state.selectedTransitLines.clear();
        state.itineraryLineKey = null;
      }
      if (parsed.maxEur !== undefined) state.maxEur = parsed.maxEur;
      if (parsed.people !== undefined) state.people = parsed.people;
      if (parsed.propertyType !== undefined) state.propertyType = parsed.propertyType;
      if (parsed.minRooms !== undefined) state.minRooms = parsed.minRooms;
      return true;
    };

    const handleRouteHash = () => {
      const h = location.hash || '#/';
      if (h.startsWith('#/listing/')) {
        openListingByHash(h);
      } else if (h.startsWith('#/explore')) {
        applyExploreHashParams(h);
        applyTranslations();
        enterExplorer(false, false);
      } else {
        backToLanding(false);
      }
    };
    window.addEventListener('hashchange', handleRouteHash);
    window.addEventListener('popstate', handleRouteHash);

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        $('lightboxModal').classList.add('hidden');
        $('compareModal').classList.add('hidden');
        $('filtersDrawer').classList.add('hidden');
        $('settingsDrawer').classList.add('hidden');
        if ($('transitLinesPopover')) {
          $('transitLinesPopover').classList.add('hidden');
          if ($('trLinesBtn')) {
            $('trLinesBtn').classList.toggle('active', Boolean(state.activeTransitLineKey));
            $('trLinesBtn').setAttribute('aria-expanded', 'false');
          }
        }
        setOpenPopover(null);
        closeFloatingMenus();
      }
      if (!$('lightboxModal').classList.contains('hidden')) {
        if (e.key === 'ArrowLeft') stepLightbox(-1);
        if (e.key === 'ArrowRight') stepLightbox(1);
      }
    });

    return applyExploreHashParams;
  }

  function initLandingExtras() {
    const marquee = $('portalMarqueeTrack');
    if (marquee) {
      const portals = [
        'Idealista', 'Otodom', 'HousingAnywhere', 'Spotahome',
        'Immobiliare.it', 'WG-Gesucht', 'Leboncoin', 'Uniplaces',
        'Flatio', 'Sreality', 'Pararius', 'Willhaben'
      ];
      const items = [...portals, ...portals];
      marquee.innerHTML = items.map((name) => (
        `<span class="portal-marquee-item" title="${escapeHtml(name)}">${getPortalLogoSVG(name)}</span>`
      )).join('');
    }
  }

  // ==================== CUSTOM FLATEU COMBOBOXES ====================
  const flateuCombos = [];
  let activeComboClose = null;

  function closeAllFlatEUComboboxes() {
    if (activeComboClose) {
      activeComboClose();
      activeComboClose = null;
    }
  }

  function enhanceFlatEUSelect(selectId, isSettings = false) {
    const sel = $(selectId);
    if (!sel || sel.dataset.feCombo === '1') return;
    sel.dataset.feCombo = '1';
    sel.classList.add('flateu-native-select-hidden');
    sel.tabIndex = -1;

    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'flateu-combo-btn' + (isSettings ? ' is-settings' : '');
    btn.id = selectId + 'ComboBtn';
    btn.setAttribute('aria-haspopup', 'listbox');
    btn.setAttribute('aria-expanded', 'false');
    btn.innerHTML = `<span class="flateu-combo-lbl"></span><svg class="flateu-combo-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="6 9 12 15 18 9"/></svg>`;
    sel.parentNode.insertBefore(btn, sel.nextSibling);

    const menu = document.createElement('div');
    menu.className = 'flateu-combo-menu hidden';
    menu.setAttribute('role', 'listbox');
    document.body.appendChild(menu);

    const syncLabel = () => {
      const opt = sel.options[sel.selectedIndex] || sel.options[0];
      const lbl = btn.querySelector('.flateu-combo-lbl');
      if (lbl && opt) lbl.textContent = opt.textContent;
    };

    const buildMenu = () => {
      menu.innerHTML = Array.from(sel.options).map((o) => {
        const active = o.value === sel.value;
        return `<button type="button" role="option" aria-selected="${active}" class="flateu-combo-opt${active ? ' selected' : ''}" data-val="${escapeHtml(o.value)}"><span>${escapeHtml(o.textContent)}</span><svg class="flateu-combo-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg></button>`;
      }).join('');
      menu.querySelectorAll('.flateu-combo-opt').forEach((item) => {
        item.onclick = (e) => {
          e.stopPropagation();
          const val = item.getAttribute('data-val');
          if (sel.value !== val) {
            sel.value = val;
            sel.dispatchEvent(new Event('change', { bubbles: true }));
          }
          syncLabel();
          closeMenu();
          btn.focus();
        };
      });
    };

    const closeMenu = () => {
      menu.classList.add('hidden');
      btn.setAttribute('aria-expanded', 'false');
    };

    const openMenu = () => {
      closeAllFlatEUComboboxes();
      closeFloatingMenus();
      buildMenu();
      menu.classList.remove('hidden');
      btn.setAttribute('aria-expanded', 'true');
      const r = btn.getBoundingClientRect();
      menu.style.minWidth = `${Math.max(196, Math.round(r.width))}px`;
      const mh = Math.min(280, menu.scrollHeight || 220);
      const spaceBelow = window.innerHeight - r.bottom - 10;
      const top = spaceBelow >= mh || spaceBelow >= r.top ? (r.bottom + 6) : Math.max(8, r.top - mh - 6);
      const left = Math.max(8, Math.min(window.innerWidth - Math.max(196, r.width) - 8, r.left));
      menu.style.top = `${Math.round(top)}px`;
      menu.style.left = `${Math.round(left)}px`;
      activeComboClose = closeMenu;
    };

    btn.onclick = (e) => {
      e.stopPropagation();
      if (menu.classList.contains('hidden')) openMenu();
      else closeAllFlatEUComboboxes();
    };
    btn.onkeydown = (e) => {
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        e.preventDefault();
        if (menu.classList.contains('hidden')) openMenu();
        const opts = Array.from(menu.querySelectorAll('.flateu-combo-opt'));
        const cur = Math.max(0, opts.findIndex((x) => x.classList.contains('selected')));
        const next = opts[(cur + (e.key === 'ArrowDown' ? 1 : -1) + opts.length) % opts.length];
        if (next) next.focus();
      }
    };
    menu.onkeydown = (e) => {
      if (e.key === 'Escape') { closeAllFlatEUComboboxes(); btn.focus(); }
      else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        e.preventDefault();
        const opts = Array.from(menu.querySelectorAll('.flateu-combo-opt'));
        const cur = opts.indexOf(document.activeElement);
        const next = opts[(cur + (e.key === 'ArrowDown' ? 1 : -1) + opts.length) % opts.length];
        if (next) next.focus();
      }
    };

    syncLabel();
    flateuCombos.push({ syncLabel, closeMenu });
  }

  function initFlatEUComboboxes() {
    enhanceFlatEUSelect('sortFilterSelect', false);
    enhanceFlatEUSelect('setLangSelect', true);
    enhanceFlatEUSelect('setCurrSelect', true);
    document.addEventListener('click', (e) => {
      if (!e.target.closest('.flateu-combo-btn') && !e.target.closest('.flateu-combo-menu')) {
        closeAllFlatEUComboboxes();
      }
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') closeAllFlatEUComboboxes();
    });
  }

  function syncFlatEUComboboxes() {
    flateuCombos.forEach((c) => c.syncLabel());
  }

  populateSettingsLangSelect();
  initLandingExtras();
  loadLiveFxRates();
  const applyInitialExploreHash = bindEvents();
  initFlatEUComboboxes();
  const initialHash = location.hash || '';
  const isInitialListing = initialHash.startsWith('#/listing/');
  const hasInitialExplore = !isInitialListing && applyInitialExploreHash(initialHash);
  state.selectedCampus = loadCampusForCity(state.cityId);
  if (state.selectedCampus) computeCityCommutesForCampus(state.selectedCampus);
  applyTheme();
  applyTranslations();
  if (isInitialListing) {
    openListingByHash(initialHash);
  } else if (hasInitialExplore) {
    enterExplorer(false, false);
  }
})();
