import asyncio
import os

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramAPIError

import MesSA
import Nookie
import Reply
import UTiLs
import cAsh
import chANeL
import yTdLp

boT_TokeN = os.getenv("boT_TokeN")


async def send_notice(bot: Bot) -> None:
    for chat_id in await UTiLs.get_ids():
        try:
            await bot.send_message(chat_id=chat_id, text=Reply.boT_NoTice_TEXT)
        except TelegramAPIError:
            continue


async def main() -> None:
    await cAsh.setup()

    bot = Bot(
        token=boT_TokeN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()
    dp.include_router(MesSA.router)
    dp.include_router(chANeL.router)
    dp.include_router(yTdLp.router)
    dp.include_router(Nookie.router)

    try:
        await send_notice(bot)
        await dp.start_polling(bot)
    finally:
        await bot.session.close()
        await cAsh.close()


if __name__ == "__main__":
    asyncio.run(main())
