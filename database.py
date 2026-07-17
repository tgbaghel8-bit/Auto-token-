import aiosqlite
from config import DB_PATH

async def get_db():
    db = await aiosqlite.connect(DB_PATH)
    db.row_factory = aiosqlite.Row
    return db

async def init_db():
    db = await get_db()
    await db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            active_group_id INTEGER
        );
        CREATE TABLE IF NOT EXISTS devices (
            device_id TEXT NOT NULL,
            user_id INTEGER NOT NULL,
            sim_slot INTEGER DEFAULT 0,
            PRIMARY KEY (device_id, user_id),
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        );
        CREATE TABLE IF NOT EXISTS sms_queue (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            device_id TEXT NOT NULL,
            from_sim INTEGER,
            to_number TEXT NOT NULL,
            message TEXT NOT NULL,
            status TEXT DEFAULT 'queued',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            retry_count INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS sms_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            device_id TEXT,
            to_number TEXT,
            message TEXT,
            status TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS user_rate_limit (
            user_id INTEGER,
            last_sent_timestamp REAL
        );
    """)
    await db.commit()
    await db.close()