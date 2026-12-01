from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

import Nookie
import Reply
import bToN
import cAsh
import ediT
import yTdLp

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
    if message.from_user is None:
        return True
    member = await message.bot.get_chat_member(
        message.chat.id, message.from_user.id
    )
    return member.status in ("creator", "administrator")


async def _start_edit(post: Message, state: FSMContext) -> None:
    if not post.reply_to_message:
        return
    await state.set_state(EditState.waiting_duration)
    await state.update_data(source_message_id=post.reply_to_message.message_id)
    await post.reply(Reply.EDIT_WAITING)


async def _apply_edit(
    post: Message, state: FSMContext, source: Message
) -> None:
    duration = ediT.parse_duration(post.text)
    if duration is None:
        await post.reply(Reply.EDIT_INVALID.format(ediT.media_name(source)))
        await state.clear()
        return

    start, end = duration
    await state.clear()
    await ediT.trim_media(post, start, end)


@router.channel_post(EditState.waiting_duration, F.text)
async def waiting_duration(post: Message, state: FSMContext) -> None:
    data = await state.get_data()
    source_id = data.get("source_message_id")
    if source_id is None:
        await state.clear()
        return

    source = await post.bot.forward_message(
        chat_id=post.chat.id,
        from_chat_id=post.chat.id,
        message_id=source_id,
    )
    await source.delete()

    if not _is_editable(source):
        await post.reply(Reply.EDIT_INVALID.format("هذا الوسيط"))
        await state.clear()
        return

    await _apply_edit(post, state, source)


@router.channel_post(F.reply_to_message, F.text == Reply.VOICE)
async def convert_to_voice(post: Message, state: FSMContext) -> None:
    source = post.reply_to_message
    if not _is_editable(source):
        await Nookie.rotate_reply(post, state)
        return

    await ediT.to_voice_media(post)


@router.channel_post(F.reply_to_message, F.text)
async def edit_media(post: Message, state: FSMContext) -> None:
    source = post.reply_to_message
    if not _is_editable(source):
        await Nookie.rotate_reply(post, state)
        return

    if post.text in Reply.EDIT_TRIGGERS:
        await _start_edit(post, state)
        return

    duration = ediT.parse_duration(post.text)
    if duration is None:
        await Nookie.rotate_reply(post, state)
        return

    start, end = duration
    await ediT.trim_media(post, start, end)


@router.channel_post(F.text.in_(Reply.SETTINGS_TRIGGERS))
async def channel_settings(post: Message) -> None:
    if not await _is_admin(post):
        return

    owner_id = post.from_user.id if post.from_user else None
    mode = await cAsh.get_mode(post.chat.id, None)
    await post.reply(
        Reply.SETTINGS_TITLE,
        reply_markup=bToN.settings_keyboard(mode, owner_id),
    )


@router.channel_post(F.text)
async def channel_post(post: Message, state: FSMContext) -> None:
    if post.text == Reply.TRIGGER_WORD:
        await Nookie.rotate_reply(post, state)
        return
    if yTdLp.is_pure_url(post.text):
        await yTdLp.download(post, post.text)
