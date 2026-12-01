from aiogram import F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

import Reply
import UTiLs
import bToN
import cAsh

router = Router()

MODES = ("default", "voice", "video_note")


async def resolve_user_id(bot, ids: list[str], start: int) -> str | None:
    if not ids:
        return None
    for offset in range(len(ids)):
        candidate = ids[(start + offset) % len(ids)]
        try:
            chat = await bot.get_chat(candidate)
            if not chat.has_private_forwards:
                return str(chat.id)
        except TelegramAPIError:
            continue
    return None


def build_markup(name: str, color: str, user_id: str | None):
    builder = InlineKeyboardBuilder()
    if user_id is None:
        builder.button(text=name, style=color)
    else:
        builder.button(text=name, url=f"tg://user?id={user_id}", style=color)
    return builder.as_markup()


@router.message(F.text)
async def rotate_reply(message: Message, state: FSMContext) -> None:
    if message.chat.type != "private" and message.text != Reply.TRIGGER_WORD:
        return

    data = await state.get_data()
    reply_index = data.get("reply_index", 0)
    name_index = data.get("name_index", 0)
    color_index = data.get("color_index", 0)
    id_index = data.get("id_index", 0)

    ids = await UTiLs.get_ids()
    user_id = await resolve_user_id(message.bot, ids, id_index)

    await message.reply(
        Reply.REPLIES[reply_index],
        reply_markup=build_markup(
            Reply.BUTTON_NAMES[name_index],
            bToN.BUTTON_COLORS[color_index],
            user_id,
        ),
    )

    await state.update_data(
        reply_index=(reply_index + 1) % len(Reply.REPLIES),
        name_index=(name_index + 1) % len(Reply.BUTTON_NAMES),
        color_index=(color_index + 1) % len(bToN.BUTTON_COLORS),
        id_index=(id_index + 1) % len(ids) if ids else 0,
    )


@router.callback_query(F.data.startswith("mode:"))
async def toggle_mode(callback: CallbackQuery) -> None:
    _, _, owner_id = callback.data.split(":")
    owner_id = int(owner_id) if owner_id != "None" else None

    if owner_id is not None and callback.from_user.id != owner_id:
        await callback.answer(Reply.SETTINGS_FORBIDDEN, show_alert=True)
        return

    chat_id = callback.message.chat.id
    thread_id = callback.message.message_thread_id

    current = await cAsh.get_mode(chat_id, thread_id)
    index = MODES.index(current) if current in MODES else 0
    new_mode = MODES[(index + 1) % len(MODES)]
    await cAsh.set_mode(chat_id, thread_id, new_mode)

    await callback.message.edit_reply_markup(
        reply_markup=bToN.settings_keyboard(new_mode, owner_id)
    )
    await callback.answer()
