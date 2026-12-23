# Graph Report - flatpulse  (2026-12-23)

## Corpus Check
- 15 files · ~75,766 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 4 file(s) not represented in the graph (top: (none) 3, .bat 1)

## Summary
- 437 nodes · 1446 edges · 14 communities
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 22 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `a174d23c`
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
- json
- README.md
- services
- logos.js
- transit.js
- _get_conn

## God Nodes (most connected - your core abstractions)
1. `polite_fetch_text()` - 36 edges
2. `bindEvents()` - 34 edges
3. `cache_set()` - 34 edges
4. `cache_get()` - 32 edges
5. `get_city_info()` - 32 edges
6. `_normalize_property_type()` - 32 edges
7. `search_europe_city()` - 32 edges
8. `is_circuit_open()` - 29 edges
9. `_parse_float_safe()` - 27 edges
10. `_parse_int_safe()` - 25 edges

## Surprising Connections (you probably didn't know these)
- `search_europe_city()` --calls--> `extract_czynsz_from_text()`  [INFERRED]
  flatpulse-app/server.py → scraper_v3/crawl_round4b_4pok.py
- `search_europe_city()` --calls--> `parse_appliances_and_flags()`  [INFERRED]
  flatpulse-app/server.py → scraper_v3/crawl_round4b_4pok.py
- `parse_morizon_or_gratka_city()` --calls--> `decode_morizon_photo_id()`  [INFERRED]
  flatpulse-app/server.py → scraper_v3/crawl_round4b_4pok.py
- `parse_one()` --calls--> `parse_adresowo()`  [INFERRED]
  flatpulse-app/server.py → scraper_v3/crawl_round4b_4pok.py
- `parse_one()` --calls--> `parse_gethome()`  [INFERRED]
  flatpulse-app/server.py → scraper_v3/crawl_round4b_4pok.py

## Import Cycles
- None detected.

## Communities (14 total, 0 thin omitted)

### Community 0 - "europe_providers.py"
Cohesion: 0.07
Nodes (35): _c(), _classify_property_type(), compute_booking_fee(), _extract_ha_preloaded_state(), fetch_europe_connectors(), fetch_flatfox_ch(), fetch_flatio(), fetch_fotocasa_es() (+27 more)

### Community 1 - "app.js"
Cohesion: 0.07
Nodes (87): applyEsriThemeTiles(), applyTheme(), applyTranslations(), backToLanding(), bindEvents(), refreshPartnerKeysStatus(), buildShareableExploreHash(), buildStaticPartnerLinks() (+79 more)

### Community 2 - "national_providers.py"
Cohesion: 0.13
Nodes (38): cache_get(), cache_set(), _extract_host(), _get_pepe_city_urls(), is_circuit_open(), _jitter_coords(), _normalize_property_type(), polite_fetch_text() (+30 more)

### Community 3 - "re"
Cohesion: 0.10
Nodes (34): clean_str(), parse_eur(), parse_pln(), translate_pl_title_es(), _ascii_pl(), _extract_olx_search_items(), _extract_otodom_search_items(), parse_morizon_or_gratka_city() (+26 more)

### Community 4 - "cache_db.py"
Cohesion: 0.15
Nodes (8): get_cached_detail(), get_pool_state(), _normalize_url_key(), _parse_iso_date(), query_listings(), _safe_int(), set_cached_detail(), upsert_listings()

### Community 5 - "server.py"
Cohesion: 0.11
Nodes (16): mark_pool_fetched(), get_partner_links(), _build_provider_counts(), _chunk_text_sentences(), _extract_full_description_from_html(), fetch_listing_detail(), _load_trans_cache_locked(), nearest_metro_warsaw() (+8 more)

### Community 6 - ".do_GET"
Cohesion: 0.19
Nodes (5): db_stats(), cache_entry_count(), get_circuit_status(), _load_disk_cache_locked(), EuroNestHandler

### Community 7 - "verify_app.py"
Cohesion: 0.15
Nodes (10): main(), main(), cdp(), eval_js(), save_shot(), wait_images(), wait_scanner_hidden(), ws_connect() (+2 more)

### Community 8 - "json"
Cohesion: 0.18
Nodes (7): close_thread_conn(), _ensure_parent_dir(), get_partner_keys_status(), get_pool_meta(), load_partner_keys(), _read_partner_keys_file(), save_partner_keys()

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

### Community 13 - "_get_conn"
Cohesion: 0.22
Nodes (6): clear_city_pools(), _configure_connection(), _get_conn(), init_db(), _init_schema(), wipe_all_listings()

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `main()` connect `verify_app.py` to `re`, `cache_db.py`, `json`?**
  _High betweenness centrality (0.019) - this node is a cross-community bridge._
- **Should `europe_providers.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07263157894736842 - nodes in this community are weakly interconnected._
- **Why does `polite_fetch_text()` connect `national_providers.py` to `europe_providers.py`, `re`, `server.py`?**
  _High betweenness centrality (0.018) - this node is a cross-community bridge._
- **Should `app.js` be split into smaller, more focused modules?**
  _Cohesion score 0.07091136079900125 - nodes in this community are weakly interconnected._
- **Why does `search_europe_city()` connect `server.py` to `europe_providers.py`, `national_providers.py`, `re`, `cache_db.py`, `.do_GET`, `json`?**
  _High betweenness centrality (0.017) - this node is a cross-community bridge._
- **Should `national_providers.py` be split into smaller, more focused modules?**
  _Cohesion score 0.1287297527706735 - nodes in this community are weakly interconnected._
- **Should `re` be split into smaller, more focused modules?**
  _Cohesion score 0.1026827012025902 - nodes in this community are weakly interconnected._