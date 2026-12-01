from aiogram.utils.keyboard import InlineKeyboardBuilder

import Reply

BUTTON_COLOR_BLUE = "primary"
BUTTON_COLOR_RED = "danger"
BUTTON_COLOR_GREEN = "success"

BUTTON_COLORS = (BUTTON_COLOR_BLUE, BUTTON_COLOR_RED, BUTTON_COLOR_GREEN)


def settings_keyboard(current_mode: str, owner_id: int | None):
    builder = InlineKeyboardBuilder()
    default_color = (
        BUTTON_COLOR_BLUE if current_mode == "default" else BUTTON_COLOR_RED
    )
    voice_color = (
        BUTTON_COLOR_BLUE if current_mode == "voice" else BUTTON_COLOR_RED
    )
    video_note_color = (
        BUTTON_COLOR_BLUE if current_mode == "video_note" else BUTTON_COLOR_RED
    )
    builder.button(
        text=Reply.DEFAULT,
        callback_data=f"mode:default:{owner_id}",
        style=default_color,
    )
    builder.button(
        text=Reply.VOICE,
        callback_data=f"mode:voice:{owner_id}",
        style=voice_color,
    )
    builder.button(
        text=Reply.VIDEO_NOTE,
        callback_data=f"mode:video_note:{owner_id}",
        style=video_note_color,
    )
    return builder.as_markup()
