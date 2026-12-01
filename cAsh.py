import os

import aiosqlite

_NO_THREAD = 0
_db: aiosqlite.Connection | None = None


def _thread_key(thread_id: int | None) -> int:
    return _NO_THREAD if thread_id is None else thread_id


async def setup() -> None:
    global _db
    db_path = os.getenv("DATABASE_PATH", "bot.db")
    parent = os.path.dirname(db_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    _db = await aiosqlite.connect(db_path)
    await _db.execute("PRAGMA journal_mode=WAL")
    await _db.execute("PRAGMA foreign_keys=ON")
    await _db.execute(
        """
        CREATE TABLE IF NOT EXISTS user_settings (
            chat_id INTEGER NOT NULL,
            thread_id INTEGER NOT NULL DEFAULT 0,
            mode TEXT NOT NULL DEFAULT 'default',
            PRIMARY KEY (chat_id, thread_id)
        )
        """
    )
    await _db.commit()


async def close() -> None:
    global _db
    if _db is not None:
        await _db.close()
        _db = None


async def get_mode(chat_id: int, thread_id: int | None) -> str:
    if _db is None:
        return "default"
    async with _db.execute(
        "SELECT mode FROM user_settings WHERE chat_id = ? AND thread_id = ?",
        (chat_id, _thread_key(thread_id)),
    ) as cursor:
        row = await cursor.fetchone()
    return row[0] if row else "default"


async def set_mode(chat_id: int, thread_id: int | None, mode: str) -> None:
    if _db is None:
        return
    await _db.execute(
        """
        INSERT INTO user_settings (chat_id, thread_id, mode)
        VALUES (?, ?, ?)
        ON CONFLICT (chat_id, thread_id) DO UPDATE SET mode = excluded.mode
        """,
        (chat_id, _thread_key(thread_id), mode),
    )
    await _db.commit()
