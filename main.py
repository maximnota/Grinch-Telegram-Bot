import asyncio
import logging
import os
import sys
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from aiogram.types import WebAppInfo, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.filters import Command, CommandObject
import database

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
        f"Hello, {message.from_user.full_name}! Click the button below to open the Mini App.\\n\\n"
        "Available commands:\\n"
        "/wishlist - View your wishlist\\n"
        "/add <item> - Add item to wishlist\\n"
        "/remove <id> - Remove item from wishlist\\n"
        "/create_group <name> - Create a gift group\\n"
        "/join_group <code> - Join a gift group\\n"
        "/leave_group <code> - Leave a gift group\\n"
        "/my_groups - List your groups\\n"
        "/group <code> - View group members",
        reply_markup=builder.as_markup()
    )
    await database.add_user(message.from_user.id, message.from_user.username, message.from_user.full_name)

@dp.message(Command("add"))
async def add_wishlist_handler(message: types.Message, command: CommandObject):
    if command.args is None:
        await message.answer("Please provide an item name. Usage: /add <item>")
        return
    
    await database.add_wishlist_item(message.from_user.id, command.args)
    await message.answer(f"Added '{command.args}' to your wishlist!")

@dp.message(Command("wishlist"))
async def view_wishlist_handler(message: types.Message):
    items = await database.get_wishlist(message.from_user.id)
    if not items:
        await message.answer("Your wishlist is empty.")
        return
    
    text = "Your Wishlist:\\n"
    for item_id, item_name in items:
        text += f"{item_id}. {item_name}\\n"
    
    await message.answer(text)

@dp.message(Command("remove"))
async def remove_wishlist_handler(message: types.Message, command: CommandObject):
    if command.args is None:
        await message.answer("Please provide an item ID. Usage: /remove <id>")
        return
    
    try:
        item_id = int(command.args)
        await database.remove_wishlist_item(item_id, message.from_user.id)
        await message.answer(f"Removed item {item_id} from your wishlist.")
    except ValueError:
        await message.answer("Invalid ID. Please provide a number.")

@dp.message(Command("create_group"))
async def create_group_handler(message: types.Message, command: CommandObject):
    if command.args is None:
        await message.answer("Please provide a group name. Usage: /create_group <name>")
        return
    
    code = await database.create_group(message.from_user.id, command.args)
    await message.answer(f"Group '{command.args}' created! Code: `{code}`\\nShare this code with others to let them join.")

@dp.message(Command("join_group"))
async def join_group_handler(message: types.Message, command: CommandObject):
    if command.args is None:
        await message.answer("Please provide a group code. Usage: /join_group <code>")
        return
    
    result = await database.join_group(message.from_user.id, command.args.strip())
    if result and result[0]:
        await message.answer(f"Joined group '{result[1]}'! View members with /group {command.args.strip()}")
    elif result:
        await message.answer(f"You are already in group '{result[1]}'.")
    else:
        await message.answer("Group not found. Please check the code.")

@dp.message(Command("leave_group"))
async def leave_group_handler(message: types.Message, command: CommandObject):
    if command.args is None:
        await message.answer("Please provide a group code. Usage: /leave_group <code>")
        return
    
    success = await database.leave_group(message.from_user.id, command.args.strip())
    if success:
        await message.answer(f"Left group with code {command.args.strip()}.")
    else:
        await message.answer("Group not found or you are not a member.")

@dp.message(Command("my_groups"))
async def my_groups_handler(message: types.Message):
    groups = await database.get_user_groups(message.from_user.id)
    if not groups:
        await message.answer("You are not in any groups.")
        return
    
    text = "Your Groups:\\n"
    for code, name in groups:
        text += f"{name} (Code: `{code}`)\\n"
    await message.answer(text)

@dp.message(Command("group"))
async def group_details_handler(message: types.Message, command: CommandObject):
    if command.args is None:
        await message.answer("Please provide a group code. Usage: /group <code>")
        return
    
    members = await database.get_group_members(command.args.strip())
    if not members:
        await message.answer("No members found or invalid group code.")
        return
    
    text = f"Members of group {command.args.strip()}:\\n"
    for full_name, username in members:
        u_name = f" (@{username})" if username else ""
        text += f"- {full_name}{u_name}\\n"
    await message.answer(text)

async def main():
    if not BOT_TOKEN:
        print("Error: BOT_TOKEN is not set in .env file")
        return

    bot = Bot(token=BOT_TOKEN)
    await database.init_db()
    
    await dp.start_polling(bot)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, stream=sys.stdout)
    asyncio.run(main())
