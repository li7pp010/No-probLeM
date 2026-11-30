from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

import Nookie
import Reply
import bToN
import cAsh
import ediT

router = Router()


def _is_editable(source) -> bool:
    return bool(
        source.voice
        or source.audio
        or source.video
        or source.animation
        or source.video_note
        or (
            source.document
            and source.document.mime_type.startswith(("video/", "audio/"))
        )
    )


async def _is_admin(message: Message) -> bool:
    member = await message.bot.get_chat_member(
        message.chat.id, message.from_user.id
    )
    return member.status in ("creator", "administrator")


@router.message(F.reply_to_message, F.text == Reply.VOICE)
async def convert_to_voice(message: Message, state: FSMContext) -> None:
    source = message.reply_to_message
    if not _is_editable(source):
        await Nookie.rotate_reply(message, state)
        return

    await ediT.to_voice_media(message)


@router.message(F.reply_to_message, F.text)
async def edit_media(message: Message, state: FSMContext) -> None:
    source = message.reply_to_message
    if not _is_editable(source):
        await Nookie.rotate_reply(message, state)
        return

    duration = ediT.parse_duration(message.text)
    if duration is None:
        await message.reply(Reply.EDIT_INVALID.format(ediT.media_name(source)))
        return

    start, end = duration
    await ediT.trim_media(message, start, end)


@router.message(F.text.in_(Reply.SETTINGS_TRIGGERS))
async def settings(message: Message) -> None:
    if message.chat.type != "private":
        if not await _is_admin(message):
            return

    mode = await cAsh.get_mode(message.chat.id, message.message_thread_id)
    await message.reply(
        Reply.SETTINGS_TITLE,
        reply_markup=bToN.settings_keyboard(mode, message.from_user.id),
    )
