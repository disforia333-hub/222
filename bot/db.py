import aiosqlite
import os
from datetime import datetime, timezone

DB_PATH = os.getenv("DATABASE_PATH", "astralgram_bot.sqlite3")


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


async def connect():
    db = await aiosqlite.connect(DB_PATH)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA foreign_keys = ON")
    await db.execute("PRAGMA journal_mode = WAL")
    return db


async def init_db(owner_id: int, admin_ids: list[int]):
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    async with await connect() as db:
        await db.executescript("""
        CREATE TABLE IF NOT EXISTS admins (
            telegram_id INTEGER PRIMARY KEY,
            role TEXT NOT NULL CHECK(role IN ('owner','admin')),
            added_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            asset_key TEXT NOT NULL UNIQUE,
            payload_json TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'available'
                CHECK(status IN ('available','pending','issued','failed','unknown')),
            added_by INTEGER NOT NULL,
            added_at TEXT NOT NULL,
            issued_to INTEGER,
            issued_at TEXT
        );
        CREATE TABLE IF NOT EXISTS issuance_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_id INTEGER NOT NULL REFERENCES assets(id),
            category TEXT NOT NULL,
            astralgram_user_id TEXT NOT NULL,
            admin_telegram_id INTEGER NOT NULL,
            idempotency_key TEXT NOT NULL UNIQUE,
            status TEXT NOT NULL,
            response_excerpt TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_assets_status_category ON assets(status, category);
        CREATE INDEX IF NOT EXISTS idx_issuance_created ON issuance_log(created_at);
        """)
        await db.execute("INSERT OR IGNORE INTO admins(telegram_id,role,added_at) VALUES(?,?,?)", (owner_id, "owner", now()))
        for uid in admin_ids:
            if uid != owner_id:
                await db.execute("INSERT OR IGNORE INTO admins(telegram_id,role,added_at) VALUES(?,?,?)", (uid, "admin", now()))
        await db.commit()


async def is_admin(user_id: int) -> bool:
    async with await connect() as db:
        cur = await db.execute("SELECT 1 FROM admins WHERE telegram_id=?", (user_id,))
        return await cur.fetchone() is not None


async def admin_role(user_id: int):
    async with await connect() as db:
        cur = await db.execute("SELECT role FROM admins WHERE telegram_id=?", (user_id,))
        row = await cur.fetchone()
        return row["role"] if row else None


async def add_admin(user_id: int):
    async with await connect() as db:
        await db.execute("INSERT OR IGNORE INTO admins(telegram_id,role,added_at) VALUES(?,?,?)", (user_id, "admin", now()))
        await db.commit()


async def remove_admin(user_id: int):
    async with await connect() as db:
        await db.execute("DELETE FROM admins WHERE telegram_id=? AND role='admin'", (user_id,))
        await db.commit()


async def add_asset(category: str, asset_key: str, payload_json: str, added_by: int) -> int:
    async with await connect() as db:
        cur = await db.execute(
            "INSERT INTO assets(category,asset_key,payload_json,added_by,added_at) VALUES(?,?,?,?,?)",
            (category, asset_key, payload_json, added_by, now()),
        )
        await db.commit()
        return cur.lastrowid


async def list_assets():
    async with await connect() as db:
        cur = await db.execute("SELECT category,status,COUNT(*) AS amount FROM assets GROUP BY category,status ORDER BY category,status")
        return await cur.fetchall()


async def list_available(category: str | None = None, limit: int = 20):
    async with await connect() as db:
        if category:
            cur = await db.execute("SELECT id,category,asset_key FROM assets WHERE status='available' AND category=? ORDER BY id LIMIT ?", (category, limit))
        else:
            cur = await db.execute("SELECT id,category,asset_key FROM assets WHERE status='available' ORDER BY id LIMIT ?", (limit,))
        return await cur.fetchall()


async def reserve_asset(asset_id: int, target_id: str, admin_id: int, idempotency_key: str):
    async with await connect() as db:
        await db.execute("BEGIN IMMEDIATE")
        cur = await db.execute("SELECT * FROM assets WHERE id=? AND status='available'", (asset_id,))
        asset = await cur.fetchone()
        if not asset:
            await db.rollback()
            return None
        timestamp = now()
        await db.execute("UPDATE assets SET status='pending',issued_to=?,issued_at=? WHERE id=? AND status='available'", (int(target_id), timestamp, asset_id))
        await db.execute(
            "INSERT INTO issuance_log(asset_id,category,astralgram_user_id,admin_telegram_id,idempotency_key,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?)",
            (asset_id, asset["category"], target_id, admin_id, idempotency_key, "pending", timestamp, timestamp),
        )
        await db.commit()
        return dict(asset)


async def finish_issuance(asset_id: int, idempotency_key: str, status: str, response_excerpt: str = ""):
    async with await connect() as db:
        timestamp = now()
        await db.execute("UPDATE assets SET status=? WHERE id=? AND status='pending'", (status, asset_id))
        await db.execute("UPDATE issuance_log SET status=?,response_excerpt=?,updated_at=? WHERE idempotency_key=?", (status, response_excerpt[:500], timestamp, idempotency_key))
        await db.commit()


async def history(limit: int = 15):
    async with await connect() as db:
        cur = await db.execute("SELECT id,asset_id,category,astralgram_user_id,admin_telegram_id,status,created_at FROM issuance_log ORDER BY id DESC LIMIT ?", (limit,))
        return await cur.fetchall()
