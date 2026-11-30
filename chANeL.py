from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

import Nookie
import Reply
import bToN
import cAsh
import yTdLp

router = Router()


async def _is_admin(message: Message) -> bool:
    if message.from_user is None:
        return True
    member = await message.bot.get_chat_member(
        message.chat.id, message.from_user.id
    )
    return member.status in ("creator", "administrator")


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
