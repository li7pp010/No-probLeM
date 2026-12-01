import os
import re
import secrets
import string

_ALPHABET = string.ascii_uppercase + string.digits
_UPPER_SET = set("ATFGUJNMLБИА")


def random_name(length: int = 6) -> str:
    return "".join(secrets.choice(_ALPHABET) for _ in range(length))


def sanitize(text: str) -> str:
    return re.sub(r"[^\w\s\u0600-\u06FF-]", "", text).strip()


def format_case(text: str) -> str:
    return "".join(
        c.upper() if c.upper() in _UPPER_SET else c.lower() for c in text
    )


async def get_ids() -> list[str]:
    raw = os.getenv("boT_NoTice")
    if not raw:
        return []
    return [item.strip() for item in raw.split("/") if item.strip()]
