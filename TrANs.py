from pathlib import Path

BASE_DIR = Path("downloads")
GROUP_DIR = BASE_DIR / "groups"
CHANNEL_DIR = BASE_DIR / "channels"


def _target_dir(message) -> Path:
    if message.chat.type == "private":
        return BASE_DIR / str(message.bot.id) / str(message.from_user.id)
    if message.chat.type == "channel":
        channel_dir = CHANNEL_DIR / str(abs(message.chat.id))
        if message.from_user:
            return channel_dir / str(message.from_user.id)
        return channel_dir
    return GROUP_DIR / str(abs(message.chat.id)) / str(message.from_user.id)


def get_user_dir(message) -> Path:
    target = _target_dir(message)
    target.mkdir(parents=True, exist_ok=True)
    return target


def cleanup_user_dir(message) -> None:
    target = _target_dir(message)
    if target.is_dir() and not any(target.iterdir()):
        target.rmdir()
