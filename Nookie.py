from aiogram import F, Router
from freetrans import Translator

from bToN import (
    CALLS,
    FMTS,
    SUBMENU,
    build_keyboard,
    build_modes,
    get_formats,
    switch_mode,
    toggle_format,
)
from cAsh import (
    get_reply_index,
    get_state,
    reply_key,
    set_reply_index,
    set_state,
    state_key,
)
from MesSA import handle_download, is_blocked
from Reply import (
    ANIM,
    BACK,
    BOT_WORD,
    DEFAULT,
    DIM,
    DISABLE,
    DOC,
    DOWN,
    EDIT,
    ENABLE,
    ENG,
    LANG,
    LANG_OFF,
    LANG_ON,
    MODE,
    MUTE,
    NOT_OWNER,
    P16_9,
    P9_16,
    REPLIES,
    RUS,
    SUBMODE,
    UP,
    VIDEO,
    VNOTE,
    VOICE,
)
from TrANs import BLOCKED_URL, adjust_case

rOuter = Router()


async def show_modes(message):
    if message.chat.type != "private":
        member = await message.bot.get_chat_member(
            message.chat.id, message.from_user.id
        )
        if member.status not in ("administrator", "creator"):
            return await reply(message)
    key = state_key(message, message.from_user.id)
    await set_state(key, owner=str(message.from_user.id))
    state = await get_state(key)
    await message.reply(
        MODE, reply_markup=build_modes(state["active"], state.get("lang_on", "0"))
    )


async def show_formats(message):
    if message.chat.type != "private":
        member = await message.bot.get_chat_member(
            message.chat.id, message.from_user.id
        )
        if member.status not in ("administrator", "creator"):
            return await reply(message)
    key = state_key(message, message.from_user.id)
    await set_state(key, owner=str(message.from_user.id))
    state = await get_state(key)
    menu = message.text
    text = SUBMODE.format(menu)
    await message.reply(text, reply_markup=build_keyboard(state, menu))


async def handle_callback(call):
    shown, _, pressed = call.data.rpartition(":")
    if pressed not in CALLS:
        return await call.answer()
    key = state_key(call.message, call.from_user.id)
    old = await get_state(key)
    if call.message.chat.type != "private" and old.get("owner") != str(call.from_user.id):
        return await call.answer(NOT_OWNER, show_alert=True)
    try:
        state = dict(old)
        menu = shown
        if pressed == BACK:
            menu = ""
        elif pressed in (DOC, VIDEO):
            state["video"] = "0" if state["video"] == "1" else "1"
        elif pressed in FMTS:
            state[f"fmt:{menu}"] = ",".join(
                toggle_format(get_formats(state, menu), pressed)
            )
        elif pressed == LANG:
            menu = LANG
        elif pressed == DIM:
            menu = DIM
        elif pressed in (P16_9, P9_16):
            state["ratio"] = "" if state["ratio"] == pressed else pressed
            menu = DIM
        elif pressed in (UP, DOWN) and menu == DIM:
            state[f"fmt:{ANIM}"] = ",".join(
                toggle_format(get_formats(state, ANIM), pressed)
            )
            menu = DIM
        elif pressed == MUTE:
            state[f"fmt:{VNOTE}"] = ",".join(
                toggle_format(get_formats(state, VNOTE), pressed)
            )
            menu = VNOTE
        elif pressed in (LANG_ON, LANG_OFF):
            state["lang_on"] = "0" if state["lang_on"] == "1" else "1"
        elif pressed == ENG:
            state["lang"] = "en"
            state["lang_on"] = "1"
        elif pressed == RUS:
            state["lang"] = "ru"
            state["lang_on"] = "1"
        elif pressed in SUBMENU:
            menu = pressed
        else:
            target = menu if pressed in (ENABLE, DISABLE) else pressed
            active, previous = switch_mode(state["active"], state["previous"], target)
            state.update(active=active, previous=previous or "")
        if state != old or menu != shown:
            await set_state(key, **state)
            text = SUBMODE.format(menu) if menu else MODE
            await call.message.edit_text(text, reply_markup=build_keyboard(state, menu))
    finally:
        await call.answer()


async def reply(message):
    chat = message.chat
    if chat.type != "private":
        if message.text.strip() == BOT_WORD:
            key = reply_key(message, message.from_user.id)
            idx = await get_reply_index(key)
            await message.reply(REPLIES[idx % len(REPLIES)])
            await set_reply_index(key, (idx + 1) % len(REPLIES))
            return
        if is_blocked(message.text):
            return
        key = state_key(message, message.from_user.id)
        state = await get_state(key)
        if state.get("lang_on") == "1":
            async with Translator() as translator:
                result = await translator.translate(
                    message.text, dest=state.get("lang", "en")
                )
            await message.reply(adjust_case(result.text))
        return
    if is_blocked(message.text):
        rkey = reply_key(message, message.from_user.id)
        idx = await get_reply_index(rkey)
        await message.reply(REPLIES[idx % len(REPLIES)])
        await set_reply_index(rkey, (idx + 1) % len(REPLIES))
        return
    key = state_key(message, message.from_user.id)
    state = await get_state(key)
    if state.get("lang_on") == "1":
        async with Translator() as translator:
            result = await translator.translate(
                message.text, dest=state.get("lang", "en")
            )
        await message.reply(adjust_case(result.text))
        return
    rkey = reply_key(message, message.from_user.id)
    idx = await get_reply_index(rkey)
    await message.reply(REPLIES[idx % len(REPLIES)])
    await set_reply_index(rkey, (idx + 1) % len(REPLIES))


rOuter.message.register(show_modes, F.text == EDIT)
rOuter.message.register(
    handle_download,
    F.text.regexp(r"^https?://\S+$") & ~F.text.regexp(BLOCKED_URL),
)
rOuter.message.register(show_formats, F.text.in_({VNOTE, ANIM, LANG}))
rOuter.message.register(reply, F.text)
rOuter.callback_query.register(handle_callback)
