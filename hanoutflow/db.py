"""Connexion SQLite, schéma et réglages de HanoutFlow."""

from __future__ import annotations

import os
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("HANOUTFLOW_DATA_DIR", ROOT / "data"))
DB_PATH = Path(os.environ.get("HANOUTFLOW_DB", DATA_DIR / "hanoutflow.db"))

_SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS products (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    name           TEXT    NOT NULL,
    category       TEXT    NOT NULL DEFAULT 'Épicerie',
    barcode        TEXT,
    unit           TEXT    NOT NULL DEFAULT 'pièce',
    purchase_price REAL    NOT NULL DEFAULT 0,
    sale_price     REAL    NOT NULL DEFAULT 0,
    stock          REAL    NOT NULL DEFAULT 0,
    stock_alert    REAL    NOT NULL DEFAULT 5,
    is_active      INTEGER NOT NULL DEFAULT 1,
    created_at     TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS clients (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL,
    phone      TEXT,
    note       TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sales (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    date           TEXT NOT NULL,
    subtotal       REAL NOT NULL DEFAULT 0,
    discount       REAL NOT NULL DEFAULT 0,
    total          REAL NOT NULL DEFAULT 0,
    paid           REAL NOT NULL DEFAULT 0,
    payment_method TEXT NOT NULL DEFAULT 'Espèces',
    client_id      INTEGER REFERENCES clients(id) ON DELETE SET NULL,
    note           TEXT,
    created_at     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sale_items (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    sale_id      INTEGER NOT NULL REFERENCES sales(id) ON DELETE CASCADE,
    product_id   INTEGER REFERENCES products(id) ON DELETE SET NULL,
    product_name TEXT NOT NULL,
    quantity     REAL NOT NULL,
    unit_price   REAL NOT NULL,
    unit_cost    REAL NOT NULL DEFAULT 0,
    total        REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS purchases (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    date       TEXT NOT NULL,
    supplier   TEXT,
    total      REAL NOT NULL DEFAULT 0,
    paid       REAL NOT NULL DEFAULT 0,
    note       TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS purchase_items (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    purchase_id  INTEGER NOT NULL REFERENCES purchases(id) ON DELETE CASCADE,
    product_id   INTEGER REFERENCES products(id) ON DELETE SET NULL,
    product_name TEXT NOT NULL,
    quantity     REAL NOT NULL,
    unit_cost    REAL NOT NULL,
    total        REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS expenses (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    date           TEXT NOT NULL,
    category       TEXT NOT NULL,
    description    TEXT,
    amount         REAL NOT NULL,
    payment_method TEXT NOT NULL DEFAULT 'Espèces',
    created_at     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS credit_transactions (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id  INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    date       TEXT NOT NULL,
    amount     REAL NOT NULL,
    type       TEXT NOT NULL CHECK (type IN ('credit', 'paiement')),
    sale_id    INTEGER REFERENCES sales(id) ON DELETE SET NULL,
    note       TEXT
);

CREATE TABLE IF NOT EXISTS stock_movements (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    date       TEXT NOT NULL,
    quantity   REAL NOT NULL,
    type       TEXT NOT NULL,
    reference  TEXT,
    note       TEXT
);

CREATE INDEX IF NOT EXISTS idx_sales_date ON sales(date);
CREATE INDEX IF NOT EXISTS idx_sale_items_sale ON sale_items(sale_id);
CREATE INDEX IF NOT EXISTS idx_sale_items_product ON sale_items(product_id);
CREATE INDEX IF NOT EXISTS idx_purchases_date ON purchases(date);
CREATE INDEX IF NOT EXISTS idx_expenses_date ON expenses(date);
CREATE INDEX IF NOT EXISTS idx_credit_client ON credit_transactions(client_id);
CREATE INDEX IF NOT EXISTS idx_credit_date ON credit_transactions(date);
CREATE INDEX IF NOT EXISTS idx_stock_product ON stock_movements(product_id);
CREATE INDEX IF NOT EXISTS idx_stock_date ON stock_movements(date);
"""

DEFAULT_SETTINGS = {
    "shop_name": "Hanout Chez Hassan",
    "owner_name": "Hassan El Mansouri",
    "phone": "06 61 23 45 67",
    "city": "Casablanca",
    "address": "12, rue des Orangers, Derb Sultan",
    "ai_api_key": "",
    "ai_base_url": "https://api.openai.com/v1",
    "ai_model": "gpt-4o-mini",
    "demo_mode": "1",
    "created_at": "",
    "last_seed": "",
}

_init_lock = threading.Lock()
_initialized = False


def connect() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn


@contextmanager
def get_conn():
    """Ouvre une connexion, commit en cas de succès, rollback sinon."""
    conn = connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(seed_demo: bool = True, force_seed: bool = False) -> None:
    """Crée le schéma, les réglages par défaut et les données de démonstration."""
    global _initialized
    with _init_lock:
        if _initialized and not force_seed:
            return
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with get_conn() as conn:
            conn.executescript(_SCHEMA)
            for key, value in DEFAULT_SETTINGS.items():
                conn.execute(
                    "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (key, value)
                )
            conn.execute(
                "UPDATE settings SET value = ? WHERE key = 'created_at' AND value = ''",
                (__import__("datetime").datetime.now().isoformat(timespec="seconds"),),
            )
            count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
            demo_mode = conn.execute(
                "SELECT value FROM settings WHERE key = 'demo_mode'"
            ).fetchone()
            last_seed = conn.execute(
                "SELECT value FROM settings WHERE key = 'last_seed'"
            ).fetchone()
            fresh = (not demo_mode or demo_mode["value"] == "1") and (
                not last_seed or not last_seed["value"]
            )
            if (count == 0 and seed_demo and fresh) or force_seed:
                from hanoutflow.seed import seed_demo_data

                seed_demo_data(conn)
        _initialized = True


def get_settings() -> dict[str, str]:
    with get_conn() as conn:
        rows = conn.execute("SELECT key, value FROM settings").fetchall()
    return {r["key"]: r["value"] for r in rows}


def set_setting(key: str, value: str) -> None:
    set_settings({key: value})


def set_settings(values: dict[str, str]) -> None:
    with get_conn() as conn:
        for key, value in values.items():
            conn.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, str(value)),
            )


def backup_bytes() -> bytes:
    """Sauvegarde cohérente de la base (inclut le journal WAL)."""
    import tempfile

    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        tmp_path = tmp.name
    try:
        src = connect()
        dst = sqlite3.connect(tmp_path)
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()
        return Path(tmp_path).read_bytes()
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


def reset_business_data(seed_after: bool = False) -> None:
    """Vide toutes les données commerciales (conserve les réglages)."""
    with get_conn() as conn:
        for table in (
            "credit_transactions", "stock_movements", "sale_items", "sales",
            "purchase_items", "purchases", "expenses", "products", "clients",
        ):
            conn.execute(f"DELETE FROM {table}")
        conn.execute("DELETE FROM sqlite_sequence")
        conn.execute("UPDATE settings SET value = '0' WHERE key = 'demo_mode'")
    if seed_after:
        from hanoutflow.seed import seed_demo_data

        with get_conn() as conn:
            seed_demo_data(conn)


def table_counts() -> dict[str, int]:
    tables = ["products", "sales", "clients", "purchases", "expenses"]
    with get_conn() as conn:
        return {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables}
