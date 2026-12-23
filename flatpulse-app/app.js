/* FlatEU — Ultra-Minimalist App Logic with Live Scraper, Prorated Stay & Multi-City Metro */
(function () {
  'use strict';

  const LOCALES = window.FLATEU_LOCALES || window.FLATPULSE_LOCALES || {};
  const CITIES = window.FLATEU_CITIES || window.FLATPULSE_CITIES || [];
  let FLATS = [...(window.FLATEU_FLATS || window.FLATPULSE_FLATS || [])];

  const RATES_FROM_PLN = {
    PLN: 1, EUR: 0.2267, USD: 0.2448, GBP: 0.1927, CHF: 0.2142, CZK: 5.71
  };
  const CURR_SYMBOLS = {
    EUR: '€', PLN: 'zł', USD: '$', GBP: '£', CHF: 'Fr', CZK: 'Kč'
  };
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

  // Multi-City Metro Lines (Official Line Colors & Geometries)
  const CITY_METRO_LINES = {
    warsaw: [
      { id: 'M1', color: '#0ea5e9', pts: [[52.1319,21.0655],[52.1404,21.0575],[52.1497,21.0457],[52.1563,21.0345],[52.1642,21.0270],[52.1726,21.0265],[52.1817,21.0227],[52.1904,21.0167],[52.1984,21.0129],[52.2089,21.0079],[52.2175,21.0148],[52.2307,21.0108],[52.2355,21.0085],[52.2447,21.0014],[52.2535,20.9990],[52.2688,20.9854],[52.2768,20.9721],[52.2804,20.9617],[52.2862,20.9393],[52.2913,20.9293]] },
      { id: 'M2', color: '#e11d48', pts: [[52.2398,20.9136],[52.2387,20.9334],[52.2367,20.9502],[52.2345,20.9628],[52.2319,20.9735],[52.2301,20.9840],[52.2330,20.9985],[52.2355,21.0085],[52.2371,21.0169],[52.2403,21.0315],[52.2465,21.0442],[52.2546,21.0537],[52.2618,21.0631],[52.2690,21.0748],[52.2775,21.0870],[52.2852,21.1011],[52.2903,21.1165]] }
    ],
    madrid: [
      { id: 'L1', color: '#38bdf8', pts: [[40.474,-3.679],[40.453,-3.688],[40.435,-3.702],[40.420,-3.702],[40.416,-3.703],[40.409,-3.699],[40.391,-3.678],[40.371,-3.635]] },
      { id: 'L3', color: '#eab308', pts: [[40.435,-3.719],[40.424,-3.712],[40.420,-3.705],[40.416,-3.703],[40.409,-3.702],[40.392,-3.698],[40.369,-3.691]] },
      { id: 'L6', color: '#9ca3af', pts: [[40.446,-3.726],[40.446,-3.692],[40.438,-3.676],[40.424,-3.668],[40.406,-3.676],[40.392,-3.698],[40.398,-3.725],[40.418,-3.733],[40.435,-3.719],[40.446,-3.726]] }
    ],
    barcelona: [
      { id: 'L1', color: '#ef4444', pts: [[41.362,2.104],[41.375,2.149],[41.385,2.164],[41.387,2.170],[41.391,2.180],[41.412,2.192],[41.440,2.191]] },
      { id: 'L3', color: '#22c55e', pts: [[41.384,2.111],[41.379,2.140],[41.375,2.150],[41.381,2.173],[41.387,2.170],[41.395,2.162],[41.411,2.154],[41.434,2.148]] },
      { id: 'L5', color: '#2563eb', pts: [[41.366,2.088],[41.379,2.140],[41.391,2.157],[41.403,2.174],[41.425,2.178]] }
    ],
    milan: [
      { id: 'M1', color: '#ef4444', pts: [[45.495,9.109],[45.468,9.156],[45.464,9.190],[45.475,9.205],[45.495,9.226],[45.525,9.229]] },
      { id: 'M2', color: '#22c55e', pts: [[45.441,9.155],[45.458,9.170],[45.471,9.181],[45.485,9.204],[45.487,9.225],[45.512,9.261]] },
      { id: 'M3', color: '#eab308', pts: [[45.518,9.166],[45.494,9.187],[45.485,9.204],[45.464,9.190],[45.448,9.204],[45.430,9.226]] }
    ],
    berlin: [
      { id: 'U2', color: '#ef4444', pts: [[52.509,13.285],[52.506,13.332],[52.509,13.376],[52.512,13.390],[52.522,13.413],[52.548,13.413]] },
      { id: 'U6', color: '#8b5cf6', pts: [[52.581,13.289],[52.546,13.368],[52.526,13.387],[52.512,13.390],[52.499,13.392],[52.456,13.384]] },
      { id: 'U8', color: '#2563eb', pts: [[52.567,13.356],[52.538,13.393],[52.522,13.413],[52.504,13.419],[52.476,13.439]] }
    ],
    prague: [
      { id: 'A', color: '#22c55e', pts: [[50.098,14.349],[50.096,14.397],[50.088,14.415],[50.083,14.424],[50.075,14.455],[50.079,14.513]] },
      { id: 'B', color: '#eab308', pts: [[50.050,14.316],[50.071,14.404],[50.083,14.420],[50.089,14.430],[50.099,14.475],[50.109,14.578]] },
      { id: 'C', color: '#ef4444', pts: [[50.126,14.477],[50.099,14.436],[50.083,14.435],[50.076,14.430],[50.051,14.442],[50.029,14.492]] }
    ],
    lisbon: [
      { id: 'AZ', color: '#2563eb', pts: [[38.758,-9.193],[38.738,-9.160],[38.725,-9.150],[38.711,-9.137],[38.707,-9.133]] },
      { id: 'VD', color: '#22c55e', pts: [[38.760,-9.166],[38.742,-9.133],[38.726,-9.135],[38.714,-9.139],[38.706,-9.145]] },
      { id: 'AM', color: '#eab308', pts: [[38.777,-9.166],[38.748,-9.148],[38.735,-9.145],[38.720,-9.146]] }
    ],
    paris: [
      { id: 'M1', color: '#eab308', pts: [[48.892,2.238],[48.874,2.295],[48.865,2.321],[48.858,2.347],[48.853,2.369],[48.844,2.429]] },
      { id: 'M4', color: '#a855f7', pts: [[48.898,2.345],[48.877,2.355],[48.862,2.347],[48.853,2.345],[48.842,2.322],[48.818,2.326]] }
    ],
    vienna: [
      { id: 'U1', color: '#ef4444', pts: [[48.257,16.450],[48.219,16.392],[48.208,16.373],[48.185,16.376],[48.148,16.382]] },
      { id: 'U3', color: '#f97316', pts: [[48.211,16.311],[48.197,16.338],[48.208,16.373],[48.206,16.385],[48.176,16.413]] },
      { id: 'U4', color: '#22c55e', pts: [[48.248,16.362],[48.217,16.372],[48.200,16.369],[48.186,16.312],[48.201,16.259]] }
    ],
    amsterdam: [
      { id: '52', color: '#38bdf8', pts: [[52.400,4.932],[52.379,4.900],[52.370,4.892],[52.356,4.891],[52.339,4.873]] }
    ],
    munich: [
      { id: 'U3', color: '#f97316', pts: [[48.180,11.531],[48.161,11.577],[48.137,11.575],[48.118,11.547],[48.095,11.498]] },
      { id: 'U6', color: '#2563eb', pts: [[48.249,11.651],[48.161,11.586],[48.137,11.575],[48.113,11.547],[48.110,11.479]] }
    ],
    rome: [
      { id: 'A', color: '#f97316', pts: [[41.908,12.429],[41.909,12.464],[41.901,12.501],[41.886,12.514],[41.855,12.570]] },
      { id: 'B', color: '#2563eb', pts: [[41.937,12.548],[41.901,12.501],[41.891,12.491],[41.874,12.481],[41.829,12.471]] }
    ],
    budapest: [
      { id: 'M2', color: '#ef4444', pts: [[47.500,19.024],[47.506,19.038],[47.498,19.055],[47.500,19.084],[47.503,19.136]] },
      { id: 'M3', color: '#2563eb', pts: [[47.560,19.089],[47.510,19.057],[47.498,19.055],[47.479,19.089],[47.463,19.148]] }
    ],
    brussels: [
      { id: 'M1', color: '#a855f7', pts: [[50.848,4.294],[50.847,4.349],[50.844,4.369],[50.838,4.405],[50.816,4.434]] },
      { id: 'M2', color: '#f97316', pts: [[50.863,4.353],[50.855,4.368],[50.838,4.366],[50.833,4.345],[50.839,4.336],[50.861,4.334]] }
    ]
  };

  const savedPrefs = (() => {
    try { return JSON.parse(localStorage.getItem('flateu_prefs') || localStorage.getItem('euronest_prefs') || '{}'); } catch { return {}; }
  })();
  const savedFavs = (() => {
    try { return new Set(JSON.parse(localStorage.getItem('flateu_favs') || localStorage.getItem('euronest_favs') || '[]')); } catch { return new Set(); }
  })();

  const state = {
    lang: savedPrefs.lang || 'es',
    curr: savedPrefs.curr || 'EUR',
    perPerson: savedPrefs.perPerson !== undefined ? savedPrefs.perPerson : true,
    areaUnit: savedPrefs.areaUnit || 'm2',
    theme: savedPrefs.theme === 'light' ? 'light' : 'dark',
    mapTheme: savedPrefs.mapTheme || 'auto',
    reducedMotion: Boolean(savedPrefs.reducedMotion),
    customApiBase: String(savedPrefs.customApiBase || '').trim().replace(/\/+$/, ''),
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
    metroOverlay: true,
    isScraping: false,
    scrapedCount: null,
    liveNotice: '',
    partnerLinks: [],
    cardPhotoIdx: {},
    favs: savedFavs,
    compareIds: [],
    activeListingId: null,
    lightboxIdx: 0,
    openPopover: null
  };

  let map = null;
  let mapTilesLayer = null;
  let mapLabelsLayer = null;
  let markers = {};
  let metroLayer = null;
  let lastMapCityId = null;
  let lastMapTheme = null;
  let listingMiniMap = null;
  let listingMiniLayers = null;
  let globeRafId = null;
  let globePoints = null;
  let globeBeacons = null;
  let globeStartTs = 0;
  let transitionToken = 0;
  let activeSettingsTab = 'appearance';

  const SUN_SVG = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>';
  const MOON_SVG = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>';

  const $ = (id) => document.getElementById(id);
  const t = (key) => (LOCALES[state.lang] && LOCALES[state.lang][key]) || (LOCALES.es && LOCALES.es[key]) || key;
  const tFallback = (key, fallback) => {
    const val = (LOCALES[state.lang] && LOCALES[state.lang][key]) || (LOCALES.es && LOCALES.es[key]);
    return val || fallback;
  };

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

    if (map && lastMapTheme !== effMap && typeof applyEsriThemeTiles === 'function') {
      if (mapTilesLayer) map.removeLayer(mapTilesLayer);
      if (mapLabelsLayer) map.removeLayer(mapLabelsLayer);
      const layers = applyEsriThemeTiles(map, effMap === 'dark');
      mapTilesLayer = layers.baseLayer;
      mapLabelsLayer = layers.refLayer;
      lastMapTheme = effMap;
    }
    if (listingMiniMap && listingMiniLayers && typeof applyEsriThemeTiles === 'function') {
      if (listingMiniLayers.baseLayer) listingMiniMap.removeLayer(listingMiniLayers.baseLayer);
      if (listingMiniLayers.refLayer) listingMiniMap.removeLayer(listingMiniLayers.refLayer);
      listingMiniLayers = applyEsriThemeTiles(listingMiniMap, effMap === 'dark');
    }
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
        lang: state.lang, curr: state.curr, perPerson: state.perPerson,
        areaUnit: state.areaUnit, theme: state.theme, mapTheme: state.mapTheme,
        reducedMotion: state.reducedMotion, customApiBase: state.customApiBase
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
    const key = `${targetLang}:${text.length}:${hashTextShort(text)}`;
    if (translationCache.has(key)) return translationCache.get(key);
    const res = await fetch(`${getApiBase()}/api/translate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text, target: targetLang })
    });
    if (!res.ok) throw new Error('translate_failed');
    const data = await res.json();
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

  function renderBudgetPopover() {
    const presetsEur = [350, 450, 600, 9999];
    $('landBudgetPresets').innerHTML = presetsEur.map((val) => {
      const active = (val >= 9000 && state.maxEur >= 9000) || (Math.abs(state.maxEur - val) < 5);
      const label = val >= 9000 ? t('budgetNoLimit') : `≤ ${eurToCurr(val)} ${CURR_SYMBOLS[state.curr] || '€'}`;
      return `<button type="button" class="pill-btn ${active ? 'active' : ''}" data-budget-preset="${val}">${label}</button>`;
    }).join('');
    renderRoomsGroupHTML('landRoomsGroup');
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
    const qNorm = normText(state.cityQuery);
    let matched;
    if (!qNorm) {
      const featured = ['warsaw', 'madrid', 'barcelona', 'milan', 'lisbon', 'berlin', 'paris', 'prague', 'amsterdam'];
      matched = featured.map((id) => CITIES.find((c) => c.id === id)).filter(Boolean);
      if (matched.length < 9) matched = CITIES.slice(0, 9);
    } else {
      matched = CITIES.filter((c) => cityMatchesQuery(c, qNorm)).slice(0, 12);
    }

    $('cityResultsList').innerHTML = matched.length ? matched.map((c) => `
      <button type="button" class="city-row ${c.id === state.cityId ? 'selected' : ''}" data-city-id="${c.id}" title="${escapeHtml(c.native)}">
        <span class="city-row-left">
          ${svgFlag(c.cc)}
          <span class="city-primary">${escapeHtml(getCityDisplayName(c))}</span>
        </span>
        <span class="city-cc-tag">${escapeHtml(c.cc)}</span>
      </button>
    `).join('') : `<div style="padding:10px;color:var(--text-muted);font-size:0.82rem;grid-column:1/-1;">${t('noResults')}</div>`;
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
  }

  function renderPlatformFilterGroup() {
    const cityFlats = FLATS.filter((a) => (a.city_id || 'warsaw') === state.cityId);
    const activePlats = getActivePlatforms(cityFlats);
    $('platformFilterGroup').innerHTML = activePlats.map((p) => {
      const count = cityFlats.filter((a) => a.platform_key === p).length;
      const active = state.filterPlatforms.has(p);
      return `<button type="button" class="pill-btn ${active ? 'active' : ''}" data-plat-toggle="${p}">${p} <span class="num" style="opacity:0.75;">${count}</span></button>`;
    }).join('');
  }

  // ==================== APARTMENT CARD RENDERER ====================
  function renderAptCardHTML(apt, isAboveFold = false) {
    const idx = state.cardPhotoIdx[apt.id] || 0;
    const gal = apt.gallery && apt.gallery.length ? apt.gallery : [apt.cover];
    const photoUrl = gal[idx] || apt.cover;
    const isFav = state.favs.has(apt.id);
    const dotCount = Math.min(gal.length, 6);
    const activeDot = idx % dotCount;
    const dots = Array.from({ length: dotCount }, (_, i) => `<span class="car-dot ${i === activeDot ? 'active' : ''}"></span>`).join('');
    const effPln = effectiveMonthlyPln(apt);
    const stayPln = estTotalStayPln(apt);
    const title = apt.display_title || apt.name;

    return `
      <article class="apt-card" id="card-${apt.id}" data-apt-id="${apt.id}">
        <div class="card-carousel">
          <img src="${photoUrl}" alt="${title}" width="400" height="205" ${isAboveFold ? '' : 'loading="lazy"'} data-open-apt="${apt.id}">
          <div class="card-top-badges">
            <span class="badge-pill">${apt.platform_key}</span>
            <button type="button" class="heart-btn" aria-label="${t('favorite')}" aria-pressed="${isFav}" data-fav-apt="${apt.id}">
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
              <span class="price-main num">${fmtMoneyFromPln(effPln)}</span>
              <span class="price-unit">${state.perPerson ? t('perPerson') : t('entireFlat')} · incl. tasas</span>
            </div>
            <span class="price-alt num">
              ${state.perPerson ? `${fmtMoneyFromPln(effPln, false)} total` : `${fmtMoneyFromPln(effPln, true)} /p`}
            </span>
          </div>

          <button type="button" class="card-title-btn" data-open-apt="${apt.id}">${title}</button>
          <div class="card-line-2">${apt.district || ''}${apt.metro_station && apt.metro_walk_min ? ` · Metro ${apt.metro_station} (${apt.metro_walk_min} min)` : ''}</div>

          <div class="card-line-3 num">
            <span>${fmtArea(apt.area_m2)} · ${apt.rooms} ${t('rooms')} · ${fmtMoneyPerM2(effPln, apt.area_m2)}</span>
            <span class="card-stay-total">${fmtMoneyFromPln(stayPln)}</span>
          </div>
        </div>
      </article>
    `;
  }

  // ==================== FILTERING, PRORATED SORTING & LIVE SCRAPER ====================
  function getFilteredFlats() {
    const q = normText(state.streetQuery);
    let list = FLATS.filter((a) => {
      if ((a.city_id || 'warsaw') !== state.cityId) return false;
      if (state.propertyType === 'entire' && (a.property_type === 'privateRoom' || a.property_type === 'studio')) return false;
      if (state.propertyType === 'privateRoom' && a.property_type && a.property_type !== 'privateRoom') return false;
      if (state.propertyType === 'studio' && a.property_type && a.property_type !== 'studio') return false;
      const effPln = effectiveMonthlyPln(a);
      const eurCheck = ((effPln / (state.perPerson ? state.people : 1)) * RATES_FROM_PLN.EUR);
      if (state.minEur > 0 && eurCheck < state.minEur - 0.5) return false;
      if (state.maxEur < 9000 && eurCheck > state.maxEur + 0.5) return false;
      const effMinRooms = getEffectiveMinRooms();
      if (effMinRooms > 1 && Number(a.rooms) < effMinRooms) return false;
      if (state.minArea > 0 && a.area_m2 < state.minArea) return false;
      if (state.maxArea > 0 && a.area_m2 > state.maxArea) return false;
      if (state.filterSalon4r && !(a.has_salon || a.rooms >= 4)) return false;
      if (state.filterNoComm && !a.no_commission) return false;
      if (state.filterNearMetro && a.metro_walk_min > 10) return false;
      if (state.filterDishwasher && !a.dishwasher) return false;
      if (state.filterWasher && !a.washer) return false;
      if (state.filterFavsOnly && !state.favs.has(a.id)) return false;
      if (state.filterPlatforms.size > 0 && !state.filterPlatforms.has(a.platform_key)) return false;
      if (q) {
        const hay = normText(`${a.display_title || ''} ${a.name} ${a.address} ${a.district} ${a.metro_station} ${a.platform} ${a.description}`);
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    list.sort((a, b) => {
      if (state.sortBy === 'price_desc') return effectiveMonthlyPln(b) - effectiveMonthlyPln(a);
      if (state.sortBy === 'value') return (effectiveMonthlyPln(a) / Math.max(a.area_m2, 1)) - (effectiveMonthlyPln(b) / Math.max(b.area_m2, 1));
      if (state.sortBy === 'largest') return b.area_m2 - a.area_m2;
      if (state.sortBy === 'metro') return a.metro_walk_min - b.metro_walk_min;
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

  function startGlobeAnimation() {
    stopGlobeAnimation();
    const canvas = $('scanGlobeCanvas');
    if (!canvas) return;
    ensureGlobeGeometry();

    // Always spin smoothly unless the user explicitly enabled Reduced Motion in FlatEU Settings
    if (state.reducedMotion) {
      drawGlobeFrame(canvas, 0.85);
      return;
    }

    globeStartTs = performance.now();
    drawGlobeFrame(canvas, 0);
    const tick = (now) => {
      const elapsed = (now - globeStartTs) / 1000;
      drawGlobeFrame(canvas, elapsed);
      globeRafId = requestAnimationFrame(tick);
    };
    globeRafId = requestAnimationFrame(tick);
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
    const myToken = transitionToken;

    $('scanCityFlag').innerHTML = svgFlag(city ? city.cc : 'EU');
    $('scanTitle').textContent = `${scanHeadlineBase} · ${getCityDisplayName(city)}…`;
    $('scanPhaseText').classList.remove('fading');
    $('scanPhaseText').textContent = phrases[0];
    $('scanPercent').textContent = '10%';
    $('scanProgressBar').style.width = '10%';
    initOrbitingLogos(portals);
    overlay.classList.remove('leaving', 'hidden');
    startGlobeAnimation();

    if (fromLanding) {
      landingView.classList.add('hidden');
      landingView.classList.remove('view-leaving');
      $('listingView').classList.add('hidden');
      appView.classList.remove('hidden');
      appView.classList.add('view-entering');
      syncBudgetInputs();
      renderExplorer();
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
    try {
      const ctrl = new AbortController();
      const timeoutId = setTimeout(() => ctrl.abort(), 55000);
      const minWait = new Promise((r) => setTimeout(r, 1100));
      const fetchPromise = (async () => {
        if (!hasLiveBackend()) {
          clearTimeout(timeoutId);
          return;
        }
        try {
          const mult = state.perPerson ? state.people : 1;
          const minPln = Math.max(0, Math.round((state.minEur * mult) / RATES_FROM_PLN.EUR));
          const maxPln = Math.round(((state.maxEur >= 9000 ? 7500 : state.maxEur) * mult) / RATES_FROM_PLN.EUR);
          const effMinRooms = getEffectiveMinRooms();
          const checkInIso = fmtIsoDate(state.checkIn);
          const checkOutIso = fmtIsoDate(state.checkOut);
          const flexDays = state.flexibility === 'exact' ? 0 : (Number(state.flexibility) || 0);
          const qs = new URLSearchParams({
            city: city.id,
            min_pln: String(minPln),
            max_pln: String(maxPln),
            min_rooms: String(effMinRooms),
            people: String(state.people),
            property_type: state.propertyType,
            check_in: checkInIso,
            check_out: checkOutIso,
            flex_days: String(flexDays)
          });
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
        const byUrl = new Map();
        FLATS.forEach((f) => {
          const k = (f.url || String(f.id)).split('?')[0].replace(/\/$/, '');
          byUrl.set(k, f);
        });
        apiResult.flats.forEach((f) => {
          const k = (f.url || String(f.id)).split('?')[0].replace(/\/$/, '');
          byUrl.set(k, f);
        });
        FLATS = Array.from(byUrl.values());
        const availCount = getFilteredFlats().length;
        state.liveNotice = `${getCityDisplayName(city)} · ${apiResult.scraped_count || availCount} anuncios revisados en vivo (${availCount} disponibles).`;
      } else {
        const effMinRooms = getEffectiveMinRooms();
        const maxPerSearch = state.maxEur >= 9000 ? 0 : Math.round(state.maxEur * (state.perPerson ? state.people : 1));
        state.partnerLinks = buildStaticPartnerLinks(city, maxPerSearch, effMinRooms);
        state.liveNotice = '';
      }

      $('scanPercent').textContent = '100%';
      $('scanProgressBar').style.width = '100%';
      const foundFlats = getFilteredFlats().length;
      if (foundFlats > 0 || hasLiveBackend()) {
        setScanPhaseSmooth(`${foundFlats} ${t('resultsCount')}`);
      } else {
        setScanPhaseSmooth(`${state.partnerLinks.length} portales listos`);
      }

      await new Promise((r) => setTimeout(r, 240));
    } finally {
      clearInterval(stepTimer);
      clearInterval(phraseTimer);
      state.isScraping = false;
      if (myToken === transitionToken) {
        renderExplorer();
        if (!state.reducedMotion) {
          overlay.classList.add('leaving');
          requestAnimationFrame(() => {
            requestAnimationFrame(() => {
              appView.classList.remove('view-entering');
              if (map) setTimeout(() => map.invalidateSize(), 120);
            });
          });
          await new Promise((r) => setTimeout(r, 280));
        } else {
          appView.classList.remove('view-entering');
        }
        stopGlobeAnimation();
        overlay.classList.add('hidden');
        overlay.classList.remove('leaving');
        if (map) setTimeout(() => map.invalidateSize(), 60);
      } else {
        stopGlobeAnimation();
        overlay.classList.add('hidden');
        overlay.classList.remove('leaving');
        appView.classList.remove('view-entering');
      }
    }
  }

  // ==================== NATIVE DARK GRAY MAP + MULTI-CITY METRO ====================
  function applyEsriThemeTiles(targetMap, isDark) {
    const baseUrl = isDark
      ? 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}'
      : 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}';
    const refUrl = isDark
      ? 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}'
      : 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}';
    const baseLayer = L.tileLayer(baseUrl, { attribution: '&copy; Esri', maxZoom: 19 }).addTo(targetMap);
    const refLayer = L.tileLayer(refUrl, { maxZoom: 19, pane: 'overlayPane' }).addTo(targetMap);
    return { baseLayer, refLayer };
  }

  function updateMetroControlAndLayer(city) {
    const lines = CITY_METRO_LINES[city.id] || [];
    const btn = $('metroToggleBtn');
    const badges = $('metroBadges');
    if (!lines.length) {
      btn.classList.add('hidden');
      if (metroLayer && map && map.hasLayer(metroLayer)) map.removeLayer(metroLayer);
      return;
    }
    btn.classList.remove('hidden');
    btn.classList.toggle('active', state.metroOverlay);
    btn.setAttribute('aria-pressed', String(state.metroOverlay));
    badges.innerHTML = lines.map((l) => `<span class="metro-line-dot" style="background:${l.color};">${l.id}</span>`).join('');

    if (map) {
      if (metroLayer && map.hasLayer(metroLayer)) map.removeLayer(metroLayer);
      metroLayer = L.layerGroup(lines.map((l) => L.polyline(l.pts, {
        color: l.color, weight: 3.5, opacity: 0.82, dashArray: '6,5'
      })));
      if (state.metroOverlay) metroLayer.addTo(map);
    }
  }

  function initOrUpdateMap(list) {
    const mapEl = $('map');
    if (!mapEl || typeof L === 'undefined') return;
    const city = CITIES.find((c) => c.id === state.cityId) || CITIES[0];
    const effMapTheme = getEffectiveMapTheme();
    const isDark = effMapTheme === 'dark';

    if (!map) {
      map = L.map('map', { zoomControl: false }).setView([city.lat, city.lng], 12);
      L.control.zoom({ position: 'bottomright' }).addTo(map);
      const layers = applyEsriThemeTiles(map, isDark);
      mapTilesLayer = layers.baseLayer;
      mapLabelsLayer = layers.refLayer;
      lastMapTheme = effMapTheme;
      lastMapCityId = city.id;
    }

    if (lastMapTheme !== effMapTheme) {
      if (mapTilesLayer) map.removeLayer(mapTilesLayer);
      if (mapLabelsLayer) map.removeLayer(mapLabelsLayer);
      const layers = applyEsriThemeTiles(map, isDark);
      mapTilesLayer = layers.baseLayer;
      mapLabelsLayer = layers.refLayer;
      lastMapTheme = effMapTheme;
    }

    if (lastMapCityId !== city.id) {
      map.setView([city.lat, city.lng], 12);
      lastMapCityId = city.id;
    }

    updateMetroControlAndLayer(city);

    Object.values(markers).forEach((m) => map.removeLayer(m));
    markers = {};

    list.forEach((a) => {
      const effPln = effectiveMonthlyPln(a);
      const title = a.display_title || a.name;
      const icon = L.divIcon({
        className: '',
        html: `<div class="price-pin" id="pin-${a.id}">${fmtMoneyFromPln(effPln)}</div>`,
        iconSize: [74, 28],
        iconAnchor: [37, 14]
      });
      const marker = L.marker([a.lat, a.lng], { icon }).addTo(map);
      marker.bindPopup(`
        <div>
          <img class="map-pop-img" src="${a.cover}" alt="${title}">
          <div style="font-weight:700;font-size:0.84rem;margin-bottom:4px;">${title}</div>
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
            <span class="num" style="color:var(--emerald);font-weight:800;">${fmtMoneyFromPln(effPln)}</span>
            <span class="num" style="font-size:0.74rem;color:var(--text-secondary);">${fmtArea(a.area_m2)} · ${a.platform_key}</span>
          </div>
          <button type="button" class="pill-btn primary-solid" style="width:100%;justify-content:center;" onclick="window.__fpOpenListing(${a.id})">${t('viewDetails')}</button>
        </div>
      `);
      marker.on('mouseover', () => { const c = $('card-' + a.id); if (c) c.classList.add('hovered'); });
      marker.on('mouseout', () => { const c = $('card-' + a.id); if (c) c.classList.remove('hovered'); });
      markers[a.id] = marker;
    });
  }

  function syncFilterButtons() {
    $('f4rBtn').classList.toggle('active', state.filterSalon4r);
    $('fNoCommBtn').classList.toggle('active', state.filterNoComm);
    $('fNearMetroBtn').classList.toggle('active', state.filterNearMetro);
    $('fDwBtn').classList.toggle('active', state.filterDishwasher);
    $('fWashBtn').classList.toggle('active', state.filterWasher);
    if ($('gNoCommBtn')) $('gNoCommBtn').classList.toggle('active', state.filterNoComm);
    if ($('gDwBtn')) $('gDwBtn').classList.toggle('active', state.filterDishwasher);
    if ($('gWashBtn')) $('gWashBtn').classList.toggle('active', state.filterWasher);
    renderPlatformFilterGroup();
    renderRoomsGroupHTML('drawerRoomsGroup');
    renderRoomsGroupHTML('guestsRoomsGroup');
    syncBudgetInputs();
    updateSearchSummaries();

    const activeCount = [
      state.filterSalon4r, state.filterNoComm, state.filterNearMetro,
      state.filterDishwasher, state.filterWasher,
      state.minRooms > 0, state.minArea > 0, state.maxArea > 0,
      state.minEur > 0, state.maxEur !== 450 && state.maxEur < 9000
    ].filter(Boolean).length + state.filterPlatforms.size;

    $('activeFilterCount').textContent = String(activeCount);
    $('activeFilterCount').classList.toggle('hidden', activeCount === 0);
    $('openFiltersBtn').classList.toggle('active', activeCount > 0);
  }

  function renderExplorer() {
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

    const list = getFilteredFlats();
    const showPortalList = !state.isScraping && list.length === 0 && state.partnerLinks && state.partnerLinks.length > 0;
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
            <button type="button" class="pill-btn" id="copyPortalLinksBtn">Copiar enlaces</button>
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
      if ($('resultsCountLbl')) $('resultsCountLbl').textContent = t('resultsCount');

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
      } else if (list.length === 0) {
        $('cardsGrid').innerHTML = `
          <div style="grid-column:1/-1;padding:40px 20px;text-align:center;background:var(--bg-card);border-radius:16px;">
            <p style="color:var(--text-secondary);margin-bottom:14px;">${t('noResults')}</p>
            <button type="button" class="pill-btn primary-solid" id="resetAllBtn">${t('resetFilters')}</button>
          </div>
        `;
        if ($('resetAllBtn')) $('resetAllBtn').onclick = resetFilters;
      } else {
        $('cardsGrid').innerHTML = list.map((a, idx) => renderAptCardHTML(a, idx < 6)).join('');
      }
    }

    updateCompareDock();
    initOrUpdateMap(list);
    if (map) setTimeout(() => map.invalidateSize(), 60);
  }

  function resetFilters() {
    state.filterSalon4r = false;
    state.filterNoComm = false;
    state.filterNearMetro = false;
    state.filterDishwasher = false;
    state.filterWasher = false;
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
  }

  // ==================== DEDICATED FULL LISTING PAGE ====================
  function openListingPage(id, pushHash = true) {
    const apt = FLATS.find((a) => a.id === id);
    if (!apt) return;
    state.activeListingId = id;
    state.lightboxIdx = state.cardPhotoIdx[id] || 0;
    setOpenPopover(null);
    closeFloatingMenus();
    $('landingView').classList.add('hidden');
    $('appView').classList.add('hidden');
    $('listingView').classList.remove('hidden');
    if (pushHash) { try { location.hash = `#/listing/${id}`; } catch {} }
    window.scrollTo({ top: 0, behavior: 'auto' });
    renderListingPage();
  }
  window.__fpOpenListing = openListingPage;

  function renderListingPage() {
    const apt = FLATS.find((a) => a.id === state.activeListingId);
    if (!apt) return;
    const gal = apt.gallery && apt.gallery.length ? apt.gallery : [apt.cover];
    const mosaicPhotos = [0, 1, 2, 3, 4].map((i) => gal[i % gal.length]);
    const { days } = stayMonthsAndDays();
    const effPln = effectiveMonthlyPln(apt);
    const stayPln = estTotalStayPln(apt);
    const streetUrl = `https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=${apt.lat},${apt.lng}`;
    const isFav = state.favs.has(apt.id);
    const isComp = state.compareIds.includes(apt.id);
    const flexLabel = state.flexibility === 'exact' ? t('flexExact') : t('flex' + state.flexibility);
    const title = apt.display_title || apt.name;

    const feePln = getBookingFeePln(apt);
    const feeDisplayText = feePln > 0
      ? (state.curr === 'EUR' && Number(apt.commission_eur) > 0
          ? `${Number(apt.commission_eur).toLocaleString('es-ES', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} €`
          : fmtMoneyFromPln(feePln, false))
      : (apt.fee_label || '0%');

    $('listingMainContent').innerHTML = `
      <div class="mosaic-wrap">
        <div class="mosaic-main" data-open-lightbox="0">
          <img src="${mosaicPhotos[0]}" alt="${title}">
        </div>
        <div class="mosaic-subgrid">
          ${[1, 2, 3, 4].map((i) => `
            <div class="mosaic-tile" data-open-lightbox="${i < gal.length ? i : 0}">
              <img src="${mosaicPhotos[i]}" alt="" loading="lazy">
            </div>
          `).join('')}
        </div>
        <button type="button" class="all-photos-btn" data-open-lightbox="0">
          ${t('allPhotos')} (${gal.length})
        </button>
      </div>

      <div class="listing-grid">
        <div>
          <h1 class="listing-title" id="listingTitleHeading">${escapeHtml(title)}</h1>
          <div class="listing-sub">
            <span>${escapeHtml(apt.address || '')}</span>
            ${apt.district ? `<span>·</span><span>${escapeHtml(apt.district)}</span>` : ''}
            <span>·</span>
            <span class="badge-pill">${apt.platform_key}</span>
          </div>

          <section class="listing-sec">
            <h2 class="listing-sec-title">${t('featuresTitle')}</h2>
            <div class="features-grid">
              <div class="feat-item"><div class="feat-k">${t('areaUnit')}</div><div class="feat-v num">${fmtArea(apt.area_m2)}</div></div>
              <div class="feat-item"><div class="feat-k">${t('rooms')}</div><div class="feat-v">${apt.rooms} ${t('rooms')}${apt.has_salon ? ' + salón' : ''}</div></div>
              ${(apt.metro_station && apt.metro_walk_min) ? `<div class="feat-item"><div class="feat-k">${t('metroWalk')}</div><div class="feat-v num">${apt.metro_walk_min} min (${escapeHtml(apt.metro_station)})</div></div>` : ''}
              ${(apt.dishwasher || apt.washer) ? `<div class="feat-item"><div class="feat-k">Electrodomésticos</div><div class="feat-v">${[apt.dishwasher ? 'Lavavajillas' : '', apt.washer ? 'Lavadora' : ''].filter(Boolean).join(' + ')}</div></div>` : ''}
              <div class="feat-item"><div class="feat-k">${t('commission')}</div><div class="feat-v">${feeDisplayText}</div></div>
              <div class="feat-item"><div class="feat-k">${tFallback('availableFromLbl', 'Disponibilidad')}</div><div class="feat-v num">${apt.available_from ? escapeHtml(apt.available_from) : tFallback('availableNow', 'Inmediata')}</div></div>
              <div class="feat-item"><div class="feat-k">${t('areaUnit')} / precio</div><div class="feat-v num">${fmtMoneyPerM2(effPln, apt.area_m2)}</div></div>
            </div>
          </section>

          <section class="listing-sec">
            <div class="desc-dual-stack">
              <div class="desc-card desc-card-translated" id="listingDescTranslated">
                <div class="desc-card-hdr">
                  <span class="desc-card-title">${tFallback('descTranslatedTitle', 'Descripción traducida')}</span>
                  <span class="desc-lang-pill">${state.lang.toUpperCase()}</span>
                </div>
                <p class="desc-body desc-body-loading" id="listingDescTranslatedBody">${tFallback('translatingMsg', 'Traduciendo descripción…')}</p>
              </div>
              <div class="desc-card desc-card-original" id="listingDescOriginal">
                <div class="desc-card-hdr">
                  <span class="desc-card-title">${tFallback('descOriginalTitle', 'Texto original')}</span>
                </div>
                <p class="desc-body" id="listingDescOriginalBody">${escapeHtml(apt.description || '')}</p>
              </div>
            </div>
          </section>

          <section class="listing-sec">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
              <h2 class="listing-sec-title" style="margin-bottom:0;">${t('locationTitle')}</h2>
              <a href="${streetUrl}" target="_blank" rel="noopener noreferrer" class="pill-btn" style="text-decoration:none;">🌍 ${t('streetView')}</a>
            </div>
            <div id="listingMiniMap"></div>
          </section>
        </div>

        <aside class="listing-summary-card">
          <div style="display:flex;justify-content:space-between;align-items:flex-start;">
            <div>
              <div class="num" style="font-size:1.75rem;font-weight:800;color:var(--emerald);letter-spacing:-0.03em;">
                ${fmtMoneyExactFromPln(effPln, state.perPerson)}
              </div>
              <div style="font-size:0.8rem;color:var(--text-secondary);">${state.perPerson ? t('perPerson') : t('entireFlat')} · ${t('proratedHint')}</div>
              <div class="fee-included-note" style="margin-top:4px;">
                <span class="fee-included-dot" aria-hidden="true"></span>
                <span>${tFallback('bookingFeeIncluded', 'Comisiones y tasas incluidas')}</span>
              </div>
            </div>
            <button type="button" class="heart-btn" aria-label="${t('favorite')}" aria-pressed="${isFav}" data-fav-apt="${apt.id}">${svgHeart(isFav)}</button>
          </div>

          <div style="background:var(--bg-card);border-radius:12px;padding:10px 12px;font-size:0.8rem;">
            <span style="color:var(--text-muted);">${t('stayDuration')}:</span>
            <strong class="num" style="margin-left:6px;">${fmtShortDate(state.checkIn)} – ${fmtShortDate(state.checkOut)} (${flexLabel})</strong>
          </div>

          <div>
            <div class="cost-row"><span>${t('baseRent')}</span><strong class="num">${fmtMoneyFromPln(apt.rent_pln, false)}</strong></div>
            <div class="cost-row"><span>${t('bills')}</span><strong class="num">${fmtMoneyFromPln(apt.bills_pln, false)}</strong></div>
            <div class="cost-row"><span>${t('deposit')}</span><strong class="num">${fmtMoneyFromPln(apt.deposit_pln, state.perPerson)}</strong></div>
            <div class="cost-row"><span>${t('commission')}</span><strong class="num">${feeDisplayText}</strong></div>
            <div class="cost-row"><span>${t('estTotalStay')} (${days} ${t('days')})</span><strong class="num" style="color:var(--emerald);">${fmtMoneyFromPln(stayPln)}</strong></div>
          </div>

          <a href="${apt.url}" target="_blank" rel="noopener noreferrer" class="sp-cta" style="width:100%;margin-left:0;text-decoration:none;justify-content:center;">
            ${t('openListing')} (${apt.platform_key}) ↗
          </a>
          <button type="button" class="pill-btn ${isComp ? 'active' : ''}" data-comp-apt="${apt.id}" style="width:100%;justify-content:center;padding:11px;">
            ${t('compare')}
          </button>
        </aside>
      </div>
    `;

    setTimeout(() => {
      if (listingMiniMap) { listingMiniMap.remove(); listingMiniMap = null; listingMiniLayers = null; }
      const el = $('listingMiniMap');
      if (el && typeof L !== 'undefined') {
        listingMiniMap = L.map(el, { zoomControl: true, scrollWheelZoom: false }).setView([apt.lat, apt.lng], 15);
        listingMiniLayers = applyEsriThemeTiles(listingMiniMap, getEffectiveMapTheme() === 'dark');
        const pinIcon = L.divIcon({
          className: '',
          html: `<div class="price-pin active">${fmtMoneyFromPln(effPln)}</div>`,
          iconSize: [74, 28], iconAnchor: [37, 14]
        });
        L.marker([apt.lat, apt.lng], { icon: pinIcon }).addTo(listingMiniMap);
      }
    }, 30);

    // Async full description fetch (for truncated texts) + auto-translation (cached + race-safe)
    const rawDesc = String(apt.description || '').trim();
    const targetLang = state.lang;
    const reqAptId = apt.id;
    const needsFullDetail = Boolean(apt.url) && (rawDesc.length < 220 || /(\.{3}|…)\s*$/.test(rawDesc));
    const transBody = $('listingDescTranslatedBody');
    if (transBody) {
      const detailKey = `detail:${targetLang}:${apt.url || reqAptId}`;
      if (needsFullDetail && translationCache.has(detailKey)) {
        try {
          const cached = JSON.parse(translationCache.get(detailKey));
          if (cached.translated) {
            transBody.classList.remove('desc-body-loading');
            transBody.textContent = cached.translated;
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
        const qs = new URLSearchParams({
          url: apt.url,
          target: targetLang,
          title: title
        });
        fetch(`${getApiBase()}/api/listing_detail?${qs.toString()}`)
          .then((r) => { if (!r.ok) throw new Error('detail_http'); return r.json(); })
          .then((data) => {
            if (state.activeListingId !== reqAptId || state.lang !== targetLang) return;
            const fullOrig = (data && typeof data.description === 'string' && data.description.trim())
              ? data.description.trim()
              : (data && typeof data.original === 'string' && data.original.trim() ? data.original.trim() : rawDesc);
            const fullTrans = (data && typeof data.translated === 'string' && data.translated.trim())
              ? data.translated.trim()
              : (data && typeof data.translated_description === 'string' && data.translated_description.trim() ? data.translated_description.trim() : '');
            const transTitle = (data && typeof data.translated_title === 'string' && data.translated_title.trim())
              ? data.translated_title.trim() : '';
            if (fullOrig && $('listingDescOriginalBody')) {
              $('listingDescOriginalBody').textContent = fullOrig;
              apt.description = fullOrig;
            }
            if (transTitle && $('listingTitleHeading')) {
              $('listingTitleHeading').textContent = transTitle;
            }
            if (fullTrans && $('listingDescTranslatedBody')) {
              const node = $('listingDescTranslatedBody');
              node.classList.remove('desc-body-loading');
              node.textContent = fullTrans;
              translationCache.set(detailKey, JSON.stringify({ original: fullOrig, translated: fullTrans, title: transTitle }));
              saveTranslationCache();
              return;
            }
            throw new Error('detail_no_translation');
          })
          .catch(() => {
            if (state.activeListingId !== reqAptId || state.lang !== targetLang) return;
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
                if (state.activeListingId !== reqAptId || state.lang !== targetLang) return;
                const node = $('listingDescTranslatedBody');
                if (!node) return;
                node.classList.remove('desc-body-loading');
                node.textContent = translated;
              })
              .catch(() => {
                if (state.activeListingId !== reqAptId || state.lang !== targetLang) return;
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
        const cacheKey = `${targetLang}:${rawDesc.length}:${hashTextShort(rawDesc)}`;
        if (translationCache.has(cacheKey)) {
          transBody.classList.remove('desc-body-loading');
          transBody.textContent = translationCache.get(cacheKey);
        } else {
          fetchListingTranslation(rawDesc, targetLang)
            .then((translated) => {
              if (state.activeListingId !== reqAptId || state.lang !== targetLang) return;
              const node = $('listingDescTranslatedBody');
              if (!node) return;
              node.classList.remove('desc-body-loading');
              node.textContent = translated;
            })
            .catch(() => {
              if (state.activeListingId !== reqAptId || state.lang !== targetLang) return;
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
      <div class="lightbox-stage">
        <img src="${gal[state.lightboxIdx]}" alt="${title}">
        <button type="button" class="car-arrow car-prev" style="opacity:1;width:40px;height:40px;left:16px;" id="lbPrevBtn" aria-label="${t('previousPhoto')}">‹</button>
        <button type="button" class="car-arrow car-next" style="opacity:1;width:40px;height:40px;right:16px;" id="lbNextBtn" aria-label="${t('nextPhoto')}">›</button>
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

    if (pushHash) { try { location.hash = '#/explore'; } catch {} }

    if (triggerScan && fromLanding && !state.reducedMotion) {
      landingView.classList.add('view-leaving');
      await new Promise((r) => setTimeout(r, 220));
      if (myToken !== transitionToken) return;
      runSearchScanner({ fromLanding: true });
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

  function backToLanding(pushHash = true) {
    ++transitionToken;
    setOpenPopover(null);
    closeFloatingMenus();
    stopGlobeAnimation();
    const overlay = $('scannerOverlay');
    if (overlay) overlay.classList.add('hidden', 'leaving');
    const landingView = $('landingView');
    const appView = $('appView');
    appView.classList.add('hidden');
    appView.classList.remove('view-entering');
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
    $('heroSearchBtn').onclick = () => enterExplorer(true, true);
    $('backToResultsBtn').onclick = () => enterExplorer(true, false);
    $('liveScrapeBtn').onclick = () => runSearchScanner();

    $('cspCityBtn').onclick = () => { backToLanding(); setOpenPopover('city'); $('citySearchInput').focus(); };
    $('cspDatesBtn').onclick = () => { backToLanding(); setOpenPopover('date'); };
    $('cspGuestsBtn').onclick = () => { backToLanding(); setOpenPopover('guests'); };
    $('cspBudgetBtn').onclick = () => { backToLanding(); setOpenPopover('budget'); };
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
      if (state.openPopover && !$('searchPillShell').contains(e.target)) setOpenPopover(null);
      const filtersPop = $('filtersDrawer');
      if (filtersPop && !filtersPop.classList.contains('hidden') && !filtersPop.contains(e.target) && !e.target.closest('#openFiltersBtn')) {
        filtersPop.classList.add('hidden');
      }

      const cityBtn = e.target.closest('[data-city-id], [data-pick-city]');
      if (cityBtn) {
        const nextCityId = cityBtn.getAttribute('data-city-id') || cityBtn.getAttribute('data-pick-city');
        if (nextCityId !== state.cityId) {
          state.partnerLinks = [];
          state.filterPlatforms.clear();
        }
        state.cityId = nextCityId;
        state.cityQuery = '';
        updateSearchSummaries(); renderCityPopover();
        if (cityBtn.hasAttribute('data-pick-city')) enterExplorer();
        else setOpenPopover('date');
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
      if (ptBtn) { state.propertyType = ptBtn.getAttribute('data-prop-type'); renderGuestsPopover(); updateSearchSummaries(); return; }

      const bPresetBtn = e.target.closest('[data-budget-preset]');
      if (bPresetBtn) {
        state.maxEur = Number(bPresetBtn.getAttribute('data-budget-preset'));
        syncBudgetInputs();
        renderBudgetPopover();
        updateSearchSummaries();
        return;
      }

      const rmBtn = e.target.closest('[data-rooms-min]');
      if (rmBtn) {
        state.minRooms = Number(rmBtn.getAttribute('data-rooms-min'));
        renderBudgetPopover();
        renderGuestsPopover();
        if (!$('appView').classList.contains('hidden')) renderExplorer();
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
      if (openBtn) { openListingPage(Number(openBtn.getAttribute('data-open-apt'))); return; }

      const lbBtn = e.target.closest('[data-open-lightbox]');
      if (lbBtn) { openLightbox(Number(lbBtn.getAttribute('data-open-lightbox'))); return; }

      const thumbBtn = e.target.closest('[data-lb-thumb]');
      if (thumbBtn) { state.lightboxIdx = Number(thumbBtn.getAttribute('data-lb-thumb')); renderLightbox(); }
    });

    $('cardsGrid').addEventListener('mouseover', (e) => {
      const card = e.target.closest('[data-apt-id]');
      if (card) { const pin = $('pin-' + card.getAttribute('data-apt-id')); if (pin) pin.classList.add('active'); }
    });
    $('cardsGrid').addEventListener('mouseout', (e) => {
      const card = e.target.closest('[data-apt-id]');
      if (card) { const pin = $('pin-' + card.getAttribute('data-apt-id')); if (pin) pin.classList.remove('active'); }
    });

    $('calPrevMonth').onclick = () => { state.calMonth = new Date(state.calMonth.getFullYear(), state.calMonth.getMonth() - 1, 1); renderDatePopover(); };
    $('calNextMonth').onclick = () => { state.calMonth = new Date(state.calMonth.getFullYear(), state.calMonth.getMonth() + 1, 1); renderDatePopover(); };
    $('peopleMinusBtn').onclick = () => { state.people = Math.max(1, state.people - 1); applyTranslations(); };
    $('peoplePlusBtn').onclick = () => { state.people = Math.min(8, state.people + 1); applyTranslations(); };
    $('splitToggleCheck').onchange = (e) => { state.perPerson = e.target.checked; persistPrefs(); applyTranslations(); };

    if ($('gNoCommBtn')) $('gNoCommBtn').onclick = () => { state.filterNoComm = !state.filterNoComm; syncFilterButtons(); if (!$('appView').classList.contains('hidden')) renderExplorer(); };
    if ($('gDwBtn')) $('gDwBtn').onclick = () => { state.filterDishwasher = !state.filterDishwasher; syncFilterButtons(); if (!$('appView').classList.contains('hidden')) renderExplorer(); };
    if ($('gWashBtn')) $('gWashBtn').onclick = () => { state.filterWasher = !state.filterWasher; syncFilterButtons(); if (!$('appView').classList.contains('hidden')) renderExplorer(); };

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
      const willOpen = pop.classList.contains('hidden');
      if (willOpen) {
        positionFiltersPopover();
        pop.classList.remove('hidden');
      } else {
        pop.classList.add('hidden');
      }
    };
    $('closeFiltersBtn').onclick = () => $('filtersDrawer').classList.add('hidden');
    window.addEventListener('resize', () => {
      if ($('filtersDrawer') && !$('filtersDrawer').classList.contains('hidden')) positionFiltersPopover();
    });
    $('f4rBtn').onclick = () => { state.filterSalon4r = !state.filterSalon4r; renderExplorer(); };
    $('fNoCommBtn').onclick = () => { state.filterNoComm = !state.filterNoComm; renderExplorer(); };
    $('fNearMetroBtn').onclick = () => { state.filterNearMetro = !state.filterNearMetro; renderExplorer(); };
    $('fDwBtn').onclick = () => { state.filterDishwasher = !state.filterDishwasher; renderExplorer(); };
    $('fWashBtn').onclick = () => { state.filterWasher = !state.filterWasher; renderExplorer(); };
    $('drawerResetFiltersBtn').onclick = resetFilters;

    ['landMinPrice', 'barMinPrice', 'drawerMinPrice'].forEach((id) => {
      $(id).oninput = (e) => {
        const val = Number(e.target.value);
        state.minEur = val > 0 ? currToEur(val) : 0;
        updateSearchSummaries();
        if (!$('appView').classList.contains('hidden')) renderExplorer();
      };
    });
    ['landMaxPrice', 'barMaxPrice', 'drawerMaxPrice'].forEach((id) => {
      $(id).oninput = (e) => {
        const raw = e.target.value.trim();
        state.maxEur = raw === '' ? 9999 : Math.max(0, currToEur(Number(raw)));
        renderBudgetPopover();
        updateSearchSummaries();
        if (!$('appView').classList.contains('hidden')) renderExplorer();
      };
    });
    $('minAreaInput').oninput = (e) => { state.minArea = Math.max(0, Number(e.target.value) || 0); renderExplorer(); };
    $('maxAreaInput').oninput = (e) => { state.maxArea = Math.max(0, Number(e.target.value) || 0); renderExplorer(); };

    $('favFilterBtn').onclick = () => { state.filterFavsOnly = !state.filterFavsOnly; renderExplorer(); };
    $('sortFilterSelect').onchange = (e) => { state.sortBy = e.target.value; renderExplorer(); };
    $('vSplitBtn').onclick = () => { state.viewMode = 'split'; renderExplorer(); };
    $('vGridBtn').onclick = () => { state.viewMode = 'grid'; renderExplorer(); };
    $('vMapBtn').onclick = () => { state.viewMode = 'map'; renderExplorer(); };
    $('metroToggleBtn').onclick = () => { state.metroOverlay = !state.metroOverlay; renderExplorer(); };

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

    window.addEventListener('hashchange', () => {
      const h = location.hash || '#/';
      const m = h.match(/^#\/listing\/(\d+)$/);
      if (m) openListingPage(Number(m[1]), false);
      else if (h === '#/explore') enterExplorer(false, false);
      else backToLanding(false);
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        $('lightboxModal').classList.add('hidden');
        $('compareModal').classList.add('hidden');
        $('filtersDrawer').classList.add('hidden');
        $('settingsDrawer').classList.add('hidden');
        setOpenPopover(null);
        closeFloatingMenus();
      }
      if (!$('lightboxModal').classList.contains('hidden')) {
        if (e.key === 'ArrowLeft') stepLightbox(-1);
        if (e.key === 'ArrowRight') stepLightbox(1);
      }
    });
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

  populateSettingsLangSelect();
  initLandingExtras();
  bindEvents();
  applyTheme();
  applyTranslations();
})();
