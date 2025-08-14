"""
DBManager for SmartPOS Pro

Implements Phase 2: SQLite schema, connection, and utilities.
"""

from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple


DEFAULT_DB_RELATIVE_PATH = os.path.join("db", "smartpos.db")


class DBManager:
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or DEFAULT_DB_RELATIVE_PATH
        # Ensure folder exists
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.execute("PRAGMA foreign_keys = ON;")
        self.create_tables()

    def close(self):
        try:
            self.conn.close()
        except Exception:
            pass

    @contextmanager
    def cursor(self):
        cur = self.conn.cursor()
        try:
            yield cur
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise
        finally:
            cur.close()

    def execute(self, sql: str, params: Sequence[Any] = ()):  # type: ignore[assignment]
        with self.cursor() as cur:
            cur.execute(sql, params)
            return cur.lastrowid

    def executemany(self, sql: str, seq_of_params: Iterable[Sequence[Any]]):
        with self.cursor() as cur:
            cur.executemany(sql, seq_of_params)

    def query_all(self, sql: str, params: Sequence[Any] = ()) -> List[Tuple[Any, ...]]:
        with self.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall()

    # --- Schema ---
    def create_tables(self):
        with self.cursor() as cur:
            # users
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY,
                    username TEXT UNIQUE,
                    password_hash TEXT,
                    role TEXT,
                    theme_preference TEXT,
                    referral_code TEXT UNIQUE
                );
                """
            )

            # categories
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS categories (
                    id INTEGER PRIMARY KEY,
                    name TEXT UNIQUE,
                    description TEXT
                );
                """
            )

            # units
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS units (
                    id INTEGER PRIMARY KEY,
                    name TEXT UNIQUE
                );
                """
            )

            # tax_rates
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS tax_rates (
                    id INTEGER PRIMARY KEY,
                    rate REAL,
                    name TEXT
                );
                """
            )

            # currencies
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS currencies (
                    id INTEGER PRIMARY KEY,
                    code TEXT UNIQUE,
                    symbol TEXT,
                    is_default INTEGER DEFAULT 0
                );
                """
            )

            # products
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS products (
                    id INTEGER PRIMARY KEY,
                    name TEXT,
                    category_id INTEGER,
                    price REAL,
                    stock REAL,
                    unit_id INTEGER,
                    tax_rate_id INTEGER,
                    barcode TEXT,
                    carbon_footprint REAL,
                    FOREIGN KEY(category_id) REFERENCES categories(id) ON DELETE SET NULL,
                    FOREIGN KEY(unit_id) REFERENCES units(id) ON DELETE SET NULL,
                    FOREIGN KEY(tax_rate_id) REFERENCES tax_rates(id) ON DELETE SET NULL
                );
                """
            )

            # customers
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS customers (
                    id INTEGER PRIMARY KEY,
                    name TEXT,
                    email TEXT,
                    phone TEXT,
                    loyalty_points INTEGER DEFAULT 0,
                    sentiment_score REAL
                );
                """
            )

            # sales_persons
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS sales_persons (
                    id INTEGER PRIMARY KEY,
                    name TEXT,
                    commission_rate REAL,
                    leaderboard_score INTEGER DEFAULT 0
                );
                """
            )

            # payments
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS payments (
                    id INTEGER PRIMARY KEY,
                    type TEXT,
                    contactless_flag INTEGER DEFAULT 0
                );
                """
            )

            # sales
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS sales (
                    id INTEGER PRIMARY KEY,
                    date TEXT,
                    total REAL,
                    customer_id INTEGER,
                    sales_person_id INTEGER,
                    payment_id INTEGER,
                    eco_score REAL,
                    FOREIGN KEY(customer_id) REFERENCES customers(id) ON DELETE SET NULL,
                    FOREIGN KEY(sales_person_id) REFERENCES sales_persons(id) ON DELETE SET NULL,
                    FOREIGN KEY(payment_id) REFERENCES payments(id) ON DELETE SET NULL
                );
                """
            )

            # sale_items
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS sale_items (
                    id INTEGER PRIMARY KEY,
                    sale_id INTEGER NOT NULL,
                    product_id INTEGER NOT NULL,
                    quantity REAL,
                    subtotal REAL,
                    FOREIGN KEY(sale_id) REFERENCES sales(id) ON DELETE CASCADE,
                    FOREIGN KEY(product_id) REFERENCES products(id) ON DELETE RESTRICT
                );
                """
            )

            # promotions (future)
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS promotions (
                    id INTEGER PRIMARY KEY,
                    product_id INTEGER,
                    discount_percent REAL,
                    start_date TEXT,
                    end_date TEXT,
                    FOREIGN KEY(product_id) REFERENCES products(id) ON DELETE CASCADE
                );
                """
            )

            # audit_logs
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id INTEGER PRIMARY KEY,
                    user_id INTEGER,
                    action TEXT,
                    timestamp TEXT,
                    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE SET NULL
                );
                """
            )

            # invoices
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS invoices (
                    id INTEGER PRIMARY KEY,
                    sale_id INTEGER UNIQUE,
                    design_template TEXT,
                    FOREIGN KEY(sale_id) REFERENCES sales(id) ON DELETE CASCADE
                );
                """
            )

            # referrals
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS referrals (
                    id INTEGER PRIMARY KEY,
                    referrer_id INTEGER,
                    referred_id INTEGER,
                    reward_points INTEGER DEFAULT 0,
                    FOREIGN KEY(referrer_id) REFERENCES users(id) ON DELETE SET NULL,
                    FOREIGN KEY(referred_id) REFERENCES users(id) ON DELETE SET NULL
                );
                """
            )

            # suppliers
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS suppliers (
                    id INTEGER PRIMARY KEY,
                    name TEXT,
                    api_endpoint TEXT
                );
                """
            )

            # Indexes for performance
            cur.execute("CREATE INDEX IF NOT EXISTS idx_products_barcode ON products(barcode);")
            cur.execute("CREATE INDEX IF NOT EXISTS idx_sales_date ON sales(date);")
            cur.execute("CREATE INDEX IF NOT EXISTS idx_sale_items_sale ON sale_items(sale_id);")
            cur.execute("CREATE INDEX IF NOT EXISTS idx_sale_items_product ON sale_items(product_id);")
            cur.execute("CREATE INDEX IF NOT EXISTS idx_products_category ON products(category_id);")

    # --- Import/Export Utilities ---
    def export_to_json_file(self, file_path: str, tables: Optional[List[str]] = None):
        payload = self._export_to_json_obj(tables)
        os.makedirs(os.path.dirname(file_path) or ".", exist_ok=True)
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

    def _export_to_json_obj(self, tables: Optional[List[str]] = None) -> Dict[str, List[Dict[str, Any]]]:
        with self.cursor() as cur:
            if tables is None:
                # get all user tables
                cur.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';"
                )
                tables = [r[0] for r in cur.fetchall()]
            data: Dict[str, List[Dict[str, Any]]] = {}
            for t in tables:
                cur.execute(f"PRAGMA table_info({t});")
                cols = [r[1] for r in cur.fetchall()]
                cur.execute(f"SELECT * FROM {t};")
                rows = cur.fetchall()
                data[t] = [dict(zip(cols, row)) for row in rows]
            return data

    def export_table_to_csv(self, table: str, csv_path: str):
        import pandas as pd  # lazy import

        df = pd.read_sql_query(f"SELECT * FROM {table};", self.conn)
        os.makedirs(os.path.dirname(csv_path) or ".", exist_ok=True)
        df.to_csv(csv_path, index=False)

    def import_table_from_csv(self, table: str, csv_path: str, if_exists: str = "append"):
        import pandas as pd  # lazy import

        df = pd.read_csv(csv_path)
        df.to_sql(table, self.conn, if_exists=if_exists, index=False)

    # --- Backup & Restore ---
    def backup_to(self, backup_path: str):
        os.makedirs(os.path.dirname(backup_path) or ".", exist_ok=True)
        with sqlite3.connect(backup_path) as dest:
            self.conn.backup(dest)

    def restore_from(self, backup_path: str):
        # Overwrite current DB with contents of backup_path
        with sqlite3.connect(backup_path) as src:
            src.backup(self.conn)

    # --- Convenience ---
    def list_tables(self) -> List[str]:
        with self.cursor() as cur:
            cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
            return [r[0] for r in cur.fetchall()]

    # --- Demo Data ---
    def seed_demo_if_empty(self):
        # Seed categories, units, tax, products, customers, payments, sales, sale_items
        with self.cursor() as cur:
            cur.execute("SELECT COUNT(1) FROM products;")
            if cur.fetchone()[0] > 0:
                return

        # Basic dictionaries
        cat_ids = {}
        unit_ids = {}
        tax_ids = {}
        pay_ids = {}

        cat_ids['Beverages'] = self.execute("INSERT INTO categories(name,description) VALUES(?,?)", ("Beverages","Drinks"))
        cat_ids['Snacks'] = self.execute("INSERT INTO categories(name,description) VALUES(?,?)", ("Snacks","Quick bites"))

        unit_ids['pcs'] = self.execute("INSERT INTO units(name) VALUES(?)", ("pcs",))
        unit_ids['bottle'] = self.execute("INSERT INTO units(name) VALUES(?)", ("bottle",))

        tax_ids['VAT'] = self.execute("INSERT INTO tax_rates(rate,name) VALUES(?,?)", (0.15, "VAT 15%"))

        self.execute("INSERT INTO currencies(code,symbol,is_default) VALUES(?,?,1)", ("USD", "$"))

        products = [
            ("Cola", cat_ids['Beverages'], 1.50, 100, unit_ids['bottle'], tax_ids['VAT'], "111111", 0.2),
            ("Orange Juice", cat_ids['Beverages'], 2.20, 80, unit_ids['bottle'], tax_ids['VAT'], "222222", 0.3),
            ("Chips", cat_ids['Snacks'], 1.00, 150, unit_ids['pcs'], tax_ids['VAT'], "333333", 0.1),
        ]
        for p in products:
            self.execute(
                "INSERT INTO products(name,category_id,price,stock,unit_id,tax_rate_id,barcode,carbon_footprint) VALUES(?,?,?,?,?,?,?,?)",
                p,
            )

        cust_id = self.execute(
            "INSERT INTO customers(name,email,phone,loyalty_points,sentiment_score) VALUES(?,?,?,?,?)",
            ("Walk-in", "", "", 0, 0.0),
        )
        sp_id = self.execute("INSERT INTO sales_persons(name,commission_rate,leaderboard_score) VALUES(?,?,?)", ("Default", 0.05, 0))
        pay_ids['cash'] = self.execute("INSERT INTO payments(type,contactless_flag) VALUES(?,0)", ("cash",))

        # Create a couple of sales
        import datetime as _dt
        for day_offset in range(3):
            sdate = (_dt.datetime.utcnow() - _dt.timedelta(days=day_offset)).strftime("%Y-%m-%d")
            sale_id = self.execute(
                "INSERT INTO sales(date,total,customer_id,sales_person_id,payment_id,eco_score) VALUES(?,?,?,?,?,?)",
                (sdate, 0.0, cust_id, sp_id, pay_ids['cash'], 0.0),
            )
            # attach items
            items = self.query_all("SELECT id, price FROM products LIMIT 2;")
            total = 0.0
            for pid, price in items:
                qty = 1 + day_offset
                subtotal = price * qty
                total += subtotal
                self.execute(
                    "INSERT INTO sale_items(sale_id,product_id,quantity,subtotal) VALUES(?,?,?,?)",
                    (sale_id, pid, qty, subtotal),
                )
            # update total
            self.execute("UPDATE sales SET total=? WHERE id=?", (total, sale_id))


if __name__ == "__main__":
    db = DBManager()
    print("DB initialized at:", os.path.abspath(db.db_path))
    print("Tables:", ", ".join(db.list_tables()))
    db.close()
