import asyncio
import mimetypes
import os
import re
import subprocess
from functools import partial

from aiogram.types import CallbackQuery, FSInputFile, Message

import FFMpe
import Reply
import TrANs
import bToN
import cAsh
import dFile
import yTdLp

MEDIA_NAMES = {
    "document": Reply.MEDIA_DOCUMENT,
    "video": Reply.MEDIA_VIDEO,
    "video_note": Reply.MEDIA_VIDEO_NOTE,
    "voice": Reply.MEDIA_VOICE,
    "audio": Reply.MEDIA_AUDIO,
    "animation": Reply.MEDIA_ANIMATION,
}

FIXED_EXTENSIONS = {
    "voice": "ogg",
    "video_note": "mp4",
    "animation": "mp4",
}

CUT_PATTERN = re.compile(
    r"^(?P<a>\d{1,2}(?::\d{1,2}){0,2}(?:\.\d{1,2})?)"
    r"(?:(?:\s+[-/]\s+|\s+)(?P<b>\d{1,2}(?::\d{1,2}){0,2}(?:\.\d{1,2})?))?$"
)

_locks: dict[tuple[int, int], asyncio.Lock] = {}


def _lock(chat_id: int, user_id: int) -> asyncio.Lock:
    key = (chat_id, user_id)
    lock = _locks.get(key)
    if lock is None:
        lock = asyncio.Lock()
        _locks[key] = lock
    return lock


class _WaitLock:
    def __init__(
        self, chat_id: int, user_id: int, message: Message
    ) -> None:
        self.lock = _lock(chat_id, user_id)
        self.message = message
        self.waiting: Message | None = None

    async def __aenter__(self) -> "_WaitLock":
        if self.lock.locked():
            try:
                self.waiting = await self.message.reply(Reply.WAITING)
            except Exception:
                self.waiting = None
        await self.lock.acquire()
        if self.waiting is not None:
            try:
                await self.waiting.delete()
            except Exception:
                pass
        return self

    async def __aexit__(self, *args) -> None:
        self.lock.release()


def _wait_lock(message: Message) -> _WaitLock:
    return _WaitLock(message.chat.id, message.from_user.id, message)


def find_media(reply) -> tuple:
    for attr, label in MEDIA_NAMES.items():
        candidate = getattr(reply, attr)
        if candidate:
            return candidate, attr, label
    return None, None, None


def resolve_kind(media_type: str, source) -> str | None:
    if media_type != "document":
        return media_type
    mime = getattr(source, "mime_type", "") or ""
    if mime.startswith("video/"):
        return "video"
    if mime.startswith("audio/"):
        return "audio"
    return None


def _detect_ext(media_type: str, source) -> str:
    if media_type in FIXED_EXTENSIONS:
        return FIXED_EXTENSIONS[media_type]
    mime = getattr(source, "mime_type", None)
    if mime:
        ext = mimetypes.guess_extension(mime)
        if ext:
            return ext.lstrip(".")
    return ""


def _parse_time(value: str) -> float | None:
    if "." in value:
        main, _, milli = value.partition(".")
        if not milli.isdigit() or not 0 <= int(milli) <= 60:
            return None
        fraction = int(milli) / 60
    else:
        main = value
        fraction = 0.0
    parts = main.split(":")
    if not all(part.isdigit() for part in parts):
        return None
    if len(parts) > 3:
        return None
    values = [int(p) for p in parts]
    if any(v > 60 for v in values):
        return None
    if len(values) == 3 and values[0] > 24:
        return None
    total = 0.0
    for v in values:
        total = total * 60 + v
    return total + fraction


def _parse_cut(text: str) -> tuple[float, float] | None:
    match = CUT_PATTERN.match(text)
    if not match:
        return None
    start = _parse_time(match.group("a"))
    if start is None:
        return None
    if match.group("b") is None:
        return 0.0, start
    end = _parse_time(match.group("b"))
    if end is None:
        return None
    return start, end


def _cleanup(
    path: str | None,
    chat_id: int,
    user_id: int,
    is_private: bool,
    mode: str | None = None,
) -> None:
    if path is not None:
        TrANs.cleanup(path, chat_id, user_id, is_private, mode)
    else:
        TrANs.cleanup_empty(chat_id, user_id, is_private, mode)


async def is_group_admin(message: Message) -> bool:
    if message.chat.type == "private":
        return True
    member = await message.bot.get_chat_member(
        message.chat.id, message.from_user.id
    )
    return member.status in ("administrator", "creator")


async def send_menu(message: Message) -> None:
    await message.reply(
        Reply.MENU_TEXT,
        reply_markup=bToN.main_menu(
            message.chat.id,
            message.from_user.id,
            cAsh.get_mode(message.chat.id, message.message_thread_id),
            message.message_thread_id,
        ),
    )


async def send_main_menu(callback: CallbackQuery) -> None:
    thread_id = callback.message.message_thread_id
    await callback.message.edit_text(
        Reply.MENU_TEXT,
        reply_markup=bToN.main_menu(
            callback.message.chat.id,
            callback.from_user.id,
            cAsh.get_mode(callback.message.chat.id, thread_id),
            thread_id,
        ),
    )


async def send_animation_menu(callback: CallbackQuery) -> None:
    thread_id = callback.message.message_thread_id
    await callback.message.edit_text(
        Reply.SUB_MENU_TEXT.format(Reply.ANIMATION),
        reply_markup=bToN.animation_menu(
            callback.message.chat.id, callback.from_user.id, thread_id
        ),
    )


async def send_videonote_menu(callback: CallbackQuery) -> None:
    thread_id = callback.message.message_thread_id
    await callback.message.edit_text(
        Reply.SUB_MENU_TEXT.format(Reply.VIDEONOTE),
        reply_markup=bToN.videonote_menu(
            callback.message.chat.id, callback.from_user.id, thread_id
        ),
    )


async def send_default_menu(callback: CallbackQuery) -> None:
    thread_id = callback.message.message_thread_id
    await callback.message.edit_text(
        Reply.SUB_MENU_TEXT.format(Reply.DEFAULT),
        reply_markup=bToN.default_menu(
            callback.message.chat.id, callback.from_user.id, thread_id
        ),
    )


async def send_language_menu(callback: CallbackQuery) -> None:
    thread_id = callback.message.message_thread_id
    await callback.message.edit_text(
        Reply.SUB_MENU_LANG_TEXT,
        reply_markup=bToN.language_menu(
            callback.message.chat.id, callback.from_user.id, thread_id
        ),
    )


async def toggle_mode(callback: CallbackQuery, mode: str) -> None:
    chat_id = callback.message.chat.id
    thread_id = callback.message.message_thread_id
    if cAsh.get_mode(chat_id, thread_id) == mode:
        cAsh.deactivate(chat_id, thread_id)
    else:
        cAsh.activate(chat_id, mode, thread_id)


async def switch_mode(callback: CallbackQuery, action: str) -> None:
    thread_id = callback.message.message_thread_id
    cAsh.activate(callback.message.chat.id, action, thread_id)
    await callback.message.edit_text(
        Reply.MENU_TEXT,
        reply_markup=bToN.main_menu(
            callback.message.chat.id, callback.from_user.id, action, thread_id
        ),
    )


async def toggle_rotation(
    callback: CallbackQuery, mode: str, value: str
) -> None:
    thread_id = callback.message.message_thread_id
    cAsh.toggle_rotation(callback.message.chat.id, mode, value, thread_id)
    if mode == "animation":
        await send_animation_menu(callback)
    else:
        await send_videonote_menu(callback)


async def toggle_mirror(callback: CallbackQuery, mode: str) -> None:
    thread_id = callback.message.message_thread_id
    cAsh.toggle_mirror(callback.message.chat.id, mode, thread_id)
    if mode == "animation":
        await send_animation_menu(callback)
    else:
        await send_videonote_menu(callback)


async def toggle_triple(callback: CallbackQuery, mode: str) -> None:
    thread_id = callback.message.message_thread_id
    cAsh.toggle_triple(callback.message.chat.id, mode, thread_id)
    if mode == "animation":
        await send_animation_menu(callback)
    else:
        await send_videonote_menu(callback)


async def _run_link(
    message: Message,
    url: str,
    mode: str,
    config: tuple,
    process,
    send,
) -> None:
    chat_id = message.chat.id
    cached = dFile.get(chat_id, url, mode, config)
    if cached is not None:
        try:
            await send(cached)
            return
        except Exception:
            pass
    sent = await message.reply(Reply.START)
    path = None
    try:
        path = await process
        sent_msg = await send(FSInputFile(path))
        if sent_msg is not None and sent_msg.file_id:
            dFile.put(chat_id, url, mode, config, sent_msg.file_id)
        await sent.delete()
    except yTdLp.DownloadError:
        await sent.edit_text(Reply.ERROR_DOWNLOAD)
    except Exception:
        await sent.edit_text(Reply.ERROR_PROCESS)
    finally:
        _cleanup(
            path,
            chat_id,
            message.from_user.id,
            message.chat.type == "private",
            mode,
        )


async def _send_animation(message: Message, url: str) -> None:
    thread_id = message.message_thread_id
    chat_id = message.chat.id
    config = (
        cAsh.get_rotation(chat_id, "animation", thread_id),
        cAsh.get_mirror(chat_id, "animation", thread_id),
        cAsh.get_triple(chat_id, "animation", thread_id),
    )
    await _run_link(
        message,
        url,
        "animation",
        config,
        yTdLp.process_animation(
            url,
            chat_id,
            message.from_user.id,
            message.chat.type == "private",
            *config,
        ),
        message.reply_animation,
    )


async def _send_video_note(message: Message, url: str) -> None:
    thread_id = message.message_thread_id
    chat_id = message.chat.id
    config = (
        cAsh.get_rotation(chat_id, "videonote", thread_id),
        cAsh.get_mirror(chat_id, "videonote", thread_id),
        cAsh.get_triple(chat_id, "videonote", thread_id),
        cAsh.get_anchor(chat_id, "videonote", thread_id),
        cAsh.get_axis(chat_id, "videonote", thread_id),
    )
    await _run_link(
        message,
        url,
        "videonote",
        config,
        yTdLp.process_video_note(
            url,
            chat_id,
            message.from_user.id,
            message.chat.type == "private",
            *config,
        ),
        partial(message.reply_video_note, length=640),
    )


async def _send_voice(message: Message, url: str) -> None:
    await _run_link(
        message,
        url,
        "voice",
        (),
        yTdLp.process_voice(
            url,
            message.chat.id,
            message.from_user.id,
            message.chat.type == "private",
        ),
        message.reply_voice,
    )


async def _send_default(message: Message, url: str) -> None:
    thread_id = message.message_thread_id
    chat_id = message.chat.id
    delivery = cAsh.get_delivery(chat_id, thread_id)
    send = (
        message.reply_video
        if delivery == "video"
        else message.reply_document
    )
    await _run_link(
        message,
        url,
        delivery,
        (delivery,),
        yTdLp.process_default(
            url,
            chat_id,
            message.from_user.id,
            message.chat.type == "private",
            delivery,
        ),
        send,
    )


def _wrap_lock(func):
    async def wrapper(message: Message, *args, **kwargs) -> None:
        async with _wait_lock(message):
            await func(message, *args, **kwargs)

    return wrapper


send_animation = _wrap_lock(_send_animation)
send_video_note = _wrap_lock(_send_video_note)
send_voice = _wrap_lock(_send_voice)
send_default = _wrap_lock(_send_default)


async def translate_text(message: Message) -> None:
    thread_id = message.message_thread_id
    if TrANs.has_format_chars(message.text):
        await message.reply(TrANs._normalize(message.text))
        return
    lang = cAsh.get_language(message.chat.id, thread_id)
    try:
        translated = await TrANs.translate(message.text, lang)
    except Exception:
        return
    await message.reply(translated)


async def send_text_reply(message: Message, developer_ids: list[int]) -> None:
    thread_id = message.message_thread_id
    text = cAsh.next_text_reply(message.chat.id, thread_id)
    developer = cAsh.next_developer(
        message.chat.id, developer_ids, bToN.COLORS, thread_id
    )
    markup = None
    if developer is not None:
        name, dev_id, color = developer
        markup = bToN.developer_button(name, dev_id, color)
    await message.reply(text, reply_markup=markup)


async def _make_via_ffmpeg(
    message: Message,
    developer_ids: list[int],
    mode: str,
    config: tuple,
    process,
    send,
) -> None:
    reply = message.reply_to_message
    source, media_type, _ = find_media(reply)
    kind = resolve_kind(media_type, source) if source else None
    if kind not in ("video", "video_note", "animation"):
        await send_text_reply(message, developer_ids)
        return
    chat_id = message.chat.id
    ref = str(reply.message_id)
    cached = dFile.get(chat_id, ref, mode, config)
    if cached is not None:
        try:
            await send(cached)
            return
        except Exception:
            pass
    async with _wait_lock(message):
        sent = await message.reply(Reply.START)
        path = None
        try:
            target_dir = TrANs.build_dir(
                chat_id,
                message.from_user.id,
                message.chat.type == "private",
                media_type,
            )
            raw_path = os.path.join(target_dir, ref)
            await message.bot.download(source, destination=raw_path)
            output = os.path.join(target_dir, f"{ref}.mp4")
            path = output
            await asyncio.to_thread(process, raw_path, output)
            sent_msg = await send(FSInputFile(output))
            if sent_msg is not None and sent_msg.file_id:
                dFile.put(chat_id, ref, mode, config, sent_msg.file_id)
            await sent.delete()
        except Exception:
            await sent.edit_text(Reply.ERROR_PROCESS)
        finally:
            _cleanup(
                path,
                chat_id,
                message.from_user.id,
                message.chat.type == "private",
                media_type,
            )


async def make_animation(
    message: Message, developer_ids: list[int]
) -> None:
    thread_id = message.message_thread_id
    chat_id = message.chat.id
    config = (
        cAsh.get_rotation(chat_id, "animation", thread_id),
        cAsh.get_mirror(chat_id, "animation", thread_id),
        cAsh.get_triple(chat_id, "animation", thread_id),
    )
    process = partial(
        FFMpe.to_animation,
        rotation=config[0],
        mirror=config[1],
        triple=config[2],
    )
    await _make_via_ffmpeg(
        message,
        developer_ids,
        "animation",
        config,
        process,
        message.reply_animation,
    )


async def make_video_note(
    message: Message, developer_ids: list[int]
) -> None:
    thread_id = message.message_thread_id
    chat_id = message.chat.id
    config = (
        cAsh.get_rotation(chat_id, "videonote", thread_id),
        cAsh.get_mirror(chat_id, "videonote", thread_id),
        cAsh.get_triple(chat_id, "videonote", thread_id),
        cAsh.get_anchor(chat_id, "videonote", thread_id),
        cAsh.get_axis(chat_id, "videonote", thread_id),
    )
    process = partial(
        FFMpe.to_video_note,
        rotation=config[0],
        mirror=config[1],
        triple=config[2],
        anchor=config[3],
        axis=config[4],
    )
    await _make_via_ffmpeg(
        message,
        developer_ids,
        "videonote",
        config,
        process,
        partial(message.reply_video_note, length=640),
    )


async def extract_voice(message: Message) -> None:
    reply = message.reply_to_message
    source, media_type, name = find_media(reply)
    if source is None:
        return
    chat_id = message.chat.id
    ref = str(reply.message_id)
    cached = dFile.get(chat_id, ref, "voice", ())
    if cached is not None:
        try:
            await message.reply_voice(cached)
            return
        except Exception:
            pass
    async with _wait_lock(message):
        sent = await message.reply(Reply.VOICE_REPLY.format(name))
        path = None
        try:
            target_dir = TrANs.build_dir(
                chat_id,
                message.from_user.id,
                message.chat.type == "private",
                media_type,
            )
            raw_path = os.path.join(target_dir, ref)
            await message.bot.download(source, destination=raw_path)
            output = os.path.join(target_dir, f"{ref}.ogg")
            path = output
            await asyncio.to_thread(FFMpe.to_voice, raw_path, output)
            sent_msg = await message.reply_voice(FSInputFile(output))
            if sent_msg is not None and sent_msg.file_id:
                dFile.put(chat_id, ref, "voice", (), sent_msg.file_id)
            await sent.delete()
        except subprocess.CalledProcessError:
            await sent.edit_text(Reply.NO_AUDIO.format(name))
        except Exception:
            await sent.edit_text(Reply.ERROR_PROCESS)
        finally:
            _cleanup(
                path,
                chat_id,
                message.from_user.id,
                message.chat.type == "private",
                media_type,
            )


async def _send_cut(
    message: Message, payload, kind: str, media_type: str
):
    if kind == "video":
        return await message.reply_video(payload)
    if kind == "audio":
        return await message.reply_audio(payload)
    if media_type == "video_note":
        return await message.reply_video_note(payload, length=640)
    if media_type == "voice":
        return await message.reply_voice(payload)
    if media_type == "animation":
        return await message.reply_animation(payload)
    return await message.reply_document(payload)


async def cut_media(message: Message) -> None:
    reply = message.reply_to_message
    source, media_type, media_name = find_media(reply)
    if source is None:
        return
    kind = resolve_kind(media_type, source)
    if kind is None:
        return
    ext = _detect_ext(media_type, source)
    command = message.text.split(maxsplit=1)
    parsed = (
        _parse_cut(command[1].strip()) if len(command) >= 2 else None
    )
    if not ext or parsed is None or parsed[1] <= parsed[0]:
        sent = await message.reply(Reply.CUT_HINT)
        await sent.edit_text(Reply.CUT_INVALID.format(media_name))
        return
    start, end = parsed
    chat_id = message.chat.id
    ref = str(reply.message_id)
    config = (start, end)
    cached = dFile.get(chat_id, ref, "cut", config)
    if cached is not None:
        try:
            await _send_cut(message, cached, kind, media_type)
            return
        except Exception:
            pass
    async with _wait_lock(message):
        sent = await message.reply(Reply.CUT_HINT)
        path = None
        try:
            target_dir = TrANs.build_dir(
                chat_id,
                message.from_user.id,
                message.chat.type == "private",
                media_type,
            )
            raw_path = os.path.join(target_dir, ref)
            await message.bot.download(source, destination=raw_path)
            output = os.path.join(target_dir, f"{ref}.{ext}")
            path = output
            await asyncio.to_thread(
                FFMpe.ediT_cUT, raw_path, output, start, end
            )
            sent_msg = await _send_cut(
                message, FSInputFile(output), kind, media_type
            )
            if sent_msg is not None and sent_msg.file_id:
                dFile.put(
                    chat_id, ref, "cut", config, sent_msg.file_id
                )
            await sent.delete()
        except Exception:
            await sent.edit_text(Reply.CUT_INVALID.format(media_name))
        finally:
            _cleanup(
                path,
                chat_id,
                message.from_user.id,
                message.chat.type == "private",
                media_type,
            )
