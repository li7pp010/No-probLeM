from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

import Nookie
import Reply
import bToN
import cAsh
import ediT

router = Router()


class EditState(StatesGroup):
    waiting_duration = State()


def _is_editable(source) -> bool:
    mime = source.document.mime_type if source.document else None
    return bool(
        source.voice
        or source.audio
        or source.video
        or source.animation
        or source.video_note
        or (mime and mime.startswith(("video/", "audio/")))
    )


async def _is_admin(message: Message) -> bool:
    if not message.from_user:
        return False
    member = await message.bot.get_chat_member(
        message.chat.id, message.from_user.id
    )
    return member.status in ("creator", "administrator")


async def _start_edit(message: Message, state: FSMContext) -> None:
    await state.set_state(EditState.waiting_duration)
    await message.reply(Reply.EDIT_WAITING)


async def _apply_edit(
    message: Message, state: FSMContext, source: Message
) -> None:
    duration = ediT.parse_duration(message.text)
    if duration is None:
        await message.reply(Reply.EDIT_INVALID.format(ediT.media_name(source)))
        await state.clear()
        return

    start, end = duration
    await state.clear()
    await ediT.trim_media(message, start, end)


@router.message(EditState.waiting_duration, F.text)
async def waiting_duration(message: Message, state: FSMContext) -> None:
    if not message.reply_to_message:
        await message.reply(Reply.EDIT_WAITING)
        return

    source = message.reply_to_message
    if not _is_editable(source):
        await message.reply(Reply.EDIT_INVALID.format("هذا الوسيط"))
        await state.clear()
        return

    if message.text in Reply.EDIT_TRIGGERS:
        await _start_edit(message, state)
        return

    await _apply_edit(message, state, source)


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

    if message.text in Reply.EDIT_TRIGGERS:
        await _start_edit(message, state)
        return

    duration = ediT.parse_duration(message.text)
    if duration is None:
        await Nookie.rotate_reply(message, state)
        return

    start, end = duration
    await ediT.trim_media(message, start, end)


@router.message(F.text.in_(Reply.SETTINGS_TRIGGERS))
async def settings(message: Message) -> None:
    if message.chat.type != "private":
        if not await _is_admin(message):
            return

    owner_id = message.from_user.id if message.from_user else None
    mode = await cAsh.get_mode(message.chat.id, message.message_thread_id)
    await message.reply(
        Reply.SETTINGS_TITLE,
        reply_markup=bToN.settings_keyboard(mode, owner_id),
    )
