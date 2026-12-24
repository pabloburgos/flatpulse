"""Thread-safe SQLite WAL cache and local partner API key store for FlatEU.

Zero external dependencies (Python stdlib only).
Database location: ``flatpulse-app/data/euronest_cache.db``.
Partner API keys:  ``flatpulse-app/data/partner_keys.json`` (never embedded in HTML).
"""

from __future__ import annotations

import datetime
import json
import os
import re
import sqlite3
import tempfile
import threading
import time
from typing import Any

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(APP_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "euronest_cache.db")
PARTNER_KEYS_PATH = os.path.join(DATA_DIR, "partner_keys.json")

_PARTNER_KEY_NAMES = (
    "IDEALISTA_API_KEY",
    "IDEALISTA_API_SECRET",
    "HOUSINGANYWHERE_API_KEY",
    "SPOTAHOME_FEED_URL",
    "UNIPLACES_API_KEY",
)

_PARTNER_KEY_ALIASES: dict[str, str] = {
    "idealista_api_key": "IDEALISTA_API_KEY",
    "idealista_key": "IDEALISTA_API_KEY",
    "idealista_api_secret": "IDEALISTA_API_SECRET",
    "idealista_secret": "IDEALISTA_API_SECRET",
    "housinganywhere_api_key": "HOUSINGANYWHERE_API_KEY",
    "housinganywhere_key": "HOUSINGANYWHERE_API_KEY",
    "spotahome_feed_url": "SPOTAHOME_FEED_URL",
    "spotahome_url": "SPOTAHOME_FEED_URL",
    "uniplaces_api_key": "UNIPLACES_API_KEY",
    "uniplaces_key": "UNIPLACES_API_KEY",
}

_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

_local = threading.local()
_write_lock = threading.RLock()
_init_lock = threading.Lock()
_keys_lock = threading.Lock()
_initialized_paths: set[str] = set()


def _normalize_url_key(url: Any) -> str:
    if not isinstance(url, str):
        return ""
    clean = url.strip()
    if not clean:
        return ""
    return clean.split("?", 1)[0].split("#", 1)[0].rstrip("/").lower()


def _safe_int(value: Any, default: int = 0) -> int:
    if value is None or isinstance(value, bool):
        return default
    try:
        return int(round(float(value)))
    except (TypeError, ValueError):
        return default


def _parse_iso_date(value: Any) -> datetime.date | None:
    if not isinstance(value, str):
        return None
    candidate = value.strip()[:10]
    if not _ISO_DATE_RE.match(candidate):
        return None
    try:
        return datetime.date.fromisoformat(candidate)
    except ValueError:
        return None


def _ensure_parent_dir(path: str) -> None:
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)


def _configure_connection(conn: sqlite3.Connection) -> None:
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA busy_timeout=5000;")


def _init_schema(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS listings (
            url_key TEXT PRIMARY KEY,
            city_id TEXT,
            provider TEXT,
            property_type TEXT,
            rooms INTEGER,
            total_pln INTEGER,
            area_m2 INTEGER,
            available_from TEXT,
            payload_json TEXT,
            updated_at REAL
        )
        """
    )
    conn.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_listings_search
        ON listings(city_id, property_type, rooms, total_pln)
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS pool_meta (
            pool_key TEXT PRIMARY KEY,
            updated_at REAL,
            count INTEGER,
            providers_json TEXT
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS detail_cache (
            url_key TEXT PRIMARY KEY,
            full_description TEXT,
            updated_at REAL
        )
        """
    )
    conn.commit()


def _get_conn() -> sqlite3.Connection:
    db_path = os.path.abspath(DB_PATH)
    conn: sqlite3.Connection | None = getattr(_local, "conn", None)
    conn_path: str | None = getattr(_local, "conn_path", None)

    if conn is not None and conn_path == db_path:
        return conn

    if conn is not None:
        try:
            conn.close()
        except sqlite3.Error:
            pass
        _local.conn = None
        _local.conn_path = None

    _ensure_parent_dir(db_path)
    conn = sqlite3.connect(db_path, timeout=5.0, check_same_thread=True)
    conn.row_factory = sqlite3.Row
    _configure_connection(conn)

    if db_path not in _initialized_paths:
        with _init_lock:
            if db_path not in _initialized_paths:
                with _write_lock:
                    _init_schema(conn)
                _initialized_paths.add(db_path)
    elif not os.path.exists(db_path):
        with _init_lock, _write_lock:
            _init_schema(conn)

    _local.conn = conn
    _local.conn_path = db_path
    return conn


def init_db() -> None:
    """Explicitly ensure the SQLite database file, WAL mode, and schema exist."""
    db_path = os.path.abspath(DB_PATH)
    with _init_lock:
        _initialized_paths.discard(db_path)
    _get_conn()


def close_thread_conn() -> None:
    """Close the calling thread's cached SQLite connection, if open."""
    conn: sqlite3.Connection | None = getattr(_local, "conn", None)
    if conn is not None:
        try:
            conn.close()
        except sqlite3.Error:
            pass
    _local.conn = None
    _local.conn_path = None


def upsert_listings(city_id: str, flats: list[dict]) -> int:
    """Bulk upsert normalized flat dicts keyed by normalized URL.

    Returns the number of listings written.
    """
    if not flats:
        return 0

    default_city = (city_id or "").strip().lower()
    now = time.time()
    rows: list[tuple[str, str, str, str, int, int, int, str, str, float]] = []

    for flat in flats:
        if not isinstance(flat, dict):
            continue
        url_key = _normalize_url_key(flat.get("url"))
        if not url_key:
            continue

        row_city = (default_city or str(flat.get("city_id") or "")).strip().lower()
        provider = str(
            flat.get("platform_key")
            or flat.get("provider")
            or flat.get("platform")
            or ""
        ).strip()
        prop_type = str(flat.get("property_type") or "entire").strip().lower()
        rooms = _safe_int(flat.get("rooms"), 0)
        total_pln = _safe_int(flat.get("total_pln"), 0)
        area_m2 = _safe_int(flat.get("area_m2"), 0)
        available_from = str(flat.get("available_from") or "").strip()
        payload_json = json.dumps(flat, ensure_ascii=False, separators=(",", ":"))

        rows.append(
            (
                url_key,
                row_city,
                provider,
                prop_type,
                rooms,
                total_pln,
                area_m2,
                available_from,
                payload_json,
                now,
            )
        )

    if not rows:
        return 0

    conn = _get_conn()
    with _write_lock:
        conn.executemany(
            """
            INSERT INTO listings (
                url_key, city_id, provider, property_type, rooms,
                total_pln, area_m2, available_from, payload_json, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(url_key) DO UPDATE SET
                city_id = excluded.city_id,
                provider = excluded.provider,
                property_type = excluded.property_type,
                rooms = excluded.rooms,
                total_pln = excluded.total_pln,
                area_m2 = excluded.area_m2,
                available_from = excluded.available_from,
                payload_json = excluded.payload_json,
                updated_at = excluded.updated_at
            """,
            rows,
        )
        conn.commit()
    return len(rows)


def query_listings(
    city_id: str,
    property_type: str = "entire",
    min_rooms: int = 1,
    min_pln: int = 0,
    max_pln: int = 999999,
    check_in: str = "",
    flex_days: int = 0,
    max_age_sec: int = 21600,
) -> list[dict]:
    """Run an indexed SQL query for cached listings sorted by ``total_pln ASC``.

    Matches ``property_type`` strictly (``entire``, ``studio``, and
    ``privateRoom`` are kept completely separate). When ``check_in`` and a
    listing's ``available_from`` are both ISO ``YYYY-MM-DD`` dates, filters to
    ``available_from <= check_in + flex_days``.
    """
    cid = (city_id or "").strip().lower()
    pt = (property_type or "entire").strip().lower()
    rooms_floor = max(0, _safe_int(min_rooms, 1))
    price_min = _safe_int(min_pln, 0)
    price_max = _safe_int(max_pln, 999999)

    clauses = ["city_id = ?"]
    params: list[Any] = [cid]

    if pt == "residence":
        clauses.append("property_type IN ('residence', 'privateRoom', 'studio')")
        rooms_floor = 1
    elif pt in ("privateroom", "studio"):
        clauses.append("property_type = ?")
        params.append("privateRoom" if pt == "privateroom" else "studio")
        rooms_floor = 1
    elif pt and pt not in ("all", "any"):
        clauses.append("property_type = ?")
        params.append(pt)

    clauses.append("rooms >= ?")
    params.append(rooms_floor)
    clauses.append("total_pln >= ?")
    params.append(price_min)
    clauses.append("total_pln <= ?")
    params.append(price_max)

    if max_age_sec is not None and max_age_sec > 0:
        clauses.append("updated_at >= ?")
        params.append(time.time() - float(max_age_sec))

    sql = (
        "SELECT available_from, payload_json FROM listings "
        f"WHERE {' AND '.join(clauses)} "
        "ORDER BY total_pln ASC"
    )

    cutoff_iso: str | None = None
    check_in_date = _parse_iso_date(check_in)
    if check_in_date is not None:
        flex = max(0, _safe_int(flex_days, 0))
        cutoff_iso = (check_in_date + datetime.timedelta(days=flex)).isoformat()

    conn = _get_conn()
    rows = conn.execute(sql, params).fetchall()

    results: list[dict] = []
    for row in rows:
        if cutoff_iso is not None:
            avail_raw = row["available_from"]
            avail_date = _parse_iso_date(avail_raw)
            if avail_date is not None and avail_date.isoformat() > cutoff_iso:
                continue
        try:
            flat = json.loads(row["payload_json"])
        except (TypeError, ValueError):
            continue
        if isinstance(flat, dict):
            results.append(flat)
    return results


def get_pool_state(
    pool_key: str,
    fresh_ttl: int = 1800,
    stale_ttl: int = 21600,
) -> str:
    """Return SWR cache state for ``pool_key``: ``'fresh'``, ``'stale'``, or ``'miss'``."""
    key = (pool_key or "").strip()
    if not key:
        return "miss"

    conn = _get_conn()
    row = conn.execute(
        "SELECT updated_at FROM pool_meta WHERE pool_key = ?",
        (key,),
    ).fetchone()
    if row is None or row["updated_at"] is None:
        return "miss"

    age = time.time() - float(row["updated_at"])
    if age <= fresh_ttl:
        return "fresh"
    if age <= stale_ttl:
        return "stale"
    return "miss"


def get_pool_meta(pool_key: str) -> dict | None:
    """Return ``{"updated_at": float, "count": int, "providers": dict}`` or ``None``."""
    key = (pool_key or "").strip()
    if not key:
        return None

    conn = _get_conn()
    row = conn.execute(
        "SELECT updated_at, count, providers_json FROM pool_meta WHERE pool_key = ?",
        (key,),
    ).fetchone()
    if row is None:
        return None

    try:
        providers = json.loads(row["providers_json"]) if row["providers_json"] else {}
        if not isinstance(providers, dict):
            providers = {}
    except (TypeError, ValueError):
        providers = {}

    return {
        "updated_at": float(row["updated_at"] or 0.0),
        "count": int(row["count"] or 0),
        "providers": providers,
    }


def mark_pool_fetched(pool_key: str, count: int, providers: dict) -> None:
    """Record a completed pool fetch timestamp, count, and provider breakdown."""
    key = (pool_key or "").strip()
    if not key:
        return

    now = time.time()
    providers_json = json.dumps(providers or {}, ensure_ascii=False, separators=(",", ":"))
    conn = _get_conn()
    with _write_lock:
        conn.execute(
            """
            INSERT INTO pool_meta (pool_key, updated_at, count, providers_json)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(pool_key) DO UPDATE SET
                updated_at = excluded.updated_at,
                count = excluded.count,
                providers_json = excluded.providers_json
            """,
            (key, now, int(count), providers_json),
        )
        conn.commit()


def clear_city_pools(city_id: str = "") -> None:
    """Clear ``pool_meta`` rows for ``city_id``, or all pools if ``city_id`` is empty."""
    cid = (city_id or "").strip().lower()
    conn = _get_conn()
    with _write_lock:
        if not cid:
            conn.execute("DELETE FROM pool_meta")
        else:
            conn.execute(
                """
                DELETE FROM pool_meta
                WHERE lower(pool_key) = ?
                   OR lower(pool_key) LIKE ?
                   OR lower(pool_key) LIKE ?
                   OR lower(pool_key) LIKE ?
                   OR lower(pool_key) LIKE ?
                """,
                (cid, f"{cid}:%", f"%:{cid}:%", f"%:{cid}", f"{cid}|%"),
            )
        conn.commit()


def wipe_all_listings() -> None:
    """Clear all rows from ``listings`` and ``pool_meta`` (leaves ``partner_keys.json`` intact)."""
    conn = _get_conn()
    with _write_lock:
        conn.execute("DELETE FROM listings")
        conn.execute("DELETE FROM pool_meta")
        conn.commit()


def get_cached_detail(url_key: str, ttl: int = 86400) -> str | None:
    """Return cached full description for ``url_key`` if present and within ``ttl`` seconds."""
    key = _normalize_url_key(url_key)
    if not key:
        return None

    conn = _get_conn()
    row = conn.execute(
        "SELECT full_description, updated_at FROM detail_cache WHERE url_key = ?",
        (key,),
    ).fetchone()
    if row is None or row["updated_at"] is None:
        return None
    if ttl is not None and ttl > 0 and (time.time() - float(row["updated_at"])) > float(ttl):
        return None
    desc = row["full_description"]
    if not isinstance(desc, str) or not desc.strip():
        return None
    return desc


def set_cached_detail(url_key: str, full_description: str) -> None:
    """Cache an untruncated full listing description keyed by normalized URL."""
    key = _normalize_url_key(url_key)
    if not key or not isinstance(full_description, str):
        return
    clean = full_description.strip()
    if not clean:
        return

    now = time.time()
    conn = _get_conn()
    with _write_lock:
        conn.execute(
            """
            INSERT INTO detail_cache (url_key, full_description, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(url_key) DO UPDATE SET
                full_description = excluded.full_description,
                updated_at = excluded.updated_at
            """,
            (key, clean, now),
        )
        conn.commit()


def db_stats() -> dict:
    """Return ``{"listings_indexed": N, "pools": M}``."""
    conn = _get_conn()
    listings_row = conn.execute("SELECT COUNT(*) AS cnt FROM listings").fetchone()
    pools_row = conn.execute("SELECT COUNT(*) AS cnt FROM pool_meta").fetchone()
    return {
        "listings_indexed": int(listings_row["cnt"] if listings_row else 0),
        "pools": int(pools_row["cnt"] if pools_row else 0),
    }


def _read_partner_keys_file() -> dict[str, str]:
    path = PARTNER_KEYS_PATH
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as fh:
            raw = json.load(fh)
    except (OSError, ValueError):
        return {}
    if not isinstance(raw, dict):
        return {}

    cleaned: dict[str, str] = {}
    for k, v in raw.items():
        if not isinstance(k, str) or not isinstance(v, str):
            continue
        canon = _PARTNER_KEY_ALIASES.get(k.strip().lower(), k.strip().upper())
        if canon in _PARTNER_KEY_NAMES:
            val = v.strip()
            if val:
                cleaned[canon] = val
    return cleaned


def load_partner_keys() -> dict:
    """Merge env vars and ``partner_keys.json`` for official partner API credentials.

    Non-empty values saved in ``partner_keys.json`` take precedence over env vars;
    env vars fill in any key absent or empty in the file.
    """
    with _keys_lock:
        file_keys = _read_partner_keys_file()

    merged: dict[str, str] = {}
    for name in _PARTNER_KEY_NAMES:
        file_val = file_keys.get(name, "").strip()
        env_val = os.environ.get(name, "").strip()
        merged[name] = file_val if file_val else env_val
    return merged


def get_partner_keys_status() -> dict:
    """Return masked configuration booleans without exposing raw secret values."""
    keys = load_partner_keys()
    return {
        "idealista_configured": bool(
            keys.get("IDEALISTA_API_KEY") and keys.get("IDEALISTA_API_SECRET")
        ),
        "housinganywhere_configured": bool(keys.get("HOUSINGANYWHERE_API_KEY")),
        "spotahome_configured": bool(keys.get("SPOTAHOME_FEED_URL")),
        "uniplaces_configured": bool(keys.get("UNIPLACES_API_KEY")),
    }


def save_partner_keys(updates: dict) -> dict:
    """Atomically persist partner API key updates to ``partner_keys.json``.

    Accepts both snake_case aliases (e.g. ``idealista_key``, ``idealista_secret``)
    and canonical uppercase env names (e.g. ``IDEALISTA_API_KEY``). Values set to
    ``None`` are ignored; empty strings remove the saved key from the file.

    Returns ``get_partner_keys_status()``.
    """
    if not isinstance(updates, dict):
        return get_partner_keys_status()

    with _keys_lock:
        current = _read_partner_keys_file()
        for raw_key, raw_val in updates.items():
            if not isinstance(raw_key, str) or raw_val is None:
                continue
            canon = _PARTNER_KEY_ALIASES.get(
                raw_key.strip().lower(), raw_key.strip().upper()
            )
            if canon not in _PARTNER_KEY_NAMES:
                continue
            val = str(raw_val).strip()
            if val:
                current[canon] = val
            else:
                current.pop(canon, None)

        path = os.path.abspath(PARTNER_KEYS_PATH)
        _ensure_parent_dir(path)
        parent = os.path.dirname(path)
        tmp_path = ""
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=parent,
                prefix=".partner_keys_",
                suffix=".tmp",
                delete=False,
            ) as tmp:
                tmp_path = tmp.name
                json.dump(current, tmp, ensure_ascii=False, indent=2, sort_keys=True)
                tmp.flush()
                os.fsync(tmp.fileno())
            try:
                os.chmod(tmp_path, 0o600)
            except OSError:
                pass
            os.replace(tmp_path, path)
            tmp_path = ""
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass

    return get_partner_keys_status()
