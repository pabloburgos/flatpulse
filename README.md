# FlatPulse / EuroNest

Comparador paneuropeo de pisos para Erasmus y estancias medias (**80 ciudades en 32 países**, **8 idiomas**, **53 logos SVG monocromo**, **caché SQLite WAL + SWR**, **globo terráqueo 3D de puntos azules** y **traducción automática dual**).

## Cómo ejecutarlo en casa (sin `pip install`)

Solo necesitas **Python 3.10+**:

```bash
git clone https://github.com/pabloburgos/flatpulse.git
cd flatpulse
python flatpulse-app/server.py
```

Luego abre **http://127.0.0.1:8765/index.html** en tu navegador (en Windows también puedes hacer doble clic en `Iniciar_EuroNest.bat`).

## Recompilar datos y bundle autónomo

```bash
python flatpulse-app/build_data.py
python flatpulse-app/build_bundle.py
```

Esto regenera `flatpulse-app/data/cities.json`, `flatpulse-app/locales/*.json`, `flatpulse-app/data/bundle.js` y `varsovia_minimal_app.html`.

## APIs oficiales opcionales (Idealista, etc.)

Idealista protege sus páginas públicas con DataDome (`HTTP 403`). Puedes activar su API oficial desde **Ajustes → APIs oficiales (opcional)** usando tus claves gratuitas de `developers.idealista.com`. Las claves se guardan únicamente en local en `flatpulse-app/data/partner_keys.json` (incluido en `.gitignore`).

## Estructura principal

- `flatpulse-app/index.html`, `styles.css`, `app.js` — Interfaz web minimalista (Landing, Explorador con mapa y metro, Ficha de anuncio con descripción traducida + original).
- `flatpulse-app/logos.js` — 53 logotipos SVG monocromo blanco transparentes.
- `flatpulse-app/server.py` — Servidor local HTTP/API v9.0 (`/api/search`, `/api/listing_detail`, `/api/translate`, `/api/config`, `/api/health`).
- `flatpulse-app/europe_providers.py` — Conectores paneuropeos (HousingAnywhere, Pepe Housing, Flatio, Spotahome, Uniplaces, Pisos.com, Fotocasa, Flatfox, hook API Idealista), caché TTL de 2 niveles, rate limiter y circuit breaker.
- `flatpulse-app/national_providers.py` — 15 conectores nacionales (Bien'ici, Imovirtual, Casa Sapo, Willhaben, Rightmove, Immoweb, Bezrealitky, Immowelt, Kleinanzeigen, Tecnocasa, Alberlet.hu, etc.).
- `flatpulse-app/cache_db.py` — Caché indexada SQLite WAL + Stale-While-Revalidate + caché de detalles + almacén local de claves.
- `varsovia_minimal_app.html` — Versión autónoma empaquetada en un solo HTML.
