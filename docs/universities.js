/* FlatEU Curated European University & Campus Database */
(function () {
  'use strict';

  const UNIVERSITIES = {
    warsaw: [
      { id: 'uw-central', name: 'Universidad de Varsovia (UW — Campus Central)', short: 'UW', lat: 52.2403, lng: 21.0186 },
      { id: 'pw-main', name: 'Politechnika Warszawska (PW)', short: 'PW', lat: 52.2206, lng: 21.0106 },
      { id: 'sgh', name: 'SGH Escuela de Economía de Varsovia', short: 'SGH', lat: 52.2089, lng: 21.0085 },
      { id: 'kozminski', name: 'Universidad Kozminski', short: 'Kozminski', lat: 52.2757, lng: 21.0184 },
      { id: 'wum', name: 'Universidad Médica de Varsovia (WUM)', short: 'WUM', lat: 52.2067, lng: 20.9854 },
      { id: 'sggw', name: 'SGGW Campus Ursynów', short: 'SGGW', lat: 52.1636, lng: 21.0457 },
      { id: 'swps', name: 'Universidad SWPS Varsovia', short: 'SWPS', lat: 52.2498, lng: 21.0695 }
    ],
    madrid: [
      { id: 'ucm-cu', name: 'Universidad Complutense (Ciudad Universitaria)', short: 'UCM', lat: 40.4496, lng: -3.7267 },
      { id: 'upm-moncloa', name: 'Universidad Politécnica (Moncloa)', short: 'UPM', lat: 40.4460, lng: -3.7265 },
      { id: 'uam-canto', name: 'Universidad Autónoma (Cantoblanco)', short: 'UAM', lat: 40.5453, lng: -3.6941 },
      { id: 'uc3m-getafe', name: 'Universidad Carlos III (Getafe)', short: 'UC3M', lat: 40.3168, lng: -3.7270 },
      { id: 'ie-tower', name: 'IE University (IE Tower)', short: 'IE', lat: 40.4782, lng: -3.6881 }
    ],
    barcelona: [
      { id: 'ub-uni', name: 'Universitat de Barcelona (Plaza Universitat)', short: 'UB', lat: 41.3867, lng: 2.1639 },
      { id: 'upf-ciut', name: 'Universitat Pompeu Fabra (Ciutadella)', short: 'UPF', lat: 41.3894, lng: 2.1897 },
      { id: 'upc-nord', name: 'UPC Campus Nord', short: 'UPC', lat: 41.3895, lng: 2.1133 },
      { id: 'uab-bell', name: 'UAB Campus Bellaterra', short: 'UAB', lat: 41.5008, lng: 2.1076 }
    ],
    burgos: [
      { id: 'ubu-hr', name: 'UBU Hospital del Rey', short: 'UBU HR', lat: 42.3413, lng: -3.7269 },
      { id: 'ubu-mil', name: 'UBU Campus La Milanera', short: 'Milanera', lat: 42.3490, lng: -3.7254 },
      { id: 'ubu-rv', name: 'UBU Río Vena (Politécnica)', short: 'Río Vena', lat: 42.3508, lng: -3.6894 }
    ],
    krakow: [
      { id: 'uj-main', name: 'Universidad Jaguelónica (UJ — Centro)', short: 'UJ', lat: 50.0617, lng: 19.9329 },
      { id: 'agh', name: 'AGH Universidad de Ciencia y Tecnología', short: 'AGH', lat: 50.0645, lng: 19.9234 },
      { id: 'uek', name: 'Universidad de Economía de Cracovia (UEK)', short: 'UEK', lat: 50.0683, lng: 19.9544 }
    ],
    wroclaw: [
      { id: 'uwr', name: 'Universidad de Breslavia (UWr)', short: 'UWr', lat: 51.1142, lng: 17.0345 },
      { id: 'pwr', name: 'Politechnika Wrocławska (PWr)', short: 'PWr', lat: 51.1078, lng: 17.0614 }
    ],
    gdansk: [
      { id: 'ug', name: 'Universidad de Gdansk (UG Oliwa)', short: 'UG', lat: 54.3958, lng: 18.5742 },
      { id: 'pg', name: 'Politechnika Gdańska (PG)', short: 'PG', lat: 54.3716, lng: 18.6191 }
    ],
    poznan: [
      { id: 'uam-poz', name: 'Universidad Adam Mickiewicz (UAM)', short: 'UAM', lat: 52.4084, lng: 16.9209 },
      { id: 'pp-poz', name: 'Politechnika Poznańska (PP)', short: 'PP', lat: 52.4036, lng: 16.9501 }
    ],
    berlin: [
      { id: 'hu-mitte', name: 'Humboldt-Universität (Mitte)', short: 'HU', lat: 52.5180, lng: 13.3935 },
      { id: 'tu-char', name: 'Technische Universität Berlin (TU)', short: 'TU', lat: 52.5125, lng: 13.3269 },
      { id: 'fu-dahlem', name: 'Freie Universität Berlin (Dahlem)', short: 'FU', lat: 52.4533, lng: 13.2909 }
    ],
    munich: [
      { id: 'lmu', name: 'LMU Múnich (Campus Principal)', short: 'LMU', lat: 48.1508, lng: 11.5802 },
      { id: 'tum-stamm', name: 'TU Múnich (Stammgelände)', short: 'TUM', lat: 48.1497, lng: 11.5679 }
    ],
    hamburg: [
      { id: 'uhh', name: 'Universität Hamburg (Von-Melle-Park)', short: 'UHH', lat: 53.5666, lng: 9.9840 },
      { id: 'tuhh', name: 'TU Hamburg (Harburg)', short: 'TUHH', lat: 53.4614, lng: 9.9690 }
    ],
    cologne: [
      { id: 'uzk', name: 'Universität zu Köln', short: 'UzK', lat: 50.9280, lng: 6.9289 }
    ],
    frankfurt: [
      { id: 'goethe', name: 'Goethe-Universität (Campus Westend)', short: 'Goethe', lat: 50.1277, lng: 8.6669 }
    ],
    heidelberg: [
      { id: 'uni-hd', name: 'Universität Heidelberg (Altstadt)', short: 'Uni HD', lat: 49.4104, lng: 8.7064 }
    ],
    paris: [
      { id: 'sorbonne', name: 'Sorbonne Université (Campus Pierre et Marie Curie)', short: 'Sorbonne', lat: 48.8471, lng: 2.3574 },
      { id: 'sciencespo', name: 'Sciences Po Paris', short: 'Sciences Po', lat: 48.8542, lng: 2.3283 },
      { id: 'dauphine', name: 'Université Paris Dauphine-PSL', short: 'Dauphine', lat: 48.8700, lng: 2.2731 }
    ],
    lyon: [
      { id: 'lyon2', name: 'Université Lumière Lyon 2 (Berges)', short: 'Lyon 2', lat: 45.7517, lng: 4.8371 },
      { id: 'insa-lyon', name: 'INSA Lyon / Campus La Doua', short: 'La Doua', lat: 45.7833, lng: 4.8726 }
    ],
    lille: [
      { id: 'univ-lille', name: 'Université de Lille (Pont-de-Bois)', short: 'ULille', lat: 50.6279, lng: 3.1243 },
      { id: 'catho-lille', name: 'Université Catholique de Lille', short: 'La Catho', lat: 50.6336, lng: 3.0468 }
    ],
    milan: [
      { id: 'polimi-leo', name: 'Politecnico di Milano (Leonardo)', short: 'Polimi', lat: 45.4781, lng: 9.2272 },
      { id: 'bocconi', name: 'Università Bocconi', short: 'Bocconi', lat: 45.4487, lng: 9.1904 },
      { id: 'unimi', name: 'Università degli Studi di Milano (Statale)', short: 'Statale', lat: 45.4601, lng: 9.1945 }
    ],
    bologna: [
      { id: 'unibo', name: 'Università di Bologna (Zona Universitaria)', short: 'UniBo', lat: 44.4969, lng: 11.3524 }
    ],
    rome: [
      { id: 'sapienza', name: 'Sapienza Università di Roma', short: 'Sapienza', lat: 41.9036, lng: 12.5150 },
      { id: 'luiss', name: 'LUISS Guido Carli (Viale Romania)', short: 'LUISS', lat: 41.9247, lng: 12.4926 },
      { id: 'romatre', name: 'Università Roma Tre (Ostiense)', short: 'Roma Tre', lat: 41.8617, lng: 12.4788 }
    ],
    florence: [
      { id: 'unifi', name: 'Università di Firenze (Novoli)', short: 'UniFi', lat: 43.7924, lng: 11.2248 },
      { id: 'unifi-centro', name: 'UniFi Centro Storico', short: 'UniFi Centro', lat: 43.7764, lng: 11.2584 }
    ],
    turin: [
      { id: 'polito', name: 'Politecnico di Torino', short: 'PoliTo', lat: 45.0623, lng: 7.6626 },
      { id: 'unito', name: 'Università di Torino (Palazzo Nuovo)', short: 'UniTo', lat: 45.0672, lng: 7.6949 }
    ],
    naples: [
      { id: 'unina', name: 'Università Federico II (Centro)', short: 'Federico II', lat: 40.8473, lng: 14.2571 }
    ],
    lisbon: [
      { id: 'ulisboa', name: 'ULisboa (Cidade Universitária)', short: 'ULisboa', lat: 38.7527, lng: -9.1583 },
      { id: 'ist', name: 'Instituto Superior Técnico (IST)', short: 'IST', lat: 38.7369, lng: -9.1387 },
      { id: 'nova-sbe', name: 'NOVA Campolide', short: 'NOVA', lat: 38.7327, lng: -9.1604 }
    ],
    porto: [
      { id: 'uporto-c', name: 'Universidade do Porto (Reitoria / Centro)', short: 'UPorto', lat: 41.1469, lng: -8.6157 },
      { id: 'feup', name: 'FEUP Campus Asprela', short: 'FEUP', lat: 41.1780, lng: -8.5979 }
    ],
    coimbra: [
      { id: 'uc-alta', name: 'Universidade de Coimbra (Alta)', short: 'UC', lat: 40.2076, lng: -8.4258 }
    ],
    prague: [
      { id: 'cuni', name: 'Universidad Carolina (Praga)', short: 'Charles U.', lat: 50.0884, lng: 14.4161 },
      { id: 'ctu', name: 'CTU / ČVUT (Dejvice)', short: 'CTU', lat: 50.1030, lng: 14.3917 },
      { id: 'vse', name: 'VŠE Universidad de Economía', short: 'VŠE', lat: 50.0842, lng: 14.4413 }
    ],
    amsterdam: [
      { id: 'uva-roet', name: 'UvA Roeterseilandcampus', short: 'UvA', lat: 52.3632, lng: 4.9114 },
      { id: 'vu-ams', name: 'Vrije Universiteit Amsterdam (VU)', short: 'VU', lat: 52.3339, lng: 4.8659 }
    ],
    rotterdam: [
      { id: 'eur', name: 'Erasmus University Rotterdam (Woudestein)', short: 'EUR', lat: 51.9175, lng: 4.5256 }
    ],
    utrecht: [
      { id: 'uu-sp', name: 'Utrecht University (Science Park)', short: 'UU', lat: 52.0853, lng: 5.1746 },
      { id: 'uu-city', name: 'Utrecht University (Centro)', short: 'UU Centro', lat: 52.0909, lng: 5.1228 }
    ],
    vienna: [
      { id: 'univie', name: 'Universität Wien (Campus Principal)', short: 'Uni Wien', lat: 48.2132, lng: 16.3601 },
      { id: 'tuwien', name: 'TU Wien (Karlsplatz)', short: 'TU Wien', lat: 48.1987, lng: 16.3699 },
      { id: 'wuwien', name: 'WU Vienna (Campus Prater)', short: 'WU', lat: 48.2137, lng: 16.4084 }
    ],
    valencia: [
      { id: 'upv', name: 'Universitat Politècnica (UPV Vera)', short: 'UPV', lat: 39.4811, lng: -0.3409 },
      { id: 'uv-blasco', name: 'Universitat de València (Blasco Ibáñez)', short: 'UV', lat: 39.4795, lng: -0.3633 }
    ],
    seville: [
      { id: 'us-rect', name: 'Universidad de Sevilla (Rectorado)', short: 'US', lat: 37.3811, lng: -5.9906 },
      { id: 'us-reina', name: 'US Campus Reina Mercedes', short: 'Reina Merc.', lat: 37.3586, lng: -5.9870 }
    ],
    granada: [
      { id: 'ugr-fuen', name: 'Universidad de Granada (Fuentenueva)', short: 'UGR', lat: 37.1806, lng: -3.6096 },
      { id: 'ugr-cart', name: 'UGR Campus Cartuja', short: 'Cartuja', lat: 37.1930, lng: -3.5990 }
    ],
    salamanca: [
      { id: 'usal', name: 'Universidad de Salamanca (Centro)', short: 'USAL', lat: 40.9613, lng: -5.6673 },
      { id: 'usal-unam', name: 'USAL Campus Unamuno', short: 'Unamuno', lat: 40.9652, lng: -5.6754 }
    ],
    dublin: [
      { id: 'tcd', name: 'Trinity College Dublin', short: 'Trinity', lat: 53.3438, lng: -6.2546 },
      { id: 'ucd', name: 'University College Dublin (Belfield)', short: 'UCD', lat: 53.3065, lng: -6.2211 }
    ],
    ghent: [
      { id: 'ugent', name: 'Ghent University (Blandijn)', short: 'UGent', lat: 51.0445, lng: 3.7263 }
    ],
    leuven: [
      { id: 'kuleuven', name: 'KU Leuven (Centro)', short: 'KU Leuven', lat: 50.8780, lng: 4.7009 }
    ],
    brussels: [
      { id: 'ulb', name: 'Université Libre de Bruxelles (Solbosch)', short: 'ULB', lat: 50.8133, lng: 4.3822 },
      { id: 'vub', name: 'Vrije Universiteit Brussel (Etterbeek)', short: 'VUB', lat: 50.8225, lng: 4.3951 }
    ],
    budapest: [
      { id: 'elte', name: 'ELTE (Campus Lágymányos)', short: 'ELTE', lat: 47.4727, lng: 19.0616 },
      { id: 'bme', name: 'BME Universidad Técnica', short: 'BME', lat: 47.4812, lng: 19.0558 },
      { id: 'corvinus', name: 'Corvinus University Budapest', short: 'Corvinus', lat: 47.4864, lng: 19.0581 }
    ],
    zurich: [
      { id: 'ethz', name: 'ETH Zürich (Zentrum)', short: 'ETH', lat: 47.3764, lng: 8.5476 },
      { id: 'uzh', name: 'Universität Zürich', short: 'UZH', lat: 47.3744, lng: 8.5510 }
    ],
    geneva: [
      { id: 'unige', name: 'Université de Genève (Uni Mail)', short: 'UNIGE', lat: 46.1945, lng: 6.1404 }
    ],
    stockholm: [
      { id: 'kth', name: 'KTH Royal Institute of Technology', short: 'KTH', lat: 59.3498, lng: 18.0707 },
      { id: 'su', name: 'Stockholm University (Frescati)', short: 'SU', lat: 59.3652, lng: 18.0580 }
    ],
    copenhagen: [
      { id: 'ku', name: 'University of Copenhagen (City Campus)', short: 'KU', lat: 55.6805, lng: 12.5724 },
      { id: 'cbs', name: 'Copenhagen Business School (CBS)', short: 'CBS', lat: 55.6816, lng: 12.5293 }
    ],
    helsinki: [
      { id: 'uh', name: 'University of Helsinki (City Centre)', short: 'UH', lat: 60.1699, lng: 24.9499 },
      { id: 'aalto', name: 'Aalto University (Otaniemi)', short: 'Aalto', lat: 60.1865, lng: 24.8283 }
    ],
    oslo: [
      { id: 'uio', name: 'University of Oslo (Blindern)', short: 'UiO', lat: 59.9400, lng: 10.7219 }
    ],
    athens: [
      { id: 'uoa', name: 'Universidad de Atenas (NKUA)', short: 'NKUA', lat: 37.9808, lng: 23.7339 },
      { id: 'ntua', name: 'NTUA (Zografou)', short: 'NTUA', lat: 37.9772, lng: 23.7819 }
    ],
    thessaloniki: [
      { id: 'auth', name: 'Aristotle University (AUTh)', short: 'AUTh', lat: 40.6305, lng: 22.9590 }
    ],
    ljubljana: [
      { id: 'uni-lj', name: 'University of Ljubljana', short: 'UL', lat: 46.0491, lng: 14.5042 }
    ],
    bratislava: [
      { id: 'comenius', name: 'Comenius University', short: 'UK BA', lat: 48.1415, lng: 17.1160 }
    ],
    bucharest: [
      { id: 'unibuc', name: 'University of Bucharest', short: 'UniBuc', lat: 44.4355, lng: 26.1008 },
      { id: 'upb', name: 'Politehnica Bucharest (UPB)', short: 'UPB', lat: 44.4384, lng: 26.0507 }
    ],
    sofia: [
      { id: 'uni-sofia', name: 'Sofia University St. Kliment Ohridski', short: 'SU Sofia', lat: 42.6936, lng: 23.3347 }
    ],
    zagreb: [
      { id: 'unizg', name: 'University of Zagreb', short: 'UniZG', lat: 45.8104, lng: 15.9698 }
    ],
    tallinn: [
      { id: 'taltech', name: 'TalTech University', short: 'TalTech', lat: 59.3948, lng: 24.6716 },
      { id: 'tlu', name: 'Tallinn University', short: 'TLÜ', lat: 59.4387, lng: 24.7722 }
    ],
    riga: [
      { id: 'lu-riga', name: 'University of Latvia', short: 'LU', lat: 56.9507, lng: 24.1157 }
    ],
    vilnius: [
      { id: 'vu-viln', name: 'Vilnius University', short: 'VU', lat: 54.6826, lng: 25.2877 }
    ]
  };

  const ALIASES = {
    warszawa: 'warsaw',
    varsovia: 'warsaw',
    cracow: 'krakow',
    cracovia: 'krakow',
    breslavia: 'wroclaw',
    munchen: 'munich',
    muenchen: 'munich',
    koln: 'cologne',
    koeln: 'cologne',
    colonia: 'cologne',
    sevilla: 'seville',
    lisboa: 'lisbon',
    wien: 'vienna',
    viena: 'vienna',
    roma: 'rome',
    milano: 'milan',
    milan: 'milan',
    firenze: 'florence',
    florencia: 'florence',
    torino: 'turin',
    napoli: 'naples',
    napoles: 'naples',
    praha: 'prague',
    praga: 'prague',
    bruxelles: 'brussels',
    bruselas: 'brussels',
    gent: 'ghent',
    gante: 'ghent',
    lovaina: 'leuven',
    kobenhavn: 'copenhagen',
    copenhague: 'copenhagen',
    atenas: 'athens',
    estocolmo: 'stockholm',
    zurich: 'zurich',
    zuerich: 'zurich',
    ginebra: 'geneva',
    geneve: 'geneva',
    bucarest: 'bucharest',
    bolonia: 'bologna'
  };

  function normCityId(raw) {
    return String(raw || '')
      .toLowerCase()
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .replace(/[^a-z0-9-]+/g, '-')
      .replace(/^-+|-+$/g, '');
  }

  function getFlatEuUniversities(cityId) {
    const k = normCityId(cityId);
    if (!k) return [];
    if (UNIVERSITIES[k]) return UNIVERSITIES[k];
    const ali = ALIASES[k];
    if (ali && UNIVERSITIES[ali]) return UNIVERSITIES[ali];
    const base = k.split('-')[0];
    if (UNIVERSITIES[base]) return UNIVERSITIES[base];
    if (ALIASES[base] && UNIVERSITIES[ALIASES[base]]) return UNIVERSITIES[ALIASES[base]];
    return [];
  }

  window.FLATEU_UNIVERSITIES = UNIVERSITIES;
  window.getFlatEuUniversities = getFlatEuUniversities;
})();
