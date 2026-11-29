import os

from freetrans import Translator

BASE_DIR = "downloads"
UPPER_CHARS = set("ATFGUJNMLБИА")
LANG_CODES = {"eNG": "en", "rUS": "ru", "FrA": "fr"}

MODE_DIRS = {
    "voice": "212",
    "animation": "213",
    "videonote": "214",
    "document": "215",
    "video": "216",
    "audio": "217",
}


def _normalize(text: str) -> str:
    return "".join(
        ch.upper() if ch.upper() in UPPER_CHARS else ch.lower() for ch in text
    )


def has_format_chars(text: str) -> bool:
    return any(ch.upper() in UPPER_CHARS for ch in text)


def build_name(info: dict) -> str:
    parts = [info.get("uploader") or info.get("channel"), info.get("title")]
    name = " - ".join(_normalize(part) for part in parts if part)
    return name or info.get("id", "video")


def _base_dir(chat_id: int, user_id: int, is_private: bool) -> str:
    if is_private:
        return os.path.join(BASE_DIR, str(user_id))
    return os.path.join(
        BASE_DIR, str(chat_id).lstrip("-"), str(user_id)
    )


def build_dir(
    chat_id: int,
    user_id: int,
    is_private: bool,
    mode: str | None = None,
) -> str:
    path = _base_dir(chat_id, user_id, is_private)
    if mode is not None and mode in MODE_DIRS:
        path = os.path.join(path, MODE_DIRS[mode])
    os.makedirs(path, exist_ok=True)
    return path


def cleanup_empty(
    chat_id: int,
    user_id: int,
    is_private: bool,
    mode: str | None = None,
) -> None:
    user_dir = _base_dir(chat_id, user_id, is_private)
    if mode is not None and mode in MODE_DIRS:
        mode_dir = os.path.join(user_dir, MODE_DIRS[mode])
        if os.path.isdir(mode_dir) and not os.listdir(mode_dir):
            os.rmdir(mode_dir)
    if os.path.isdir(user_dir) and not os.listdir(user_dir):
        os.rmdir(user_dir)


def cleanup(
    file_path: str,
    chat_id: int,
    user_id: int,
    is_private: bool,
    mode: str | None = None,
) -> None:
    if os.path.exists(file_path):
        os.remove(file_path)
    cleanup_empty(chat_id, user_id, is_private, mode)


async def translate(text: str, lang_key: str) -> str:
    dest = LANG_CODES.get(lang_key, "en")
    async with Translator() as translator:
        result = await translator.translate(text, dest=dest)
    return _normalize(result.text)
