import asyncio
import os
from urllib.parse import urlparse

import yt_dlp
from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import FSInputFile, Message

import Nookie
import Reply
import TrANs
import UTiLs
import cAsh
import ediT

router = Router()


def is_pure_url(text: str) -> bool:
    parsed = urlparse(text)
    return bool(parsed.scheme and parsed.netloc) and " " not in text


def _build_title(info: dict) -> str:
    uploader = info.get("uploader") or info.get("channel")
    title = info.get("title")
    if uploader and title:
        return UTiLs.format_case(
            f"{UTiLs.sanitize(uploader)} - {UTiLs.sanitize(title)}"
        )
    if uploader:
        return UTiLs.format_case(UTiLs.sanitize(uploader))
    if title:
        return UTiLs.format_case(UTiLs.sanitize(title))
    return UTiLs.random_name()


async def download(message: Message, url: str) -> None:
    status = await message.reply(Reply.DOWNLOAD_START)
    user_dir = TrANs.get_user_dir(message)
    mode = await cAsh.get_mode(message.chat.id, message.message_thread_id)

    fmt = "ba/b" if mode == "voice" else "bv*+ba/b"
    opts = {
        "format": fmt,
        "outtmpl": os.path.join(str(user_dir), "%(title)s.%(ext)s"),
        "quiet": True,
        "no_warnings": True,
    }

    path = None
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = await asyncio.to_thread(ydl.extract_info, url, download=False)
            title = _build_title(info)
            ydl.params["outtmpl"] = os.path.join(str(user_dir), title + ".%(ext)s")
            await asyncio.to_thread(ydl.download, [url])

            files = os.listdir(user_dir)
            if not files:
                raise RuntimeError("no file")
            path = user_dir / files[0]

            if mode == "voice":
                await ediT.send_voice_file(message, str(path))
            elif mode == "video_note":
                await ediT.send_video_note_file(message, str(path))
            else:
                await message.reply_document(FSInputFile(path))

            await status.delete()
    except Exception:
        await status.edit_text(Reply.DOWNLOAD_FAILED)
        if path is not None:
            path.unlink()
        TrANs.cleanup_user_dir(message)


@router.message(F.text)
async def handle_text(message: Message, state: FSMContext) -> None:
    if not is_pure_url(message.text):
        await Nookie.rotate_reply(message, state)
        return

    await download(message, message.text)
