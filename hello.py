from asyncio import run
from contextlib import suppress
from os import environ
from shutil import rmtree

from aiogram import Bot, Dispatcher
from aiogram.exceptions import TelegramAPIError
from aiogram.fsm.storage.redis import RedisStorage

from cAsh import db
from Nookie import rOuter
from Reply import BOT_UP
from TrANs import DOWNLOAD

boT_TokeN = environ["boT_TokeN"]
boT_NoTice = [
    int(i)
    for i in environ.get("boT_NoTice", "").split("/")
    if i.lstrip("-").isdecimal()
]


async def main():
    with suppress(OSError):
        rmtree(DOWNLOAD, ignore_errors=True)
    bot = Bot(boT_TokeN)
    for chat_id in boT_NoTice:
        with suppress(TelegramAPIError):
            await bot.send_message(chat_id, BOT_UP)
    dp = Dispatcher(storage=RedisStorage(redis=db))
    dp.include_router(rOuter)
    try:
        await dp.start_polling(bot)
    finally:
        with suppress(Exception):
            await bot.session.close()
        await db.aclose()


if __name__ == "__main__":
    run(main())
