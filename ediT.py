import mimetypes
import os
import tempfile

from aiogram.types import (
    Animation,
    Audio,
    FSInputFile,
    Message,
    VideoNote,
    Voice,
)

import FFMpe
import Reply
import UTiLs


def media_name(source) -> str:
    if source.voice:
        return Reply.MEDIA_VOICE
    if source.audio:
        return Reply.MEDIA_AUDIO
    if source.video:
        return Reply.MEDIA_VIDEO
    if source.animation:
        return Reply.MEDIA_ANIMATION
    if source.video_note:
        return Reply.MEDIA_VIDEO_NOTE
    return Reply.MEDIA_DOCUMENT


def _media_ext(media) -> str:
    if isinstance(media, (Animation, VideoNote)):
        return ".mp4"
    if isinstance(media, Voice):
        return ".ogg"
    if media.mime_type:
        return mimetypes.guess_extension(media.mime_type) or ""
    if media.file_name:
        return os.path.splitext(media.file_name)[1]
    return ""


def _file_name(source, media) -> str:
    if isinstance(media, Audio) and media.title:
        if media.performer:
            return UTiLs.sanitize(f"{media.performer} - {media.title}")
        return UTiLs.sanitize(media.title)
    return str(source.message_id)


def _to_seconds(parts: list[str]) -> float | None:
    sub = 0
    if "." in parts[-1]:
        sec_part, sub_part = parts[-1].split(".")
        parts[-1] = sec_part
        try:
            sub = int(sub_part)
        except ValueError:
            return None
        if sub > 60:
            return None

    try:
        values = [int(p) for p in reversed(parts)]
    except ValueError:
        return None

    if len(values) == 1:
        total = values[0]
    elif len(values) == 2:
        if values[0] > 60:
            return None
        total = values[1] * 60 + values[0]
    elif len(values) == 3:
        if values[0] > 60 or values[1] > 60 or values[2] > 24:
            return None
        total = values[2] * 3600 + values[1] * 60 + values[0]
    else:
        return None

    return total + sub / 60


def parse_duration(text: str) -> tuple[float, float] | None:
    for sep in (" - ", " / "):
        if sep in text:
            parts = text.split(sep)
            break
    else:
        parts = text.split()

    if len(parts) == 1:
        end = _to_seconds(parts[0].split(":"))
        return (0.0, end) if end is not None else None

    if len(parts) == 2:
        start = _to_seconds(parts[0].split(":"))
        end = _to_seconds(parts[1].split(":"))
        if start is None or end is None:
            return None
        return start, end

    return None


async def trim_media(message: Message, start: float, end: float) -> None:
    source = message.reply_to_message
    if source.voice:
        media, sender = source.voice, message.reply_voice
    elif source.audio:
        media, sender = source.audio, message.reply_audio
    elif source.video:
        media, sender = source.video, message.reply_video
    elif source.animation:
        media, sender = source.animation, message.reply_animation
    elif source.video_note:
        media, sender = source.video_note, message.reply_video_note
    else:
        media, sender = source.document, message.reply_document

    with tempfile.TemporaryDirectory() as tmp:
        ext = _media_ext(media)
        name = _file_name(source, media)
        input_path = os.path.join(tmp, name + ext)
        output_path = os.path.join(tmp, name + "_trim" + ext)
        await message.bot.download(media, destination=input_path)

        duration = end - start
        await FFMpe.trim(input_path, output_path, start, duration)

        await sender(FSInputFile(output_path), duration=int(duration))


async def to_voice_media(message: Message) -> None:
    source = message.reply_to_message
    if source.voice:
        media = source.voice
    elif source.audio:
        media = source.audio
    elif source.video:
        media = source.video
    elif source.animation:
        media = source.animation
    elif source.video_note:
        media = source.video_note
    else:
        media = source.document

    status = await message.reply(
        Reply.VOICE_CONVERT_WAIT.format(media_name(source), Reply.VOICE)
    )

    with tempfile.TemporaryDirectory() as tmp:
        ext = _media_ext(media)
        name = _file_name(source, media)
        input_path = os.path.join(tmp, name + ext)
        output_path = os.path.join(tmp, name + ".ogg")
        await message.bot.download(media, destination=input_path)
        try:
            await FFMpe.to_voice_ogg(input_path, output_path)
        except RuntimeError:
            await status.edit_text(
                Reply.VOICE_NO_AUDIO.format(media_name(source))
            )
            return
        await message.reply_voice(FSInputFile(output_path))
        await status.delete()


async def send_voice_file(message: Message, file_path: str) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        output_path = os.path.join(tmp, UTiLs.random_name() + ".ogg")
        await FFMpe.to_voice_ogg(file_path, output_path)
        await message.reply_voice(FSInputFile(output_path))


async def send_video_note_file(message: Message, file_path: str) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        output_path = os.path.join(tmp, UTiLs.random_name() + ".mp4")
        await FFMpe.to_video_note(file_path, output_path)
        await message.reply_video_note(FSInputFile(output_path))
