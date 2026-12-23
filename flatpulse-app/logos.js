/* FlatEU Monochrome White Transparent Portal Logos (viewBox 0 0 180 40, no background rects) */
(function () {
  "use strict";

  const SVG_OPEN = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 40" fill="none" role="img" aria-label="';
  const FONT = "font-family=\"'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif\"";

  function wrap(label, inner) {
    const esc = String(label || "")
      .replace(/&/g, "&amp;")
      .replace(/"/g, "&quot;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
    return SVG_OPEN + esc + '">' + inner + "</svg>";
  }

  function escText(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
  }

  const FLATEU_LOGOS = {
    "HousingAnywhere": wrap(
      "HousingAnywhere",
      '<path d="M12 22.5 21 14l9 8.5M15 20.5V30h12v-9.5" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<circle cx="21" cy="23.5" r="2" fill="currentColor"/>' +
      '<text x="38" y="25" ' + FONT + ' font-size="12.5" font-weight="700" letter-spacing="-0.25" fill="currentColor">Housing<tspan font-weight="400" opacity="0.88">Anywhere</tspan></text>'
    ),

    "Pepe Housing": wrap(
      "Pepe Housing",
      '<path d="M14 29V15.5a5.5 5.5 0 0 1 11 0v1.2a5.5 5.5 0 0 1-5.5 5.3H14" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<circle cx="24.5" cy="26.5" r="2.2" fill="currentColor"/>' +
      '<text x="35" y="25.5" ' + FONT + ' font-size="13.5" font-weight="800" letter-spacing="-0.2" fill="currentColor">Pepe<tspan font-weight="400" opacity="0.85"> Housing</tspan></text>'
    ),

    "Otodom": wrap(
      "Otodom",
      '<circle cx="22" cy="20" r="8.5" stroke="currentColor" stroke-width="2.6"/>' +
      '<path d="M17.8 20.6 22 16.5l4.2 4.1" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<text x="38" y="26" ' + FONT + ' font-size="18.5" font-weight="800" letter-spacing="-0.6" fill="currentColor">otodom</text>'
    ),

    "OLX": wrap(
      "OLX",
      '<circle cx="67" cy="20" r="9.2" stroke="currentColor" stroke-width="4.2"/>' +
      '<path d="M84 9.5v20.2h10.5" stroke="currentColor" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<path d="m101.5 11.5 14 17m0-17-14 17" stroke="currentColor" stroke-width="4.2" stroke-linecap="round"/>'
    ),

    "Adresowo": wrap(
      "Adresowo",
      '<path d="M22 11a7 7 0 0 1 7 7c0 5-7 11.5-7 11.5S15 23 15 18a7 7 0 0 1 7-7Z" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/>' +
      '<circle cx="22" cy="18" r="2.3" fill="currentColor"/>' +
      '<text x="37" y="25.5" ' + FONT + ' font-size="16" font-weight="700" letter-spacing="-0.3" fill="currentColor">adresowo<tspan font-weight="400" opacity="0.78">.pl</tspan></text>'
    ),

    "Morizon": wrap(
      "Morizon",
      '<path d="M15 27V14l7 7 7-7v13" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<text x="38" y="25.5" ' + FONT + ' font-size="16.5" font-weight="800" letter-spacing="0.4" fill="currentColor">MORIZON</text>'
    ),

    "Gratka": wrap(
      "Gratka",
      '<path d="M27.5 16.5A8 8 0 1 0 29 21h-7" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<circle cx="22" cy="21" r="1.5" fill="currentColor"/>' +
      '<text x="38" y="26" ' + FONT + ' font-size="18" font-weight="700" letter-spacing="-0.5" fill="currentColor">gratka<tspan font-weight="400" opacity="0.72">.pl</tspan></text>'
    ),

    "Gethome": wrap(
      "Gethome",
      '<path d="M14 21 22 13l8 8" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<path d="M16.5 21v7.5h11V21" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<text x="38" y="25.5" ' + FONT + ' font-size="17" font-weight="700" letter-spacing="-0.4" fill="currentColor">get<tspan font-weight="400" opacity="0.86">home</tspan></text>'
    ),

    "Spotahome": wrap(
      "Spotahome",
      '<path d="M21 11.5c-4 0-7.2 3.1-7.2 7.1 0 5.3 7.2 10.9 7.2 10.9s7.2-5.6 7.2-10.9c0-4-3.2-7.1-7.2-7.1Z" stroke="currentColor" stroke-width="2.1" stroke-linejoin="round"/>' +
      '<path d="M18 19.2 21 16.4l3 2.8v2.6h-6v-2.6Z" fill="currentColor"/>' +
      '<text x="36" y="25.5" ' + FONT + ' font-size="15.5" font-weight="700" letter-spacing="-0.3" fill="currentColor">spota<tspan font-weight="400" opacity="0.88">home</tspan></text>'
    ),

    "Uniplaces": wrap(
      "Uniplaces",
      '<path d="M15 13v8.5a6.5 6.5 0 0 0 13 0V13" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"/>' +
      '<circle cx="21.5" cy="19.5" r="2.2" fill="currentColor"/>' +
      '<text x="37" y="25.5" ' + FONT + ' font-size="16.5" font-weight="700" letter-spacing="-0.3" fill="currentColor">uni<tspan font-weight="400" opacity="0.88">places</tspan></text>'
    ),

    "Flatio": wrap(
      "Flatio",
      '<path d="M17 28V13h11M17 20.5h8" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<circle cx="29" cy="13" r="2" fill="currentColor"/>' +
      '<text x="41" y="26" ' + FONT + ' font-size="19" font-weight="800" letter-spacing="-0.4" fill="currentColor">Flatio</text>'
    ),

    "Erasmusu": wrap(
      "Erasmusu",
      '<circle cx="22" cy="20" r="8.5" stroke="currentColor" stroke-width="1.9"/>' +
      '<path d="M13.5 20h17M22 11.5c2.6 2.3 2.6 14.7 0 17M22 11.5c-2.6 2.3-2.6 14.7 0 17" stroke="currentColor" stroke-width="1.4"/>' +
      '<text x="38" y="25.5" ' + FONT + ' font-size="16.5" font-weight="700" letter-spacing="-0.3" fill="currentColor">erasmusu</text>'
    ),

    "Idealista": wrap(
      "Idealista",
      '<path d="M16 28V15l7 7V28" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<circle cx="23" cy="13" r="2.2" fill="currentColor"/>' +
      '<text x="36" y="26" ' + FONT + ' font-size="18.5" font-weight="800" letter-spacing="-0.6" fill="currentColor">idealista</text>'
    ),

    "Idealista PT": wrap(
      "Idealista PT",
      '<circle cx="20" cy="13" r="2" fill="currentColor"/>' +
      '<path d="M20 17.5V28" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"/>' +
      '<text x="31" y="25.5" ' + FONT + ' font-size="16.5" font-weight="800" letter-spacing="-0.5" fill="currentColor">idealista<tspan font-size="10.5" font-weight="600" dx="4" opacity="0.72">PT</tspan></text>'
    ),

    "Idealista IT": wrap(
      "Idealista IT",
      '<circle cx="20" cy="13" r="2" fill="currentColor"/>' +
      '<path d="M20 17.5V28" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"/>' +
      '<text x="31" y="25.5" ' + FONT + ' font-size="16.5" font-weight="800" letter-spacing="-0.5" fill="currentColor">idealista<tspan font-size="10.5" font-weight="600" dx="4" opacity="0.72">IT</tspan></text>'
    ),

    "Fotocasa": wrap(
      "Fotocasa",
      '<path d="M14 21 22 13l8 8v7.5H14V21Z" stroke="currentColor" stroke-width="2.1" stroke-linejoin="round"/>' +
      '<circle cx="22" cy="22" r="2.6" stroke="currentColor" stroke-width="1.8"/>' +
      '<text x="38" y="25.5" ' + FONT + ' font-size="17" font-weight="800" letter-spacing="-0.4" fill="currentColor">fotocasa</text>'
    ),

    "Pisos.com": wrap(
      "Pisos.com",
      '<path d="M14 27.5V15.5l8-3.5 8 3.5v12M14 21.5h16" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<circle cx="19" cy="18.5" r="1.2" fill="currentColor"/>' +
      '<circle cx="25" cy="18.5" r="1.2" fill="currentColor"/>' +
      '<text x="37" y="25.5" ' + FONT + ' font-size="16.5" font-weight="800" letter-spacing="-0.35" fill="currentColor">pisos<tspan font-weight="400" opacity="0.72">.com</tspan></text>'
    ),

    "Immobiliare.it": wrap(
      "Immobiliare.it",
      '<path d="M13 21.5 20.5 14 28 21.5M15.5 20.5V28h10v-7.5" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<text x="35" y="25" ' + FONT + ' font-size="14.5" font-weight="700" letter-spacing="-0.3" fill="currentColor">Immobiliare<tspan font-weight="400" opacity="0.75">.it</tspan></text>'
    ),

    "Subito": wrap(
      "Subito",
      '<path d="M15 24l4.5-9 3.5 5 5.5-7" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<circle cx="28.5" cy="13" r="1.8" fill="currentColor"/>' +
      '<text x="38" y="26" ' + FONT + ' font-size="19" font-weight="800" letter-spacing="-0.4" fill="currentColor">Subito</text>'
    ),

    "WG-Gesucht": wrap(
      "WG-Gesucht",
      '<path d="M13 15l3 11 4-9 4 9 3-11" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<text x="35" y="25.5" ' + FONT + ' font-size="15.5" font-weight="800" letter-spacing="-0.25" fill="currentColor">WG-<tspan font-weight="500" opacity="0.88">Gesucht</tspan></text>'
    ),

    "ImmoScout24": wrap(
      "ImmoScout24",
      '<path d="M13 20.5 20 13.5l7 7" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<path d="M16 20v7.5h8V20" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>' +
      '<text x="34" y="25" ' + FONT + ' font-size="14" font-weight="700" letter-spacing="-0.3" fill="currentColor">ImmoScout<tspan font-weight="800" opacity="0.8">24</tspan></text>'
    ),

    "Leboncoin": wrap(
      "Leboncoin",
      '<circle cx="19" cy="20" r="6" stroke="currentColor" stroke-width="2.2"/>' +
      '<path d="M19 11v2.5M19 26.5V29M10 20h2.5M25.5 20H28" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>' +
      '<text x="36" y="25.5" ' + FONT + ' font-size="17" font-weight="800" letter-spacing="-0.4" fill="currentColor">leboncoin</text>'
    ),

    "SeLoger": wrap(
      "SeLoger",
      '<path d="M15 26l6.5-13L28 26M18 22.5h7" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<text x="36" y="26" ' + FONT + ' font-size="18" font-weight="700" letter-spacing="-0.3" fill="currentColor">Se<tspan font-weight="800">Loger</tspan></text>'
    ),

    "Funda": wrap(
      "Funda",
      '<path d="M14 21 22 13l8 8v7H14v-7Z" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/>' +
      '<path d="M19.5 28v-5h5v5" stroke="currentColor" stroke-width="2"/>' +
      '<text x="39" y="26" ' + FONT + ' font-size="19.5" font-weight="800" letter-spacing="-0.5" fill="currentColor">funda</text>'
    ),

    "Pararius": wrap(
      "Pararius",
      '<path d="M16 28V14h6a4.5 4.5 0 0 1 0 9h-6" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<text x="36" y="25.5" ' + FONT + ' font-size="17.5" font-weight="700" letter-spacing="-0.2" fill="currentColor">pararius</text>'
    ),

    "Kamernet": wrap(
      "Kamernet",
      '<path d="M16 12.5v15M26 13.5l-9 6.5 9 7" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<text x="35" y="25.5" ' + FONT + ' font-size="17" font-weight="700" letter-spacing="-0.3" fill="currentColor">kamernet</text>'
    ),

    "Sreality": wrap(
      "Sreality",
      '<path d="M26 15.5c-1.5-1.7-5-2-7-.5-2 1.6-1.4 3.8 1.4 4.6 3 .8 6 2 5.4 5-.5 2.7-4 4-7.5 3-1.5-.4-2.5-1-3.3-1.8" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/>' +
      '<text x="36" y="26" ' + FONT + ' font-size="17.5" font-weight="700" letter-spacing="-0.2" fill="currentColor">Sreality<tspan font-weight="400" opacity="0.72">.cz</tspan></text>'
    ),

    "Bezrealitky": wrap(
      "Bezrealitky",
      '<path d="M14 27V13h5.5a3.4 3.4 0 0 1 0 6.8H14m0 0h6.5a3.6 3.6 0 0 1 0 7.2H14" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<text x="33" y="25.5" ' + FONT + ' font-size="15.5" font-weight="700" letter-spacing="-0.3" fill="currentColor">bezrealitky</text>'
    ),

    "Immoweb": wrap(
      "Immoweb",
      '<path d="M13 21l8-8 8 8" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<path d="M16.5 22v5.5h9V22" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/>' +
      '<text x="36" y="25.5" ' + FONT + ' font-size="16" font-weight="800" letter-spacing="0.4" fill="currentColor">IMMOWEB</text>'
    ),

    "Willhaben": wrap(
      "Willhaben",
      '<path d="M13 15l3 11 4-8.5 4 8.5 3-11" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<text x="35" y="25.5" ' + FONT + ' font-size="16.5" font-weight="700" letter-spacing="-0.35" fill="currentColor">willhaben</text>'
    ),

    "Daft.ie": wrap(
      "Daft.ie",
      '<path d="M15 27V13h5a7 7 0 0 1 0 14h-5Z" stroke="currentColor" stroke-width="2.3" stroke-linejoin="round"/>' +
      '<text x="36" y="26" ' + FONT + ' font-size="19" font-weight="800" letter-spacing="-0.5" fill="currentColor">daft<tspan font-weight="400" opacity="0.72">.ie</tspan></text>'
    ),

    "Rightmove": wrap(
      "Rightmove",
      '<path d="M14 27V17l7.5-4.5L29 17v10" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<path d="M19 27v-5.5h5V27" stroke="currentColor" stroke-width="1.9"/>' +
      '<text x="37" y="25.5" ' + FONT + ' font-size="16" font-weight="700" letter-spacing="-0.35" fill="currentColor">right<tspan font-weight="400" opacity="0.88">move</tspan></text>'
    ),

    "SpareRoom": wrap(
      "SpareRoom",
      '<rect x="13" y="13" width="14" height="14" rx="3" stroke="currentColor" stroke-width="2.1"/>' +
      '<path d="M20 13v14M13 20h7" stroke="currentColor" stroke-width="1.8"/>' +
      '<text x="35" y="25.5" ' + FONT + ' font-size="16" font-weight="800" letter-spacing="-0.35" fill="currentColor">Spare<tspan font-weight="400" opacity="0.86">Room</tspan></text>'
    ),

    "Blocket Bostad": wrap(
      "Blocket Bostad",
      '<path d="M14 14h12v12H14z" stroke="currentColor" stroke-width="2.1" stroke-linejoin="round"/>' +
      '<path d="M18 14v12M18 20h8" stroke="currentColor" stroke-width="1.9"/>' +
      '<text x="34" y="25" ' + FONT + ' font-size="13.5" font-weight="800" letter-spacing="-0.25" fill="currentColor">Blocket <tspan font-weight="400" opacity="0.84">Bostad</tspan></text>'
    ),

    "BoligPortal": wrap(
      "BoligPortal",
      '<path d="M14 27V19a6.5 6.5 0 0 1 13 0v8" stroke="currentColor" stroke-width="2.3" stroke-linecap="round"/>' +
      '<circle cx="20.5" cy="21" r="1.8" fill="currentColor"/>' +
      '<text x="35" y="25.5" ' + FONT + ' font-size="15.5" font-weight="700" letter-spacing="-0.3" fill="currentColor">Bolig<tspan font-weight="400" opacity="0.86">Portal</tspan></text>'
    ),

    "Spitogatos": wrap(
      "Spitogatos",
      '<path d="M14 21l7.5-7 7.5 7M16.5 21v6.5h10V21" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<path d="M16 14.5l2.5 2.2M27 14.5l-2.5 2.2" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>' +
      '<text x="36" y="25.5" ' + FONT + ' font-size="16" font-weight="700" letter-spacing="-0.3" fill="currentColor">spitogatos</text>'
    ),

    "Flatfox": wrap(
      "Flatfox",
      '<path d="M14 14l4.5 4.5 4-3 4-3-1.5 10.5-5.5 4.5-5.5-4.5V14Z" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/>' +
      '<circle cx="19.5" cy="21" r="1.3" fill="currentColor"/>' +
      '<text x="36" y="25.5" ' + FONT + ' font-size="17.5" font-weight="800" letter-spacing="-0.3" fill="currentColor">flatfox</text>'
    ),

    "Ingatlan.com": wrap(
      "Ingatlan.com",
      '<path d="M13 21.5 20.5 14 28 21.5" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<path d="M17 20.5V28h7v-7.5" stroke="currentColor" stroke-width="2"/>' +
      '<text x="35" y="25" ' + FONT + ' font-size="14.5" font-weight="700" letter-spacing="-0.25" fill="currentColor">ingatlan<tspan font-weight="400" opacity="0.72">.com</tspan></text>'
    ),

    "Finn.no": wrap(
      "Finn.no",
      '<path d="M14 21.5h7V14a7 7 0 0 0-7 7.5Z" fill="currentColor" opacity="0.9"/>' +
      '<path d="M21 21.5v7a7 7 0 0 0 7-7h-7Z" stroke="currentColor" stroke-width="2"/>' +
      '<text x="36" y="26" ' + FONT + ' font-size="18.5" font-weight="800" letter-spacing="0.2" fill="currentColor">FINN<tspan font-size="12" font-weight="500" opacity="0.75">.no</tspan></text>'
    ),

    "Oikotie": wrap(
      "Oikotie",
      '<path d="M15 26c0-6 4-11 10.5-11 0 6.5-4.5 11-10.5 11Z" stroke="currentColor" stroke-width="2.1" stroke-linejoin="round"/>' +
      '<path d="M15 26l6.5-6.5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>' +
      '<text x="35" y="26" ' + FONT + ' font-size="18" font-weight="700" letter-spacing="-0.3" fill="currentColor">Oikotie</text>'
    ),

    "Njuskalo": wrap(
      "Njuskalo",
      '<circle cx="20.5" cy="18.5" r="5.5" stroke="currentColor" stroke-width="2.2"/>' +
      '<path d="M24.8 22.8 29 27" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/>' +
      '<text x="36" y="25.5" ' + FONT + ' font-size="17" font-weight="800" letter-spacing="-0.3" fill="currentColor">Njuškalo</text>'
    ),

    "Imobiliare.ro": wrap(
      "Imobiliare.ro",
      '<path d="M13 21.5 20.5 14 28 21.5M15.5 21v6.5h10V21" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<text x="34" y="25" ' + FONT + ' font-size="14" font-weight="700" letter-spacing="-0.3" fill="currentColor">Imobiliare<tspan font-weight="400" opacity="0.72">.ro</tspan></text>'
    ),

    "Imot.bg": wrap(
      "Imot.bg",
      '<path d="M14 27V17.5L21 13l7 4.5V27" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<path d="M18.5 27v-5h5v5" stroke="currentColor" stroke-width="1.8"/>' +
      '<text x="36" y="26" ' + FONT + ' font-size="18" font-weight="800" letter-spacing="-0.3" fill="currentColor">imot<tspan font-weight="400" opacity="0.72">.bg</tspan></text>'
    ),

    "Habitaclia": wrap(
      "Habitaclia",
      '<path d="M15 13v15M27 13v15M15 20.5h12" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/>' +
      '<circle cx="21" cy="14" r="1.7" fill="currentColor"/>' +
      '<text x="36" y="25.5" ' + FONT + ' font-size="16" font-weight="800" letter-spacing="-0.35" fill="currentColor">habitaclia</text>'
    ),

    "Bien'ici": wrap(
      "Bien'ici",
      '<path d="M21 11.5a6.8 6.8 0 0 1 6.8 6.8c0 4.6-6.8 10.7-6.8 10.7s-6.8-6.1-6.8-10.7a6.8 6.8 0 0 1 6.8-6.8Z" stroke="currentColor" stroke-width="2.1" stroke-linejoin="round"/>' +
      '<path d="M18.4 18.4h5.2M21 15.8v5.2" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>' +
      '<text x="36" y="25.5" ' + FONT + ' font-size="17" font-weight="800" letter-spacing="-0.3" fill="currentColor">bien<tspan font-weight="400" opacity="0.78">&apos;ici</tspan></text>'
    ),

    "Imovirtual": wrap(
      "Imovirtual",
      '<path d="M13 21.5 20.5 14 28 21.5M15.5 21v6.5h10V21" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<circle cx="20.5" cy="21" r="1.9" stroke="currentColor" stroke-width="1.6"/>' +
      '<text x="35" y="25.5" ' + FONT + ' font-size="16" font-weight="800" letter-spacing="-0.35" fill="currentColor">imo<tspan font-weight="400" opacity="0.86">virtual</tspan></text>'
    ),

    "Immowelt": wrap(
      "Immowelt",
      '<path d="M13 25V14.5l4.2 7 3.8-5.5 3.8 5.5 4.2-7V25" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<text x="36" y="25.5" ' + FONT + ' font-size="16.5" font-weight="800" letter-spacing="-0.35" fill="currentColor">immowelt</text>'
    ),

    "Huurwoningen": wrap(
      "Huurwoningen",
      '<path d="M13 21.5 20 14.5l7 7M15.5 21v6.5h9V21" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<text x="33" y="25" ' + FONT + ' font-size="13.5" font-weight="700" letter-spacing="-0.25" fill="currentColor">huur<tspan font-weight="400" opacity="0.84">woningen</tspan></text>'
    ),

    "Tecnocasa": wrap(
      "Tecnocasa",
      '<path d="M13 21.5 21 14l8 7.5M15.5 20.5V28h11v-7.5" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<path d="M18.5 19.5h5M21 19.5V25" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/>' +
      '<text x="35" y="25.5" ' + FONT + ' font-size="15.5" font-weight="800" letter-spacing="0.2" fill="currentColor">TECNO<tspan font-weight="500" opacity="0.84">CASA</tspan></text>'
    ),

    "Wunderflats": wrap(
      "Wunderflats",
      '<path d="M12.5 15l3 11 3.8-8.5 3.8 8.5 3-11" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<circle cx="29" cy="14.5" r="1.6" fill="currentColor"/>' +
      '<text x="35" y="25.5" ' + FONT + ' font-size="15" font-weight="700" letter-spacing="-0.3" fill="currentColor">Wunder<tspan font-weight="400" opacity="0.85">flats</tspan></text>'
    ),

    "Kleinanzeigen": wrap(
      "Kleinanzeigen",
      '<path d="M14 13.5v13M24.5 13.5l-7.5 6.5 7.5 6.5" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<circle cx="28" cy="20" r="1.8" fill="currentColor"/>' +
      '<text x="34" y="25" ' + FONT + ' font-size="13.5" font-weight="800" letter-spacing="-0.25" fill="currentColor">klein<tspan font-weight="500" opacity="0.86">anzeigen</tspan></text>'
    ),

    "Alberlet.hu": wrap(
      "Alberlet.hu",
      '<path d="M14 27l6.5-13L27 27M16.8 22.5h7.4" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<text x="34" y="25.5" ' + FONT + ' font-size="15.5" font-weight="700" letter-spacing="-0.3" fill="currentColor">albérlet<tspan font-weight="400" opacity="0.72">.hu</tspan></text>'
    ),

    "Casa Sapo": wrap(
      "Casa Sapo",
      '<path d="M14 21.5 21.5 14l7.5 7.5M16.5 21v6.5h10V21" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<circle cx="21.5" cy="22.5" r="1.9" fill="currentColor"/>' +
      '<text x="35" y="25.5" ' + FONT + ' font-size="15.5" font-weight="700" letter-spacing="-0.25" fill="currentColor">Casa <tspan font-weight="800">SAPO</tspan></text>'
    ),

    "Spiti24": wrap(
      "Spiti24",
      '<path d="M14 21 21 14l7 7M16 21v6h10v-6" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<text x="36" y="25.5" ' + FONT + ' font-size="16" font-weight="800" letter-spacing="-0.4" fill="currentColor">Spiti<tspan font-weight="500" opacity="0.82">24</tspan></text>'
    ),

    "XE.gr": wrap(
      "XE.gr",
      '<rect x="13" y="13" width="14" height="14" rx="3" stroke="currentColor" stroke-width="2.1"/>' +
      '<path d="M17.5 17.5l5 5M22.5 17.5l-5 5" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/>' +
      '<text x="35" y="25.5" ' + FONT + ' font-size="16.5" font-weight="800" letter-spacing="-0.3" fill="currentColor">XE<tspan font-weight="400" opacity="0.72">.gr</tspan></text>'
    ),

    "Sahibinden": wrap(
      "Sahibinden",
      '<rect x="13" y="13" width="14" height="14" rx="3" stroke="currentColor" stroke-width="2.1"/>' +
      '<circle cx="20" cy="20" r="2.2" fill="currentColor"/>' +
      '<text x="35" y="25.5" ' + FONT + ' font-size="15" font-weight="700" letter-spacing="-0.3" fill="currentColor">sahibinden</text>'
    ),

    "Hepsiemlak": wrap(
      "Hepsiemlak",
      '<path d="M14 21.5 21 14.5l7 7M16.5 20.5V27h9v-6.5" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<text x="35" y="25.5" ' + FONT + ' font-size="14.5" font-weight="700" letter-spacing="-0.3" fill="currentColor">hepsi<tspan font-weight="500" opacity="0.84">emlak</tspan></text>'
    ),

    "OLX UA": wrap(
      "OLX UA",
      '<circle cx="19" cy="20" r="5.5" stroke="currentColor" stroke-width="2.2"/>' +
      '<text x="32" y="25.5" ' + FONT + ' font-size="16.5" font-weight="800" letter-spacing="-0.2" fill="currentColor">OLX<tspan font-size="10.5" font-weight="600" dx="4" opacity="0.72">UA</tspan></text>'
    )
  };

  function normalizeKey(str) {
    return String(str || "")
      .toLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .replace(/[^a-z0-9]/g, "");
  }

  const NORMALIZED_MAP = {};
  Object.keys(FLATEU_LOGOS).forEach(function (k) {
    NORMALIZED_MAP[normalizeKey(k)] = FLATEU_LOGOS[k];
  });

  function buildFallbackWordmark(name) {
    const clean = String(name || "Portal").trim();
    const len = clean.length;
    const fontSize = len > 18 ? 11 : len > 14 ? 12.5 : len > 10 ? 14.5 : 16.5;
    const weight = len > 14 ? 600 : 700;
    return wrap(
      clean,
      '<circle cx="16" cy="20" r="3" stroke="currentColor" stroke-width="1.8"/>' +
      '<circle cx="16" cy="20" r="0.9" fill="currentColor"/>' +
      '<text x="26" y="25" ' + FONT + ' font-size="' + fontSize + '" font-weight="' + weight + '" letter-spacing="-0.25" fill="currentColor">' + escText(clean) + "</text>"
    );
  }

  function getFlatEULogoSVG(name) {
    if (!name) return buildFallbackWordmark("Portal");
    const raw = String(name).trim();
    if (FLATEU_LOGOS[raw]) return FLATEU_LOGOS[raw];
    const base = raw.split("/")[0].trim();
    if (FLATEU_LOGOS[base]) return FLATEU_LOGOS[base];
    const norm = normalizeKey(raw);
    if (NORMALIZED_MAP[norm]) return NORMALIZED_MAP[norm];
    const normBase = normalizeKey(base);
    if (NORMALIZED_MAP[normBase]) return NORMALIZED_MAP[normBase];
    return buildFallbackWordmark(base || raw);
  }

  window.FLATEU_LOGOS = FLATEU_LOGOS;
  window.getFlatEULogoSVG = getFlatEULogoSVG;
  window.EURONEST_LOGOS = FLATEU_LOGOS;
  window.getEuroNestLogoSVG = getFlatEULogoSVG;
})();
