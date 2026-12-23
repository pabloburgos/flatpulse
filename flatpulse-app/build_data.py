import json
import os
import re
import html as html_lib

os.makedirs("flatpulse-app/locales", exist_ok=True)
os.makedirs("flatpulse-app/data", exist_ok=True)

# 1. 8 COMPLETE MODULAR LOCALES
LOCALES = {
    "es": {
        "langName": "Español",
        "skipToMain": "Saltar al contenido principal",
        "brandTag": "Buscador Europeo Verificado",
        "navSearch": "Búsqueda",
        "navExplorer": "Explorar",
        "navFavorites": "Favoritos",
        "navSettings": "Ajustes",
        "heroEyebrow": "Alquiler verificado en Europa • Anti-estafas",
        "heroTitle": "Encuentra tu piso en Europa",
        "heroSubtitle": "Comparamos portales locales (Otodom, OLX, Idealista, Immobiliare…), verificamos camas reales por foto y calculamos el coste exacto total y por persona.",
        "whereLabel": "Ciudad",
        "wherePlaceholder": "Varsovia, Warszawa, Munich, Прага…",
        "datesLabel": "Fechas y duración",
        "checkIn": "Entrada",
        "checkOut": "Salida",
        "flexibility": "Flexibilidad",
        "guestsLabel": "Tipo y personas",
        "propertyType": "Tipo de alojamiento",
        "peopleCount": "Personas",
        "splitPerPerson": "Dividir precio por persona",
        "searchBtn": "Buscar pisos",
        "flexExact": "Fechas exactas",
        "flex3": "±3 días",
        "flex7": "±7 días",
        "flex15": "±15 días",
        "flex30": "±1 mes",
        "presetSemester": "Semestre (Feb – Jun)",
        "presetYear": "Curso completo (10m)",
        "preset3m": "3 meses",
        "preset6m": "6 meses",
        "typeEntire": "Piso entero",
        "typePrivateRoom": "Habitación privada",
        "typeStudio": "Estudio",
        "typeResidence": "Residencia",
        "activeFlats": "pisos verificados",
        "comingSoon": "Próximamente",
        "livePreview": "Previsualización en vivo",
        "localPortals": "Portales locales",
        "notifyMe": "Avisarme al activar",
        "topPreviewsTitle": "Mejores pisos verificados en Varsovia",
        "popularCities": "Destinos Erasmus populares",
        "featuredTitle": "Selección verificada en Varsovia",
        "featuredSub": "Inspeccionados foto a foto • Precio exacto con gastos incluidos",
        "filterStreetPlaceholder": "Filtrar calle, distrito o metro…",
        "budget": "Presupuesto",
        "budgetNoLimit": "Sin límite",
        "rooms": "hab.",
        "beds": "Camas",
        "allFlats": "Todos",
        "realBedsOnly": "3 Camas Reales",
        "salonOr4": "Con Salón / 4+ Hab",
        "noCommission": "0% Comisión",
        "nearMetro": "≤ 10 min Metro",
        "moreFilters": "Más filtros",
        "resetFilters": "Limpiar filtros",
        "sortRecommended": "Recomendados",
        "sortCheapest": "Más baratos",
        "sortBestValue": "Mejor relación €/m²",
        "sortLargest": "Más amplios",
        "sortNearestMetro": "Más cerca del metro",
        "viewSplit": "Mixta",
        "viewGrid": "Lista",
        "viewMap": "Mapa",
        "perPerson": "/ pers / mes",
        "entireFlat": "piso entero / mes",
        "estTotalStay": "Estancia est.",
        "verifiedSafe": "Verificado • 0% riesgo estafa",
        "priceValueGreat": "Chollo zona/m²",
        "priceValueGood": "Buen precio m²",
        "priceValueFair": "Precio justo zona",
        "baseRent": "Alquiler base",
        "bills": "Comunidad + gastos",
        "deposit": "Fianza",
        "commission": "Comisión agencia",
        "commissionZero": "0 € (Directo)",
        "metroWalk": "a pie al metro",
        "openListing": "Abrir anuncio original",
        "streetView": "Street View 360°",
        "compare": "Comparar",
        "compareSelected": "Comparar seleccionados",
        "favorite": "Guardar favorito",
        "months": "meses",
        "days": "días",
        "settings": "Ajustes",
        "language": "Idioma de interfaz",
        "currency": "Moneda",
        "priceDisplay": "Mostrar precio principal",
        "areaUnit": "Unidad de superficie",
        "mapTheme": "Estilo de mapa",
        "mapDark": "Oscuro",
        "mapLight": "Claro",
        "reducedMotion": "Reducir animaciones",
        "exchangeInfo": "Tipo de cambio real: 1 PLN = 0,2267 EUR",
        "close": "Cerrar",
        "previousPhoto": "Foto anterior",
        "nextPhoto": "Siguiente foto",
        "noResults": "No hay pisos que coincidan con estos filtros.",
        "resultsCount": "resultados",
        "metroOverlay": "Líneas M1/M2",
        "viewDetails": "Ver ficha completa",
        "scoreBreakdown": "Desglose de puntuación transparente",
        "scoreBeds": "Camas y dormitorios",
        "scorePrice": "Precio vs zona",
        "scoreTransport": "Cercanía al metro",
        "scoreAppliances": "Lavadora y lavavajillas",
        "scoreSalon": "Salón / zonas comunes",
        "antiScamTitle": "Auditoría anti-estafa superada",
        "antiScamBody": "Anuncio activo contrastado, fotos reales consistentes sin marcas sospechosas, sin peticiones de pago previo por adelantado.",
        "stayDuration": "Duración seleccionada",
        "filtersBtn": "Filtros",
        "backToResults": "Volver a resultados",
        "platformsLbl": "Plataformas",
        "sortPriceAsc": "Precio: menor a mayor",
        "sortPriceDesc": "Precio: mayor a menor",
        "allPhotos": "Ver todas las fotos",
        "locationTitle": "Ubicación y transporte",
        "featuresTitle": "Características",
        "liveRefresh": "Buscar nuevos",
        "scrapingMsg": "Buscando pisos en vivo (OLX, Otodom, Adresowo, Morizon, Gratka, Gethome)…",
        "proratedHint": "Prorrateado con gastos y comisión",
        "minPrice": "Mín.",
        "maxPrice": "Máx.",
        "areaRangeLbl": "Superficie (m²)",
        "roomsFilterLbl": "Habitaciones",
        "anyOpt": "Cualquiera",
        "dishwasherLbl": "Lavavajillas",
        "washerLbl": "Lavadora",
        "cityNotActiveNotice": "Ciudad en catálogo europeo. Mostrando mercado estimado y portales que se indexarán; pulsa Varsovia para explorar pisos verificados ahora.",
        "scanningHeadline": "Buscando pisos…",
        "scanPhrase1": "Conectando con portales europeos y locales…",
        "scanPhrase2": "Comparando comisiones, tasas y gastos reales…",
        "scanPhrase3": "Calculando el coste prorrateado para tu estancia…",
        "scanPhrase4": "Ordenando las mejores ofertas disponibles…",
        "comparatorDisclaimer": "FlatEU es únicamente un comparador de pisos. No gestiona reservas ni pagos y no se hace responsable de los anuncios de portales externos.",
        "bookingFeeIncluded": "Comisiones y tasas incluidas",
        "partnerLinksTitle": "Buscar también directamente en portales locales",
        "descTranslatedTitle": "Descripción traducida",
        "descOriginalTitle": "Texto original",
        "translatingMsg": "Traduciendo descripción…",
        "availableFromLbl": "Disponibilidad",
        "availableNow": "Inmediata",
        "autoRoomsHint": "Mín. automático según personas",
        "partnerApisLbl": "APIs oficiales (opcional)",
        "idealistaKeyLbl": "Idealista API Key",
        "idealistaSecretLbl": "Idealista API Secret",
        "saveKeysBtn": "Guardar claves",
        "keysSavedMsg": "Claves guardadas en servidor local",
        "idealistaBlockedNote": "Idealista bloquea búsquedas automáticas (DataDome). Añade tu clave oficial gratuita de developers.idealista.com para activarlo aquí.",
        "quickFiltersLbl": "Filtros rápidos",
        "minRoomsLbl": "Habitaciones mínimas",
        "citySearchHint": "Busca cualquier ciudad de Europa en tiempo real"
    },
    "en": {
        "langName": "English",
        "skipToMain": "Skip to main content",
        "brandTag": "Verified European Flat Finder",
        "navSearch": "Search",
        "navExplorer": "Explore",
        "navFavorites": "Saved",
        "navSettings": "Settings",
        "heroEyebrow": "Verified housing across Europe • Anti-scam audited",
        "heroTitle": "Find your home in Europe",
        "heroSubtitle": "We aggregate local portals (Otodom, OLX, Idealista, Immobiliare…), visually verify real beds in photos, and calculate exact total & per-person costs.",
        "whereLabel": "City",
        "wherePlaceholder": "Warsaw, Warszawa, Munich, Praha…",
        "datesLabel": "Dates & stay",
        "checkIn": "Check-in",
        "checkOut": "Check-out",
        "flexibility": "Flexibility",
        "guestsLabel": "Type & people",
        "propertyType": "Accommodation type",
        "peopleCount": "People",
        "splitPerPerson": "Split price per person",
        "searchBtn": "Search flats",
        "flexExact": "Exact dates",
        "flex3": "±3 days",
        "flex7": "±7 days",
        "flex15": "±15 days",
        "flex30": "±1 month",
        "presetSemester": "Semester (Feb – Jun)",
        "presetYear": "Academic year (10m)",
        "preset3m": "3 months",
        "preset6m": "6 months",
        "typeEntire": "Entire flat",
        "typePrivateRoom": "Private room",
        "typeStudio": "Studio",
        "typeResidence": "Residence",
        "activeFlats": "verified flats",
        "comingSoon": "Coming soon",
        "livePreview": "Live preview",
        "localPortals": "Local portals",
        "notifyMe": "Notify when live",
        "topPreviewsTitle": "Top verified previews in Warsaw",
        "popularCities": "Popular Erasmus cities",
        "featuredTitle": "Verified selection in Warsaw",
        "featuredSub": "Visually audited photo by photo • Exact bills-included cost",
        "filterStreetPlaceholder": "Filter street, district or metro…",
        "budget": "Max budget",
        "budgetNoLimit": "No limit",
        "rooms": "rms",
        "beds": "Beds",
        "allFlats": "All",
        "realBedsOnly": "3 Real Beds",
        "salonOr4": "Living Room / 4+ Rms",
        "noCommission": "0% Agency Fee",
        "nearMetro": "≤ 10 min Metro",
        "moreFilters": "More filters",
        "resetFilters": "Reset filters",
        "sortRecommended": "Recommended",
        "sortCheapest": "Lowest price",
        "sortBestValue": "Best €/m² value",
        "sortLargest": "Largest area",
        "sortNearestMetro": "Nearest metro",
        "viewSplit": "Split",
        "viewGrid": "Grid",
        "viewMap": "Map",
        "perPerson": "/ person / mo",
        "entireFlat": "entire flat / mo",
        "estTotalStay": "Est. stay",
        "verifiedSafe": "Verified • 0% scam risk",
        "priceValueGreat": "Great value / m²",
        "priceValueGood": "Good value / m²",
        "priceValueFair": "Fair market rate",
        "baseRent": "Base rent",
        "bills": "Admin + utilities",
        "deposit": "Deposit",
        "commission": "Agency fee",
        "commissionZero": "€0 (Direct)",
        "metroWalk": "walk to metro",
        "openListing": "Open original listing",
        "streetView": "Street View 360°",
        "compare": "Compare",
        "compareSelected": "Compare selected",
        "favorite": "Save favorite",
        "months": "months",
        "days": "days",
        "settings": "Settings",
        "language": "Interface language",
        "currency": "Currency",
        "priceDisplay": "Primary price view",
        "areaUnit": "Area unit",
        "mapTheme": "Map theme",
        "mapDark": "Dark",
        "mapLight": "Light",
        "reducedMotion": "Reduce motion",
        "exchangeInfo": "Live reference rate: 1 PLN = 0.2267 EUR",
        "close": "Close",
        "previousPhoto": "Previous photo",
        "nextPhoto": "Next photo",
        "noResults": "No flats match your current filters.",
        "resultsCount": "results",
        "metroOverlay": "M1/M2 Lines",
        "viewDetails": "Full details",
        "scoreBreakdown": "Transparent score breakdown",
        "scoreBeds": "Beds & bedrooms",
        "scorePrice": "Price vs district",
        "scoreTransport": "Metro proximity",
        "scoreAppliances": "Washer & dishwasher",
        "scoreSalon": "Living / shared space",
        "antiScamTitle": "Anti-scam audit passed",
        "antiScamBody": "Live active listing verified, consistent real room photos, zero advance-payment red flags.",
        "stayDuration": "Selected stay",
        "filtersBtn": "Filters",
        "backToResults": "Back to results",
        "platformsLbl": "Platforms",
        "sortPriceAsc": "Price: low to high",
        "sortPriceDesc": "Price: high to low",
        "allPhotos": "Show all photos",
        "locationTitle": "Location & transit",
        "featuresTitle": "Features",
        "liveRefresh": "Fetch live",
        "scrapingMsg": "Scraping live portals (OLX, Otodom, Adresowo, Morizon, Gratka, Gethome)…",
        "proratedHint": "Prorated incl. bills & fee",
        "minPrice": "Min",
        "maxPrice": "Max",
        "areaRangeLbl": "Area (m²)",
        "roomsFilterLbl": "Rooms",
        "anyOpt": "Any",
        "dishwasherLbl": "Dishwasher",
        "washerLbl": "Washing machine",
        "cityNotActiveNotice": "City indexed in our European catalog. Showing market benchmark & target local portals; select Warsaw to browse verified flats now.",
        "scanningHeadline": "Searching apartments…",
        "scanPhrase1": "Connecting to European & local portals…",
        "scanPhrase2": "Comparing commissions, fees & real bills…",
        "scanPhrase3": "Calculating prorated cost for your stay…",
        "scanPhrase4": "Ranking the best available deals…",
        "comparatorDisclaimer": "FlatEU is solely a housing comparator. It does not process bookings or payments and is not responsible for third-party listings.",
        "bookingFeeIncluded": "Commissions & fees included",
        "partnerLinksTitle": "Also search directly on local portals",
        "descTranslatedTitle": "Translated description",
        "descOriginalTitle": "Original text",
        "translatingMsg": "Translating description…",
        "availableFromLbl": "Availability",
        "availableNow": "Immediate",
        "autoRoomsHint": "Auto min. based on guests",
        "partnerApisLbl": "Official Partner APIs (optional)",
        "idealistaKeyLbl": "Idealista API Key",
        "idealistaSecretLbl": "Idealista API Secret",
        "saveKeysBtn": "Save API keys",
        "keysSavedMsg": "Keys saved on local server",
        "idealistaBlockedNote": "Idealista blocks automated scraping (DataDome). Add your free official key from developers.idealista.com to enable it here.",
        "quickFiltersLbl": "Quick filters",
        "minRoomsLbl": "Minimum bedrooms",
        "citySearchHint": "Search any European city in real time"
    },
    "pl": {
        "langName": "Polski",
        "skipToMain": "Przejdź do głównej treści",
        "brandTag": "Zweryfikowana Wyszukiwarka Mieszkań",
        "navSearch": "Szukaj",
        "navExplorer": "Przeglądaj",
        "navFavorites": "Zapisane",
        "navSettings": "Ustawienia",
        "heroEyebrow": "Zweryfikowane oferty w Europie • Ochrona przed oszustwami",
        "heroTitle": "Znajdź mieszkanie w Europie",
        "heroSubtitle": "Łączymy lokalne portale (Otodom, OLX, Idealista…), sprawdzamy prawdziwe łóżka na zdjęciach i liczymy dokładny koszt całkowity oraz na osobę.",
        "whereLabel": "Miasto",
        "wherePlaceholder": "Warszawa, Warsaw, Monachium, Praga…",
        "datesLabel": "Termin i długość",
        "checkIn": "Od",
        "checkOut": "Do",
        "flexibility": "Elastyczność",
        "guestsLabel": "Typ i osoby",
        "propertyType": "Rodzaj lokalu",
        "peopleCount": "Osoby",
        "splitPerPerson": "Podziel cenę na osobę",
        "searchBtn": "Szukaj mieszkań",
        "flexExact": "Dokładne daty",
        "flex3": "±3 dni",
        "flex7": "±7 dni",
        "flex15": "±15 dni",
        "flex30": "±1 miesiąc",
        "presetSemester": "Semestr (Lut – Cze)",
        "presetYear": "Rok akademicki (10m)",
        "preset3m": "3 miesiące",
        "preset6m": "6 miesięcy",
        "typeEntire": "Całe mieszkanie",
        "typePrivateRoom": "Pokój jednoosobowy",
        "typeStudio": "Kawalerka",
        "typeResidence": "Akademik",
        "activeFlats": "zweryfikowanych ofert",
        "comingSoon": "Wkrótce",
        "livePreview": "Podgląd na żywo",
        "localPortals": "Lokalne portale",
        "notifyMe": "Powiadom mnie",
        "topPreviewsTitle": "Najlepsze zweryfikowane w Warszawie",
        "popularCities": "Popularne miasta Erasmus",
        "featuredTitle": "Zweryfikowane w Warszawie",
        "featuredSub": "Sprawdzone zdjęcie po zdjęciu • Pełny koszt z czynszem i mediami",
        "filterStreetPlaceholder": "Filtruj ulicę, dzielnicę lub metro…",
        "budget": "Maks. budżet",
        "budgetNoLimit": "Bez limitu",
        "rooms": "pok.",
        "beds": "Łóżka",
        "allFlats": "Wszystkie",
        "realBedsOnly": "3 Prawdziwe Łóżka",
        "salonOr4": "Salon / 4+ Pokoje",
        "noCommission": "0% Prowizji",
        "nearMetro": "≤ 10 min Metro",
        "moreFilters": "Więcej filtrów",
        "resetFilters": "Resetuj filtry",
        "sortRecommended": "Polecane",
        "sortCheapest": "Najtańsze",
        "sortBestValue": "Najlepsza cena/m²",
        "sortLargest": "Największe",
        "sortNearestMetro": "Najbliżej metra",
        "viewSplit": "Podzielony",
        "viewGrid": "Siatka",
        "viewMap": "Mapa",
        "perPerson": "/ os. / mies.",
        "entireFlat": "całe / mies.",
        "estTotalStay": "Szac. pobyt",
        "verifiedSafe": "Zweryfikowane • 0% ryzyka",
        "priceValueGreat": "Okazja za m²",
        "priceValueGood": "Dobra cena/m²",
        "priceValueFair": "Cena rynkowa",
        "baseRent": "Czynsz najmu",
        "bills": "Czynsz adm. + media",
        "deposit": "Kaucja",
        "commission": "Prowizja",
        "commissionZero": "0 zł (Bezpośrednio)",
        "metroWalk": "pieszo do metra",
        "openListing": "Otwórz ogłoszenie",
        "streetView": "Street View 360°",
        "compare": "Porównaj",
        "compareSelected": "Porównaj wybrane",
        "favorite": "Zapisz",
        "months": "mies.",
        "days": "dni",
        "settings": "Ustawienia",
        "language": "Język interfejsu",
        "currency": "Waluta",
        "priceDisplay": "Wyświetlanie ceny",
        "areaUnit": "Jednostka powierzchni",
        "mapTheme": "Styl mapy",
        "mapDark": "Ciemna",
        "mapLight": "Jasna",
        "reducedMotion": "Ogranicz animacje",
        "exchangeInfo": "Kurs referencyjny: 1 PLN = 0,2267 EUR",
        "close": "Zamknij",
        "previousPhoto": "Poprzednie zdjęcie",
        "nextPhoto": "Następne zdjęcie",
        "noResults": "Brak mieszkań spełniających kryteria.",
        "resultsCount": "wyników",
        "metroOverlay": "Linie M1/M2",
        "viewDetails": "Zobacz szczegóły",
        "scoreBreakdown": "Przejrzysta punktacja",
        "scoreBeds": "Łóżka i sypialnie",
        "scorePrice": "Cena vs dzielnica",
        "scoreTransport": "Bliskość metra",
        "scoreAppliances": "Pralka i zmywarka",
        "scoreSalon": "Salon / część wspólna",
        "antiScamTitle": "Audyt bezpieczeństwa zaliczony",
        "antiScamBody": "Aktywna oferta potwierdzona, spójne zdjęcia wnętrz, brak podejrzanych zaliczek.",
        "stayDuration": "Wybrany okres",
        "filtersBtn": "Filtry",
        "backToResults": "Powrót do wyników",
        "platformsLbl": "Portale",
        "sortPriceAsc": "Cena: rosnąco",
        "sortPriceDesc": "Cena: malejąco",
        "allPhotos": "Wszystkie zdjęcia",
        "locationTitle": "Lokalizacja i transport",
        "featuresTitle": "Udogodnienia",
        "liveRefresh": "Odśwież na żywo",
        "scrapingMsg": "Przeszukiwanie portali (OLX, Otodom, Adresowo, Morizon, Gratka, Gethome)…",
        "proratedHint": "Średnio miesięcznie z opłatami i prowizją",
        "minPrice": "Min.",
        "maxPrice": "Maks.",
        "areaRangeLbl": "Powierzchnia (m²)",
        "roomsFilterLbl": "Pokoje",
        "anyOpt": "Dowolna",
        "dishwasherLbl": "Zmywarka",
        "washerLbl": "Pralka",
        "cityNotActiveNotice": "Miasto w katalogu europejskim. Wybierz Warszawę, aby przeglądać zweryfikowane oferty.",
        "scanningHeadline": "Szukam mieszkań…",
        "scanPhrase1": "Łączenie z portalami europejskimi i lokalnymi…",
        "scanPhrase2": "Porównywanie prowizji, opłat i realnych rachunków…",
        "scanPhrase3": "Obliczanie kosztu proporcjonalnego dla Twojego pobytu…",
        "scanPhrase4": "Sortowanie najlepszych dostępnych ofert…",
        "comparatorDisclaimer": "FlatEU jest wyłącznie porównywarką mieszkań. Nie obsługuje rezerwacji ani płatności i nie odpowiada za ogłoszenia z portali zewnętrznych.",
        "bookingFeeIncluded": "Prowizje i opłaty wliczone",
        "partnerLinksTitle": "Szukaj także bezpośrednio na lokalnych portalach",
        "descTranslatedTitle": "Przetłumaczony opis",
        "descOriginalTitle": "Oryginalny tekst",
        "translatingMsg": "Tłumaczenie opisu…",
        "availableFromLbl": "Dostępność",
        "availableNow": "Od zaraz",
        "autoRoomsHint": "Auto min. wg liczby osób",
        "partnerApisLbl": "Oficjalne API partnerów (opcjonalnie)",
        "idealistaKeyLbl": "Idealista API Key",
        "idealistaSecretLbl": "Idealista API Secret",
        "saveKeysBtn": "Zapisz klucze API",
        "keysSavedMsg": "Klucze zapisane na lokalnym serwerze",
        "idealistaBlockedNote": "Idealista blokuje automatyczne pobieranie (DataDome). Dodaj swój darmowy oficjalny klucz z developers.idealista.com, aby włączyć portal tutaj.",
        "quickFiltersLbl": "Szybkie filtry",
        "minRoomsLbl": "Minimalna liczba pokoi",
        "citySearchHint": "Wyszukaj dowolne miasto w Europie w czasie rzeczywistym"
    },
    "fr": {
        "langName": "Français",
        "skipToMain": "Aller au contenu principal",
        "brandTag": "Moteur Européen Vérifié",
        "navSearch": "Recherche",
        "navExplorer": "Explorer",
        "navFavorites": "Favoris",
        "navSettings": "Paramètres",
        "heroEyebrow": "Logement vérifié en Europe • Anti-arnaque",
        "heroTitle": "Trouvez votre logement en Europe",
        "heroSubtitle": "Nous analysons les portails locaux (Otodom, OLX, Leboncoin…), vérifions les vrais lits en photo et calculons le coût exact par personne.",
        "whereLabel": "Ville",
        "wherePlaceholder": "Varsovie, Warszawa, Munich, Prague…",
        "datesLabel": "Dates et durée",
        "checkIn": "Arrivée",
        "checkOut": "Départ",
        "flexibility": "Flexibilité",
        "guestsLabel": "Type et personnes",
        "propertyType": "Type de logement",
        "peopleCount": "Personnes",
        "splitPerPerson": "Diviser par personne",
        "searchBtn": "Rechercher",
        "flexExact": "Dates exactes",
        "flex3": "±3 jours",
        "flex7": "±7 jours",
        "flex15": "±15 jours",
        "flex30": "±1 mois",
        "presetSemester": "Semestre (Fév – Juin)",
        "presetYear": "Année univ. (10m)",
        "preset3m": "3 mois",
        "preset6m": "6 mois",
        "typeEntire": "Logement entier",
        "typePrivateRoom": "Chambre privée",
        "typeStudio": "Studio",
        "typeResidence": "Résidence",
        "activeFlats": "logements vérifiés",
        "comingSoon": "Bientôt",
        "livePreview": "Aperçu en direct",
        "localPortals": "Portails locaux",
        "notifyMe": "Me prévenir",
        "topPreviewsTitle": "Meilleurs aperçus à Varsovie",
        "popularCities": "Villes Erasmus populaires",
        "featuredTitle": "Sélection vérifiée à Varsovie",
        "featuredSub": "Vérifiés photo par photo • Charges comprises",
        "filterStreetPlaceholder": "Filtrer rue, quartier ou métro…",
        "budget": "Budget max",
        "budgetNoLimit": "Sans limite",
        "rooms": "p.",
        "beds": "Lits",
        "allFlats": "Tous",
        "realBedsOnly": "3 Vrais Lits",
        "salonOr4": "Salon / 4+ Pièces",
        "noCommission": "0% Frais d'agence",
        "nearMetro": "≤ 10 min Métro",
        "moreFilters": "Plus de filtres",
        "resetFilters": "Réinitialiser",
        "sortRecommended": "Recommandés",
        "sortCheapest": "Moins chers",
        "sortBestValue": "Meilleur €/m²",
        "sortLargest": "Plus grands",
        "sortNearestMetro": "Plus proche métro",
        "viewSplit": "Mixte",
        "viewGrid": "Grille",
        "viewMap": "Carte",
        "perPerson": "/ pers / mois",
        "entireFlat": "entier / mois",
        "estTotalStay": "Séjour est.",
        "verifiedSafe": "Vérifié • 0% risque",
        "priceValueGreat": "Excellente affaire",
        "priceValueGood": "Bon prix / m²",
        "priceValueFair": "Prix du marché",
        "baseRent": "Loyer de base",
        "bills": "Charges + eau/él.",
        "deposit": "Dépôt",
        "commission": "Frais d'agence",
        "commissionZero": "0 € (Direct)",
        "metroWalk": "à pied du métro",
        "openListing": "Voir l'annonce",
        "streetView": "Street View 360°",
        "compare": "Comparer",
        "compareSelected": "Comparer la sélection",
        "favorite": "Sauvegarder",
        "months": "mois",
        "days": "jours",
        "settings": "Paramètres",
        "language": "Langue",
        "currency": "Devise",
        "priceDisplay": "Affichage du prix",
        "areaUnit": "Unité de surface",
        "mapTheme": "Thème de carte",
        "mapDark": "Sombre",
        "mapLight": "Clair",
        "reducedMotion": "Réduire animations",
        "exchangeInfo": "Taux de référence : 1 PLN = 0,2267 EUR",
        "close": "Fermer",
        "previousPhoto": "Photo précédente",
        "nextPhoto": "Photo suivante",
        "noResults": "Aucun logement ne correspond à vos filtres.",
        "resultsCount": "résultats",
        "metroOverlay": "Lignes M1/M2",
        "viewDetails": "Voir la fiche",
        "scoreBreakdown": "Détail de la note",
        "scoreBeds": "Lits et chambres",
        "scorePrice": "Prix vs quartier",
        "scoreTransport": "Proximité métro",
        "scoreAppliances": "Lave-linge et lave-vaisselle",
        "scoreSalon": "Salon / espace commun",
        "antiScamTitle": "Audit anti-arnaque validé",
        "antiScamBody": "Annonce active vérifiée, photos cohérentes, aucun signal d'avance suspecte.",
        "stayDuration": "Durée choisie",
        "filtersBtn": "Filtres",
        "backToResults": "Retour aux résultats",
        "platformsLbl": "Plateformes",
        "sortPriceAsc": "Prix : croissant",
        "sortPriceDesc": "Prix : décroissant",
        "allPhotos": "Voir toutes les photos",
        "locationTitle": "Localisation et transports",
        "featuresTitle": "Caractéristiques",
        "liveRefresh": "Actualiser",
        "scrapingMsg": "Recherche sur les portails (OLX, Otodom, Adresowo, Morizon, Gratka, Gethome)…",
        "proratedHint": "Proratisé charges et frais inclus",
        "minPrice": "Min.",
        "maxPrice": "Max.",
        "areaRangeLbl": "Surface (m²)",
        "roomsFilterLbl": "Pièces",
        "anyOpt": "Tous",
        "dishwasherLbl": "Lave-vaisselle",
        "washerLbl": "Lave-linge",
        "cityNotActiveNotice": "Ville dans notre catalogue européen. Choisissez Varsovie pour explorer les annonces vérifiées maintenant.",
        "scanningHeadline": "Recherche de logements…",
        "scanPhrase1": "Connexion aux portails européens et locaux…",
        "scanPhrase2": "Comparaison des commissions, frais et charges réelles…",
        "scanPhrase3": "Calcul du coût proratisé pour votre séjour…",
        "scanPhrase4": "Classement des meilleures offres disponibles…",
        "comparatorDisclaimer": "FlatEU est uniquement un comparateur de logements. Il ne gère ni les réservations ni les paiements et décline toute responsabilité concernant les annonces tierces.",
        "bookingFeeIncluded": "Commissions et frais inclus",
        "partnerLinksTitle": "Rechercher aussi directement sur les portails locaux",
        "descTranslatedTitle": "Description traduite",
        "descOriginalTitle": "Texte original",
        "translatingMsg": "Traduction de la description…",
        "availableFromLbl": "Disponibilité",
        "availableNow": "Immédiate",
        "autoRoomsHint": "Min. auto selon voyageurs",
        "partnerApisLbl": "APIs partenaires officielles (optionnel)",
        "idealistaKeyLbl": "Idealista API Key",
        "idealistaSecretLbl": "Idealista API Secret",
        "saveKeysBtn": "Enregistrer les clés",
        "keysSavedMsg": "Clés enregistrées sur le serveur local",
        "idealistaBlockedNote": "Idealista bloque les recherches automatisées (DataDome). Ajoutez votre clé officielle gratuite depuis developers.idealista.com pour l'activer ici.",
        "quickFiltersLbl": "Filtres rapides",
        "minRoomsLbl": "Chambres minimales",
        "citySearchHint": "Recherchez n'importe quelle ville d'Europe en temps réel"
    },
    "de": {
        "langName": "Deutsch",
        "skipToMain": "Zum Hauptinhalt springen",
        "brandTag": "Verifizierte Wohnungssuche",
        "navSearch": "Suche",
        "navExplorer": "Entdecken",
        "navFavorites": "Favoriten",
        "navSettings": "Einstellungen",
        "heroEyebrow": "Geprüfte Wohnungen in Europa • Betrugsschutz",
        "heroTitle": "Finde deine Wohnung in Europa",
        "heroSubtitle": "Wir durchsuchen lokale Portale (Otodom, OLX, WG-Gesucht…), prüfen echte Betten auf Fotos und berechnen den genauen Preis pro Person.",
        "whereLabel": "Stadt",
        "wherePlaceholder": "Warschau, Warszawa, München, Prag…",
        "datesLabel": "Daten & Dauer",
        "checkIn": "Einzug",
        "checkOut": "Auszug",
        "flexibility": "Flexibilität",
        "guestsLabel": "Typ & Personen",
        "propertyType": "Unterkunftsart",
        "peopleCount": "Personen",
        "splitPerPerson": "Preis pro Person teilen",
        "searchBtn": "Wohnungen suchen",
        "flexExact": "Genaue Daten",
        "flex3": "±3 Tage",
        "flex7": "±7 Tage",
        "flex15": "±15 Tage",
        "flex30": "±1 Monat",
        "presetSemester": "Semester (Feb – Jun)",
        "presetYear": "Studienjahr (10M)",
        "preset3m": "3 Monate",
        "preset6m": "6 Monate",
        "typeEntire": "Ganze Wohnung",
        "typePrivateRoom": "Privatzimmer",
        "typeStudio": "Studio",
        "typeResidence": "Wohnheim",
        "activeFlats": "geprüfte Wohnungen",
        "comingSoon": "Bald verfügbar",
        "livePreview": "Live-Vorschau",
        "localPortals": "Lokale Portale",
        "notifyMe": "Benachrichtigen",
        "topPreviewsTitle": "Top-Vorschauen in Warschau",
        "popularCities": "Beliebte Erasmus-Städte",
        "featuredTitle": "Geprüfte Auswahl in Warschau",
        "featuredSub": "Foto für Foto geprüft • Gesamtpreis inkl. Nebenkosten",
        "filterStreetPlaceholder": "Straße, Bezirk oder Metro filtern…",
        "budget": "Max. Budget",
        "budgetNoLimit": "Kein Limit",
        "rooms": "Zi.",
        "beds": "Betten",
        "allFlats": "Alle",
        "realBedsOnly": "3 Echte Betten",
        "salonOr4": "Wohnzimmer / 4+ Zi.",
        "noCommission": "0% Provision",
        "nearMetro": "≤ 10 Min. Metro",
        "moreFilters": "Mehr Filter",
        "resetFilters": "Zurücksetzen",
        "sortRecommended": "Empfohlen",
        "sortCheapest": "Günstigste",
        "sortBestValue": "Bester €/m²-Wert",
        "sortLargest": "Größte Fläche",
        "sortNearestMetro": "Nächste Metro",
        "viewSplit": "Geteilt",
        "viewGrid": "Raster",
        "viewMap": "Karte",
        "perPerson": "/ Pers. / Mon.",
        "entireFlat": "gesamt / Mon.",
        "estTotalStay": "Gesch. Aufenthalt",
        "verifiedSafe": "Geprüft • 0% Betrugsrisiko",
        "priceValueGreat": "Top-Preis / m²",
        "priceValueGood": "Guter Preis / m²",
        "priceValueFair": "Marktpreis",
        "baseRent": "Kaltmiete",
        "bills": "Nebenkosten",
        "deposit": "Kaution",
        "commission": "Provision",
        "commissionZero": "0 € (Privat)",
        "metroWalk": "Fußweg zur Metro",
        "openListing": "Originalinserat öffnen",
        "streetView": "Street View 360°",
        "compare": "Vergleichen",
        "compareSelected": "Auswahl vergleichen",
        "favorite": "Merken",
        "months": "Monate",
        "days": "Tage",
        "settings": "Einstellungen",
        "language": "Sprache",
        "currency": "Währung",
        "priceDisplay": "Preisanzeige",
        "areaUnit": "Flächeneinheit",
        "mapTheme": "Kartenstil",
        "mapDark": "Dunkel",
        "mapLight": "Hell",
        "reducedMotion": "Animationen reduzieren",
        "exchangeInfo": "Referenzkurs: 1 PLN = 0,2267 EUR",
        "close": "Schließen",
        "previousPhoto": "Vorheriges Foto",
        "nextPhoto": "Nächstes Foto",
        "noResults": "Keine passenden Wohnungen gefunden.",
        "resultsCount": "Ergebnisse",
        "metroOverlay": "M1/M2 Linien",
        "viewDetails": "Details ansehen",
        "scoreBreakdown": "Transparente Bewertung",
        "scoreBeds": "Betten & Zimmer",
        "scorePrice": "Preis vs. Lage",
        "scoreTransport": "Metro-Anbindung",
        "scoreAppliances": "Wasch- & Spülmaschine",
        "scoreSalon": "Wohnbereich",
        "antiScamTitle": "Anti-Betrugs-Check bestanden",
        "antiScamBody": "Aktives Inserat bestätigt, echte Raumfotos, keine verdächtigen Vorauszahlungen.",
        "stayDuration": "Ausgewählte Dauer",
        "filtersBtn": "Filter",
        "backToResults": "Zurück zu Ergebnissen",
        "platformsLbl": "Portale",
        "sortPriceAsc": "Preis: aufsteigend",
        "sortPriceDesc": "Preis: absteigend",
        "allPhotos": "Alle Fotos",
        "locationTitle": "Lage & ÖPNV",
        "featuresTitle": "Ausstattung",
        "liveRefresh": "Live suchen",
        "scrapingMsg": "Suche auf Portalen (OLX, Otodom, Adresowo, Morizon, Gratka, Gethome)…",
        "proratedHint": "Anteilig inkl. Nebenkosten & Provision",
        "minPrice": "Min.",
        "maxPrice": "Max.",
        "areaRangeLbl": "Fläche (m²)",
        "roomsFilterLbl": "Zimmer",
        "anyOpt": "Beliebig",
        "dishwasherLbl": "Spülmaschine",
        "washerLbl": "Waschmaschine",
        "cityNotActiveNotice": "Stadt im europäischen Katalog. Wähle Warschau, um sofort geprüfte Wohnungen zu durchsuchen.",
        "scanningHeadline": "Wohnungen werden gesucht…",
        "scanPhrase1": "Verbindung zu europäischen und lokalen Portalen…",
        "scanPhrase2": "Vergleich von Provisionen, Gebühren und echten Nebenkosten…",
        "scanPhrase3": "Berechnung der anteiligen Kosten für deinen Aufenthalt…",
        "scanPhrase4": "Sortierung der besten verfügbaren Angebote…",
        "comparatorDisclaimer": "FlatEU ist ausschließlich ein Wohnungsvergleich. Es wickelt keine Buchungen oder Zahlungen ab und übernimmt keine Haftung für Inserate externer Portale.",
        "bookingFeeIncluded": "Provisionen & Gebühren inklusive",
        "partnerLinksTitle": "Auch direkt auf lokalen Portalen suchen",
        "descTranslatedTitle": "Übersetzte Beschreibung",
        "descOriginalTitle": "Originaltext",
        "translatingMsg": "Beschreibung wird übersetzt…",
        "availableFromLbl": "Verfügbarkeit",
        "availableNow": "Sofort",
        "autoRoomsHint": "Auto-Min. nach Personen",
        "partnerApisLbl": "Offizielle Partner-APIs (optional)",
        "idealistaKeyLbl": "Idealista API Key",
        "idealistaSecretLbl": "Idealista API Secret",
        "saveKeysBtn": "API-Schlüssel speichern",
        "keysSavedMsg": "Schlüssel auf dem lokalen Server gespeichert",
        "idealistaBlockedNote": "Idealista blockiert automatisierte Abfragen (DataDome). Füge deinen kostenlosen offiziellen Schlüssel von developers.idealista.com hinzu, um es hier zu aktivieren.",
        "quickFiltersLbl": "Schnellfilter",
        "minRoomsLbl": "Mindestanzahl Zimmer",
        "citySearchHint": "Suche jede Stadt in Europa in Echtzeit"
    },
    "it": {
        "langName": "Italiano",
        "skipToMain": "Vai al contenuto principale",
        "brandTag": "Motore Europeo Verificato",
        "navSearch": "Cerca",
        "navExplorer": "Esplora",
        "navFavorites": "Preferiti",
        "navSettings": "Impostazioni",
        "heroEyebrow": "Alloggi verificati in Europa • Anti-truffa",
        "heroTitle": "Trova la tua casa in Europa",
        "heroSubtitle": "Analizziamo i portali locali (Otodom, OLX, Immobiliare…), verifichiamo i letti reali dalle foto e calcoliamo il prezzo esatto a persona.",
        "whereLabel": "Città",
        "wherePlaceholder": "Varsavia, Warszawa, Monaco, Praga…",
        "datesLabel": "Date e durata",
        "checkIn": "Check-in",
        "checkOut": "Check-out",
        "flexibility": "Flessibilità",
        "guestsLabel": "Tipo e persone",
        "propertyType": "Tipo di alloggio",
        "peopleCount": "Persone",
        "splitPerPerson": "Dividi per persona",
        "searchBtn": "Cerca case",
        "flexExact": "Date esatte",
        "flex3": "±3 giorni",
        "flex7": "±7 giorni",
        "flex15": "±15 giorni",
        "flex30": "±1 mese",
        "presetSemester": "Semestre (Feb – Giu)",
        "presetYear": "Anno acc. (10m)",
        "preset3m": "3 mesi",
        "preset6m": "6 mesi",
        "typeEntire": "Intero appartamento",
        "typePrivateRoom": "Stanza privata",
        "typeStudio": "Monolocale",
        "typeResidence": "Residenza",
        "activeFlats": "case verificate",
        "comingSoon": "Prossimamente",
        "livePreview": "Anteprima live",
        "localPortals": "Portali locali",
        "notifyMe": "Avvisami",
        "topPreviewsTitle": "Migliori anteprime a Varsavia",
        "popularCities": "Città Erasmus popolari",
        "featuredTitle": "Selezione verificata a Varsavia",
        "featuredSub": "Controllate foto per foto • Prezzo esatto tutto incluso",
        "filterStreetPlaceholder": "Filtra via, quartiere o metro…",
        "budget": "Budget max",
        "budgetNoLimit": "Nessun limite",
        "rooms": "loc.",
        "beds": "Letti",
        "allFlats": "Tutti",
        "realBedsOnly": "3 Letti Reali",
        "salonOr4": "Soggiorno / 4+ Loc.",
        "noCommission": "0% Commissione",
        "nearMetro": "≤ 10 min Metro",
        "moreFilters": "Altri filtri",
        "resetFilters": "Ripristina",
        "sortRecommended": "Consigliati",
        "sortCheapest": "Più economici",
        "sortBestValue": "Miglior €/m²",
        "sortLargest": "Più grandi",
        "sortNearestMetro": "Più vicini alla metro",
        "viewSplit": "Mista",
        "viewGrid": "Griglia",
        "viewMap": "Mappa",
        "perPerson": "/ pers / mese",
        "entireFlat": "intero / mese",
        "estTotalStay": "Soggiorno st.",
        "verifiedSafe": "Verificato • 0% rischio",
        "priceValueGreat": "Affare zona/m²",
        "priceValueGood": "Buon prezzo / m²",
        "priceValueFair": "Prezzo di mercato",
        "baseRent": "Affitto base",
        "bills": "Spese + utenze",
        "deposit": "Cauzione",
        "commission": "Commissione",
        "commissionZero": "0 € (Privato)",
        "metroWalk": "a piedi dalla metro",
        "openListing": "Apri annuncio originale",
        "streetView": "Street View 360°",
        "compare": "Confronta",
        "compareSelected": "Confronta selezionati",
        "favorite": "Salva",
        "months": "mesi",
        "days": "giorni",
        "settings": "Impostazioni",
        "language": "Lingua",
        "currency": "Valuta",
        "priceDisplay": "Visualizzazione prezzo",
        "areaUnit": "Unità di superficie",
        "mapTheme": "Stile mappa",
        "mapDark": "Scura",
        "mapLight": "Chiara",
        "reducedMotion": "Riduci animazioni",
        "exchangeInfo": "Tasso di cambio: 1 PLN = 0,2267 EUR",
        "close": "Chiudi",
        "previousPhoto": "Foto precedente",
        "nextPhoto": "Foto successiva",
        "noResults": "Nessun appartamento trovato con questi filtri.",
        "resultsCount": "risultati",
        "metroOverlay": "Linee M1/M2",
        "viewDetails": "Vedi dettagli",
        "scoreBreakdown": "Dettaglio punteggio",
        "scoreBeds": "Letti e camere",
        "scorePrice": "Prezzo vs zona",
        "scoreTransport": "Vicinanza metro",
        "scoreAppliances": "Lavatrice e lavastoviglie",
        "scoreSalon": "Soggiorno",
        "antiScamTitle": "Audit anti-truffa superato",
        "antiScamBody": "Annuncio attivo verificato, foto reali coerenti, nessun segnale di anticipo sospetto.",
        "stayDuration": "Durata scelta",
        "filtersBtn": "Filtri",
        "backToResults": "Torna ai risultati",
        "platformsLbl": "Portali",
        "sortPriceAsc": "Prezzo: crescente",
        "sortPriceDesc": "Prezzo: decrescente",
        "allPhotos": "Mostra tutte le foto",
        "locationTitle": "Posizione e trasporti",
        "featuresTitle": "Caratteristiche",
        "liveRefresh": "Aggiorna live",
        "scrapingMsg": "Ricerca sui portali (OLX, Otodom, Adresowo, Morizon, Gratka, Gethome)…",
        "proratedHint": "Proporzionato con spese e commissione",
        "minPrice": "Min.",
        "maxPrice": "Max.",
        "areaRangeLbl": "Superficie (m²)",
        "roomsFilterLbl": "Locali",
        "anyOpt": "Qualsiasi",
        "dishwasherLbl": "Lavastoviglie",
        "washerLbl": "Lavatrice",
        "cityNotActiveNotice": "Città nel catalogo europeo. Seleziona Varsavia per esplorare subito le case verificate.",
        "scanningHeadline": "Ricerca appartamenti…",
        "scanPhrase1": "Connessione ai portali europei e locali…",
        "scanPhrase2": "Confronto di commissioni, tariffe e spese reali…",
        "scanPhrase3": "Calcolo del costo proporzionato al tuo soggiorno…",
        "scanPhrase4": "Classifica delle migliori offerte disponibili…",
        "comparatorDisclaimer": "FlatEU è esclusivamente un comparatore di alloggi. Non gestisce prenotazioni né pagamenti e non è responsabile degli annunci di portali esterni.",
        "bookingFeeIncluded": "Commissioni e spese incluse",
        "partnerLinksTitle": "Cerca anche direttamente sui portali locali",
        "descTranslatedTitle": "Descrizione tradotta",
        "descOriginalTitle": "Testo originale",
        "translatingMsg": "Traduzione della descrizione…",
        "availableFromLbl": "Disponibilità",
        "availableNow": "Immediata",
        "autoRoomsHint": "Min. automatico per ospiti",
        "partnerApisLbl": "API ufficiali dei partner (opzionale)",
        "idealistaKeyLbl": "Idealista API Key",
        "idealistaSecretLbl": "Idealista API Secret",
        "saveKeysBtn": "Salva chiavi API",
        "keysSavedMsg": "Chiavi salvate sul server locale",
        "idealistaBlockedNote": "Idealista blocca la ricerca automatica (DataDome). Aggiungi la tua chiave ufficiale gratuita da developers.idealista.com per attivarlo qui.",
        "quickFiltersLbl": "Filtri rapidi",
        "minRoomsLbl": "Camere minime",
        "citySearchHint": "Cerca qualsiasi città europea in tempo reale"
    },
    "pt": {
        "langName": "Português",
        "skipToMain": "Saltar para o conteúdo principal",
        "brandTag": "Buscador Europeu Verificado",
        "navSearch": "Pesquisar",
        "navExplorer": "Explorar",
        "navFavorites": "Favoritos",
        "navSettings": "Definições",
        "heroEyebrow": "Alojamento verificado na Europa • Anti-fraude",
        "heroTitle": "Encontra a tua casa na Europa",
        "heroSubtitle": "Analisamos portais locais (Otodom, OLX, Idealista…), verificamos camas reais por foto e calculamos o preço exato por pessoa.",
        "whereLabel": "Cidade",
        "wherePlaceholder": "Varsóvia, Warszawa, Munique, Praga…",
        "datesLabel": "Datas e duração",
        "checkIn": "Entrada",
        "checkOut": "Saída",
        "flexibility": "Flexibilidade",
        "guestsLabel": "Tipo e pessoas",
        "propertyType": "Tipo de alojamento",
        "peopleCount": "Pessoas",
        "splitPerPerson": "Dividir preço por pessoa",
        "searchBtn": "Pesquisar casas",
        "flexExact": "Datas exatas",
        "flex3": "±3 dias",
        "flex7": "±7 dias",
        "flex15": "±15 dias",
        "flex30": "±1 mês",
        "presetSemester": "Semestre (Fev – Jun)",
        "presetYear": "Ano letivo (10m)",
        "preset3m": "3 meses",
        "preset6m": "6 meses",
        "typeEntire": "Apartamento inteiro",
        "typePrivateRoom": "Quarto privado",
        "typeStudio": "Estúdio",
        "typeResidence": "Residência",
        "activeFlats": "casas verificadas",
        "comingSoon": "Em breve",
        "livePreview": "Pré-visualização",
        "localPortals": "Portais locais",
        "notifyMe": "Avisar-me",
        "topPreviewsTitle": "Melhores destaques em Varsóvia",
        "popularCities": "Cidades Erasmus populares",
        "featuredTitle": "Seleção verificada em Varsóvia",
        "featuredSub": "Auditados foto a foto • Preço exato com despesas",
        "filterStreetPlaceholder": "Filtrar rua, zona ou metro…",
        "budget": "Orçamento máx.",
        "budgetNoLimit": "Sem limite",
        "rooms": "as.",
        "beds": "Camas",
        "allFlats": "Todos",
        "realBedsOnly": "3 Camas Reais",
        "salonOr4": "Sala / 4+ Assoalhadas",
        "noCommission": "0% Comissão",
        "nearMetro": "≤ 10 min Metro",
        "moreFilters": "Mais filtros",
        "resetFilters": "Limpar filtros",
        "sortRecommended": "Recomendados",
        "sortCheapest": "Mais baratos",
        "sortBestValue": "Melhor €/m²",
        "sortLargest": "Maiores",
        "sortNearestMetro": "Mais perto do metro",
        "viewSplit": "Mista",
        "viewGrid": "Lista",
        "viewMap": "Mapa",
        "perPerson": "/ pess. / mês",
        "entireFlat": "inteiro / mês",
        "estTotalStay": "Estadia est.",
        "verifiedSafe": "Verificado • 0% fraude",
        "priceValueGreat": "Ótimo negócio/m²",
        "priceValueGood": "Bom preço / m²",
        "priceValueFair": "Preço justo",
        "baseRent": "Renda base",
        "bills": "Condomínio + contas",
        "deposit": "Caução",
        "commission": "Comissão",
        "commissionZero": "0 € (Direto)",
        "metroWalk": "a pé até ao metro",
        "openListing": "Abrir anúncio original",
        "streetView": "Street View 360°",
        "compare": "Comparar",
        "compareSelected": "Comparar selecionados",
        "favorite": "Guardar",
        "months": "meses",
        "days": "dias",
        "settings": "Definições",
        "language": "Idioma",
        "currency": "Moeda",
        "priceDisplay": "Exibição de preço",
        "areaUnit": "Unidade de área",
        "mapTheme": "Estilo do mapa",
        "mapDark": "Escuro",
        "mapLight": "Claro",
        "reducedMotion": "Reduzir animações",
        "exchangeInfo": "Taxa de referência: 1 PLN = 0,2267 EUR",
        "close": "Fechar",
        "previousPhoto": "Foto anterior",
        "nextPhoto": "Próxima foto",
        "noResults": "Nenhuma casa corresponde aos filtros.",
        "resultsCount": "resultados",
        "metroOverlay": "Linhas M1/M2",
        "viewDetails": "Ver ficha completa",
        "scoreBreakdown": "Pontuação detalhada",
        "scoreBeds": "Camas e quartos",
        "scorePrice": "Preço vs zona",
        "scoreTransport": "Proximidade ao metro",
        "scoreAppliances": "Máq. lavar roupa e loiça",
        "scoreSalon": "Sala comum",
        "antiScamTitle": "Auditoria anti-fraude aprovada",
        "antiScamBody": "Anúncio ativo confirmado, fotos reais consistentes, sem pedidos suspeitos de pagamento prévio.",
        "stayDuration": "Duração selecionada",
        "filtersBtn": "Filtros",
        "backToResults": "Voltar aos resultados",
        "platformsLbl": "Plataformas",
        "sortPriceAsc": "Preço: menor primeiro",
        "sortPriceDesc": "Preço: maior primeiro",
        "allPhotos": "Ver todas as fotos",
        "locationTitle": "Localização e transportes",
        "featuresTitle": "Características",
        "liveRefresh": "Atualizar",
        "scrapingMsg": "A procurar nos portais (OLX, Otodom, Adresowo, Morizon, Gratka, Gethome)…",
        "proratedHint": "Rateado com despesas e comissão",
        "minPrice": "Mín.",
        "maxPrice": "Máx.",
        "areaRangeLbl": "Área (m²)",
        "roomsFilterLbl": "Assoalhadas",
        "anyOpt": "Qualquer",
        "dishwasherLbl": "Máq. loiça",
        "washerLbl": "Máq. roupa",
        "cityNotActiveNotice": "Cidade no catálogo europeu. Escolhe Varsóvia para ver apartamentos verificados já.",
        "scanningHeadline": "A procurar apartamentos…",
        "scanPhrase1": "A ligar a portais europeus e locais…",
        "scanPhrase2": "A comparar comissões, taxas e despesas reais…",
        "scanPhrase3": "A calcular o custo proporcional para a tua estadia…",
        "scanPhrase4": "A ordenar as melhores ofertas disponíveis…",
        "comparatorDisclaimer": "A FlatEU é exclusivamente um comparador de alojamento. Não processa reservas nem pagamentos e não se responsabiliza por anúncios de portais externos.",
        "bookingFeeIncluded": "Comissões e taxas incluídas",
        "partnerLinksTitle": "Pesquisar também diretamente nos portais locais",
        "descTranslatedTitle": "Descrição traduzida",
        "descOriginalTitle": "Texto original",
        "translatingMsg": "A traduzir descrição…",
        "availableFromLbl": "Disponibilidade",
        "availableNow": "Imediata",
        "autoRoomsHint": "Mín. automático por pessoas",
        "partnerApisLbl": "APIs oficiais de parceiros (opcional)",
        "idealistaKeyLbl": "Idealista API Key",
        "idealistaSecretLbl": "Idealista API Secret",
        "saveKeysBtn": "Guardar chaves API",
        "keysSavedMsg": "Chaves guardadas no servidor local",
        "idealistaBlockedNote": "O Idealista bloqueia pesquisas automáticas (DataDome). Adiciona a tua chave oficial gratuita de developers.idealista.com para o ativares aqui.",
        "quickFiltersLbl": "Filtros rápidos",
        "minRoomsLbl": "Quartos mínimos",
        "citySearchHint": "Pesquisa qualquer cidade europeia em tempo real"
    },
    "nl": {
        "langName": "Nederlands",
        "skipToMain": "Ga naar hoofdinhoud",
        "brandTag": "Geverifieerde Europese Woningzoeker",
        "navSearch": "Zoeken",
        "navExplorer": "Ontdekken",
        "navFavorites": "Bewaard",
        "navSettings": "Instellingen",
        "heroEyebrow": "Gecontroleerde woningen in Europa • Anti-oplichting",
        "heroTitle": "Vind jouw woning in Europa",
        "heroSubtitle": "We scannen lokale portals (Otodom, OLX, Funda…), controleren echte bedden op foto's en berekenen de exacte prijs per persoon.",
        "whereLabel": "Stad",
        "wherePlaceholder": "Warschau, Warszawa, München, Praag…",
        "datesLabel": "Data & verblijf",
        "checkIn": "Check-in",
        "checkOut": "Check-out",
        "flexibility": "Flexibiliteit",
        "guestsLabel": "Type & personen",
        "propertyType": "Woningtype",
        "peopleCount": "Personen",
        "splitPerPerson": "Deel prijs per persoon",
        "searchBtn": "Zoek woningen",
        "flexExact": "Exacte data",
        "flex3": "±3 dagen",
        "flex7": "±7 dagen",
        "flex15": "±15 dagen",
        "flex30": "±1 maand",
        "presetSemester": "Semester (Feb – Jun)",
        "presetYear": "Studiejaar (10m)",
        "preset3m": "3 maanden",
        "preset6m": "6 maanden",
        "typeEntire": "Geheel appartement",
        "typePrivateRoom": "Privékamer",
        "typeStudio": "Studio",
        "typeResidence": "Studentenflat",
        "activeFlats": "gecontroleerde woningen",
        "comingSoon": "Binnenkort",
        "livePreview": "Live voorbeeld",
        "localPortals": "Lokale portals",
        "notifyMe": "Seintje geven",
        "topPreviewsTitle": "Top geverifieerd in Warschau",
        "popularCities": "Populaire Erasmus-steden",
        "featuredTitle": "Gecontroleerde selectie in Warschau",
        "featuredSub": "Foto voor foto gecontroleerd • Inclusief vaste lasten",
        "filterStreetPlaceholder": "Filter straat, wijk of metro…",
        "budget": "Max. budget",
        "budgetNoLimit": "Geen limiet",
        "rooms": "kam.",
        "beds": "Bedden",
        "allFlats": "Alle",
        "realBedsOnly": "3 Echte Bedden",
        "salonOr4": "Woonkamer / 4+ Kam.",
        "noCommission": "0% Makelaarskosten",
        "nearMetro": "≤ 10 min Metro",
        "moreFilters": "Meer filters",
        "resetFilters": "Reset filters",
        "sortRecommended": "Aanbevolen",
        "sortCheapest": "Goedkoopste",
        "sortBestValue": "Beste €/m²",
        "sortLargest": "Grootste",
        "sortNearestMetro": "Dichtst bij metro",
        "viewSplit": "Gesplitst",
        "viewGrid": "Raster",
        "viewMap": "Kaart",
        "perPerson": "/ pers. / mnd",
        "entireFlat": "totaal / mnd",
        "estTotalStay": "Gesch. verblijf",
        "verifiedSafe": "Geverifieerd • 0% fraude",
        "priceValueGreat": "Topdeal / m²",
        "priceValueGood": "Goede prijs / m²",
        "priceValueFair": "Marktprijs",
        "baseRent": "Kale huur",
        "bills": "Service + G/W/E",
        "deposit": "Borg",
        "commission": "Courtage",
        "commissionZero": "€0 (Direct)",
        "metroWalk": "lopen naar metro",
        "openListing": "Open originele advertentie",
        "streetView": "Street View 360°",
        "compare": "Vergelijken",
        "compareSelected": "Vergelijk selectie",
        "favorite": "Bewaren",
        "months": "maanden",
        "days": "dagen",
        "settings": "Instellingen",
        "language": "Taal",
        "currency": "Valuta",
        "priceDisplay": "Prijsweergave",
        "areaUnit": "Oppervlakte-eenheid",
        "mapTheme": "Kaartstijl",
        "mapDark": "Donker",
        "mapLight": "Licht",
        "reducedMotion": "Minder animaties",
        "exchangeInfo": "Wisselkoers: 1 PLN = 0,2267 EUR",
        "close": "Sluiten",
        "previousPhoto": "Vorige foto",
        "nextPhoto": "Volgende foto",
        "noResults": "Geen woningen gevonden met deze filters.",
        "resultsCount": "resultaten",
        "metroOverlay": "M1/M2 Lijnen",
        "viewDetails": "Bekijk details",
        "scoreBreakdown": "Transparante score",
        "scoreBeds": "Bedden & kamers",
        "scorePrice": "Prijs vs. wijk",
        "scoreTransport": "Metro-afstand",
        "scoreAppliances": "Wasmachine & vaatwasser",
        "scoreSalon": "Woonkamer",
        "antiScamTitle": "Anti-oplichting check geslaagd",
        "antiScamBody": "Actieve advertentie bevestigd, consistente foto's, geen verdachte vooruitbetalingen.",
        "stayDuration": "Geselecteerd verblijf",
        "filtersBtn": "Filters",
        "backToResults": "Terug naar resultaten",
        "platformsLbl": "Portals",
        "sortPriceAsc": "Prijs: laag naar hoog",
        "sortPriceDesc": "Prijs: hoog naar laag",
        "allPhotos": "Alle foto's",
        "locationTitle": "Locatie & OV",
        "featuresTitle": "Kenmerken",
        "liveRefresh": "Live zoeken",
        "scrapingMsg": "Zoeken op portals (OLX, Otodom, Adresowo, Morizon, Gratka, Gethome)…",
        "proratedHint": "Naar rato incl. lasten & courtage",
        "minPrice": "Min.",
        "maxPrice": "Max.",
        "areaRangeLbl": "Oppervlakte (m²)",
        "roomsFilterLbl": "Kamers",
        "anyOpt": "Alle",
        "dishwasherLbl": "Vaatwasser",
        "washerLbl": "Wasmachine",
        "cityNotActiveNotice": "Stad in onze Europese catalogus. Kies Warschau om direct gecontroleerde woningen te bekijken.",
        "scanningHeadline": "Woningen zoeken…",
        "scanPhrase1": "Verbinding maken met Europese en lokale portals…",
        "scanPhrase2": "Vergelijken van courtage, kosten en echte lasten…",
        "scanPhrase3": "Berekenen van de kosten naar rato voor jouw verblijf…",
        "scanPhrase4": "Rangschikken van de beste beschikbare aanbiedingen…",
        "comparatorDisclaimer": "FlatEU is uitsluitend een woningvergelijker. Het verwerkt geen boekingen of betalingen en is niet verantwoordelijk voor advertenties van externe portals.",
        "bookingFeeIncluded": "Courtage & kosten inbegrepen",
        "partnerLinksTitle": "Zoek ook rechtstreeks op lokale portals",
        "descTranslatedTitle": "Vertaalde beschrijving",
        "descOriginalTitle": "Originele tekst",
        "translatingMsg": "Beschrijving vertalen…",
        "availableFromLbl": "Beschikbaarheid",
        "availableNow": "Per direct",
        "autoRoomsHint": "Auto-min. o.b.v. personen",
        "partnerApisLbl": "Officiële partner-API's (optioneel)",
        "idealistaKeyLbl": "Idealista API Key",
        "idealistaSecretLbl": "Idealista API Secret",
        "saveKeysBtn": "API-sleutels opslaan",
        "keysSavedMsg": "Sleutels opgeslagen op lokale server",
        "idealistaBlockedNote": "Idealista blokkeert automatisch scrapen (DataDome). Voeg je gratis officiële sleutel van developers.idealista.com toe om het hier te activeren.",
        "quickFiltersLbl": "Snelle filters",
        "minRoomsLbl": "Minimaal aantal kamers",
        "citySearchHint": "Zoek elke stad in Europa in realtime"
    }
}

# Validate all locales share exact key set
base_keys = set(LOCALES["es"].keys())
for code, d in LOCALES.items():
    assert set(d.keys()) == base_keys, f"Key mismatch in locale {code}: {base_keys ^ set(d.keys())}"
    with open(f"flatpulse-app/locales/{code}.json", "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)

# 2. 80 EUROPEAN CITIES ACROSS 32 COUNTRIES (searchable in English, native name, and all 8 UI languages)
PL_PORTALS = ["HousingAnywhere", "Pepe Housing", "Otodom", "OLX", "Adresowo", "Morizon", "Gratka", "Gethome", "Spotahome", "Uniplaces", "Flatio", "Erasmusu"]
EU_CORE = ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu"]
ES_PORTALS = ["Fotocasa", "Pisos.com", "Wunderflats", "Spotahome", "Uniplaces", "Flatio", "HousingAnywhere", "Idealista"]

CITIES = [
    # Poland (PL)
    {"id":"warsaw","cc":"PL","flag":"🇵🇱","lat":52.2297,"lng":21.0122,"active":True,"flatCount":0,"avgPriceEur":365,"portals":PL_PORTALS,"en":"Warsaw","native":"Warszawa","names":{"es":"Varsovia","en":"Warsaw","pl":"Warszawa","fr":"Varsovie","de":"Warschau","it":"Varsavia","pt":"Varsóvia","nl":"Warschau"},"aliases":["Wawa"]},
    {"id":"krakow","cc":"PL","flag":"🇵🇱","lat":50.0647,"lng":19.9450,"active":True,"flatCount":0,"avgPriceEur":350,"portals":PL_PORTALS,"en":"Krakow","native":"Kraków","names":{"es":"Cracovia","en":"Krakow","pl":"Kraków","fr":"Cracovie","de":"Krakau","it":"Cracovia","pt":"Cracóvia","nl":"Krakau"},"aliases":["Cracow"]},
    {"id":"wroclaw","cc":"PL","flag":"🇵🇱","lat":51.1079,"lng":17.0385,"active":True,"flatCount":0,"avgPriceEur":340,"portals":PL_PORTALS,"en":"Wroclaw","native":"Wrocław","names":{"es":"Breslavia","en":"Wroclaw","pl":"Wrocław","fr":"Wrocław","de":"Breslau","it":"Breslavia","pt":"Breslávia","nl":"Wrocław"},"aliases":[]},
    {"id":"gdansk","cc":"PL","flag":"🇵🇱","lat":54.3520,"lng":18.6466,"active":True,"flatCount":0,"avgPriceEur":345,"portals":PL_PORTALS,"en":"Gdansk","native":"Gdańsk","names":{"es":"Gdansk","en":"Gdansk","pl":"Gdańsk","fr":"Gdańsk","de":"Danzig","it":"Danzica","pt":"Gdansk","nl":"Gdansk"},"aliases":[]},
    {"id":"poznan","cc":"PL","flag":"🇵🇱","lat":52.4064,"lng":16.9252,"active":True,"flatCount":0,"avgPriceEur":320,"portals":PL_PORTALS,"en":"Poznan","native":"Poznań","names":{"es":"Poznan","en":"Poznan","pl":"Poznań","fr":"Poznań","de":"Posen","it":"Poznań","pt":"Poznan","nl":"Poznań"},"aliases":[]},
    {"id":"lodz","cc":"PL","flag":"🇵🇱","lat":51.7592,"lng":19.4560,"active":True,"flatCount":0,"avgPriceEur":285,"portals":PL_PORTALS,"en":"Lodz","native":"Łódź","names":{"es":"Lodz","en":"Lodz","pl":"Łódź","fr":"Łódź","de":"Lodsch","it":"Łódź","pt":"Lodz","nl":"Łódź"},"aliases":[]},
    # Spain (ES)
    {"id":"madrid","cc":"ES","flag":"🇪🇸","lat":40.4168,"lng":-3.7038,"active":True,"flatCount":0,"avgPriceEur":520,"portals":ES_PORTALS,"en":"Madrid","native":"Madrid","names":{"es":"Madrid","en":"Madrid","pl":"Madryt","fr":"Madrid","de":"Madrid","it":"Madrid","pt":"Madrid","nl":"Madrid"},"aliases":[]},
    {"id":"barcelona","cc":"ES","flag":"🇪🇸","lat":41.3874,"lng":2.1686,"active":True,"flatCount":0,"avgPriceEur":560,"portals":ES_PORTALS+["Badi"],"en":"Barcelona","native":"Barcelona","names":{"es":"Barcelona","en":"Barcelona","pl":"Barcelona","fr":"Barcelone","de":"Barcelona","it":"Barcellona","pt":"Barcelona","nl":"Barcelona"},"aliases":["BCN"]},
    {"id":"valencia","cc":"ES","flag":"🇪🇸","lat":39.4699,"lng":-0.3763,"active":True,"flatCount":0,"avgPriceEur":390,"portals":ES_PORTALS,"en":"Valencia","native":"València","names":{"es":"Valencia","en":"Valencia","pl":"Walencja","fr":"Valence","de":"Valencia","it":"Valencia","pt":"Valência","nl":"Valencia"},"aliases":[]},
    {"id":"sevilla","cc":"ES","flag":"🇪🇸","lat":37.3891,"lng":-5.9845,"active":True,"flatCount":0,"avgPriceEur":360,"portals":ES_PORTALS,"en":"Seville","native":"Sevilla","names":{"es":"Sevilla","en":"Seville","pl":"Sewilla","fr":"Séville","de":"Sevilla","it":"Siviglia","pt":"Sevilha","nl":"Sevilla"},"aliases":[]},
    {"id":"granada","cc":"ES","flag":"🇪🇸","lat":37.1773,"lng":-3.5986,"active":True,"flatCount":0,"avgPriceEur":290,"portals":ES_PORTALS,"en":"Granada","native":"Granada","names":{"es":"Granada","en":"Granada","pl":"Grenada","fr":"Grenade","de":"Granada","it":"Granada","pt":"Granada","nl":"Granada"},"aliases":[]},
    {"id":"malaga","cc":"ES","flag":"🇪🇸","lat":36.7213,"lng":-4.4214,"active":True,"flatCount":0,"avgPriceEur":410,"portals":ES_PORTALS,"en":"Malaga","native":"Málaga","names":{"es":"Málaga","en":"Malaga","pl":"Malaga","fr":"Malaga","de":"Málaga","it":"Malaga","pt":"Málaga","nl":"Málaga"},"aliases":[]},
    {"id":"bilbao","cc":"ES","flag":"🇪🇸","lat":43.2630,"lng":-2.9350,"active":True,"flatCount":0,"avgPriceEur":440,"portals":ES_PORTALS,"en":"Bilbao","native":"Bilbao / Bilbo","names":{"es":"Bilbao","en":"Bilbao","pl":"Bilbao","fr":"Bilbao","de":"Bilbao","it":"Bilbao","pt":"Bilbau","nl":"Bilbao"},"aliases":[]},
    {"id":"salamanca","cc":"ES","flag":"🇪🇸","lat":40.9701,"lng":-5.6635,"active":True,"flatCount":0,"avgPriceEur":280,"portals":ES_PORTALS,"en":"Salamanca","native":"Salamanca","names":{"es":"Salamanca","en":"Salamanca","pl":"Salamanka","fr":"Salamanque","de":"Salamanca","it":"Salamanca","pt":"Salamanca","nl":"Salamanca"},"aliases":[]},
    {"id":"zaragoza","cc":"ES","flag":"🇪🇸","lat":41.6488,"lng":-0.8891,"active":True,"flatCount":0,"avgPriceEur":320,"portals":ES_PORTALS,"en":"Zaragoza","native":"Zaragoza","names":{"es":"Zaragoza","en":"Zaragoza","pl":"Saragossa","fr":"Saragosse","de":"Saragossa","it":"Saragozza","pt":"Saragoça","nl":"Zaragoza"},"aliases":[]},
    # Italy (IT)
    {"id":"milan","cc":"IT","flag":"🇮🇹","lat":45.4642,"lng":9.1900,"active":True,"flatCount":0,"avgPriceEur":620,"portals":EU_CORE+["Tecnocasa","Wunderflats","Immobiliare.it","Idealista IT","Subito"],"en":"Milan","native":"Milano","names":{"es":"Milán","en":"Milan","pl":"Mediolan","fr":"Milan","de":"Mailand","it":"Milano","pt":"Milão","nl":"Milaan"},"aliases":[]},
    {"id":"rome","cc":"IT","flag":"🇮🇹","lat":41.9028,"lng":12.4964,"active":True,"flatCount":0,"avgPriceEur":540,"portals":EU_CORE+["Tecnocasa","Wunderflats","Immobiliare.it","Idealista IT","Subito"],"en":"Rome","native":"Roma","names":{"es":"Roma","en":"Rome","pl":"Rzym","fr":"Rome","de":"Rom","it":"Roma","pt":"Roma","nl":"Rome"},"aliases":[]},
    {"id":"bologna","cc":"IT","flag":"🇮🇹","lat":44.4949,"lng":11.3426,"active":True,"flatCount":0,"avgPriceEur":480,"portals":EU_CORE+["Tecnocasa","Wunderflats","Immobiliare.it","Idealista IT","Subito","Bakeca"],"en":"Bologna","native":"Bologna","names":{"es":"Bolonia","en":"Bologna","pl":"Bolonia","fr":"Bologne","de":"Bologna","it":"Bologna","pt":"Bolonha","nl":"Bologna"},"aliases":[]},
    {"id":"florence","cc":"IT","flag":"🇮🇹","lat":43.7696,"lng":11.2558,"active":True,"flatCount":0,"avgPriceEur":510,"portals":EU_CORE+["Tecnocasa","Wunderflats","Immobiliare.it","Idealista IT","Subito"],"en":"Florence","native":"Firenze","names":{"es":"Florencia","en":"Florence","pl":"Florencja","fr":"Florence","de":"Florenz","it":"Firenze","pt":"Florença","nl":"Florence"},"aliases":[]},
    {"id":"turin","cc":"IT","flag":"🇮🇹","lat":45.0703,"lng":7.6869,"active":True,"flatCount":0,"avgPriceEur":420,"portals":EU_CORE+["Tecnocasa","Wunderflats","Immobiliare.it","Idealista IT","Subito"],"en":"Turin","native":"Torino","names":{"es":"Turín","en":"Turin","pl":"Turyn","fr":"Turin","de":"Turin","it":"Torino","pt":"Turim","nl":"Turijn"},"aliases":[]},
    {"id":"naples","cc":"IT","flag":"🇮🇹","lat":40.8518,"lng":14.2681,"active":True,"flatCount":0,"avgPriceEur":390,"portals":EU_CORE+["Tecnocasa","Wunderflats","Immobiliare.it","Idealista IT","Subito"],"en":"Naples","native":"Napoli","names":{"es":"Nápoles","en":"Naples","pl":"Neapol","fr":"Naples","de":"Neapel","it":"Napoli","pt":"Nápoles","nl":"Napels"},"aliases":[]},
    {"id":"padua","cc":"IT","flag":"🇮🇹","lat":45.4064,"lng":11.8768,"active":True,"flatCount":0,"avgPriceEur":400,"portals":EU_CORE+["Tecnocasa","Wunderflats","Immobiliare.it","Idealista IT","Subito"],"en":"Padua","native":"Padova","names":{"es":"Padua","en":"Padua","pl":"Padwa","fr":"Padoue","de":"Padua","it":"Padova","pt":"Pádua","nl":"Padua"},"aliases":[]},
    {"id":"venice","cc":"IT","flag":"🇮🇹","lat":45.4408,"lng":12.3155,"active":True,"flatCount":0,"avgPriceEur":530,"portals":EU_CORE+["Tecnocasa","Wunderflats","Immobiliare.it","Idealista IT","Subito"],"en":"Venice","native":"Venezia","names":{"es":"Venecia","en":"Venice","pl":"Wenecja","fr":"Venise","de":"Venedig","it":"Venezia","pt":"Veneza","nl":"Venetië"},"aliases":[]},
    {"id":"pisa","cc":"IT","flag":"🇮🇹","lat":43.7228,"lng":10.4017,"active":True,"flatCount":0,"avgPriceEur":385,"portals":EU_CORE+["Tecnocasa","Wunderflats","Immobiliare.it","Idealista IT","Subito"],"en":"Pisa","native":"Pisa","names":{"es":"Pisa","en":"Pisa","pl":"Piza","fr":"Pise","de":"Pisa","it":"Pisa","pt":"Pisa","nl":"Pisa"},"aliases":[]},
    # Germany (DE)
    {"id":"berlin","cc":"DE","flag":"🇩🇪","lat":52.5200,"lng":13.4050,"active":True,"flatCount":0,"avgPriceEur":580,"portals":EU_CORE+["Wunderflats","Kleinanzeigen","Immowelt","WG-Gesucht","ImmoScout24"],"en":"Berlin","native":"Berlin","names":{"es":"Berlín","en":"Berlin","pl":"Berlin","fr":"Berlin","de":"Berlin","it":"Berlino","pt":"Berlim","nl":"Berlijn"},"aliases":[]},
    {"id":"munich","cc":"DE","flag":"🇩🇪","lat":48.1351,"lng":11.5820,"active":True,"flatCount":0,"avgPriceEur":680,"portals":EU_CORE+["Wunderflats","Kleinanzeigen","Immowelt","WG-Gesucht","ImmoScout24"],"en":"Munich","native":"München","names":{"es":"Múnich","en":"Munich","pl":"Monachium","fr":"Munich","de":"München","it":"Monaco di Baviera","pt":"Munique","nl":"München"},"aliases":["Munchen"]},
    {"id":"cologne","cc":"DE","flag":"🇩🇪","lat":50.9375,"lng":6.9603,"active":True,"flatCount":0,"avgPriceEur":510,"portals":EU_CORE+["Wunderflats","Kleinanzeigen","Immowelt","WG-Gesucht","ImmoScout24"],"en":"Cologne","native":"Köln","names":{"es":"Colonia","en":"Cologne","pl":"Kolonia","fr":"Cologne","de":"Köln","it":"Colonia","pt":"Colónia","nl":"Keulen"},"aliases":["Koln"]},
    {"id":"hamburg","cc":"DE","flag":"🇩🇪","lat":53.5511,"lng":9.9937,"active":True,"flatCount":0,"avgPriceEur":540,"portals":EU_CORE+["Wunderflats","Kleinanzeigen","Immowelt","WG-Gesucht","ImmoScout24"],"en":"Hamburg","native":"Hamburg","names":{"es":"Hamburgo","en":"Hamburg","pl":"Hamburg","fr":"Hambourg","de":"Hamburg","it":"Amburgo","pt":"Hamburgo","nl":"Hamburg"},"aliases":[]},
    {"id":"frankfurt","cc":"DE","flag":"🇩🇪","lat":50.1109,"lng":8.6821,"active":True,"flatCount":0,"avgPriceEur":560,"portals":EU_CORE+["Wunderflats","Kleinanzeigen","Immowelt","WG-Gesucht","ImmoScout24"],"en":"Frankfurt","native":"Frankfurt am Main","names":{"es":"Fráncfort","en":"Frankfurt","pl":"Frankfurt","fr":"Francfort","de":"Frankfurt","it":"Francoforte","pt":"Frankfurt","nl":"Frankfurt"},"aliases":[]},
    {"id":"heidelberg","cc":"DE","flag":"🇩🇪","lat":49.3988,"lng":8.6724,"active":True,"flatCount":0,"avgPriceEur":470,"portals":EU_CORE+["Wunderflats","Kleinanzeigen","Immowelt","WG-Gesucht","ImmoScout24"],"en":"Heidelberg","native":"Heidelberg","names":{"es":"Heidelberg","en":"Heidelberg","pl":"Heidelberg","fr":"Heidelberg","de":"Heidelberg","it":"Heidelberg","pt":"Heidelberg","nl":"Heidelberg"},"aliases":[]},
    {"id":"leipzig","cc":"DE","flag":"🇩🇪","lat":51.3397,"lng":12.3731,"active":True,"flatCount":0,"avgPriceEur":390,"portals":EU_CORE+["Wunderflats","Kleinanzeigen","Immowelt","WG-Gesucht","ImmoScout24"],"en":"Leipzig","native":"Leipzig","names":{"es":"Leipzig","en":"Leipzig","pl":"Lipsk","fr":"Leipzig","de":"Leipzig","it":"Lipsia","pt":"Leipzig","nl":"Leipzig"},"aliases":[]},
    {"id":"stuttgart","cc":"DE","flag":"🇩🇪","lat":48.7758,"lng":9.1829,"active":True,"flatCount":0,"avgPriceEur":590,"portals":EU_CORE+["Wunderflats","Kleinanzeigen","Immowelt","WG-Gesucht","ImmoScout24"],"en":"Stuttgart","native":"Stuttgart","names":{"es":"Stuttgart","en":"Stuttgart","pl":"Stuttgart","fr":"Stuttgart","de":"Stuttgart","it":"Stoccarda","pt":"Estugarda","nl":"Stuttgart"},"aliases":[]},
    # France (FR)
    {"id":"paris","cc":"FR","flag":"🇫🇷","lat":48.8566,"lng":2.3522,"active":True,"flatCount":0,"avgPriceEur":740,"portals":EU_CORE+["Bien'ici","Leboncoin","SeLoger","PAP","La Carte des Colocs"],"en":"Paris","native":"Paris","names":{"es":"París","en":"Paris","pl":"Paryż","fr":"Paris","de":"Paris","it":"Parigi","pt":"Paris","nl":"Parijs"},"aliases":[]},
    {"id":"lyon","cc":"FR","flag":"🇫🇷","lat":45.7640,"lng":4.8357,"active":True,"flatCount":0,"avgPriceEur":490,"portals":EU_CORE+["Bien'ici","Leboncoin","SeLoger","La Carte des Colocs"],"en":"Lyon","native":"Lyon","names":{"es":"Lyon","en":"Lyon","pl":"Lyon","fr":"Lyon","de":"Lyon","it":"Lione","pt":"Lyon","nl":"Lyon"},"aliases":[]},
    {"id":"toulouse","cc":"FR","flag":"🇫🇷","lat":43.6047,"lng":1.4442,"active":True,"flatCount":0,"avgPriceEur":430,"portals":EU_CORE+["Bien'ici","Leboncoin","SeLoger","PAP"],"en":"Toulouse","native":"Toulouse","names":{"es":"Toulouse","en":"Toulouse","pl":"Tuluza","fr":"Toulouse","de":"Toulouse","it":"Tolosa","pt":"Toulouse","nl":"Toulouse"},"aliases":[]},
    {"id":"bordeaux","cc":"FR","flag":"🇫🇷","lat":44.8378,"lng":-0.5792,"active":True,"flatCount":0,"avgPriceEur":470,"portals":EU_CORE+["Bien'ici","Leboncoin","SeLoger","PAP"],"en":"Bordeaux","native":"Bordeaux","names":{"es":"Burdeos","en":"Bordeaux","pl":"Bordeaux","fr":"Bordeaux","de":"Bordeaux","it":"Bordeaux","pt":"Bordéus","nl":"Bordeaux"},"aliases":[]},
    {"id":"marseille","cc":"FR","flag":"🇫🇷","lat":43.2965,"lng":5.3698,"active":True,"flatCount":0,"avgPriceEur":460,"portals":EU_CORE+["Bien'ici","Leboncoin","SeLoger","PAP"],"en":"Marseille","native":"Marseille","names":{"es":"Marsella","en":"Marseille","pl":"Marsylia","fr":"Marseille","de":"Marseille","it":"Marsiglia","pt":"Marselha","nl":"Marseille"},"aliases":[]},
    {"id":"lille","cc":"FR","flag":"🇫🇷","lat":50.6292,"lng":3.0573,"active":True,"flatCount":0,"avgPriceEur":440,"portals":EU_CORE+["Bien'ici","Leboncoin","SeLoger","La Carte des Colocs"],"en":"Lille","native":"Lille","names":{"es":"Lille","en":"Lille","pl":"Lille","fr":"Lille","de":"Lille","it":"Lilla","pt":"Lille","nl":"Rijsel"},"aliases":[]},
    {"id":"montpellier","cc":"FR","flag":"🇫🇷","lat":43.6108,"lng":3.8767,"active":True,"flatCount":0,"avgPriceEur":420,"portals":EU_CORE+["Bien'ici","Leboncoin","SeLoger","La Carte des Colocs"],"en":"Montpellier","native":"Montpellier","names":{"es":"Montpellier","en":"Montpellier","pl":"Montpellier","fr":"Montpellier","de":"Montpellier","it":"Montpellier","pt":"Montpellier","nl":"Montpellier"},"aliases":[]},
    # Portugal (PT)
    {"id":"lisbon","cc":"PT","flag":"🇵🇹","lat":38.7223,"lng":-9.1393,"active":True,"flatCount":0,"avgPriceEur":510,"portals":EU_CORE+["Imovirtual","Casa Sapo","Idealista PT","OLX PT"],"en":"Lisbon","native":"Lisboa","names":{"es":"Lisboa","en":"Lisbon","pl":"Lizbona","fr":"Lisbonne","de":"Lissabon","it":"Lisbona","pt":"Lisboa","nl":"Lissabon"},"aliases":[]},
    {"id":"porto","cc":"PT","flag":"🇵🇹","lat":41.1579,"lng":-8.6291,"active":True,"flatCount":0,"avgPriceEur":420,"portals":EU_CORE+["Imovirtual","Casa Sapo","Idealista PT","OLX PT"],"en":"Porto","native":"Porto","names":{"es":"Oporto","en":"Porto","pl":"Porto","fr":"Porto","de":"Porto","it":"Porto","pt":"Porto","nl":"Porto"},"aliases":[]},
    {"id":"coimbra","cc":"PT","flag":"🇵🇹","lat":40.2033,"lng":-8.4103,"active":True,"flatCount":0,"avgPriceEur":320,"portals":EU_CORE+["Imovirtual","Casa Sapo","Idealista PT"],"en":"Coimbra","native":"Coimbra","names":{"es":"Coímbra","en":"Coimbra","pl":"Coimbra","fr":"Coimbra","de":"Coimbra","it":"Coimbra","pt":"Coimbra","nl":"Coimbra"},"aliases":[]},
    # Czechia (CZ)
    {"id":"prague","cc":"CZ","flag":"🇨🇿","lat":50.0755,"lng":14.4378,"active":True,"flatCount":0,"avgPriceEur":430,"portals":EU_CORE+["Sreality","Bezrealitky","UlovDomov"],"en":"Prague","native":"Praha","names":{"es":"Praga","en":"Prague","pl":"Praga","fr":"Prague","de":"Prag","it":"Praga","pt":"Praga","nl":"Praag"},"aliases":[]},
    {"id":"brno","cc":"CZ","flag":"🇨🇿","lat":49.1951,"lng":16.6068,"active":True,"flatCount":0,"avgPriceEur":350,"portals":EU_CORE+["Sreality","Bezrealitky","UlovDomov"],"en":"Brno","native":"Brno","names":{"es":"Brno","en":"Brno","pl":"Brno","fr":"Brno","de":"Brünn","it":"Brno","pt":"Brno","nl":"Brno"},"aliases":[]},
    # Netherlands (NL)
    {"id":"amsterdam","cc":"NL","flag":"🇳🇱","lat":52.3676,"lng":4.9041,"active":True,"flatCount":0,"avgPriceEur":790,"portals":EU_CORE+["Huurwoningen","Funda","Pararius","Kamernet"],"en":"Amsterdam","native":"Amsterdam","names":{"es":"Ámsterdam","en":"Amsterdam","pl":"Amsterdam","fr":"Amsterdam","de":"Amsterdam","it":"Amsterdam","pt":"Amesterdão","nl":"Amsterdam"},"aliases":[]},
    {"id":"utrecht","cc":"NL","flag":"🇳🇱","lat":52.0907,"lng":5.1214,"active":True,"flatCount":0,"avgPriceEur":650,"portals":EU_CORE+["Huurwoningen","Funda","Pararius","Kamernet"],"en":"Utrecht","native":"Utrecht","names":{"es":"Utrecht","en":"Utrecht","pl":"Utrecht","fr":"Utrecht","de":"Utrecht","it":"Utrecht","pt":"Utreque","nl":"Utrecht"},"aliases":[]},
    {"id":"groningen","cc":"NL","flag":"🇳🇱","lat":53.2194,"lng":6.5665,"active":True,"flatCount":0,"avgPriceEur":540,"portals":EU_CORE+["Huurwoningen","Funda","Pararius","Kamernet"],"en":"Groningen","native":"Groningen","names":{"es":"Groninga","en":"Groningen","pl":"Groningen","fr":"Groningue","de":"Groningen","it":"Groninga","pt":"Groninga","nl":"Groningen"},"aliases":[]},
    # Belgium (BE)
    {"id":"brussels","cc":"BE","flag":"🇧🇪","lat":50.8503,"lng":4.3517,"active":True,"flatCount":0,"avgPriceEur":550,"portals":EU_CORE+["Immoweb","Zimmo","BruKot"],"en":"Brussels","native":"Bruxelles / Brussel","names":{"es":"Bruselas","en":"Brussels","pl":"Bruksela","fr":"Bruxelles","de":"Brüssel","it":"Bruxelles","pt":"Bruxelas","nl":"Brussel"},"aliases":[]},
    {"id":"ghent","cc":"BE","flag":"🇧🇪","lat":51.0543,"lng":3.7174,"active":True,"flatCount":0,"avgPriceEur":480,"portals":EU_CORE+["Immoweb","Zimmo","Kotweb"],"en":"Ghent","native":"Gent","names":{"es":"Gante","en":"Ghent","pl":"Gandawa","fr":"Gand","de":"Gent","it":"Gand","pt":"Gante","nl":"Gent"},"aliases":[]},
    {"id":"leuven","cc":"BE","flag":"🇧🇪","lat":50.8798,"lng":4.7005,"active":True,"flatCount":0,"avgPriceEur":470,"portals":EU_CORE+["Immoweb","Kotwijs"],"en":"Leuven","native":"Leuven","names":{"es":"Lovaina","en":"Leuven","pl":"Leuven","fr":"Louvain","de":"Löwen","it":"Lovanio","pt":"Lovaina","nl":"Leuven"},"aliases":[]},
    # Austria (AT)
    {"id":"vienna","cc":"AT","flag":"🇦🇹","lat":48.2082,"lng":16.3738,"active":True,"flatCount":0,"avgPriceEur":530,"portals":EU_CORE+["Willhaben","ImmoScout24 AT","WG-Gesucht"],"en":"Vienna","native":"Wien","names":{"es":"Viena","en":"Vienna","pl":"Wiedeń","fr":"Vienne","de":"Wien","it":"Vienna","pt":"Viena","nl":"Wenen"},"aliases":[]},
    # Hungary (HU)
    {"id":"budapest","cc":"HU","flag":"🇭🇺","lat":47.4979,"lng":19.0402,"active":True,"flatCount":0,"avgPriceEur":340,"portals":EU_CORE+["Alberlet.hu","Ingatlan.com"],"en":"Budapest","native":"Budapest","names":{"es":"Budapest","en":"Budapest","pl":"Budapeszt","fr":"Budapest","de":"Budapest","it":"Budapest","pt":"Budapeste","nl":"Boedapest"},"aliases":[]},
    # Ireland (IE)
    {"id":"dublin","cc":"IE","flag":"🇮🇪","lat":53.3498,"lng":-6.2603,"active":True,"flatCount":0,"avgPriceEur":850,"portals":EU_CORE+["Daft.ie","MyHome.ie"],"en":"Dublin","native":"Dublin / Baile Átha Cliath","names":{"es":"Dublín","en":"Dublin","pl":"Dublin","fr":"Dublin","de":"Dublin","it":"Dublino","pt":"Dublin","nl":"Dublin"},"aliases":[]},
    # Sweden (SE)
    {"id":"stockholm","cc":"SE","flag":"🇸🇪","lat":59.3293,"lng":18.0686,"active":True,"flatCount":0,"avgPriceEur":640,"portals":EU_CORE+["Blocket Bostad","Qasa"],"en":"Stockholm","native":"Stockholm","names":{"es":"Estocolmo","en":"Stockholm","pl":"Sztokholm","fr":"Stockholm","de":"Stockholm","it":"Stoccolma","pt":"Estocolmo","nl":"Stockholm"},"aliases":[]},
    # Denmark (DK)
    {"id":"copenhagen","cc":"DK","flag":"🇩🇰","lat":55.6761,"lng":12.5683,"active":True,"flatCount":0,"avgPriceEur":690,"portals":EU_CORE+["BoligPortal","Akutbolig"],"en":"Copenhagen","native":"København","names":{"es":"Copenhague","en":"Copenhagen","pl":"Kopenhaga","fr":"Copenhague","de":"Kopenhagen","it":"Copenaghen","pt":"Copenhaga","nl":"Kopenhagen"},"aliases":["Kobenhavn"]},
    # Greece (GR)
    {"id":"athens","cc":"GR","flag":"🇬🇷","lat":37.9838,"lng":23.7275,"active":True,"flatCount":0,"avgPriceEur":350,"portals":EU_CORE+["Spitogatos","Xe.gr"],"en":"Athens","native":"Αθήνα (Athina)","names":{"es":"Atenas","en":"Athens","pl":"Ateny","fr":"Athènes","de":"Athen","it":"Atene","pt":"Atenas","nl":"Athene"},"aliases":["Athina"]},
    {"id":"thessaloniki","cc":"GR","flag":"🇬🇷","lat":40.6401,"lng":22.9444,"active":True,"flatCount":0,"avgPriceEur":300,"portals":EU_CORE+["Spitogatos","Xe.gr"],"en":"Thessaloniki","native":"Θεσσαλονίκη","names":{"es":"Salónica","en":"Thessaloniki","pl":"Saloniki","fr":"Thessalonique","de":"Thessaloniki","it":"Salonicco","pt":"Salónica","nl":"Thessaloniki"},"aliases":["Salonica"]},
    # Switzerland (CH)
    {"id":"zurich","cc":"CH","flag":"🇨🇭","lat":47.3769,"lng":8.5417,"active":True,"flatCount":0,"avgPriceEur":950,"portals":EU_CORE+["Flatfox","Homegate","WGZimmer.ch"],"en":"Zurich","native":"Zürich","names":{"es":"Zúrich","en":"Zurich","pl":"Zurych","fr":"Zurich","de":"Zürich","it":"Zurigo","pt":"Zurique","nl":"Zürich"},"aliases":[]},
    {"id":"geneva","cc":"CH","flag":"🇨🇭","lat":46.2044,"lng":6.1432,"active":True,"flatCount":0,"avgPriceEur":980,"portals":EU_CORE+["Flatfox","Homegate","WGZimmer.ch"],"en":"Geneva","native":"Genève","names":{"es":"Ginebra","en":"Geneva","pl":"Genewa","fr":"Genève","de":"Genf","it":"Ginevra","pt":"Genebra","nl":"Genève"},"aliases":["Genf"]},
    {"id":"basel","cc":"CH","flag":"🇨🇭","lat":47.5596,"lng":7.5886,"active":True,"flatCount":0,"avgPriceEur":820,"portals":EU_CORE+["Flatfox","Homegate","WGZimmer.ch"],"en":"Basel","native":"Basel","names":{"es":"Basilea","en":"Basel","pl":"Bazylea","fr":"Bâle","de":"Basel","it":"Basilea","pt":"Basileia","nl":"Bazel"},"aliases":[]},
    # Slovenia (SI)
    {"id":"ljubljana","cc":"SI","flag":"🇸🇮","lat":46.0569,"lng":14.5058,"active":True,"flatCount":0,"avgPriceEur":380,"portals":EU_CORE+["Nepremicnine.net","Bolha"],"en":"Ljubljana","native":"Ljubljana","names":{"es":"Liubliana","en":"Ljubljana","pl":"Lublana","fr":"Ljubljana","de":"Laibach","it":"Lubiana","pt":"Liubliana","nl":"Ljubljana"},"aliases":[]},
    # Estonia (EE)
    {"id":"tallinn","cc":"EE","flag":"🇪🇪","lat":59.4370,"lng":24.7536,"active":True,"flatCount":0,"avgPriceEur":360,"portals":EU_CORE+["KV.ee","City24"],"en":"Tallinn","native":"Tallinn","names":{"es":"Tallin","en":"Tallinn","pl":"Tallinn","fr":"Tallinn","de":"Tallinn","it":"Tallinn","pt":"Talim","nl":"Tallinn"},"aliases":[]},
    # Lithuania (LT)
    {"id":"vilnius","cc":"LT","flag":"🇱🇹","lat":54.6872,"lng":25.2797,"active":True,"flatCount":0,"avgPriceEur":330,"portals":EU_CORE+["Aruodas.lt","Domoplius"],"en":"Vilnius","native":"Vilnius","names":{"es":"Vilna","en":"Vilnius","pl":"Wilno","fr":"Vilnius","de":"Wilna","it":"Vilnius","pt":"Vílnius","nl":"Vilnius"},"aliases":[]},
    # United Kingdom (GB)
    {"id":"london","cc":"GB","flag":"🇬🇧","lat":51.5072,"lng":-0.1276,"active":True,"flatCount":0,"avgPriceEur":1120,"portals":EU_CORE+["Rightmove","SpareRoom","Zoopla"],"en":"London","native":"London","names":{"es":"Londres","en":"London","pl":"Londyn","fr":"Londres","de":"London","it":"Londra","pt":"Londres","nl":"Londen"},"aliases":[]},
    {"id":"edinburgh","cc":"GB","flag":"🇬🇧","lat":55.9533,"lng":-3.1883,"active":True,"flatCount":0,"avgPriceEur":710,"portals":EU_CORE+["Rightmove","SpareRoom","Zoopla"],"en":"Edinburgh","native":"Edinburgh","names":{"es":"Edimburgo","en":"Edinburgh","pl":"Edynburg","fr":"Édimbourg","de":"Edinburgh","it":"Edimburgo","pt":"Edimburgo","nl":"Edinburgh"},"aliases":[]},
    {"id":"manchester","cc":"GB","flag":"🇬🇧","lat":53.4808,"lng":-2.2426,"active":True,"flatCount":0,"avgPriceEur":640,"portals":EU_CORE+["Rightmove","SpareRoom","Zoopla"],"en":"Manchester","native":"Manchester","names":{"es":"Mánchester","en":"Manchester","pl":"Manchester","fr":"Manchester","de":"Manchester","it":"Manchester","pt":"Manchester","nl":"Manchester"},"aliases":[]},
    # Norway (NO)
    {"id":"oslo","cc":"NO","flag":"🇳🇴","lat":59.9139,"lng":10.7522,"active":True,"flatCount":0,"avgPriceEur":740,"portals":EU_CORE+["Finn.no","Hybel.no"],"en":"Oslo","native":"Oslo","names":{"es":"Oslo","en":"Oslo","pl":"Oslo","fr":"Oslo","de":"Oslo","it":"Oslo","pt":"Oslo","nl":"Oslo"},"aliases":[]},
    # Finland (FI)
    {"id":"helsinki","cc":"FI","flag":"🇫🇮","lat":60.1699,"lng":24.9384,"active":True,"flatCount":0,"avgPriceEur":620,"portals":EU_CORE+["Oikotie","Vuokraovi"],"en":"Helsinki","native":"Helsinki","names":{"es":"Helsinki","en":"Helsinki","pl":"Helsinki","fr":"Helsinki","de":"Helsinki","it":"Helsinki","pt":"Helsínquia","nl":"Helsinki"},"aliases":[]},
    # Slovakia (SK)
    {"id":"bratislava","cc":"SK","flag":"🇸🇰","lat":48.1486,"lng":17.1077,"active":True,"flatCount":0,"avgPriceEur":410,"portals":EU_CORE+["Nehnutelnosti.sk","Reality.sk"],"en":"Bratislava","native":"Bratislava","names":{"es":"Bratislava","en":"Bratislava","pl":"Bratysława","fr":"Bratislava","de":"Bratislava","it":"Bratislava","pt":"Bratislava","nl":"Bratislava"},"aliases":[]},
    # Romania (RO)
    {"id":"bucharest","cc":"RO","flag":"🇷🇴","lat":44.4268,"lng":26.1025,"active":True,"flatCount":0,"avgPriceEur":320,"portals":EU_CORE+["Imobiliare.ro","Storia.ro","OLX RO"],"en":"Bucharest","native":"București","names":{"es":"Bucarest","en":"Bucharest","pl":"Bukareszt","fr":"Bucarest","de":"Bukarest","it":"Bucarest","pt":"Bucareste","nl":"Boekarest"},"aliases":["Bucuresti"]},
    {"id":"cluj","cc":"RO","flag":"🇷🇴","lat":46.7712,"lng":23.6236,"active":True,"flatCount":0,"avgPriceEur":300,"portals":EU_CORE+["Imobiliare.ro","Storia.ro","OLX RO"],"en":"Cluj-Napoca","native":"Cluj-Napoca","names":{"es":"Cluj-Napoca","en":"Cluj-Napoca","pl":"Kluż-Napoka","fr":"Cluj-Napoca","de":"Klausenburg","it":"Cluj-Napoca","pt":"Cluj-Napoca","nl":"Cluj-Napoca"},"aliases":["Cluj"]},
    # Bulgaria (BG)
    {"id":"sofia","cc":"BG","flag":"🇧🇬","lat":42.6977,"lng":23.3219,"active":True,"flatCount":0,"avgPriceEur":270,"portals":EU_CORE+["Imot.bg","Alo.bg"],"en":"Sofia","native":"София (Sofia)","names":{"es":"Sofía","en":"Sofia","pl":"Sofia","fr":"Sofia","de":"Sofia","it":"Sofia","pt":"Sófia","nl":"Sofia"},"aliases":[]},
    # Croatia (HR)
    {"id":"zagreb","cc":"HR","flag":"🇭🇷","lat":45.8150,"lng":15.9819,"active":True,"flatCount":0,"avgPriceEur":350,"portals":EU_CORE+["Njuskalo","Index Oglasi"],"en":"Zagreb","native":"Zagreb","names":{"es":"Zagreb","en":"Zagreb","pl":"Zagrzeb","fr":"Zagreb","de":"Zagreb","it":"Zagabria","pt":"Zagreb","nl":"Zagreb"},"aliases":[]},
    {"id":"split","cc":"HR","flag":"🇭🇷","lat":43.5081,"lng":16.4402,"active":True,"flatCount":0,"avgPriceEur":370,"portals":EU_CORE+["Njuskalo","Index Oglasi"],"en":"Split","native":"Split","names":{"es":"Split","en":"Split","pl":"Split","fr":"Split","de":"Split","it":"Spalato","pt":"Split","nl":"Split"},"aliases":[]},
    # Latvia (LV)
    {"id":"riga","cc":"LV","flag":"🇱🇻","lat":56.9496,"lng":24.1052,"active":True,"flatCount":0,"avgPriceEur":310,"portals":EU_CORE+["SS.com","City24 LV"],"en":"Riga","native":"Rīga","names":{"es":"Riga","en":"Riga","pl":"Ryga","fr":"Riga","de":"Riga","it":"Riga","pt":"Riga","nl":"Riga"},"aliases":[]},
    # Luxembourg (LU)
    {"id":"luxembourg","cc":"LU","flag":"🇱🇺","lat":49.6116,"lng":6.1319,"active":True,"flatCount":0,"avgPriceEur":990,"portals":EU_CORE+["ATHOME.lu","Immotop.lu"],"en":"Luxembourg","native":"Lëtzebuerg","names":{"es":"Luxemburgo","en":"Luxembourg","pl":"Luksemburg","fr":"Luxembourg","de":"Luxemburg","it":"Lussemburgo","pt":"Luxemburgo","nl":"Luxemburg"},"aliases":[]},
    # Malta (MT)
    {"id":"valletta","cc":"MT","flag":"🇲🇹","lat":35.8989,"lng":14.5146,"active":True,"flatCount":0,"avgPriceEur":540,"portals":EU_CORE+["PropertyMarket.com.mt","MaltaPark"],"en":"Valletta","native":"Il-Belt Valletta","names":{"es":"La Valeta","en":"Valletta","pl":"Valletta","fr":"La Valette","de":"Valletta","it":"La Valletta","pt":"Valeta","nl":"Valletta"},"aliases":["Malta"]},
    # Cyprus (CY)
    {"id":"nicosia","cc":"CY","flag":"🇨🇾","lat":35.1856,"lng":33.3823,"active":True,"flatCount":0,"avgPriceEur":410,"portals":EU_CORE+["Bazaraki","Spitogatos CY"],"en":"Nicosia","native":"Λευκωσία / Lefkoşa","names":{"es":"Nicosia","en":"Nicosia","pl":"Nikozja","fr":"Nicosie","de":"Nikosia","it":"Nicosia","pt":"Nicósia","nl":"Nicosia"},"aliases":[]},
    # Iceland (IS)
    {"id":"reykjavik","cc":"IS","flag":"🇮🇸","lat":64.1466,"lng":-21.9426,"active":True,"flatCount":0,"avgPriceEur":780,"portals":EU_CORE+["Mbl.is","Bland.is"],"en":"Reykjavik","native":"Reykjavík","names":{"es":"Reikiavik","en":"Reykjavik","pl":"Reykjavík","fr":"Reykjavik","de":"Reykjavík","it":"Reykjavík","pt":"Reiquiavique","nl":"Reykjavik"},"aliases":[]},
    # Serbia (RS)
    {"id":"belgrade","cc":"RS","flag":"🇷🇸","lat":44.7866,"lng":20.4489,"active":True,"flatCount":0,"avgPriceEur":330,"portals":EU_CORE+["Halo Oglasi","4zida.rs"],"en":"Belgrade","native":"Београд (Beograd)","names":{"es":"Belgrado","en":"Belgrade","pl":"Belgrad","fr":"Belgrade","de":"Belgrad","it":"Belgrado","pt":"Belgrado","nl":"Belgrado"},"aliases":["Beograd"]}
    # --- Expanded Erasmus+ Europe Destinations ---
    ,{"id": "crete", "cc": "GR", "flag": "🇬🇷", "lat": 35.2401, "lng": 24.8093, "active": True, "flatCount": 0, "avgPriceEur": 310, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Spitogatos", "Spiti24"], "en": "Crete", "native": "Κρήτη (Kriti)", "names": {"es": "Creta", "en": "Crete", "pl": "Crete", "fr": "Crete", "de": "Crete", "it": "Crete", "pt": "Creta", "nl": "Crete"}, "aliases": ["Creta", "Crete", "Kriti", "Heraklion", "Chania", "Rethymno", "Grecia"]}
    ,{"id": "heraklion", "cc": "GR", "flag": "🇬🇷", "lat": 35.3387, "lng": 25.1442, "active": True, "flatCount": 0, "avgPriceEur": 300, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Spitogatos", "Spiti24"], "en": "Heraklion", "native": "Ηράκλειο (Iraklio)", "names": {"es": "Heraclión", "en": "Heraklion", "pl": "Heraklion", "fr": "Heraklion", "de": "Heraklion", "it": "Heraklion", "pt": "Heraclión", "nl": "Heraklion"}, "aliases": ["Creta", "Crete", "Iraklio", "Heraclion", "Grecia"]}
    ,{"id": "chania", "cc": "GR", "flag": "🇬🇷", "lat": 35.5138, "lng": 24.018, "active": True, "flatCount": 0, "avgPriceEur": 320, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Spitogatos", "Spiti24"], "en": "Chania", "native": "Χανιά (Chania)", "names": {"es": "La Canea", "en": "Chania", "pl": "Chania", "fr": "Chania", "de": "Chania", "it": "Chania", "pt": "La Canea", "nl": "Chania"}, "aliases": ["Creta", "Crete", "Hania", "La Canea", "Grecia"]}
    ,{"id": "rethymno", "cc": "GR", "flag": "🇬🇷", "lat": 35.3693, "lng": 24.4738, "active": True, "flatCount": 0, "avgPriceEur": 290, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Spitogatos", "Spiti24"], "en": "Rethymno", "native": "Ρέθυμνο (Rethymno)", "names": {"es": "Rétino", "en": "Rethymno", "pl": "Rethymno", "fr": "Rethymno", "de": "Rethymno", "it": "Rethymno", "pt": "Rétino", "nl": "Rethymno"}, "aliases": ["Creta", "Crete", "Retino", "Rethymnon", "Grecia"]}
    ,{"id": "patras", "cc": "GR", "flag": "🇬🇷", "lat": 38.2466, "lng": 21.7346, "active": True, "flatCount": 0, "avgPriceEur": 280, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Spitogatos", "Spiti24"], "en": "Patras", "native": "Πάτρα (Patra)", "names": {"es": "Patras", "en": "Patras", "pl": "Patras", "fr": "Patras", "de": "Patras", "it": "Patras", "pt": "Patras", "nl": "Patras"}, "aliases": ["Patra", "Grecia"]}
    ,{"id": "ioannina", "cc": "GR", "flag": "🇬🇷", "lat": 39.665, "lng": 20.8537, "active": True, "flatCount": 0, "avgPriceEur": 270, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Spitogatos", "Spiti24"], "en": "Ioannina", "native": "Ιωάννινα (Ioannina)", "names": {"es": "Ioánina", "en": "Ioannina", "pl": "Ioannina", "fr": "Ioannina", "de": "Ioannina", "it": "Ioannina", "pt": "Ioánina", "nl": "Ioannina"}, "aliases": ["Yanina", "Grecia"]}
    ,{"id": "volos", "cc": "GR", "flag": "🇬🇷", "lat": 39.3622, "lng": 22.9422, "active": True, "flatCount": 0, "avgPriceEur": 275, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Spitogatos", "Spiti24"], "en": "Volos", "native": "Βόλος (Volos)", "names": {"es": "Volos", "en": "Volos", "pl": "Volos", "fr": "Volos", "de": "Volos", "it": "Volos", "pt": "Volos", "nl": "Volos"}, "aliases": ["Grecia"]}
    ,{"id": "corfu", "cc": "GR", "flag": "🇬🇷", "lat": 39.6243, "lng": 19.9217, "active": True, "flatCount": 0, "avgPriceEur": 320, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Spitogatos", "Spiti24"], "en": "Corfu", "native": "Κέρκυρα (Kerkyra)", "names": {"es": "Corfú", "en": "Corfu", "pl": "Corfu", "fr": "Corfu", "de": "Corfu", "it": "Corfu", "pt": "Corfú", "nl": "Corfu"}, "aliases": ["Kerkyra", "Grecia"]}
    ,{"id": "rhodes", "cc": "GR", "flag": "🇬🇷", "lat": 36.4341, "lng": 28.2176, "active": True, "flatCount": 0, "avgPriceEur": 330, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Spitogatos", "Spiti24"], "en": "Rhodes", "native": "Ρόδος (Rodos)", "names": {"es": "Rodas", "en": "Rhodes", "pl": "Rhodes", "fr": "Rhodes", "de": "Rhodes", "it": "Rhodes", "pt": "Rodas", "nl": "Rhodes"}, "aliases": ["Rodos", "Grecia"]}
    ,{"id": "alicante", "cc": "ES", "flag": "🇪🇸", "lat": 38.3452, "lng": -0.481, "active": True, "flatCount": 0, "avgPriceEur": 350, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Idealista", "Fotocasa", "Pisos.com"], "en": "Alicante", "native": "Alacant / Alicante", "names": {"es": "Alicante", "en": "Alicante", "pl": "Alicante", "fr": "Alicante", "de": "Alicante", "it": "Alicante", "pt": "Alicante", "nl": "Alicante"}, "aliases": ["Alacant"]}
    ,{"id": "murcia", "cc": "ES", "flag": "🇪🇸", "lat": 37.9922, "lng": -1.1307, "active": True, "flatCount": 0, "avgPriceEur": 285, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Idealista", "Fotocasa", "Pisos.com"], "en": "Murcia", "native": "Murcia", "names": {"es": "Murcia", "en": "Murcia", "pl": "Murcia", "fr": "Murcia", "de": "Murcia", "it": "Murcia", "pt": "Murcia", "nl": "Murcia"}, "aliases": []}
    ,{"id": "cordoba", "cc": "ES", "flag": "🇪🇸", "lat": 37.8882, "lng": -4.7794, "active": True, "flatCount": 0, "avgPriceEur": 290, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Idealista", "Fotocasa", "Pisos.com"], "en": "Cordoba", "native": "Córdoba", "names": {"es": "Córdoba", "en": "Cordoba", "pl": "Cordoba", "fr": "Cordoba", "de": "Cordoba", "it": "Cordoba", "pt": "Córdoba", "nl": "Cordoba"}, "aliases": ["Cordoba"]}
    ,{"id": "santiago", "cc": "ES", "flag": "🇪🇸", "lat": 42.8782, "lng": -8.5448, "active": True, "flatCount": 0, "avgPriceEur": 295, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Idealista", "Fotocasa", "Pisos.com"], "en": "Santiago de Compostela", "native": "Santiago de Compostela", "names": {"es": "Santiago de Compostela", "en": "Santiago de Compostela", "pl": "Santiago de Compostela", "fr": "Santiago de Compostela", "de": "Santiago de Compostela", "it": "Santiago de Compostela", "pt": "Santiago de Compostela", "nl": "Santiago de Compostela"}, "aliases": ["Compostela", "Galicia"]}
    ,{"id": "vigo", "cc": "ES", "flag": "🇪🇸", "lat": 42.2406, "lng": -8.7207, "active": True, "flatCount": 0, "avgPriceEur": 310, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Idealista", "Fotocasa", "Pisos.com"], "en": "Vigo", "native": "Vigo", "names": {"es": "Vigo", "en": "Vigo", "pl": "Vigo", "fr": "Vigo", "de": "Vigo", "it": "Vigo", "pt": "Vigo", "nl": "Vigo"}, "aliases": ["Galicia"]}
    ,{"id": "pamplona", "cc": "ES", "flag": "🇪🇸", "lat": 42.8125, "lng": -1.6458, "active": True, "flatCount": 0, "avgPriceEur": 340, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Idealista", "Fotocasa", "Pisos.com"], "en": "Pamplona", "native": "Iruña / Pamplona", "names": {"es": "Pamplona", "en": "Pamplona", "pl": "Pamplona", "fr": "Pamplona", "de": "Pamplona", "it": "Pamplona", "pt": "Pamplona", "nl": "Pamplona"}, "aliases": ["Iruna", "Navarra"]}
    ,{"id": "valladolid", "cc": "ES", "flag": "🇪🇸", "lat": 41.6523, "lng": -4.7245, "active": True, "flatCount": 0, "avgPriceEur": 290, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Idealista", "Fotocasa", "Pisos.com"], "en": "Valladolid", "native": "Valladolid", "names": {"es": "Valladolid", "en": "Valladolid", "pl": "Valladolid", "fr": "Valladolid", "de": "Valladolid", "it": "Valladolid", "pt": "Valladolid", "nl": "Valladolid"}, "aliases": []}
    ,{"id": "cadiz", "cc": "ES", "flag": "🇪🇸", "lat": 36.5271, "lng": -6.2886, "active": True, "flatCount": 0, "avgPriceEur": 320, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Idealista", "Fotocasa", "Pisos.com"], "en": "Cadiz", "native": "Cádiz", "names": {"es": "Cádiz", "en": "Cadiz", "pl": "Cadiz", "fr": "Cadiz", "de": "Cadiz", "it": "Cadiz", "pt": "Cádiz", "nl": "Cadiz"}, "aliases": ["Cadiz"]}
    ,{"id": "san-sebastian", "cc": "ES", "flag": "🇪🇸", "lat": 43.3183, "lng": -1.9812, "active": True, "flatCount": 0, "avgPriceEur": 520, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Idealista", "Fotocasa", "Pisos.com"], "en": "San Sebastian", "native": "Donostia / San Sebastián", "names": {"es": "San Sebastián", "en": "San Sebastian", "pl": "San Sebastian", "fr": "San Sebastian", "de": "San Sebastian", "it": "San Sebastian", "pt": "San Sebastián", "nl": "San Sebastian"}, "aliases": ["Donostia"]}
    ,{"id": "tenerife", "cc": "ES", "flag": "🇪🇸", "lat": 28.4853, "lng": -16.3201, "active": True, "flatCount": 0, "avgPriceEur": 340, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Idealista", "Fotocasa", "Pisos.com"], "en": "La Laguna / Tenerife", "native": "San Cristóbal de La Laguna", "names": {"es": "Tenerife (La Laguna)", "en": "La Laguna / Tenerife", "pl": "La Laguna / Tenerife", "fr": "La Laguna / Tenerife", "de": "La Laguna / Tenerife", "it": "La Laguna / Tenerife", "pt": "Tenerife (La Laguna)", "nl": "La Laguna / Tenerife"}, "aliases": ["La Laguna", "Canarias", "Santa Cruz"]}
    ,{"id": "palma", "cc": "ES", "flag": "🇪🇸", "lat": 39.5696, "lng": 2.6502, "active": True, "flatCount": 0, "avgPriceEur": 480, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Idealista", "Fotocasa", "Pisos.com"], "en": "Palma de Mallorca", "native": "Palma", "names": {"es": "Palma de Mallorca", "en": "Palma de Mallorca", "pl": "Palma de Mallorca", "fr": "Palma de Mallorca", "de": "Palma de Mallorca", "it": "Palma de Mallorca", "pt": "Palma de Mallorca", "nl": "Palma de Mallorca"}, "aliases": ["Mallorca", "Baleares"]}
    ,{"id": "braga", "cc": "PT", "flag": "🇵🇹", "lat": 41.5454, "lng": -8.4265, "active": True, "flatCount": 0, "avgPriceEur": 310, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Idealista PT", "Imovirtual", "Casa Sapo"], "en": "Braga", "native": "Braga", "names": {"es": "Braga", "en": "Braga", "pl": "Braga", "fr": "Braga", "de": "Braga", "it": "Braga", "pt": "Braga", "nl": "Braga"}, "aliases": []}
    ,{"id": "aveiro", "cc": "PT", "flag": "🇵🇹", "lat": 40.6405, "lng": -8.6538, "active": True, "flatCount": 0, "avgPriceEur": 330, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Idealista PT", "Imovirtual", "Casa Sapo"], "en": "Aveiro", "native": "Aveiro", "names": {"es": "Aveiro", "en": "Aveiro", "pl": "Aveiro", "fr": "Aveiro", "de": "Aveiro", "it": "Aveiro", "pt": "Aveiro", "nl": "Aveiro"}, "aliases": []}
    ,{"id": "faro", "cc": "PT", "flag": "🇵🇹", "lat": 37.0194, "lng": -7.9304, "active": True, "flatCount": 0, "avgPriceEur": 340, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Idealista PT", "Imovirtual", "Casa Sapo"], "en": "Faro", "native": "Faro", "names": {"es": "Faro", "en": "Faro", "pl": "Faro", "fr": "Faro", "de": "Faro", "it": "Faro", "pt": "Faro", "nl": "Faro"}, "aliases": ["Algarve"]}
    ,{"id": "evora", "cc": "PT", "flag": "🇵🇹", "lat": 38.5667, "lng": -7.9, "active": True, "flatCount": 0, "avgPriceEur": 290, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Idealista PT", "Imovirtual", "Casa Sapo"], "en": "Evora", "native": "Évora", "names": {"es": "Évora", "en": "Evora", "pl": "Evora", "fr": "Evora", "de": "Evora", "it": "Evora", "pt": "Évora", "nl": "Evora"}, "aliases": ["Evora"]}
    ,{"id": "trieste", "cc": "IT", "flag": "🇮🇹", "lat": 45.6495, "lng": 13.7768, "active": True, "flatCount": 0, "avgPriceEur": 370, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Idealista IT", "Immobiliare.it", "Subito"], "en": "Trieste", "native": "Trieste", "names": {"es": "Trieste", "en": "Trieste", "pl": "Trieste", "fr": "Trieste", "de": "Trieste", "it": "Trieste", "pt": "Trieste", "nl": "Trieste"}, "aliases": []}
    ,{"id": "genoa", "cc": "IT", "flag": "🇮🇹", "lat": 44.4056, "lng": 8.9463, "active": True, "flatCount": 0, "avgPriceEur": 380, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Idealista IT", "Immobiliare.it", "Subito"], "en": "Genoa", "native": "Genova", "names": {"es": "Génova", "en": "Genoa", "pl": "Genoa", "fr": "Genoa", "de": "Genoa", "it": "Genoa", "pt": "Génova", "nl": "Genoa"}, "aliases": ["Genova"]}
    ,{"id": "palermo", "cc": "IT", "flag": "🇮🇹", "lat": 38.1157, "lng": 13.3615, "active": True, "flatCount": 0, "avgPriceEur": 310, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Idealista IT", "Immobiliare.it", "Subito"], "en": "Palermo", "native": "Palermo", "names": {"es": "Palermo", "en": "Palermo", "pl": "Palermo", "fr": "Palermo", "de": "Palermo", "it": "Palermo", "pt": "Palermo", "nl": "Palermo"}, "aliases": ["Sicilia", "Sicily"]}
    ,{"id": "catania", "cc": "IT", "flag": "🇮🇹", "lat": 37.5079, "lng": 15.083, "active": True, "flatCount": 0, "avgPriceEur": 300, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Idealista IT", "Immobiliare.it", "Subito"], "en": "Catania", "native": "Catania", "names": {"es": "Catania", "en": "Catania", "pl": "Catania", "fr": "Catania", "de": "Catania", "it": "Catania", "pt": "Catania", "nl": "Catania"}, "aliases": ["Sicilia", "Sicily"]}
    ,{"id": "bari", "cc": "IT", "flag": "🇮🇹", "lat": 41.1171, "lng": 16.8719, "active": True, "flatCount": 0, "avgPriceEur": 320, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Idealista IT", "Immobiliare.it", "Subito"], "en": "Bari", "native": "Bari", "names": {"es": "Bari", "en": "Bari", "pl": "Bari", "fr": "Bari", "de": "Bari", "it": "Bari", "pt": "Bari", "nl": "Bari"}, "aliases": ["Puglia"]}
    ,{"id": "verona", "cc": "IT", "flag": "🇮🇹", "lat": 45.4384, "lng": 10.9916, "active": True, "flatCount": 0, "avgPriceEur": 430, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Idealista IT", "Immobiliare.it", "Subito"], "en": "Verona", "native": "Verona", "names": {"es": "Verona", "en": "Verona", "pl": "Verona", "fr": "Verona", "de": "Verona", "it": "Verona", "pt": "Verona", "nl": "Verona"}, "aliases": []}
    ,{"id": "trento", "cc": "IT", "flag": "🇮🇹", "lat": 46.0748, "lng": 11.1217, "active": True, "flatCount": 0, "avgPriceEur": 390, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Idealista IT", "Immobiliare.it", "Subito"], "en": "Trento", "native": "Trento", "names": {"es": "Trento", "en": "Trento", "pl": "Trento", "fr": "Trento", "de": "Trento", "it": "Trento", "pt": "Trento", "nl": "Trento"}, "aliases": []}
    ,{"id": "perugia", "cc": "IT", "flag": "🇮🇹", "lat": 43.1107, "lng": 12.3908, "active": True, "flatCount": 0, "avgPriceEur": 320, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Idealista IT", "Immobiliare.it", "Subito"], "en": "Perugia", "native": "Perugia", "names": {"es": "Perugia", "en": "Perugia", "pl": "Perugia", "fr": "Perugia", "de": "Perugia", "it": "Perugia", "pt": "Perugia", "nl": "Perugia"}, "aliases": []}
    ,{"id": "siena", "cc": "IT", "flag": "🇮🇹", "lat": 43.3188, "lng": 11.3308, "active": True, "flatCount": 0, "avgPriceEur": 380, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Idealista IT", "Immobiliare.it", "Subito"], "en": "Siena", "native": "Siena", "names": {"es": "Siena", "en": "Siena", "pl": "Siena", "fr": "Siena", "de": "Siena", "it": "Siena", "pt": "Siena", "nl": "Siena"}, "aliases": ["Toscana"]}
    ,{"id": "cagliari", "cc": "IT", "flag": "🇮🇹", "lat": 39.2238, "lng": 9.1217, "active": True, "flatCount": 0, "avgPriceEur": 330, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Idealista IT", "Immobiliare.it", "Subito"], "en": "Cagliari", "native": "Cagliari", "names": {"es": "Cagliari", "en": "Cagliari", "pl": "Cagliari", "fr": "Cagliari", "de": "Cagliari", "it": "Cagliari", "pt": "Cagliari", "nl": "Cagliari"}, "aliases": ["Cerdeña", "Sardinia"]}
    ,{"id": "strasbourg", "cc": "FR", "flag": "🇫🇷", "lat": 48.5734, "lng": 7.7521, "active": True, "flatCount": 0, "avgPriceEur": 450, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Leboncoin", "SeLoger", "Bien'ici"], "en": "Strasbourg", "native": "Strasbourg", "names": {"es": "Estrasburgo", "en": "Strasbourg", "pl": "Strasbourg", "fr": "Strasbourg", "de": "Strasbourg", "it": "Strasbourg", "pt": "Estrasburgo", "nl": "Strasbourg"}, "aliases": []}
    ,{"id": "nantes", "cc": "FR", "flag": "🇫🇷", "lat": 47.2184, "lng": -1.5536, "active": True, "flatCount": 0, "avgPriceEur": 440, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Leboncoin", "SeLoger", "Bien'ici"], "en": "Nantes", "native": "Nantes", "names": {"es": "Nantes", "en": "Nantes", "pl": "Nantes", "fr": "Nantes", "de": "Nantes", "it": "Nantes", "pt": "Nantes", "nl": "Nantes"}, "aliases": []}
    ,{"id": "rennes", "cc": "FR", "flag": "🇫🇷", "lat": 48.1173, "lng": -1.6778, "active": True, "flatCount": 0, "avgPriceEur": 420, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Leboncoin", "SeLoger", "Bien'ici"], "en": "Rennes", "native": "Rennes", "names": {"es": "Rennes", "en": "Rennes", "pl": "Rennes", "fr": "Rennes", "de": "Rennes", "it": "Rennes", "pt": "Rennes", "nl": "Rennes"}, "aliases": []}
    ,{"id": "grenoble", "cc": "FR", "flag": "🇫🇷", "lat": 45.1885, "lng": 5.7245, "active": True, "flatCount": 0, "avgPriceEur": 420, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Leboncoin", "SeLoger", "Bien'ici"], "en": "Grenoble", "native": "Grenoble", "names": {"es": "Grenoble", "en": "Grenoble", "pl": "Grenoble", "fr": "Grenoble", "de": "Grenoble", "it": "Grenoble", "pt": "Grenoble", "nl": "Grenoble"}, "aliases": []}
    ,{"id": "nice", "cc": "FR", "flag": "🇫🇷", "lat": 43.7102, "lng": 7.262, "active": True, "flatCount": 0, "avgPriceEur": 560, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Leboncoin", "SeLoger", "Bien'ici"], "en": "Nice", "native": "Nice", "names": {"es": "Niza", "en": "Nice", "pl": "Nice", "fr": "Nice", "de": "Nice", "it": "Nice", "pt": "Niza", "nl": "Nice"}, "aliases": []}
    ,{"id": "tours", "cc": "FR", "flag": "🇫🇷", "lat": 47.3941, "lng": 0.6848, "active": True, "flatCount": 0, "avgPriceEur": 390, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Leboncoin", "SeLoger", "Bien'ici"], "en": "Tours", "native": "Tours", "names": {"es": "Tours", "en": "Tours", "pl": "Tours", "fr": "Tours", "de": "Tours", "it": "Tours", "pt": "Tours", "nl": "Tours"}, "aliases": []}
    ,{"id": "angers", "cc": "FR", "flag": "🇫🇷", "lat": 47.4784, "lng": -0.5632, "active": True, "flatCount": 0, "avgPriceEur": 390, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Leboncoin", "SeLoger", "Bien'ici"], "en": "Angers", "native": "Angers", "names": {"es": "Angers", "en": "Angers", "pl": "Angers", "fr": "Angers", "de": "Angers", "it": "Angers", "pt": "Angers", "nl": "Angers"}, "aliases": []}
    ,{"id": "poitiers", "cc": "FR", "flag": "🇫🇷", "lat": 46.5802, "lng": 0.3404, "active": True, "flatCount": 0, "avgPriceEur": 360, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Leboncoin", "SeLoger", "Bien'ici"], "en": "Poitiers", "native": "Poitiers", "names": {"es": "Poitiers", "en": "Poitiers", "pl": "Poitiers", "fr": "Poitiers", "de": "Poitiers", "it": "Poitiers", "pt": "Poitiers", "nl": "Poitiers"}, "aliases": []}
    ,{"id": "dresden", "cc": "DE", "flag": "🇩🇪", "lat": 51.0504, "lng": 13.7373, "active": True, "flatCount": 0, "avgPriceEur": 390, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "WG-Gesucht", "ImmoScout24", "Kleinanzeigen"], "en": "Dresden", "native": "Dresden", "names": {"es": "Dresde", "en": "Dresden", "pl": "Dresden", "fr": "Dresden", "de": "Dresden", "it": "Dresden", "pt": "Dresde", "nl": "Dresden"}, "aliases": []}
    ,{"id": "bonn", "cc": "DE", "flag": "🇩🇪", "lat": 50.7374, "lng": 7.0982, "active": True, "flatCount": 0, "avgPriceEur": 480, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "WG-Gesucht", "ImmoScout24", "Kleinanzeigen"], "en": "Bonn", "native": "Bonn", "names": {"es": "Bonn", "en": "Bonn", "pl": "Bonn", "fr": "Bonn", "de": "Bonn", "it": "Bonn", "pt": "Bonn", "nl": "Bonn"}, "aliases": []}
    ,{"id": "freiburg", "cc": "DE", "flag": "🇩🇪", "lat": 47.999, "lng": 7.8421, "active": True, "flatCount": 0, "avgPriceEur": 520, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "WG-Gesucht", "ImmoScout24", "Kleinanzeigen"], "en": "Freiburg", "native": "Freiburg im Breisgau", "names": {"es": "Friburgo", "en": "Freiburg", "pl": "Freiburg", "fr": "Freiburg", "de": "Freiburg", "it": "Freiburg", "pt": "Friburgo", "nl": "Freiburg"}, "aliases": []}
    ,{"id": "tubingen", "cc": "DE", "flag": "🇩🇪", "lat": 48.5216, "lng": 9.0576, "active": True, "flatCount": 0, "avgPriceEur": 480, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "WG-Gesucht", "ImmoScout24", "Kleinanzeigen"], "en": "Tubingen", "native": "Tübingen", "names": {"es": "Tubinga", "en": "Tubingen", "pl": "Tubingen", "fr": "Tubingen", "de": "Tubingen", "it": "Tubingen", "pt": "Tubinga", "nl": "Tubingen"}, "aliases": ["Tuebingen"]}
    ,{"id": "aachen", "cc": "DE", "flag": "🇩🇪", "lat": 50.7753, "lng": 6.0839, "active": True, "flatCount": 0, "avgPriceEur": 430, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "WG-Gesucht", "ImmoScout24", "Kleinanzeigen"], "en": "Aachen", "native": "Aachen", "names": {"es": "Aquisgrán", "en": "Aachen", "pl": "Aachen", "fr": "Aachen", "de": "Aachen", "it": "Aachen", "pt": "Aquisgrán", "nl": "Aachen"}, "aliases": []}
    ,{"id": "munster", "cc": "DE", "flag": "🇩🇪", "lat": 51.9607, "lng": 7.6261, "active": True, "flatCount": 0, "avgPriceEur": 470, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "WG-Gesucht", "ImmoScout24", "Kleinanzeigen"], "en": "Munster", "native": "Münster", "names": {"es": "Münster", "en": "Munster", "pl": "Munster", "fr": "Munster", "de": "Munster", "it": "Munster", "pt": "Münster", "nl": "Munster"}, "aliases": ["Muenster"]}
    ,{"id": "dusseldorf", "cc": "DE", "flag": "🇩🇪", "lat": 51.2277, "lng": 6.7735, "active": True, "flatCount": 0, "avgPriceEur": 560, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "WG-Gesucht", "ImmoScout24", "Kleinanzeigen"], "en": "Dusseldorf", "native": "Düsseldorf", "names": {"es": "Düsseldorf", "en": "Dusseldorf", "pl": "Dusseldorf", "fr": "Dusseldorf", "de": "Dusseldorf", "it": "Dusseldorf", "pt": "Düsseldorf", "nl": "Dusseldorf"}, "aliases": ["Duesseldorf"]}
    ,{"id": "bremen", "cc": "DE", "flag": "🇩🇪", "lat": 53.0793, "lng": 8.8017, "active": True, "flatCount": 0, "avgPriceEur": 420, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "WG-Gesucht", "ImmoScout24", "Kleinanzeigen"], "en": "Bremen", "native": "Bremen", "names": {"es": "Bremen", "en": "Bremen", "pl": "Bremen", "fr": "Bremen", "de": "Bremen", "it": "Bremen", "pt": "Bremen", "nl": "Bremen"}, "aliases": []}
    ,{"id": "hannover", "cc": "DE", "flag": "🇩🇪", "lat": 52.3759, "lng": 9.732, "active": True, "flatCount": 0, "avgPriceEur": 440, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "WG-Gesucht", "ImmoScout24", "Kleinanzeigen"], "en": "Hannover", "native": "Hannover", "names": {"es": "Hannover", "en": "Hannover", "pl": "Hannover", "fr": "Hannover", "de": "Hannover", "it": "Hannover", "pt": "Hannover", "nl": "Hannover"}, "aliases": []}
    ,{"id": "karlsruhe", "cc": "DE", "flag": "🇩🇪", "lat": 49.0069, "lng": 8.4037, "active": True, "flatCount": 0, "avgPriceEur": 460, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "WG-Gesucht", "ImmoScout24", "Kleinanzeigen"], "en": "Karlsruhe", "native": "Karlsruhe", "names": {"es": "Karlsruhe", "en": "Karlsruhe", "pl": "Karlsruhe", "fr": "Karlsruhe", "de": "Karlsruhe", "it": "Karlsruhe", "pt": "Karlsruhe", "nl": "Karlsruhe"}, "aliases": []}
    ,{"id": "nuremberg", "cc": "DE", "flag": "🇩🇪", "lat": 49.4521, "lng": 11.0767, "active": True, "flatCount": 0, "avgPriceEur": 460, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "WG-Gesucht", "ImmoScout24", "Kleinanzeigen"], "en": "Nuremberg", "native": "Nürnberg", "names": {"es": "Núremberg", "en": "Nuremberg", "pl": "Nuremberg", "fr": "Nuremberg", "de": "Nuremberg", "it": "Nuremberg", "pt": "Núremberg", "nl": "Nuremberg"}, "aliases": ["Nuernberg"]}
    ,{"id": "lublin", "cc": "PL", "flag": "🇵🇱", "lat": 51.2465, "lng": 22.5684, "active": True, "flatCount": 0, "avgPriceEur": 270, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Otodom", "OLX", "Adresowo"], "en": "Lublin", "native": "Lublin", "names": {"es": "Lublin", "en": "Lublin", "pl": "Lublin", "fr": "Lublin", "de": "Lublin", "it": "Lublin", "pt": "Lublin", "nl": "Lublin"}, "aliases": []}
    ,{"id": "torun", "cc": "PL", "flag": "🇵🇱", "lat": 53.0138, "lng": 18.5984, "active": True, "flatCount": 0, "avgPriceEur": 275, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Otodom", "OLX", "Adresowo"], "en": "Torun", "native": "Toruń", "names": {"es": "Toruń", "en": "Torun", "pl": "Torun", "fr": "Torun", "de": "Torun", "it": "Torun", "pt": "Toruń", "nl": "Torun"}, "aliases": []}
    ,{"id": "katowice", "cc": "PL", "flag": "🇵🇱", "lat": 50.2649, "lng": 19.0238, "active": True, "flatCount": 0, "avgPriceEur": 290, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Otodom", "OLX", "Adresowo"], "en": "Katowice", "native": "Katowice", "names": {"es": "Katowice", "en": "Katowice", "pl": "Katowice", "fr": "Katowice", "de": "Katowice", "it": "Katowice", "pt": "Katowice", "nl": "Katowice"}, "aliases": []}
    ,{"id": "bialystok", "cc": "PL", "flag": "🇵🇱", "lat": 53.1325, "lng": 23.1688, "active": True, "flatCount": 0, "avgPriceEur": 260, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Otodom", "OLX", "Adresowo"], "en": "Bialystok", "native": "Białystok", "names": {"es": "Białystok", "en": "Bialystok", "pl": "Bialystok", "fr": "Bialystok", "de": "Bialystok", "it": "Bialystok", "pt": "Białystok", "nl": "Bialystok"}, "aliases": []}
    ,{"id": "szczecin", "cc": "PL", "flag": "🇵🇱", "lat": 53.4285, "lng": 14.5528, "active": True, "flatCount": 0, "avgPriceEur": 295, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Otodom", "OLX", "Adresowo"], "en": "Szczecin", "native": "Szczecin", "names": {"es": "Szczecin", "en": "Szczecin", "pl": "Szczecin", "fr": "Szczecin", "de": "Szczecin", "it": "Szczecin", "pt": "Szczecin", "nl": "Szczecin"}, "aliases": []}
    ,{"id": "bydgoszcz", "cc": "PL", "flag": "🇵🇱", "lat": 53.1235, "lng": 18.0084, "active": True, "flatCount": 0, "avgPriceEur": 270, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Otodom", "OLX", "Adresowo"], "en": "Bydgoszcz", "native": "Bydgoszcz", "names": {"es": "Bydgoszcz", "en": "Bydgoszcz", "pl": "Bydgoszcz", "fr": "Bydgoszcz", "de": "Bydgoszcz", "it": "Bydgoszcz", "pt": "Bydgoszcz", "nl": "Bydgoszcz"}, "aliases": []}
    ,{"id": "rotterdam", "cc": "NL", "flag": "🇳🇱", "lat": 51.9244, "lng": 4.4777, "active": True, "flatCount": 0, "avgPriceEur": 680, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Funda", "Pararius", "Kamernet"], "en": "Rotterdam", "native": "Rotterdam", "names": {"es": "Róterdam", "en": "Rotterdam", "pl": "Rotterdam", "fr": "Rotterdam", "de": "Rotterdam", "it": "Rotterdam", "pt": "Róterdam", "nl": "Rotterdam"}, "aliases": []}
    ,{"id": "leiden", "cc": "NL", "flag": "🇳🇱", "lat": 52.1601, "lng": 4.497, "active": True, "flatCount": 0, "avgPriceEur": 620, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Funda", "Pararius", "Kamernet"], "en": "Leiden", "native": "Leiden", "names": {"es": "Leiden", "en": "Leiden", "pl": "Leiden", "fr": "Leiden", "de": "Leiden", "it": "Leiden", "pt": "Leiden", "nl": "Leiden"}, "aliases": []}
    ,{"id": "delft", "cc": "NL", "flag": "🇳🇱", "lat": 52.0116, "lng": 4.3571, "active": True, "flatCount": 0, "avgPriceEur": 610, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Funda", "Pararius", "Kamernet"], "en": "Delft", "native": "Delft", "names": {"es": "Delft", "en": "Delft", "pl": "Delft", "fr": "Delft", "de": "Delft", "it": "Delft", "pt": "Delft", "nl": "Delft"}, "aliases": []}
    ,{"id": "eindhoven", "cc": "NL", "flag": "🇳🇱", "lat": 51.4416, "lng": 5.4697, "active": True, "flatCount": 0, "avgPriceEur": 590, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Funda", "Pararius", "Kamernet"], "en": "Eindhoven", "native": "Eindhoven", "names": {"es": "Eindhoven", "en": "Eindhoven", "pl": "Eindhoven", "fr": "Eindhoven", "de": "Eindhoven", "it": "Eindhoven", "pt": "Eindhoven", "nl": "Eindhoven"}, "aliases": []}
    ,{"id": "maastricht", "cc": "NL", "flag": "🇳🇱", "lat": 50.8514, "lng": 5.691, "active": True, "flatCount": 0, "avgPriceEur": 560, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Funda", "Pararius", "Kamernet"], "en": "Maastricht", "native": "Maastricht", "names": {"es": "Maastricht", "en": "Maastricht", "pl": "Maastricht", "fr": "Maastricht", "de": "Maastricht", "it": "Maastricht", "pt": "Maastricht", "nl": "Maastricht"}, "aliases": []}
    ,{"id": "nijmegen", "cc": "NL", "flag": "🇳🇱", "lat": 51.8126, "lng": 5.8372, "active": True, "flatCount": 0, "avgPriceEur": 540, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Funda", "Pararius", "Kamernet"], "en": "Nijmegen", "native": "Nijmegen", "names": {"es": "Nimega", "en": "Nijmegen", "pl": "Nijmegen", "fr": "Nijmegen", "de": "Nijmegen", "it": "Nijmegen", "pt": "Nimega", "nl": "Nijmegen"}, "aliases": []}
    ,{"id": "antwerp", "cc": "BE", "flag": "🇧🇪", "lat": 51.2194, "lng": 4.4025, "active": True, "flatCount": 0, "avgPriceEur": 490, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Immoweb"], "en": "Antwerp", "native": "Antwerpen", "names": {"es": "Amberes", "en": "Antwerp", "pl": "Antwerp", "fr": "Antwerp", "de": "Antwerp", "it": "Antwerp", "pt": "Amberes", "nl": "Antwerp"}, "aliases": ["Antwerpen"]}
    ,{"id": "liege", "cc": "BE", "flag": "🇧🇪", "lat": 50.6326, "lng": 5.5797, "active": True, "flatCount": 0, "avgPriceEur": 430, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Immoweb"], "en": "Liege", "native": "Liège", "names": {"es": "Lieja", "en": "Liege", "pl": "Liege", "fr": "Liege", "de": "Liege", "it": "Liege", "pt": "Lieja", "nl": "Liege"}, "aliases": ["Liege"]}
    ,{"id": "graz", "cc": "AT", "flag": "🇦🇹", "lat": 47.0707, "lng": 15.4395, "active": True, "flatCount": 0, "avgPriceEur": 430, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Willhaben"], "en": "Graz", "native": "Graz", "names": {"es": "Graz", "en": "Graz", "pl": "Graz", "fr": "Graz", "de": "Graz", "it": "Graz", "pt": "Graz", "nl": "Graz"}, "aliases": []}
    ,{"id": "innsbruck", "cc": "AT", "flag": "🇦🇹", "lat": 47.2692, "lng": 11.4041, "active": True, "flatCount": 0, "avgPriceEur": 520, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Willhaben"], "en": "Innsbruck", "native": "Innsbruck", "names": {"es": "Innsbruck", "en": "Innsbruck", "pl": "Innsbruck", "fr": "Innsbruck", "de": "Innsbruck", "it": "Innsbruck", "pt": "Innsbruck", "nl": "Innsbruck"}, "aliases": []}
    ,{"id": "salzburg", "cc": "AT", "flag": "🇦🇹", "lat": 47.8095, "lng": 13.055, "active": True, "flatCount": 0, "avgPriceEur": 500, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Willhaben"], "en": "Salzburg", "native": "Salzburg", "names": {"es": "Salzburgo", "en": "Salzburg", "pl": "Salzburg", "fr": "Salzburg", "de": "Salzburg", "it": "Salzburg", "pt": "Salzburgo", "nl": "Salzburg"}, "aliases": []}
    ,{"id": "olomouc", "cc": "CZ", "flag": "🇨🇿", "lat": 49.5938, "lng": 17.2509, "active": True, "flatCount": 0, "avgPriceEur": 290, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Sreality", "Bezrealitky"], "en": "Olomouc", "native": "Olomouc", "names": {"es": "Olomouc", "en": "Olomouc", "pl": "Olomouc", "fr": "Olomouc", "de": "Olomouc", "it": "Olomouc", "pt": "Olomouc", "nl": "Olomouc"}, "aliases": []}
    ,{"id": "plzen", "cc": "CZ", "flag": "🇨🇿", "lat": 49.7384, "lng": 13.3736, "active": True, "flatCount": 0, "avgPriceEur": 300, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Sreality", "Bezrealitky"], "en": "Plzen", "native": "Plzeň", "names": {"es": "Pilsen", "en": "Plzen", "pl": "Plzen", "fr": "Plzen", "de": "Plzen", "it": "Plzen", "pt": "Pilsen", "nl": "Plzen"}, "aliases": ["Pilsen"]}
    ,{"id": "debrecen", "cc": "HU", "flag": "🇭🇺", "lat": 47.5316, "lng": 21.6273, "active": True, "flatCount": 0, "avgPriceEur": 280, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Alberlet.hu", "Ingatlan.com"], "en": "Debrecen", "native": "Debrecen", "names": {"es": "Debrecen", "en": "Debrecen", "pl": "Debrecen", "fr": "Debrecen", "de": "Debrecen", "it": "Debrecen", "pt": "Debrecen", "nl": "Debrecen"}, "aliases": []}
    ,{"id": "szeged", "cc": "HU", "flag": "🇭🇺", "lat": 46.253, "lng": 20.1414, "active": True, "flatCount": 0, "avgPriceEur": 270, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Alberlet.hu", "Ingatlan.com"], "en": "Szeged", "native": "Szeged", "names": {"es": "Szeged", "en": "Szeged", "pl": "Szeged", "fr": "Szeged", "de": "Szeged", "it": "Szeged", "pt": "Szeged", "nl": "Szeged"}, "aliases": []}
    ,{"id": "pecs", "cc": "HU", "flag": "🇭🇺", "lat": 46.0727, "lng": 18.2323, "active": True, "flatCount": 0, "avgPriceEur": 265, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Alberlet.hu", "Ingatlan.com"], "en": "Pecs", "native": "Pécs", "names": {"es": "Pécs", "en": "Pecs", "pl": "Pecs", "fr": "Pecs", "de": "Pecs", "it": "Pecs", "pt": "Pécs", "nl": "Pecs"}, "aliases": ["Pecs"]}
    ,{"id": "iasi", "cc": "RO", "flag": "🇷🇴", "lat": 47.1585, "lng": 27.6014, "active": True, "flatCount": 0, "avgPriceEur": 260, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Imobiliare.ro"], "en": "Iasi", "native": "Iași", "names": {"es": "Iași", "en": "Iasi", "pl": "Iasi", "fr": "Iasi", "de": "Iasi", "it": "Iasi", "pt": "Iași", "nl": "Iasi"}, "aliases": []}
    ,{"id": "timisoara", "cc": "RO", "flag": "🇷🇴", "lat": 45.7489, "lng": 21.2087, "active": True, "flatCount": 0, "avgPriceEur": 270, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Imobiliare.ro"], "en": "Timisoara", "native": "Timișoara", "names": {"es": "Timișoara", "en": "Timisoara", "pl": "Timisoara", "fr": "Timisoara", "de": "Timisoara", "it": "Timisoara", "pt": "Timișoara", "nl": "Timisoara"}, "aliases": []}
    ,{"id": "brasov", "cc": "RO", "flag": "🇷🇴", "lat": 45.6427, "lng": 25.5887, "active": True, "flatCount": 0, "avgPriceEur": 280, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Imobiliare.ro"], "en": "Brasov", "native": "Brașov", "names": {"es": "Brașov", "en": "Brasov", "pl": "Brasov", "fr": "Brasov", "de": "Brasov", "it": "Brasov", "pt": "Brașov", "nl": "Brasov"}, "aliases": []}
    ,{"id": "rijeka", "cc": "HR", "flag": "🇭🇷", "lat": 45.3271, "lng": 14.4422, "active": True, "flatCount": 0, "avgPriceEur": 310, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Njuskalo"], "en": "Rijeka", "native": "Rijeka", "names": {"es": "Rijeka", "en": "Rijeka", "pl": "Rijeka", "fr": "Rijeka", "de": "Rijeka", "it": "Rijeka", "pt": "Rijeka", "nl": "Rijeka"}, "aliases": []}
    ,{"id": "zadar", "cc": "HR", "flag": "🇭🇷", "lat": 44.1194, "lng": 15.2314, "active": True, "flatCount": 0, "avgPriceEur": 320, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Njuskalo"], "en": "Zadar", "native": "Zadar", "names": {"es": "Zadar", "en": "Zadar", "pl": "Zadar", "fr": "Zadar", "de": "Zadar", "it": "Zadar", "pt": "Zadar", "nl": "Zadar"}, "aliases": []}
    ,{"id": "kosice", "cc": "SK", "flag": "🇸🇰", "lat": 48.7164, "lng": 21.2611, "active": True, "flatCount": 0, "avgPriceEur": 320, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Nehnutelnosti.sk"], "en": "Kosice", "native": "Košice", "names": {"es": "Košice", "en": "Kosice", "pl": "Kosice", "fr": "Kosice", "de": "Kosice", "it": "Kosice", "pt": "Košice", "nl": "Kosice"}, "aliases": []}
    ,{"id": "maribor", "cc": "SI", "flag": "🇸🇮", "lat": 46.5547, "lng": 15.6459, "active": True, "flatCount": 0, "avgPriceEur": 310, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Nepremicnine.net"], "en": "Maribor", "native": "Maribor", "names": {"es": "Maribor", "en": "Maribor", "pl": "Maribor", "fr": "Maribor", "de": "Maribor", "it": "Maribor", "pt": "Maribor", "nl": "Maribor"}, "aliases": []}
    ,{"id": "plovdiv", "cc": "BG", "flag": "🇧🇬", "lat": 42.1354, "lng": 24.7453, "active": True, "flatCount": 0, "avgPriceEur": 240, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Imot.bg"], "en": "Plovdiv", "native": "Пловдив (Plovdiv)", "names": {"es": "Plovdiv", "en": "Plovdiv", "pl": "Plovdiv", "fr": "Plovdiv", "de": "Plovdiv", "it": "Plovdiv", "pt": "Plovdiv", "nl": "Plovdiv"}, "aliases": []}
    ,{"id": "varna", "cc": "BG", "flag": "🇧🇬", "lat": 43.2141, "lng": 27.9147, "active": True, "flatCount": 0, "avgPriceEur": 250, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Imot.bg"], "en": "Varna", "native": "Варна (Varna)", "names": {"es": "Varna", "en": "Varna", "pl": "Varna", "fr": "Varna", "de": "Varna", "it": "Varna", "pt": "Varna", "nl": "Varna"}, "aliases": []}
    ,{"id": "limassol", "cc": "CY", "flag": "🇨🇾", "lat": 34.7071, "lng": 33.0226, "active": True, "flatCount": 0, "avgPriceEur": 480, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Bazaraki"], "en": "Limassol", "native": "Λεμεσός (Lemesos)", "names": {"es": "Limasol", "en": "Limassol", "pl": "Limassol", "fr": "Limassol", "de": "Limassol", "it": "Limassol", "pt": "Limasol", "nl": "Limassol"}, "aliases": ["Lemesos"]}
    ,{"id": "msida", "cc": "MT", "flag": "🇲🇹", "lat": 35.8978, "lng": 14.4894, "active": True, "flatCount": 0, "avgPriceEur": 560, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "PropertyMarket.com.mt"], "en": "Msida / Sliema", "native": "Msida", "names": {"es": "Msida / Sliema (Malta)", "en": "Msida / Sliema", "pl": "Msida / Sliema", "fr": "Msida / Sliema", "de": "Msida / Sliema", "it": "Msida / Sliema", "pt": "Msida / Sliema (Malta)", "nl": "Msida / Sliema"}, "aliases": ["Malta", "Sliema", "St Julians"]}
    ,{"id": "lund", "cc": "SE", "flag": "🇸🇪", "lat": 55.7047, "lng": 13.191, "active": True, "flatCount": 0, "avgPriceEur": 490, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Blocket Bostad"], "en": "Lund", "native": "Lund", "names": {"es": "Lund", "en": "Lund", "pl": "Lund", "fr": "Lund", "de": "Lund", "it": "Lund", "pt": "Lund", "nl": "Lund"}, "aliases": []}
    ,{"id": "uppsala", "cc": "SE", "flag": "🇸🇪", "lat": 59.8586, "lng": 17.6389, "active": True, "flatCount": 0, "avgPriceEur": 510, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Blocket Bostad"], "en": "Uppsala", "native": "Uppsala", "names": {"es": "Uppsala", "en": "Uppsala", "pl": "Uppsala", "fr": "Uppsala", "de": "Uppsala", "it": "Uppsala", "pt": "Uppsala", "nl": "Uppsala"}, "aliases": []}
    ,{"id": "gothenburg", "cc": "SE", "flag": "🇸🇪", "lat": 57.7089, "lng": 11.9746, "active": True, "flatCount": 0, "avgPriceEur": 540, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Blocket Bostad"], "en": "Gothenburg", "native": "Göteborg", "names": {"es": "Gotemburgo", "en": "Gothenburg", "pl": "Gothenburg", "fr": "Gothenburg", "de": "Gothenburg", "it": "Gothenburg", "pt": "Gotemburgo", "nl": "Gothenburg"}, "aliases": ["Goteborg"]}
    ,{"id": "bergen", "cc": "NO", "flag": "🇳🇴", "lat": 60.3913, "lng": 5.3221, "active": True, "flatCount": 0, "avgPriceEur": 650, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Finn.no"], "en": "Bergen", "native": "Bergen", "names": {"es": "Bergen", "en": "Bergen", "pl": "Bergen", "fr": "Bergen", "de": "Bergen", "it": "Bergen", "pt": "Bergen", "nl": "Bergen"}, "aliases": []}
    ,{"id": "trondheim", "cc": "NO", "flag": "🇳🇴", "lat": 63.4305, "lng": 10.3951, "active": True, "flatCount": 0, "avgPriceEur": 620, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Finn.no"], "en": "Trondheim", "native": "Trondheim", "names": {"es": "Trondheim", "en": "Trondheim", "pl": "Trondheim", "fr": "Trondheim", "de": "Trondheim", "it": "Trondheim", "pt": "Trondheim", "nl": "Trondheim"}, "aliases": []}
    ,{"id": "aarhus", "cc": "DK", "flag": "🇩🇰", "lat": 56.1629, "lng": 10.2039, "active": True, "flatCount": 0, "avgPriceEur": 560, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "BoligPortal"], "en": "Aarhus", "native": "Aarhus", "names": {"es": "Aarhus", "en": "Aarhus", "pl": "Aarhus", "fr": "Aarhus", "de": "Aarhus", "it": "Aarhus", "pt": "Aarhus", "nl": "Aarhus"}, "aliases": []}
    ,{"id": "turku", "cc": "FI", "flag": "🇫🇮", "lat": 60.4518, "lng": 22.2666, "active": True, "flatCount": 0, "avgPriceEur": 480, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Oikotie"], "en": "Turku", "native": "Turku / Åbo", "names": {"es": "Turku", "en": "Turku", "pl": "Turku", "fr": "Turku", "de": "Turku", "it": "Turku", "pt": "Turku", "nl": "Turku"}, "aliases": ["Abo"]}
    ,{"id": "tampere", "cc": "FI", "flag": "🇫🇮", "lat": 61.4978, "lng": 23.761, "active": True, "flatCount": 0, "avgPriceEur": 500, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Oikotie"], "en": "Tampere", "native": "Tampere", "names": {"es": "Tampere", "en": "Tampere", "pl": "Tampere", "fr": "Tampere", "de": "Tampere", "it": "Tampere", "pt": "Tampere", "nl": "Tampere"}, "aliases": []}
    ,{"id": "cork", "cc": "IE", "flag": "🇮🇪", "lat": 51.8985, "lng": -8.4756, "active": True, "flatCount": 0, "avgPriceEur": 680, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Daft.ie"], "en": "Cork", "native": "Cork", "names": {"es": "Cork", "en": "Cork", "pl": "Cork", "fr": "Cork", "de": "Cork", "it": "Cork", "pt": "Cork", "nl": "Cork"}, "aliases": []}
    ,{"id": "galway", "cc": "IE", "flag": "🇮🇪", "lat": 53.2707, "lng": -9.0568, "active": True, "flatCount": 0, "avgPriceEur": 660, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Daft.ie"], "en": "Galway", "native": "Galway", "names": {"es": "Galway", "en": "Galway", "pl": "Galway", "fr": "Galway", "de": "Galway", "it": "Galway", "pt": "Galway", "nl": "Galway"}, "aliases": []}
    ,{"id": "glasgow", "cc": "GB", "flag": "🇬🇧", "lat": 55.8642, "lng": -4.2518, "active": True, "flatCount": 0, "avgPriceEur": 590, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Rightmove", "SpareRoom"], "en": "Glasgow", "native": "Glasgow", "names": {"es": "Glasgow", "en": "Glasgow", "pl": "Glasgow", "fr": "Glasgow", "de": "Glasgow", "it": "Glasgow", "pt": "Glasgow", "nl": "Glasgow"}, "aliases": []}
    ,{"id": "bristol", "cc": "GB", "flag": "🇬🇧", "lat": 51.4545, "lng": -2.5879, "active": True, "flatCount": 0, "avgPriceEur": 690, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Rightmove", "SpareRoom"], "en": "Bristol", "native": "Bristol", "names": {"es": "Bristol", "en": "Bristol", "pl": "Bristol", "fr": "Bristol", "de": "Bristol", "it": "Bristol", "pt": "Bristol", "nl": "Bristol"}, "aliases": []}
    ,{"id": "oxford", "cc": "GB", "flag": "🇬🇧", "lat": 51.752, "lng": -1.2577, "active": True, "flatCount": 0, "avgPriceEur": 790, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Rightmove", "SpareRoom"], "en": "Oxford", "native": "Oxford", "names": {"es": "Oxford", "en": "Oxford", "pl": "Oxford", "fr": "Oxford", "de": "Oxford", "it": "Oxford", "pt": "Oxford", "nl": "Oxford"}, "aliases": []}
    ,{"id": "cambridge", "cc": "GB", "flag": "🇬🇧", "lat": 52.2053, "lng": 0.1218, "active": True, "flatCount": 0, "avgPriceEur": 780, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Rightmove", "SpareRoom"], "en": "Cambridge", "native": "Cambridge", "names": {"es": "Cambridge", "en": "Cambridge", "pl": "Cambridge", "fr": "Cambridge", "de": "Cambridge", "it": "Cambridge", "pt": "Cambridge", "nl": "Cambridge"}, "aliases": []}
    ,{"id": "lausanne", "cc": "CH", "flag": "🇨🇭", "lat": 46.5197, "lng": 6.6323, "active": True, "flatCount": 0, "avgPriceEur": 890, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Flatfox"], "en": "Lausanne", "native": "Lausanne", "names": {"es": "Lausana", "en": "Lausanne", "pl": "Lausanne", "fr": "Lausanne", "de": "Lausanne", "it": "Lausanne", "pt": "Lausana", "nl": "Lausanne"}, "aliases": []}
    ,{"id": "bern", "cc": "CH", "flag": "🇨🇭", "lat": 46.948, "lng": 7.4474, "active": True, "flatCount": 0, "avgPriceEur": 830, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Flatfox"], "en": "Bern", "native": "Bern", "names": {"es": "Berna", "en": "Bern", "pl": "Bern", "fr": "Bern", "de": "Bern", "it": "Bern", "pt": "Berna", "nl": "Bern"}, "aliases": []}
    ,{"id": "tartu", "cc": "EE", "flag": "🇪🇪", "lat": 58.378, "lng": 26.729, "active": True, "flatCount": 0, "avgPriceEur": 290, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "KV.ee"], "en": "Tartu", "native": "Tartu", "names": {"es": "Tartu", "en": "Tartu", "pl": "Tartu", "fr": "Tartu", "de": "Tartu", "it": "Tartu", "pt": "Tartu", "nl": "Tartu"}, "aliases": []}
    ,{"id": "kaunas", "cc": "LT", "flag": "🇱🇹", "lat": 54.8985, "lng": 23.9036, "active": True, "flatCount": 0, "avgPriceEur": 280, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Aruodas.lt"], "en": "Kaunas", "native": "Kaunas", "names": {"es": "Kaunas", "en": "Kaunas", "pl": "Kaunas", "fr": "Kaunas", "de": "Kaunas", "it": "Kaunas", "pt": "Kaunas", "nl": "Kaunas"}, "aliases": []}
    ,{"id": "istanbul", "cc": "TR", "flag": "🇹🇷", "lat": 41.0082, "lng": 28.9784, "active": True, "flatCount": 0, "avgPriceEur": 340, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Sahibinden", "Hepsiemlak"], "en": "Istanbul", "native": "İstanbul", "names": {"es": "Estambul", "en": "Istanbul", "pl": "Istanbul", "fr": "Istanbul", "de": "Istanbul", "it": "Istanbul", "pt": "Estambul", "nl": "Istanbul"}, "aliases": ["Estambul", "Turquia", "Turkey"]}
    ,{"id": "ankara", "cc": "TR", "flag": "🇹🇷", "lat": 39.9334, "lng": 32.8597, "active": True, "flatCount": 0, "avgPriceEur": 250, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Sahibinden", "Hepsiemlak"], "en": "Ankara", "native": "Ankara", "names": {"es": "Ankara", "en": "Ankara", "pl": "Ankara", "fr": "Ankara", "de": "Ankara", "it": "Ankara", "pt": "Ankara", "nl": "Ankara"}, "aliases": ["Turquia", "Turkey"]}
    ,{"id": "izmir", "cc": "TR", "flag": "🇹🇷", "lat": 38.4237, "lng": 27.1428, "active": True, "flatCount": 0, "avgPriceEur": 280, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Sahibinden", "Hepsiemlak"], "en": "Izmir", "native": "İzmir", "names": {"es": "Esmirna", "en": "Izmir", "pl": "Izmir", "fr": "Izmir", "de": "Izmir", "it": "Izmir", "pt": "Esmirna", "nl": "Izmir"}, "aliases": ["Esmirna", "Turquia", "Turkey"]}
    ,{"id": "novi-sad", "cc": "RS", "flag": "🇷🇸", "lat": 45.2671, "lng": 19.8335, "active": True, "flatCount": 0, "avgPriceEur": 280, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "HaloOglasi"], "en": "Novi Sad", "native": "Нови Сад (Novi Sad)", "names": {"es": "Novi Sad", "en": "Novi Sad", "pl": "Novi Sad", "fr": "Novi Sad", "de": "Novi Sad", "it": "Novi Sad", "pt": "Novi Sad", "nl": "Novi Sad"}, "aliases": ["Serbia"]}
    ,{"id": "skopje", "cc": "MK", "flag": "🇲🇰", "lat": 41.9981, "lng": 21.4254, "active": True, "flatCount": 0, "avgPriceEur": 240, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "Pazar3"], "en": "Skopje", "native": "Скопје (Skopje)", "names": {"es": "Skopie", "en": "Skopje", "pl": "Skopje", "fr": "Skopje", "de": "Skopje", "it": "Skopje", "pt": "Skopie", "nl": "Skopje"}, "aliases": ["Macedonia"]}
    ,{"id": "tirana", "cc": "AL", "flag": "🇦🇱", "lat": 41.3275, "lng": 19.8187, "active": True, "flatCount": 0, "avgPriceEur": 270, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "MerrJep"], "en": "Tirana", "native": "Tiranë", "names": {"es": "Tirana", "en": "Tirana", "pl": "Tirana", "fr": "Tirana", "de": "Tirana", "it": "Tirana", "pt": "Tirana", "nl": "Tirana"}, "aliases": ["Albania"]}
    ,{"id": "sarajevo", "cc": "BA", "flag": "🇧🇦", "lat": 43.8563, "lng": 18.4131, "active": True, "flatCount": 0, "avgPriceEur": 260, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "OLX.ba"], "en": "Sarajevo", "native": "Sarajevo", "names": {"es": "Sarajevo", "en": "Sarajevo", "pl": "Sarajevo", "fr": "Sarajevo", "de": "Sarajevo", "it": "Sarajevo", "pt": "Sarajevo", "nl": "Sarajevo"}, "aliases": ["Bosnia"]}
    ,{"id": "podgorica", "cc": "ME", "flag": "🇲🇪", "lat": 42.4304, "lng": 19.2594, "active": True, "flatCount": 0, "avgPriceEur": 290, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "RealEstate.me"], "en": "Podgorica", "native": "Podgorica", "names": {"es": "Podgorica", "en": "Podgorica", "pl": "Podgorica", "fr": "Podgorica", "de": "Podgorica", "it": "Podgorica", "pt": "Podgorica", "nl": "Podgorica"}, "aliases": ["Montenegro"]}
    ,{"id": "kyiv", "cc": "UA", "flag": "🇺🇦", "lat": 50.4501, "lng": 30.5234, "active": True, "flatCount": 0, "avgPriceEur": 260, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "OLX UA"], "en": "Kyiv", "native": "Київ (Kyiv)", "names": {"es": "Kiev", "en": "Kyiv", "pl": "Kyiv", "fr": "Kyiv", "de": "Kyiv", "it": "Kyiv", "pt": "Kiev", "nl": "Kyiv"}, "aliases": ["Kiev", "Ucrania", "Ukraine"]}
    ,{"id": "lviv", "cc": "UA", "flag": "🇺🇦", "lat": 49.8397, "lng": 24.0297, "active": True, "flatCount": 0, "avgPriceEur": 250, "portals": ["HousingAnywhere", "Spotahome", "Uniplaces", "Flatio", "Erasmusu", "OLX UA"], "en": "Lviv", "native": "Львів (Lviv)", "names": {"es": "Leópolis", "en": "Lviv", "pl": "Lviv", "fr": "Lviv", "de": "Lviv", "it": "Lviv", "pt": "Leópolis", "nl": "Lviv"}, "aliases": ["Lvov", "Ucrania", "Ukraine"]}
]

# Attach all additional pan-European cities & real portal deep-links from europe_providers.py
_FLAGS = {
    "ES": "🇪🇸", "IT": "🇮🇹", "FR": "🇫🇷", "DE": "🇩🇪", "GB": "🇬🇧", "PT": "🇵🇹", "PL": "🇵🇱",
    "NL": "🇳🇱", "BE": "🇧🇪", "AT": "🇦🇹", "CH": "🇨🇭", "CZ": "🇨🇿", "SK": "🇸🇰", "HU": "🇭🇺",
    "RO": "🇷🇴", "BG": "🇧🇬", "GR": "🇬🇷", "HR": "🇭🇷", "SI": "🇸🇮", "SE": "🇸🇪", "NO": "🇳🇴",
    "DK": "🇩🇰", "FI": "🇫🇮", "IS": "🇮🇸", "EE": "🇪🇪", "LV": "🇱🇻", "LT": "🇱🇹", "IE": "🇮🇪",
    "RS": "🇷🇸", "BA": "🇧🇦", "MK": "🇲🇰", "AL": "🇦🇱", "ME": "🇲🇪", "XK": "🇽🇰", "MD": "🇲🇩",
    "UA": "🇺🇦", "GE": "🇬🇪", "AM": "🇦🇲", "TR": "🇹🇷", "CY": "🇨🇾", "AD": "🇦🇩", "MC": "🇲🇨",
    "SM": "🇸🇲", "LI": "🇱🇮", "GI": "🇬🇮", "FO": "🇫🇴", "LU": "🇱🇺", "MT": "🇲🇹",
}
_AVG_PRICE_BY_CC = {
    "CH": 860, "NO": 640, "LU": 950, "IE": 670, "GB": 620, "NL": 590, "DK": 560, "IS": 700,
    "SE": 510, "FI": 490, "AT": 470, "DE": 460, "FR": 440, "BE": 460, "MC": 1400, "LI": 900,
    "AD": 540, "GI": 780, "FO": 590, "MT": 520, "CY": 430, "IT": 390, "ES": 320, "SM": 410,
    "PT": 330, "SI": 330, "HR": 330, "CZ": 310, "SK": 300, "PL": 285, "EE": 310, "LV": 280,
    "LT": 290, "HU": 275, "GR": 290, "RO": 270, "BG": 250, "RS": 280, "BA": 250, "ME": 290,
    "MK": 235, "AL": 255, "XK": 240, "MD": 240, "UA": 250, "GE": 290, "AM": 300, "TR": 270,
}
_SPECIAL_NAMES_ES = {
    "a-coruna": "A Coruña", "leon": "León", "gijon": "Gijón", "logrono": "Logroño",
    "castellon": "Castellón de la Plana", "avila": "Ávila", "caceres": "Cáceres", "jaen": "Jaén",
    "almeria": "Almería", "alcala-de-henares": "Alcalá de Henares", "leganes": "Leganés",
    "the-hague": "La Haya", "bruges": "Brujas", "lucerne": "Lucerna", "gottingen": "Gotinga",
    "wurzburg": "Wurzburgo", "augsburg": "Augsburgo", "lubeck": "Lübeck", "osnabruck": "Osnabrück",
    "saarbrucken": "Sarrebruck", "regensburg": "Ratisbona", "mainz": "Maguncia", "clermont-ferrand": "Clermont-Ferrand",
    "orleans": "Orléans", "besancon": "Besançon", "saint-etienne": "Saint-Étienne", "chambery": "Chambéry",
    "nimes": "Nîmes", "reggio-calabria": "Regio de Calabria", "laquila": "L'Aquila", "setubal": "Setúbal",
    "guimaraes": "Guimarães", "covilha": "Covilhã", "braganca": "Bragança", "santarem": "Santarém",
    "portimao": "Portimão", "rzeszow": "Rzeszów", "zielona-gora": "Zielona Góra", "czestochowa": "Częstochowa",
    "bielsko-biala": "Bielsko-Biała", "slupsk": "Słupsk", "ceske-budejovice": "České Budějovice",
    "hradec-kralove": "Hradec Králové", "zlin": "Zlín", "zilina": "Žilina", "banska-bystrica": "Banská Bystrica",
    "presov": "Prešov", "gyor": "Győr", "veszprem": "Veszprém", "godollo": "Gödöllő",
    "constanta": "Constanza", "galati": "Galați", "ploiesti": "Ploiești", "targu-mures": "Târgu Mureș",
    "malmo": "Malmö", "linkoping": "Linköping", "umea": "Umeå", "orebro": "Örebro", "vaxjo": "Växjö",
    "jonkoping": "Jönköping", "lulea": "Luleå", "tromso": "Tromsø", "bodo": "Bodø", "as-norway": "Ås",
    "jyvaskyla": "Jyväskylä", "parnu": "Pärnu", "liepaja": "Liepāja", "klaipeda": "Klaipėda",
    "siauliai": "Šiauliai", "panevezys": "Panevėžys", "nis": "Niš", "ohrid": "Ohrid", "stip": "Štip",
    "durres": "Durrës", "shkoder": "Shkodër", "vlore": "Vlorë", "niksic": "Nikšić", "chisinau": "Chisináu",
    "eskisehir": "Eskişehir", "canakkale": "Çanakkale", "torshavn": "Tórshavn", "louvain-la-neuve": "Lovaina la Nueva",
    "neuchatel": "Neuchâtel", "st-polten": "Sankt Pölten", "paphos": "Pafos", "larnaca": "Lárnaca",
    "famagusta": "Famagusta", "tbilisi": "Tiflis", "yerevan": "Ereván", "kharkiv": "Járkov", "odesa": "Odesa",
}
_SPECIAL_ALIASES = {
    "burgos": ["Castilla y León", "UBU", "Universidad de Burgos", "España", "Spain"],
    "the-hague": ["Den Haag", "'s-Gravenhage", "Netherlands", "Holanda"],
    "bruges": ["Brugge", "Belgium", "Bélgica"],
    "lucerne": ["Luzern", "Switzerland", "Suiza"],
    "a-coruna": ["La Coruña", "Coruña", "Galicia"],
    "vitoria": ["Vitoria", "Gasteiz", "País Vasco", "Euskadi"],
    "castellon": ["Castelló", "Castellón", "Comunidad Valenciana"],
    "las-palmas": ["Gran Canaria", "Canarias", "ULPGC"],
    "alcala-de-henares": ["Alcalá", "UAH", "Madrid"],
    "st-gallen": ["Sankt Gallen"],
    "st-andrews": ["Saint Andrews", "Scotland"],
}

try:
    import sys as _sys
    _app_dir = os.path.dirname(os.path.abspath(__file__))
    if _app_dir not in _sys.path:
        _sys.path.insert(0, _app_dir)
    from europe_providers import EUROPE_CITY_SLUGS as _EU_CITY_SLUGS

    _existing_ids = {c["id"] for c in CITIES}
    for _cid, _info in _EU_CITY_SLUGS.items():
        if _cid in _existing_ids:
            continue
        _cc = _info.get("cc", "EU")
        _en_name = _info.get("name", _cid.replace("-", " ").title())
        _es_name = _SPECIAL_NAMES_ES.get(_cid, _en_name)
        _local_names = [n for n, _ in _info.get("local_links", [])]
        _portals = list(dict.fromkeys(EU_CORE + _local_names))
        _aliases = list(dict.fromkeys([_info.get("country", "").replace("-", " ")] + _SPECIAL_ALIASES.get(_cid, [])))
        CITIES.append({
            "id": _cid,
            "cc": _cc,
            "flag": _FLAGS.get(_cc, "🇪🇺"),
            "lat": _info["lat"],
            "lng": _info["lng"],
            "active": True,
            "flatCount": 0,
            "avgPriceEur": _AVG_PRICE_BY_CC.get(_cc, 350),
            "portals": _portals,
            "en": _en_name,
            "native": _es_name if _cc == "ES" else _en_name,
            "names": {
                "es": _es_name, "en": _en_name, "pl": _en_name, "fr": _en_name,
                "de": _en_name, "it": _en_name, "pt": _es_name if _cc in ("ES", "PT") else _en_name, "nl": _en_name,
            },
            "aliases": [a for a in _aliases if a],
        })
        _existing_ids.add(_cid)

    for _city in CITIES:
        _info = _EU_CITY_SLUGS.get(_city["id"])
        if _info:
            _city["portalConfig"] = {
                "ha": _info.get("ha", ""),
                "pepe": _info.get("pepe", ""),
                "spotahome": _info.get("spotahome", ""),
                "uniplaces": _info.get("uniplaces", ""),
                "flatio": _info.get("flatio", ""),
                "erasmusu": _info.get("erasmusu", ""),
                "localLinks": [[n, u] for n, u in _info.get("local_links", [])],
            }
except Exception as _exc:
    print(f"Warning: could not attach portalConfig from europe_providers: {_exc}")

with open("flatpulse-app/data/cities.json", "w", encoding="utf-8") as f:
    json.dump(CITIES, f, ensure_ascii=False, indent=2)

# 3. NORMALIZED CLEAN WARSAW FLATS DATASET (optional local legacy files)
if os.path.exists("all_apts_v2.json"):
    with open("all_apts_v2.json", "r", encoding="utf-8") as f:
        raw_apts = json.load(f)
else:
    raw_apts = []
if os.path.exists("photos_base64.json"):
    with open("photos_base64.json", "r", encoding="utf-8") as f:
        photos_b64 = json.load(f)
else:
    photos_b64 = {}

def clean_str(val):
    if val is None:
        return ""
    return html_lib.unescape(str(val)).strip()

def parse_pln(val, fallback=0):
    if isinstance(val, (int, float)):
        return int(round(val))
    s = clean_str(val).replace(".", "").replace(",", ".")
    m = re.search(r"(\d+(?:\.\d+)?)", s)
    return int(round(float(m.group(1)))) if m else fallback

def parse_eur(val, fallback=0.0):
    if isinstance(val, (int, float)):
        return float(val)
    s = clean_str(val).replace(".", "").replace(",", ".")
    m = re.search(r"(\d+(?:\.\d+)?)", s)
    return float(m.group(1)) if m else fallback

def translate_pl_title_es(title):
    s = clean_str(title)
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
        (r"\bAire Acond\.?", "aire acondicionado"),
        (r"\bzmywark[aąę]\b", "lavavajillas"),
        (r"\bpralk[aąę]\b", "lavadora"),
        (r"\bpokoje\b", "hab."),
        (r"\bpok\.", "hab."),
        (r"\b(\d+)P\b", r"\1 hab."),
        (r"\s*,\s*3 Camas Reales\b", ""),
        (r"\s*0%\s*Com\.?", ""),
        (r"\s*-\s*¡([^!]+)!", r" · \1"),
        (r"\s*\|\s*", " · "),
    ]
    for pat, rep in replacements:
        s = re.sub(pat, rep, s, flags=re.IGNORECASE)
    s = re.sub(r"\s{2,}", " ", s).strip(" ·,-|")
    return s

raw_queue_titles = {}
if os.path.exists("scraper_v3/dec18/queue.json"):
    for qitem in json.load(open("scraper_v3/dec18/queue.json", encoding="utf-8")):
        if qitem.get("url") and qitem.get("title"):
            raw_queue_titles[qitem["url"].split("?")[0].rstrip("/")] = clean_str(qitem["title"])

flats = []
for a in raw_apts:
    aid = str(a["id"])
    name = clean_str(a.get("name", ""))
    sub = clean_str(a.get("sub", ""))
    address = clean_str(a.get("address", "")) or name
    district = clean_str(a.get("district") or a.get("zone") or "Varsovia")
    platform = clean_str(a.get("platform") or a.get("plat") or "Portal local")
    rooms_badge = clean_str(a.get("rooms_badge", ""))
    fee_label = clean_str(a.get("fee_label", ""))
    fee_detail = clean_str(a.get("fee_detail", ""))
    stay_badge = clean_str(a.get("stay_badge", ""))
    metro_station = clean_str(a.get("metro_station", ""))
    metro_line = clean_str(a.get("metro_line", "")) or ("M2" if "M2" in clean_str(a.get("metro_name", "")) else "M1")
    metro_dist = clean_str(a.get("metro_dist", ""))
    desc = clean_str(a.get("description") or a.get("rooms_detail") or sub)

    m2_raw = a.get("area_m2") or a.get("m2") or 55
    m2_match = re.search(r"(\d+)", str(m2_raw))
    area_m2 = int(m2_match.group(1)) if m2_match else 55

    total_pln = parse_pln(a.get("total_pln") or a.get("_totalPln"), 0)
    if total_pln == 0 and a.get("eur_per_person"):
        total_pln = int(round((float(a["eur_per_person"]) * 3.0) / 0.2267))

    rent_pln = parse_pln(a.get("rent_pln") or a.get("base_pln"), 0)
    if rent_pln == 0 or rent_pln > total_pln:
        rent_pln = int(round(total_pln * 0.78))
    bills_pln = max(0, total_pln - rent_pln)

    dep_pln = parse_pln(a.get("dep_pln"), 0)
    if dep_pln == 0 and a.get("dep_t"):
        dep_pln = int(round(parse_eur(a["dep_t"], 0) / 0.2267))
    if dep_pln == 0:
        dep_pln = rent_pln

    rooms = a.get("rooms")
    if not isinstance(rooms, int):
        rooms = 4 if ("4 pok" in rooms_badge.lower() or "salón" in rooms_badge.lower() or "salon" in rooms_badge.lower()) else 3

    has_salon = bool(a.get("score_salon", 0) > 0 or rooms >= 4 or "salón" in rooms_badge.lower() or "salon" in rooms_badge.lower() or "salón" in desc.lower())
    comm_eur = parse_eur(a.get("commission_eur") if a.get("commission_eur") is not None else a.get("comm_eur", 0), 0.0)
    no_commission = bool(comm_eur == 0 and ("0%" in platform.lower() or "0%" in stay_badge or "0,00" in fee_label or "particular" in platform.lower() or "directo propietario" in fee_label.lower() or "trato directo" in desc.lower()))

    price_per_m2_pln = round(total_pln / max(area_m2, 1), 1)
    agency_fee_pln = 0 if no_commission else (int(round(comm_eur / 0.2267)) if comm_eur > 0 else rent_pln)
    clean_url = a["url"].split("?")[0].rstrip("/")
    raw_title = raw_queue_titles.get(clean_url) or name
    display_title = translate_pl_title_es(raw_title)
    if price_per_m2_pln <= 78:
        value_tier = "great"
        value_score = 95
    elif price_per_m2_pln <= 92:
        value_tier = "good"
        value_score = 84
    else:
        value_tier = "fair"
        value_score = 72

    labels = [clean_str(x) for x in a.get("gallery_labels", [])]
    gallery = a.get("gallery", [])

    flats.append({
        "id": int(a["id"]),
        "city_id": "warsaw",
        "name": name,
        "raw_title": raw_title,
        "display_title": display_title,
        "sub": sub,
        "address": address,
        "district": district,
        "platform": platform,
        "platform_key": platform.split("/")[0].strip(),
        "url": a["url"],
        "lat": float(a["lat"]),
        "lng": float(a["lng"]),
        "metro_station": metro_station,
        "metro_line": metro_line,
        "metro_walk_min": int(a.get("metro_walk_min", 10)),
        "metro_dist": metro_dist,
        "area_m2": area_m2,
        "rooms": rooms,
        "has_salon": has_salon,
        "bed_type": clean_str(a.get("bed_type", "mixed")),
        "dishwasher": bool(a.get("dishwasher", True)),
        "washer": bool(a.get("washer", True)),
        "furnished": True,
        "total_pln": total_pln,
        "rent_pln": rent_pln,
        "bills_pln": bills_pln,
        "deposit_pln": dep_pln,
        "no_commission": no_commission,
        "commission_eur": comm_eur,
        "agency_fee_pln": agency_fee_pln,
        "fee_label": fee_label or ("0,00 € (Directo)" if no_commission else "Agencia"),
        "fee_detail": fee_detail,
        "price_per_m2_pln": price_per_m2_pln,
        "value_tier": value_tier,
        "value_score": value_score,
        "scam_risk_score": 0,
        "score_total": int(a.get("score_total", 85)),
        "score_beds": int(a.get("score_beds", 30)),
        "score_price": int(a.get("score_price", 20)),
        "score_transport": int(a.get("score_transport", 17)),
        "score_washer": int(a.get("score_washer", 10)),
        "score_dishwasher": int(a.get("score_dishwasher", 8)),
        "score_salon": int(a.get("score_salon", 0)),
        "is_new": bool(a.get("is_new", False)),
        "description": desc,
        "cover": photos_b64.get(aid, gallery[0] if gallery else ""),
        "gallery": gallery,
        "gallery_labels": labels
    })

with open("flatpulse-app/data/warsaw_flats.json", "w", encoding="utf-8") as f:
    json.dump(flats, f, ensure_ascii=False, indent=2)

# 4. OFFLINE-COMPATIBLE JS BUNDLE (for file:// + HTTP + GitHub Pages — equal empty initial flats for all cities)
bundle_js = (
    "window.FLATPULSE_LOCALES = " + json.dumps(LOCALES, ensure_ascii=False) + ";\n"
    "window.FLATPULSE_CITIES = " + json.dumps(CITIES, ensure_ascii=False) + ";\n"
    "window.FLATPULSE_FLATS = [];\n"
    "window.FLATEU_LOCALES = window.FLATPULSE_LOCALES;\n"
    "window.FLATEU_CITIES = window.FLATPULSE_CITIES;\n"
    "window.FLATEU_FLATS = window.FLATPULSE_FLATS;\n"
)
with open("flatpulse-app/data/bundle.js", "w", encoding="utf-8") as f:
    f.write(bundle_js)

print(f"Generated {len(LOCALES)} locales, {len(CITIES)} cities, {len(flats)} normalized flats, and bundle.js ({len(bundle_js)} chars).")
