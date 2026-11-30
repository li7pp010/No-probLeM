import os

import asyncpg

_pool: asyncpg.Pool | None = None


async def setup() -> None:
    global _pool
    _pool = await asyncpg.create_pool(
        dsn=os.getenv("DATABASE_URL"),
        min_size=2,
        max_size=10,
    )
    async with _pool.acquire() as conn:
        await conn.execute(
            """
            CREATE TABLE IF NOT EXISTS user_settings (
                chat_id BIGINT NOT NULL,
                thread_id BIGINT,
                mode TEXT NOT NULL DEFAULT 'default',
                PRIMARY KEY (chat_id, thread_id)
            )
            """
        )


async def get_ids() -> list[str]:
    return os.getenv("boT_NoTice").split("/")


async def get_mode(chat_id: int, thread_id: int | None) -> str:
    async with _pool.acquire() as conn:
        row = await conn.fetchval(
            """
            SELECT mode FROM user_settings
            WHERE chat_id = $1 AND thread_id IS NOT DISTINCT FROM $2
            """,
            chat_id,
            thread_id,
        )
    return row if row is not None else "default"


async def set_mode(chat_id: int, thread_id: int | None, mode: str) -> None:
    async with _pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO user_settings (chat_id, thread_id, mode)
            VALUES ($1, $2, $3)
            ON CONFLICT (chat_id, thread_id)
            DO UPDATE SET mode = EXCLUDED.mode
            """,
            chat_id,
            thread_id,
            mode,
        )
