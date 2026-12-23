<p align="center">
  <img src="./flatpulse-app/assets/brand/flateu-logo-dark.svg" alt="FlatEU" width="220">
</p>

<p align="center">
  Comparador paneuropeo de pisos para Erasmus y estancias medias.<br>
  <strong>194 ciudades en 38 países · 8 idiomas · 58 logotipos SVG · globo terráqueo 3D interactivo · traducción automática dual</strong>
</p>

<p align="center">
  <a href="https://pabloburgos.github.io/flatpulse/"><strong>Abrir FlatEU en GitHub Pages →</strong></a>
</p>

---

## Identidad visual (`flatpulse-app/assets/brand/`)

Kit completo de logotipos **vectorizados en SVG** listos para web, favicon, README y redes sociales:

- `flateu-mark.svg` — Isotipo isométrico plano para fondos oscuros (cubierta e interior de piso en `#5E62F0`, `#8F92FF` y `#FFFFFF`).
- `flateu-mark-light.svg` — Isotipo isométrico plano para fondos claros (`#111116`).
- `flateu-logo-dark.svg` — Logotipo horizontal para fondos oscuros.
- `flateu-logo-light.svg` — Logotipo horizontal para fondos claros.
- `flateu-logo-mono.svg` — Versión monocromo (`currentColor`).
- `favicon.svg` — Icono optimizado para pestañas de navegador.
- `og-card.svg` — Tarjeta OpenGraph `1200×630` para compartir en redes.

## Cómo usar FlatEU

### 1. Versión web pública (GitHub Pages)

Disponible directamente en **https://pabloburgos.github.io/flatpulse/** (compilada desde `docs/`). En modo estático genera enlaces directos prefiltrados por ciudad, presupuesto y habitaciones hacia los portales europeos y locales de cada ciudad, con mapa interactivo y líneas de metro.

### 2. Servidor en vivo en la nube (gratis, sin límite mensual de búsquedas)

GitHub Pages solo sirve archivos estáticos. Para activar búsquedas en tiempo real y traducción dual desde la web pública, despliega `server.py` (sin dependencias `pip`, usa solo librería estándar de Python 3.12) y pega su URL en **Ajustes → Servidor en vivo**:

- **Oracle Cloud Always Free** (recomendado 24/7, sin límite mensual de peticiones): despliega el `Dockerfile` incluido en una VM Always Free (requiere tarjeta solo para verificación).
- **Hugging Face Spaces (Docker)**: tier gratuito sin tarjeta usando el `Dockerfile`.
- **Render Free**: despliegue rápido con un clic usando `render.yaml` (`healthCheckPath: /api/health`; se suspende tras 15 min sin tráfico y despierta en ~30–50 s).

### 3. Servidor local con búsqueda en tiempo real (sin `pip install`)

Solo necesitas **Python 3.10+**:

```bash
git clone https://github.com/pabloburgos/flatpulse.git
cd flatpulse
python flatpulse-app/server.py
```

Luego abre **http://127.0.0.1:8765/index.html** en tu navegador (en Windows también puedes hacer doble clic en `Iniciar_FlatEU.bat`).

## Recompilar datos y GitHub Pages (`docs/`)

```bash
python flatpulse-app/build_pages.py
```

Esto regenera `flatpulse-app/data/cities.json`, `flatpulse-app/locales/*.json`, `flatpulse-app/data/bundle.js` y sincroniza los archivos estáticos en `docs/` para GitHub Pages.

## APIs oficiales opcionales (Idealista, etc.)

Idealista protege sus páginas públicas con DataDome (`HTTP 403`). Cuando conectas un servidor local o en la nube puedes activar su API oficial desde **Ajustes → APIs oficiales** usando tus claves gratuitas de `developers.idealista.com`. Las claves se guardan únicamente en el servidor en `flatpulse-app/data/partner_keys.json` (incluido en `.gitignore`).

## Estructura principal

- `docs/` — Publicación estática de FlatEU para GitHub Pages (`.nojekyll`, HTML, CSS, JS, datos y SVGs).
- `Dockerfile`, `render.yaml` — Configuración lista para desplegar `server.py` en la nube.
- `flatpulse-app/assets/brand/` — Kit vectorizado de marca FlatEU (isotipo, lockups claro/oscuro/mono, favicon, OpenGraph).
- `flatpulse-app/index.html`, `styles.css`, `app.js` — Interfaz minimalista sin bordes con modo **Oscuro/Claro**, ventana de ajustes centrada estilo pMusic, mapa y globo 3D adaptativos y vista móvil compacta con iconos.
- `flatpulse-app/logos.js` — 53 logotipos SVG monocromo transparentes de portales europeos y locales.
- `flatpulse-app/server.py` — Servidor HTTP/API (`/api/search`, `/api/listing_detail`, `/api/translate`, `/api/config`, `/api/health`).
- `flatpulse-app/europe_providers.py` — Conectores paneuropeos (HousingAnywhere, Pepe Housing, Flatio, Spotahome, Uniplaces, Pisos.com, Fotocasa, Flatfox, hook API Idealista), caché TTL de 2 niveles, rate limiter y circuit breaker.
- `flatpulse-app/national_providers.py` — 15 conectores nacionales (Bien'ici, Imovirtual, Casa Sapo, Willhaben, Rightmove, Immoweb, Bezrealitky, Immowelt, Kleinanzeigen, Tecnocasa, Alberlet.hu, etc.).
- `flatpulse-app/cache_db.py` — Caché indexada SQLite WAL + Stale-While-Revalidate + caché de detalles + almacén local de claves.
- `flatpulse-app/build_pages.py` — Script para regenerar datos y construir `docs/`.
