from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

import Reply
import cAsh

COLORS = ("danger", "success", "primary")

BUTTONS = (
    (Reply.ANIMATION, "animation"),
    (Reply.VIDEONOTE, "videonote"),
    (Reply.VOICE, "voice"),
    (Reply.DEFAULT, "default"),
)


def _back(user_id: int, parent: str) -> InlineKeyboardButton:
    return InlineKeyboardButton(
        text=Reply.BACK,
        callback_data=f"menu:back:{parent}:{user_id}",
        style="success",
    )


def _transform(
    chat_id: int,
    user_id: int,
    mode: str,
    thread_id: int | None = None,
    with_anchor: bool = False,
) -> list[list[InlineKeyboardButton]]:
    rotation = cAsh.get_rotation(chat_id, mode, thread_id)
    mirror = cAsh.get_mirror(chat_id, mode, thread_id)
    triple = cAsh.get_triple(chat_id, mode, thread_id)
    rows = [
        [
            InlineKeyboardButton(
                text=Reply.ROTATE_RIGHT,
                callback_data=f"{mode}_rotate:right:{user_id}",
                style="primary" if rotation == "right" else "danger",
            ),
            InlineKeyboardButton(
                text=Reply.ROTATE_LEFT,
                callback_data=f"{mode}_rotate:left:{user_id}",
                style="primary" if rotation == "left" else "danger",
            ),
            InlineKeyboardButton(
                text=Reply.TRIPLE,
                callback_data=f"{mode}_triple:{user_id}",
                style="primary" if triple else "danger",
            ),
        ],
        [
            InlineKeyboardButton(
                text=Reply.MIRROR,
                callback_data=f"{mode}_mirror:{user_id}",
                style="primary" if mirror else "danger",
            )
        ],
    ]
    if with_anchor:
        anchor = cAsh.get_anchor(chat_id, mode, thread_id)
        axis = cAsh.get_axis(chat_id, mode, thread_id)
        rows.append(
            [
                InlineKeyboardButton(
                    text=Reply.ANCHOR_TOP,
                    callback_data=f"{mode}_anchor:top:{user_id}",
                    style="primary" if anchor == "top" else "danger",
                ),
                InlineKeyboardButton(
                    text=Reply.ANCHOR_BOTTOM,
                    callback_data=f"{mode}_anchor:bottom:{user_id}",
                    style="primary" if anchor == "bottom" else "danger",
                ),
                InlineKeyboardButton(
                    text=Reply.AXIS,
                    callback_data=f"{mode}_axis:{user_id}",
                    style="primary" if axis == "horizontal" else "danger",
                ),
            ]
        )
    return rows


def main_menu(
    chat_id: int,
    user_id: int,
    active: str,
    thread_id: int | None = None,
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for label, key in BUTTONS:
        builder.button(
            text=label,
            callback_data=f"menu:{key}:main:{user_id}",
            style="primary" if key == active else "danger",
        )
    builder.button(
        text=Reply.LANGUAGE,
        callback_data=f"menu:language:main:{user_id}",
        style="success"
        if cAsh.get_lang_active(chat_id, thread_id)
        else "danger",
    )
    builder.adjust(3, 2)
    return builder.as_markup()


def animation_menu(
    chat_id: int, user_id: int, thread_id: int | None = None
) -> InlineKeyboardMarkup:
    active = cAsh.get_mode(chat_id, thread_id) == "animation"
    rows = [
        [
            InlineKeyboardButton(
                text=Reply.DEACTIVATE if active else Reply.ACTIVATE,
                callback_data=f"animation_toggle:{user_id}",
                style="primary" if active else "danger",
            )
        ],
    ]
    rows += _transform(chat_id, user_id, "animation", thread_id)
    rows.append([_back(user_id, "main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def videonote_menu(
    chat_id: int, user_id: int, thread_id: int | None = None
) -> InlineKeyboardMarkup:
    active = cAsh.get_mode(chat_id, thread_id) == "videonote"
    rows = [
        [
            InlineKeyboardButton(
                text=Reply.DEACTIVATE if active else Reply.ACTIVATE,
                callback_data=f"videonote_toggle:{user_id}",
                style="primary" if active else "danger",
            )
        ],
    ]
    rows += _transform(
        chat_id, user_id, "videonote", thread_id, with_anchor=True
    )
    rows.append([_back(user_id, "main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def default_menu(
    chat_id: int, user_id: int, thread_id: int | None = None
) -> InlineKeyboardMarkup:
    active = cAsh.get_mode(chat_id, thread_id) == "default"
    delivery = cAsh.get_delivery(chat_id, thread_id)
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=Reply.DEACTIVATE if active else Reply.ACTIVATE,
                    callback_data=f"default_toggle:{user_id}",
                    style="primary" if active else "danger",
                )
            ],
            [
                InlineKeyboardButton(
                    text=Reply.VIDEO
                    if delivery == "video"
                    else Reply.DOCUMENT,
                    callback_data=f"default_delivery:{user_id}",
                    style="primary",
                )
            ],
            [_back(user_id, "main")],
        ]
    )


def language_menu(
    chat_id: int, user_id: int, thread_id: int | None = None
) -> InlineKeyboardMarkup:
    active = cAsh.get_lang_active(chat_id, thread_id)
    lang = cAsh.get_language(chat_id, thread_id)
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=Reply.LANG_EN,
                    callback_data=f"language_set:eNG:{user_id}",
                    style="primary" if lang == "eNG" else "danger",
                ),
                InlineKeyboardButton(
                    text=Reply.LANG_RU,
                    callback_data=f"language_set:rUS:{user_id}",
                    style="primary" if lang == "rUS" else "danger",
                ),
                InlineKeyboardButton(
                    text=Reply.LANG_FR,
                    callback_data=f"language_set:FrA:{user_id}",
                    style="primary" if lang == "FrA" else "danger",
                ),
            ],
            [
                InlineKeyboardButton(
                    text=Reply.DEACTIVATE if active else Reply.ACTIVATE,
                    callback_data=f"language_toggle:{user_id}",
                    style="primary" if active else "danger",
                )
            ],
            [_back(user_id, "main")],
        ]
    )


def developer_button(
    name: str, dev_id: int, color: str
) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=name,
                    url=f"tg://user?id={dev_id}",
                    style=color,
                )
            ]
        ]
    )
