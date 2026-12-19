import os
import asyncio
from maxapi import Bot, Dispatcher
from maxapi.types import BotStarted, MessageCreated

TOKEN = os.getenv("BOT_TOKEN")
bot = Bot(token=TOKEN)
dp = Dispatcher()

@dp.bot_started()
async def on_start(event: BotStarted):
    await bot.send_message(chat_id=event.chat_id, text="Бот работает. Список документов пришлю следующим сообщением.")

@dp.message_created()
async def on_msg(event: MessageCreated):
    await event.message.answer("Принято.")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
