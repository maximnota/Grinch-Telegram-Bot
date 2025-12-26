import asyncio
import logging
import os
import sys
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from aiogram.types import WebAppInfo, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

dp = Dispatcher()

WEB_APP_URL = os.getenv("WEB_APP_URL", "https://example.com") 

@dp.message(CommandStart())
async def command_start_handler(message: types.Message):
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(
        text="Open App",
        web_app=WebAppInfo(url=WEB_APP_URL)
    ))
    
    await message.answer(
        f"Hello, {message.from_user.full_name}! Click the button below to open the Mini App.",
        reply_markup=builder.as_markup()
    )

async def main():
    if not BOT_TOKEN:
        print("Error: BOT_TOKEN is not set in .env file")
        return

    bot = Bot(token=BOT_TOKEN)
    
    await dp.start_polling(bot)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, stream=sys.stdout)
    asyncio.run(main())
