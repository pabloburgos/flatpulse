# Graph Report - flatpulse  (2026-12-23)

## Corpus Check
- 16 files · ~78,750 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 4 file(s) not represented in the graph (top: (none) 3, .bat 1)

## Summary
- 445 nodes · 1462 edges · 17 communities (16 shown, 1 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 23 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `de777fd5`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- europe_providers.py
- app.js
- national_providers.py
- re
- cache_db.py
- server.py
- .do_GET
- verify_app.py
- get_partner_keys_status
- README.md
- services
- logos.js
- transit.js
- search_europe_city
- query_listings
- map-style.js
- close_thread_conn

## God Nodes (most connected - your core abstractions)
1. `polite_fetch_text()` - 36 edges
2. `bindEvents()` - 35 edges
3. `cache_set()` - 34 edges
4. `cache_get()` - 32 edges
5. `get_city_info()` - 32 edges
6. `search_europe_city()` - 32 edges
7. `_normalize_property_type()` - 32 edges
8. `is_circuit_open()` - 29 edges
9. `_parse_float_safe()` - 27 edges
10. `_parse_int_safe()` - 25 edges

## Surprising Connections (you probably didn't know these)
- `search_europe_city()` --calls--> `extract_czynsz_from_text()`  [INFERRED]
  flatpulse-app/server.py → scraper_v3/crawl_round4b_4pok.py
- `search_europe_city()` --calls--> `parse_appliances_and_flags()`  [INFERRED]
  flatpulse-app/server.py → scraper_v3/crawl_round4b_4pok.py
- `_extract_olx_search_items()` --calls--> `parse_num()`  [INFERRED]
  flatpulse-app/server.py → scraper_v3/crawl_round4b_4pok.py
- `_extract_otodom_search_items()` --calls--> `parse_num()`  [INFERRED]
  flatpulse-app/server.py → scraper_v3/crawl_round4b_4pok.py
- `parse_morizon_or_gratka_city()` --calls--> `decode_morizon_photo_id()`  [INFERRED]
  flatpulse-app/server.py → scraper_v3/crawl_round4b_4pok.py

## Import Cycles
- None detected.

## Communities (17 total, 1 thin omitted)

### Community 0 - "europe_providers.py"
Cohesion: 0.07
Nodes (35): _c(), _classify_property_type(), compute_booking_fee(), _extract_ha_preloaded_state(), fetch_europe_connectors(), fetch_flatfox_ch(), fetch_flatio(), fetch_fotocasa_es() (+27 more)

### Community 1 - "app.js"
Cohesion: 0.07
Nodes (91): applyTheme(), applyTranslations(), backToLanding(), bindEvents(), refreshPartnerKeysStatus(), buildFlatEuMapStyle(), buildShareableExploreHash(), buildStaticPartnerLinks() (+83 more)

### Community 2 - "national_providers.py"
Cohesion: 0.13
Nodes (38): cache_get(), cache_set(), _extract_host(), _get_pepe_city_urls(), is_circuit_open(), _jitter_coords(), _normalize_property_type(), polite_fetch_text() (+30 more)

### Community 3 - "re"
Cohesion: 0.11
Nodes (34): clean_str(), parse_eur(), parse_pln(), translate_pl_title_es(), _ascii_pl(), _extract_olx_search_items(), _extract_otodom_search_items(), parse_morizon_or_gratka_city() (+26 more)

### Community 4 - "cache_db.py"
Cohesion: 0.15
Nodes (12): _configure_connection(), get_cached_detail(), _get_conn(), get_pool_meta(), get_pool_state(), init_db(), _init_schema(), mark_pool_fetched() (+4 more)

### Community 5 - "server.py"
Cohesion: 0.18
Nodes (8): _chunk_text_sentences(), _extract_full_description_from_html(), fetch_listing_detail(), _load_trans_cache_locked(), _normalize_url_key(), _save_trans_cache_locked(), _translate_chunk_online(), translate_text()

### Community 6 - ".do_GET"
Cohesion: 0.16
Nodes (6): clear_city_pools(), db_stats(), cache_entry_count(), get_circuit_status(), _load_disk_cache_locked(), EuroNestHandler

### Community 7 - "verify_app.py"
Cohesion: 0.12
Nodes (12): main(), _ensure_parent_dir(), save_partner_keys(), main(), cdp(), eval_js(), save_shot(), wait_images() (+4 more)

### Community 8 - "get_partner_keys_status"
Cohesion: 0.40
Nodes (3): get_partner_keys_status(), load_partner_keys(), _read_partner_keys_file()

### Community 9 - "README.md"
Cohesion: 0.22
Nodes (8): 1. Versión web pública (GitHub Pages), 2. Servidor en vivo en la nube (gratis, sin límite mensual de búsquedas), 3. Servidor local con búsqueda en tiempo real (sin `pip install`), APIs oficiales opcionales (Idealista, etc.), Cómo usar FlatEU, Estructura principal, Identidad visual (`flatpulse-app/assets/brand/`), Recompilar datos y GitHub Pages (`docs/`)

### Community 10 - "services"
Cohesion: 0.22
Nodes (8): services, buildCommand, healthCheckPath, name, plan, runtime, startCommand, type

### Community 11 - "logos.js"
Cohesion: 0.60
Nodes (5): buildFallbackWordmark(), escText(), getFlatEULogoSVG(), normalizeKey(), wrap()

### Community 12 - "transit.js"
Cohesion: 0.24
Nodes (16): buildBbox(), buildNormalizedResult(), buildOverpassQuery(), fetchTransitLayer(), formatLineRef(), getFallbackData(), hashColor(), naturalCompare() (+8 more)

### Community 13 - "search_europe_city"
Cohesion: 0.20
Nodes (7): get_partner_links(), _build_provider_counts(), nearest_metro_warsaw(), _otodom_rooms_query(), search_europe_city(), _spawn_swr_refresh(), translate_pl_title_es()

### Community 14 - "query_listings"
Cohesion: 0.33
Nodes (3): _parse_iso_date(), query_listings(), _safe_int()

### Community 15 - "map-style.js"
Cohesion: 0.83
Nodes (3): createStyle(), placeNameExpr(), streetNameExpr()

## Knowledge Gaps
- **1 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `main()` connect `verify_app.py` to `re`, `cache_db.py`?**
  _High betweenness centrality (0.018) - this node is a cross-community bridge._
- **Should `europe_providers.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07263157894736842 - nodes in this community are weakly interconnected._
- **Why does `polite_fetch_text()` connect `national_providers.py` to `europe_providers.py`, `re`, `server.py`?**
  _High betweenness centrality (0.018) - this node is a cross-community bridge._
- **Should `app.js` be split into smaller, more focused modules?**
  _Cohesion score 0.06749027682452528 - nodes in this community are weakly interconnected._
- **Why does `search_europe_city()` connect `search_europe_city` to `europe_providers.py`, `national_providers.py`, `re`, `cache_db.py`, `server.py`, `.do_GET`, `query_listings`?**
  _High betweenness centrality (0.017) - this node is a cross-community bridge._
- **Should `national_providers.py` be split into smaller, more focused modules?**
  _Cohesion score 0.1287297527706735 - nodes in this community are weakly interconnected._
- **Should `re` be split into smaller, more focused modules?**
  _Cohesion score 0.10549645390070922 - nodes in this community are weakly interconnected._