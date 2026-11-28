import asyncio
import logging
import os
from aiogram import Bot, Dispatcher, types
import aiohttp
from dotenv import load_dotenv

# Загружаем переменные из .env
load_dotenv()

# ================= НАСТРОЙКИ =================
TELEGRAM_BOT_TOKEN = os.getenv("TG_BOT_TOKEN")
TELEGRAM_CHANNEL_ID = int(os.getenv("TG_CHANNEL_ID"))
DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")

if not all([TELEGRAM_BOT_TOKEN, TELEGRAM_CHANNEL_ID, DISCORD_WEBHOOK_URL]):
    raise ValueError("❌ Проверь файл .env — не все переменные заполнены!")
# =============================================

bot = Bot(token=TELEGRAM_BOT_TOKEN)
dp = Dispatcher()


async def send_to_discord(message: types.Message):
    """Формирует и отправляет сообщение из Telegram в Discord"""
    # Берем текст с сохранением HTML-разметки
    text = message.html_text if message.html_text else (message.text or "")
    
    discord_payload = {
        "content": text,
        "username": "Telegram Bridge",
    }

    # Проверяем наличие медиа
    media = message.photo or message.animation or message.video
    if media:
        # Берем файл наилучшего качества
        file_id = media[-1].file_id if isinstance(media, list) else media.file_id
        file = await bot.get_file(file_id)
        # Discord скачивает файлы по прямым ссылкам Telegram API
        file_url = f"https://api.telegram.org/file/bot{TELEGRAM_BOT_TOKEN}/{file.file_path}"
        discord_payload["attachments"] = [{"url": file_url}]

    # Отправляем в Discord
    async with aiohttp.ClientSession() as session:
        try:
            async with session.post(DISCORD_WEBHOOK_URL, json=discord_payload) as response:
                if response.status in [200, 204]:
                    logging.info("✅ Успешно отправлено в Discord!")
                else:
                    logging.error(f"❌ Ошибка Discord: {response.status} - {await response.text()}")
        except Exception as e:
            logging.error(f"❌ Ошибка сети: {e}")


@dp.message()
async def handle_channel_post(message: types.Message):
    """Обрабатывает новые сообщения из канала"""
    # Реагируем только на наш канал
    if message.chat.id == TELEGRAM_CHANNEL_ID:
        # Игнорируем служебные сообщения
        if message.is_automatic_forward or message.service:
            return
        
        logging.info(f"📩 Новый пост в канале, пересылаем...")
        await send_to_discord(message)


async def main():
    logging.basicConfig(
        level=logging.INFO, 
        format="%(asctime)s - %(levelname)s - %(message)s"
    )
    print("🤖 Бот запущен и слушает канал...")
    print(f"📡 Отслеживаемый канал ID: {TELEGRAM_CHANNEL_ID}")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())