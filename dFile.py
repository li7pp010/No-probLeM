import asyncio
import json
import os
import threading

CACHE_FILE = "dfile.json"
SEP = "\x1f"

_cache: dict[str, str] = {}
_locks: dict[str, asyncio.Lock] = {}
_save_lock = threading.Lock()


def _load() -> None:
    global _cache
    if os.path.isfile(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                _cache = json.load(f)
        except Exception:
            _cache = {}


def _save() -> None:
    with _save_lock:
        try:
            with open(CACHE_FILE, "w", encoding="utf-8") as f:
                json.dump(_cache, f, ensure_ascii=False)
        except Exception:
            pass


def _key(chat_id: int, ref: str, mode: str, config: tuple) -> str:
    return SEP.join([str(chat_id), ref, mode, str(config)])


def _lock(key: str) -> asyncio.Lock:
    lock = _locks.get(key)
    if lock is None:
        lock = asyncio.Lock()
        _locks[key] = lock
    return lock


def get(
    chat_id: int, ref: str, mode: str, config: tuple
) -> str | None:
    return _cache.get(_key(chat_id, ref, mode, config))


def put(
    chat_id: int, ref: str, mode: str, config: tuple, file_id: str
) -> None:
    _cache[_key(chat_id, ref, mode, config)] = file_id
    _save()


_load()
