import sqlite3

import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS categories(
    id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, active INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS products(
    id INTEGER PRIMARY KEY, category_id INTEGER NOT NULL REFERENCES categories(id),
    name TEXT NOT NULL, description TEXT NOT NULL, price INTEGER NOT NULL,
    discount INTEGER DEFAULT 0, image TEXT, file_id TEXT, active INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS users(
    id INTEGER PRIMARY KEY, name TEXT, bonus INTEGER DEFAULT 0,
    promo TEXT, use_bonus INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS cart(
    user_id INTEGER, product_id INTEGER, qty INTEGER, PRIMARY KEY(user_id, product_id));
CREATE TABLE IF NOT EXISTS favorites(
    user_id INTEGER, product_id INTEGER, PRIMARY KEY(user_id, product_id));
CREATE TABLE IF NOT EXISTS ratings(
    user_id INTEGER, product_id INTEGER, stars INTEGER, PRIMARY KEY(user_id, product_id));
CREATE TABLE IF NOT EXISTS promos(
    code TEXT PRIMARY KEY, percent INTEGER, active INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS orders(
    id INTEGER PRIMARY KEY, user_id INTEGER, name TEXT, phone TEXT, address TEXT,
    lat REAL, lon REAL, comment TEXT, subtotal INTEGER, delivery INTEGER,
    discount INTEGER, bonus_used INTEGER, total INTEGER, promo TEXT,
    status TEXT DEFAULT 'new', created TEXT);
CREATE TABLE IF NOT EXISTS order_items(
    order_id INTEGER, product_id INTEGER, name TEXT, price INTEGER, qty INTEGER);
CREATE TABLE IF NOT EXISTS game_profiles(
    user_id INTEGER PRIMARY KEY,
    coins INTEGER DEFAULT 0,
    xp INTEGER DEFAULT 0,
    level INTEGER DEFAULT 1,
    daily_streak INTEGER DEFAULT 0,
    last_daily TEXT,
    referrer INTEGER,
    referrals INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS game_events(
    id INTEGER PRIMARY KEY,
    user_id INTEGER,
    kind TEXT,
    delta INTEGER,
    created TEXT);
"""

_conn: sqlite3.Connection | None = None


def conn() -> sqlite3.Connection:
    global _conn
    if _conn is None:
        _conn = sqlite3.connect(config.DB_PATH)
        _conn.row_factory = sqlite3.Row
    return _conn


# So'rovlar juda qisqa, shuning uchun kichik bot uchun sqlite3 yetarli
async def fetch(sql, *args):
    return conn().execute(sql, args).fetchall()


async def fetchone(sql, *args):
    return conn().execute(sql, args).fetchone()


async def execute(sql, *args):
    with conn():
        return conn().execute(sql, args).lastrowid


async def init_db():
    from services.product_service import seed

    conn().executescript(SCHEMA)
    columns = {row[1] for row in conn().execute("PRAGMA table_info(products)").fetchall()}
    if "sold_out" not in columns:
        conn().execute("ALTER TABLE products ADD COLUMN sold_out INTEGER DEFAULT 0")
        conn().commit()
    await seed()
