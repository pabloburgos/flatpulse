/* FlatEU — Custom Vector Map Style (MapLibre GL JS + OpenFreeMap worldwide tiles)
 * Zero API keys, zero usage limits, Dark & Light pMusic palettes + Eduvo Indigo accents.
 */
(() => {
  'use strict';

  const TRANSIT_BEFORE_LAYER_ID = 'label-neighborhood';
  const SUPPORTED_LANGS = new Set(['es', 'en', 'fr', 'de', 'it', 'pl', 'pt', 'nl']);

  const PALETTES = {
    dark: {
      bg: '#0A0A0E',
      residential: '#0E0E14',
      park: '#0F1815',
      wood: '#0D1513',
      campus: '#14152B',
      water: '#060813',
      waterway: '#0A0E22',
      aeroway: '#14141D',
      runway: '#1F2030',
      building: '#14141C',
      buildingOutline: '#1C1C28',
      building3d: '#191A28',
      path: '#181822',
      minor: '#1C1C27',
      minorCasing: '#0D0D13',
      major: '#252636',
      majorCasing: '#0D0D14',
      primary: '#2F3147',
      primaryCasing: '#0B0B12',
      motorway: '#3D4066',
      motorwayCasing: '#121324',
      railNative: '#202133',
      borderCountry: '#34364E',
      borderRegion: '#232436',
      halo: '#0A0A0E',
      waterHalo: '#060813',
      waterLabel: '#6168A8',
      parkLabel: '#6F9888',
      uniLabel: '#9A9DFF',
      airportLabel: '#8F92FF',
      streetMinor: '#7E7F94',
      streetMajor: '#A2A3B6',
      neighborhood: '#B8B8C4',
      town: '#D2D2DC',
      city: '#F5F5F7',
      country: '#8E8E9B'
    },
    light: {
      bg: '#F3F4F9',
      residential: '#ECEEF6',
      park: '#E1EFE8',
      wood: '#D9EAE1',
      campus: '#E6E7FC',
      water: '#CFE0FA',
      waterway: '#C3D7F7',
      aeroway: '#E4E6F1',
      runway: '#D4D8E8',
      building: '#E4E6F1',
      buildingOutline: '#D6D9E7',
      building3d: '#DCDFF0',
      path: '#DCDFEB',
      minor: '#FFFFFF',
      minorCasing: '#E2E4F0',
      major: '#FFFFFF',
      majorCasing: '#D4D8E9',
      primary: '#FFFFFF',
      primaryCasing: '#C5CAE3',
      motorway: '#E0E2FC',
      motorwayCasing: '#B3B8E8',
      railNative: '#CFD3E4',
      borderCountry: '#B3B7D0',
      borderRegion: '#D2D5E6',
      halo: '#F3F4F9',
      waterHalo: '#CFE0FA',
      waterLabel: '#5B69AE',
      parkLabel: '#45735B',
      uniLabel: '#4F52E0',
      airportLabel: '#5E62F0',
      streetMinor: '#6C6F84',
      streetMajor: '#4A4D60',
      neighborhood: '#56596E',
      town: '#2C2E3C',
      city: '#111116',
      country: '#6F7288'
    }
  };

  function placeNameExpr(lang) {
    const code = String(lang || '').trim().toLowerCase().slice(0, 2);
    if (SUPPORTED_LANGS.has(code)) {
      return ['coalesce', ['get', `name:${code}`], ['get', 'name:latin'], ['get', 'name'], ['get', 'name_en']];
    }
    return ['coalesce', ['get', 'name:latin'], ['get', 'name'], ['get', 'name_en']];
  }

  function streetNameExpr() {
    return ['coalesce', ['get', 'name'], ['get', 'name:latin'], ['get', 'name_en']];
  }

  function createStyle(theme, lang) {
    const mode = theme === 'light' ? 'light' : 'dark';
    const p = PALETTES[mode];
    const pName = placeNameExpr(lang);
    const sName = streetNameExpr();

    const polyFilter = ['match', ['geometry-type'], ['MultiPolygon', 'Polygon'], true, false];
    const lineFilter = ['match', ['geometry-type'], ['LineString', 'MultiLineString'], true, false];
    const pointFilter = ['match', ['geometry-type'], ['MultiPoint', 'Point'], true, false];

    const layers = [
      {
        id: 'background',
        type: 'background',
        paint: {
          'background-color': p.bg
        }
      },
      {
        id: 'landuse-residential',
        type: 'fill',
        source: 'openmaptiles',
        'source-layer': 'landuse',
        filter: ['all', polyFilter, ['==', ['get', 'class'], 'residential']],
        paint: {
          'fill-color': p.residential,
          'fill-opacity': ['interpolate', ['linear'], ['zoom'], 6, 0.35, 11, 0.85]
        }
      },
      {
        id: 'landuse-campus',
        type: 'fill',
        source: 'openmaptiles',
        'source-layer': 'landuse',
        filter: ['all', polyFilter, ['match', ['get', 'class'], ['university', 'college', 'school'], true, false]],
        paint: {
          'fill-color': p.campus,
          'fill-opacity': ['interpolate', ['linear'], ['zoom'], 10, 0.45, 13, 0.9]
        }
      },
      {
        id: 'park',
        type: 'fill',
        source: 'openmaptiles',
        'source-layer': 'park',
        filter: polyFilter,
        paint: {
          'fill-color': p.park,
          'fill-opacity': ['interpolate', ['linear'], ['zoom'], 5, 0.4, 12, 0.92]
        }
      },
      {
        id: 'landcover-wood',
        type: 'fill',
        source: 'openmaptiles',
        'source-layer': 'landcover',
        minzoom: 9,
        filter: ['all', polyFilter, ['match', ['get', 'class'], ['wood', 'grass', 'wetland'], true, false]],
        paint: {
          'fill-color': p.wood,
          'fill-opacity': ['interpolate', ['linear'], ['zoom'], 9, 0.25, 13, 0.72]
        }
      },
      {
        id: 'water',
        type: 'fill',
        source: 'openmaptiles',
        'source-layer': 'water',
        filter: ['all', polyFilter, ['!=', ['get', 'brunnel'], 'tunnel']],
        paint: {
          'fill-color': p.water
        }
      },
      {
        id: 'waterway',
        type: 'line',
        source: 'openmaptiles',
        'source-layer': 'waterway',
        filter: lineFilter,
        layout: {
          'line-cap': 'round',
          'line-join': 'round'
        },
        paint: {
          'line-color': p.waterway,
          'line-width': ['interpolate', ['linear'], ['zoom'], 6, 0.4, 12, 1.8, 16, 4.5]
        }
      },
      {
        id: 'aeroway-area',
        type: 'fill',
        source: 'openmaptiles',
        'source-layer': 'aeroway',
        minzoom: 10,
        filter: polyFilter,
        paint: {
          'fill-color': p.aeroway,
          'fill-opacity': 0.85
        }
      },
      {
        id: 'aeroway-runway',
        type: 'line',
        source: 'openmaptiles',
        'source-layer': 'aeroway',
        minzoom: 11,
        filter: ['all', lineFilter, ['match', ['get', 'class'], ['runway', 'taxiway'], true, false]],
        layout: {
          'line-cap': 'butt',
          'line-join': 'round'
        },
        paint: {
          'line-color': p.runway,
          'line-width': [
            'interpolate',
            ['linear'],
            ['zoom'],
            11, ['match', ['get', 'class'], 'runway', 2.5, 1],
            14, ['match', ['get', 'class'], 'runway', 10, 3.5],
            17, ['match', ['get', 'class'], 'runway', 22, 8]
          ]
        }
      },
      {
        id: 'building-footprint',
        type: 'fill',
        source: 'openmaptiles',
        'source-layer': 'building',
        minzoom: 12.5,
        paint: {
          'fill-color': p.building,
          'fill-outline-color': p.buildingOutline,
          'fill-opacity': ['interpolate', ['linear'], ['zoom'], 12.5, 0, 13.5, 0.92]
        }
      },
      {
        id: 'building-3d',
        type: 'fill-extrusion',
        source: 'openmaptiles',
        'source-layer': 'building',
        minzoom: 14,
        filter: ['!=', ['get', 'hide_3d'], true],
        paint: {
          'fill-extrusion-color': p.building3d,
          'fill-extrusion-height': ['interpolate', ['linear'], ['zoom'], 14, 0, 14.8, ['coalesce', ['get', 'render_height'], 10]],
          'fill-extrusion-base': ['coalesce', ['get', 'render_min_height'], 0],
          'fill-extrusion-opacity': ['interpolate', ['linear'], ['zoom'], 14, 0, 14.8, 0.82],
          'fill-extrusion-vertical-gradient': true
        }
      },
      {
        id: 'road-tunnel-motorway',
        type: 'line',
        source: 'openmaptiles',
        'source-layer': 'transportation',
        minzoom: 8,
        filter: ['all', lineFilter, ['==', ['get', 'brunnel'], 'tunnel'], ['==', ['get', 'class'], 'motorway']],
        layout: {
          'line-cap': 'round',
          'line-join': 'round'
        },
        paint: {
          'line-color': p.motorway,
          'line-opacity': 0.55,
          'line-width': ['interpolate', ['exponential', 1.4], ['zoom'], 8, 1.4, 12, 3.2, 16, 9]
        }
      },
      {
        id: 'road-path',
        type: 'line',
        source: 'openmaptiles',
        'source-layer': 'transportation',
        minzoom: 14,
        filter: ['all', lineFilter, ['==', ['get', 'class'], 'path']],
        layout: {
          'line-cap': 'round',
          'line-join': 'round'
        },
        paint: {
          'line-color': p.path,
          'line-dasharray': [2, 2],
          'line-width': ['interpolate', ['linear'], ['zoom'], 14, 0.7, 17, 1.6]
        }
      },
      {
        id: 'road-minor-casing',
        type: 'line',
        source: 'openmaptiles',
        'source-layer': 'transportation',
        minzoom: 12.2,
        filter: ['all', lineFilter, ['match', ['get', 'class'], ['minor', 'service', 'track'], true, false]],
        layout: {
          'line-cap': 'round',
          'line-join': 'round'
        },
        paint: {
          'line-color': p.minorCasing,
          'line-width': ['interpolate', ['exponential', 1.45], ['zoom'], 12.2, 1.1, 14, 2.8, 16, 6.2, 18, 12],
          'line-opacity': ['interpolate', ['linear'], ['zoom'], 12.2, 0.25, 13.5, 0.9]
        }
      },
      {
        id: 'road-minor',
        type: 'line',
        source: 'openmaptiles',
        'source-layer': 'transportation',
        minzoom: 12.2,
        filter: ['all', lineFilter, ['match', ['get', 'class'], ['minor', 'service', 'track'], true, false]],
        layout: {
          'line-cap': 'round',
          'line-join': 'round'
        },
        paint: {
          'line-color': p.minor,
          'line-width': ['interpolate', ['exponential', 1.45], ['zoom'], 12.2, 0.6, 14, 1.9, 16, 4.8, 18, 10],
          'line-opacity': ['interpolate', ['linear'], ['zoom'], 12.2, 0.35, 13.5, 1]
        }
      },
      {
        id: 'road-secondary-casing',
        type: 'line',
        source: 'openmaptiles',
        'source-layer': 'transportation',
        minzoom: 10.5,
        filter: ['all', lineFilter, ['match', ['get', 'class'], ['secondary', 'tertiary'], true, false]],
        layout: {
          'line-cap': 'round',
          'line-join': 'round'
        },
        paint: {
          'line-color': p.majorCasing,
          'line-width': ['interpolate', ['exponential', 1.42], ['zoom'], 10.5, 1.2, 13, 3.6, 16, 9, 18, 16]
        }
      },
      {
        id: 'road-secondary',
        type: 'line',
        source: 'openmaptiles',
        'source-layer': 'transportation',
        minzoom: 10.5,
        filter: ['all', lineFilter, ['match', ['get', 'class'], ['secondary', 'tertiary'], true, false]],
        layout: {
          'line-cap': 'round',
          'line-join': 'round'
        },
        paint: {
          'line-color': p.major,
          'line-width': ['interpolate', ['exponential', 1.42], ['zoom'], 10.5, 0.7, 13, 2.4, 16, 7.2, 18, 13.5]
        }
      },
      {
        id: 'road-primary-casing',
        type: 'line',
        source: 'openmaptiles',
        'source-layer': 'transportation',
        minzoom: 8.5,
        filter: ['all', lineFilter, ['match', ['get', 'class'], ['primary', 'trunk'], true, false]],
        layout: {
          'line-cap': 'round',
          'line-join': 'round'
        },
        paint: {
          'line-color': p.primaryCasing,
          'line-width': ['interpolate', ['exponential', 1.4], ['zoom'], 8.5, 1.2, 12, 4, 16, 10.5, 18, 18]
        }
      },
      {
        id: 'road-primary',
        type: 'line',
        source: 'openmaptiles',
        'source-layer': 'transportation',
        minzoom: 8.5,
        filter: ['all', lineFilter, ['match', ['get', 'class'], ['primary', 'trunk'], true, false]],
        layout: {
          'line-cap': 'round',
          'line-join': 'round'
        },
        paint: {
          'line-color': p.primary,
          'line-width': ['interpolate', ['exponential', 1.4], ['zoom'], 8.5, 0.75, 12, 2.7, 16, 8.6, 18, 15.5]
        }
      },
      {
        id: 'road-motorway-casing',
        type: 'line',
        source: 'openmaptiles',
        'source-layer': 'transportation',
        minzoom: 5.5,
        filter: ['all', lineFilter, ['==', ['get', 'class'], 'motorway'], ['!=', ['get', 'brunnel'], 'tunnel']],
        layout: {
          'line-cap': 'round',
          'line-join': 'round'
        },
        paint: {
          'line-color': p.motorwayCasing,
          'line-width': ['interpolate', ['exponential', 1.4], ['zoom'], 5.5, 0.9, 10, 2.8, 13, 5.2, 16, 12.5, 18, 20]
        }
      },
      {
        id: 'road-motorway',
        type: 'line',
        source: 'openmaptiles',
        'source-layer': 'transportation',
        minzoom: 5.5,
        filter: ['all', lineFilter, ['==', ['get', 'class'], 'motorway'], ['!=', ['get', 'brunnel'], 'tunnel']],
        layout: {
          'line-cap': 'round',
          'line-join': 'round'
        },
        paint: {
          'line-color': p.motorway,
          'line-width': ['interpolate', ['exponential', 1.4], ['zoom'], 5.5, 0.5, 10, 1.8, 13, 3.8, 16, 10.2, 18, 17]
        }
      },
      {
        id: 'rail-native',
        type: 'line',
        source: 'openmaptiles',
        'source-layer': 'transportation',
        minzoom: 13,
        filter: ['all', lineFilter, ['==', ['get', 'class'], 'rail']],
        layout: {
          'line-cap': 'round',
          'line-join': 'round'
        },
        paint: {
          'line-color': p.railNative,
          'line-opacity': 0.45,
          'line-dasharray': [4, 4],
          'line-width': ['interpolate', ['linear'], ['zoom'], 13, 0.9, 16, 1.8]
        }
      },
      {
        id: 'boundary-region',
        type: 'line',
        source: 'openmaptiles',
        'source-layer': 'boundary',
        minzoom: 7,
        filter: [
          'all',
          ['==', ['typeof', ['get', 'admin_level']], 'number'],
          ['>=', ['get', 'admin_level'], 3],
          ['<=', ['get', 'admin_level'], 6],
          ['!=', ['get', 'maritime'], 1],
          ['!=', ['get', 'disputed'], 1],
          ['!', ['has', 'claimed_by']]
        ],
        paint: {
          'line-color': p.borderRegion,
          'line-width': ['interpolate', ['linear'], ['zoom'], 7, 0.6, 12, 1.1],
          'line-dasharray': [3, 2],
          'line-opacity': 0.75
        }
      },
      {
        id: 'boundary-country',
        type: 'line',
        source: 'openmaptiles',
        'source-layer': 'boundary',
        filter: [
          'all',
          ['==', ['get', 'admin_level'], 2],
          ['!=', ['get', 'maritime'], 1],
          ['!=', ['get', 'disputed'], 1],
          ['!', ['has', 'claimed_by']]
        ],
        layout: {
          'line-cap': 'round',
          'line-join': 'round'
        },
        paint: {
          'line-color': p.borderCountry,
          'line-width': ['interpolate', ['linear'], ['zoom'], 2, 0.7, 8, 1.4, 12, 1.8],
          'line-opacity': 0.88
        }
      },
      {
        id: 'waterway-label',
        type: 'symbol',
        source: 'openmaptiles',
        'source-layer': 'waterway',
        minzoom: 11,
        filter: ['all', lineFilter, ['has', 'name']],
        layout: {
          'symbol-placement': 'line',
          'symbol-spacing': 360,
          'text-field': sName,
          'text-font': ['Noto Sans Italic'],
          'text-size': ['interpolate', ['linear'], ['zoom'], 11, 9.5, 15, 11.5],
          'text-letter-spacing': 0.06
        },
        paint: {
          'text-color': p.waterLabel,
          'text-halo-color': p.waterHalo,
          'text-halo-width': 1.2
        }
      },
      {
        id: 'water-label',
        type: 'symbol',
        source: 'openmaptiles',
        'source-layer': 'water_name',
        minzoom: 4,
        filter: ['has', 'name'],
        layout: {
          'text-field': pName,
          'text-font': ['Noto Sans Italic'],
          'text-size': ['interpolate', ['linear'], ['zoom'], 4, 10, 10, 12, 14, 13.5],
          'text-letter-spacing': 0.08,
          'text-max-width': 8
        },
        paint: {
          'text-color': p.waterLabel,
          'text-halo-color': p.waterHalo,
          'text-halo-width': 1.4
        }
      },
      {
        id: 'road-label-minor',
        type: 'symbol',
        source: 'openmaptiles',
        'source-layer': 'transportation_name',
        minzoom: 14.2,
        filter: ['all', lineFilter, ['match', ['get', 'class'], ['minor', 'service', 'track'], true, false], ['has', 'name']],
        layout: {
          'symbol-placement': 'line',
          'symbol-spacing': 260,
          'text-field': sName,
          'text-font': ['Noto Sans Regular'],
          'text-size': ['interpolate', ['linear'], ['zoom'], 14.2, 9.5, 17, 11.5],
          'text-max-angle': 30
        },
        paint: {
          'text-color': p.streetMinor,
          'text-halo-color': p.halo,
          'text-halo-width': 1.35
        }
      },
      {
        id: 'road-label-major',
        type: 'symbol',
        source: 'openmaptiles',
        'source-layer': 'transportation_name',
        minzoom: 11.8,
        filter: ['all', lineFilter, ['match', ['get', 'class'], ['primary', 'secondary', 'tertiary', 'trunk'], true, false], ['has', 'name']],
        layout: {
          'symbol-placement': 'line',
          'symbol-spacing': 320,
          'text-field': sName,
          'text-font': ['Noto Sans Regular'],
          'text-size': ['interpolate', ['linear'], ['zoom'], 11.8, 10, 15, 12],
          'text-max-angle': 30
        },
        paint: {
          'text-color': p.streetMajor,
          'text-halo-color': p.halo,
          'text-halo-width': 1.5
        }
      },
      {
        id: 'park-label',
        type: 'symbol',
        source: 'openmaptiles',
        'source-layer': 'park',
        minzoom: 12.5,
        filter: ['has', 'name'],
        layout: {
          'text-field': sName,
          'text-font': ['Noto Sans Regular'],
          'text-size': ['interpolate', ['linear'], ['zoom'], 12.5, 9.5, 16, 11.5],
          'text-max-width': 9
        },
        paint: {
          'text-color': p.parkLabel,
          'text-halo-color': p.halo,
          'text-halo-width': 1.3
        }
      },
      /* ---- Place, University & Airport Labels (transit layers insert right before label-neighborhood) ---- */
      {
        id: 'label-neighborhood',
        type: 'symbol',
        source: 'openmaptiles',
        'source-layer': 'place',
        minzoom: 11.2,
        filter: ['match', ['get', 'class'], ['city', 'continent', 'country', 'state', 'town', 'village'], false, true],
        layout: {
          'text-field': pName,
          'text-font': ['Noto Sans Regular'],
          'text-size': ['interpolate', ['linear'], ['zoom'], 11.2, 10, 14, 12],
          'text-letter-spacing': 0.04,
          'text-transform': 'uppercase',
          'text-max-width': 8
        },
        paint: {
          'text-color': p.neighborhood,
          'text-halo-color': p.halo,
          'text-halo-width': 1.6
        }
      },
      {
        id: 'poi-university',
        type: 'symbol',
        source: 'openmaptiles',
        'source-layer': 'poi',
        minzoom: 13.4,
        filter: ['all', pointFilter, ['==', ['get', 'subclass'], 'university'], ['has', 'name']],
        layout: {
          'text-field': sName,
          'text-font': ['Noto Sans Bold'],
          'text-size': ['interpolate', ['linear'], ['zoom'], 12.8, 10, 16, 12],
          'text-max-width': 10,
          'text-optional': true
        },
        paint: {
          'text-color': p.uniLabel,
          'text-halo-color': p.halo,
          'text-halo-width': 1.7
        }
      },
      {
        id: 'label-airport',
        type: 'symbol',
        source: 'openmaptiles',
        'source-layer': 'aerodrome_label',
        minzoom: 10.5,
        filter: ['has', 'iata'],
        layout: {
          'text-field': ['concat', '✈ ', ['get', 'iata']],
          'text-font': ['Noto Sans Bold'],
          'text-size': ['interpolate', ['linear'], ['zoom'], 10.5, 10, 14, 12],
          'text-letter-spacing': 0.04,
          'text-optional': true
        },
        paint: {
          'text-color': p.airportLabel,
          'text-halo-color': p.halo,
          'text-halo-width': 1.6
        }
      },
      {
        id: 'label-village',
        type: 'symbol',
        source: 'openmaptiles',
        'source-layer': 'place',
        minzoom: 10,
        filter: ['==', ['get', 'class'], 'village'],
        layout: {
          'text-field': pName,
          'text-font': ['Noto Sans Regular'],
          'text-size': ['interpolate', ['linear'], ['zoom'], 10, 10, 14, 12],
          'text-max-width': 8
        },
        paint: {
          'text-color': p.neighborhood,
          'text-halo-color': p.halo,
          'text-halo-width': 1.5
        }
      },
      {
        id: 'label-town',
        type: 'symbol',
        source: 'openmaptiles',
        'source-layer': 'place',
        minzoom: 6.5,
        filter: ['==', ['get', 'class'], 'town'],
        layout: {
          'text-field': pName,
          'text-font': ['Noto Sans Regular'],
          'text-size': ['interpolate', ['linear'], ['zoom'], 6.5, 10, 12, 13],
          'text-max-width': 8
        },
        paint: {
          'text-color': p.town,
          'text-halo-color': p.halo,
          'text-halo-width': 1.6
        }
      },
      {
        id: 'label-city',
        type: 'symbol',
        source: 'openmaptiles',
        'source-layer': 'place',
        minzoom: 3.5,
        filter: ['all', ['==', ['get', 'class'], 'city'], ['!=', ['get', 'capital'], 2]],
        layout: {
          'text-field': pName,
          'text-font': ['Noto Sans Bold'],
          'text-size': ['interpolate', ['linear'], ['zoom'], 3.5, 11, 8, 13.5, 13, 17],
          'text-max-width': 8
        },
        paint: {
          'text-color': p.city,
          'text-halo-color': p.halo,
          'text-halo-width': 1.9
        }
      },
      {
        id: 'label-city-capital',
        type: 'symbol',
        source: 'openmaptiles',
        'source-layer': 'place',
        minzoom: 3,
        filter: ['all', ['==', ['get', 'class'], 'city'], ['==', ['get', 'capital'], 2]],
        layout: {
          'text-field': pName,
          'text-font': ['Noto Sans Bold'],
          'text-size': ['interpolate', ['linear'], ['zoom'], 3, 12, 8, 15, 13, 19],
          'text-max-width': 8
        },
        paint: {
          'text-color': p.city,
          'text-halo-color': p.halo,
          'text-halo-width': 2.0
        }
      },
      {
        id: 'label-country',
        type: 'symbol',
        source: 'openmaptiles',
        'source-layer': 'place',
        minzoom: 2,
        maxzoom: 7.5,
        filter: ['==', ['get', 'class'], 'country'],
        layout: {
          'text-field': pName,
          'text-font': ['Noto Sans Bold'],
          'text-transform': 'uppercase',
          'text-letter-spacing': 0.12,
          'text-size': ['interpolate', ['linear'], ['zoom'], 2, 10, 5, 13, 7, 15],
          'text-max-width': 8
        },
        paint: {
          'text-color': p.country,
          'text-halo-color': p.halo,
          'text-halo-width': 1.6
        }
      }
    ];

    return {
      version: 8,
      name: mode === 'light' ? 'FlatEU Porcelain Light' : 'FlatEU Obsidian Dark',
      glyphs: 'https://tiles.openfreemap.org/fonts/{fontstack}/{range}.pbf',
      sources: {
        openmaptiles: {
          type: 'vector',
          url: 'https://tiles.openfreemap.org/planet'
        }
      },
      layers
    };
  }

  window.FLATEU_MAP_STYLE = { createStyle, TRANSIT_BEFORE_LAYER_ID };
})();
