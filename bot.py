import asyncio
import logging
import os
import re
from aiogram import Bot, Dispatcher, types, F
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


def format_for_discord(text: str) -> str:
    """Адаптирует Markdown из Telegram (MarkdownV2) под формат Discord"""
    if not text:
        return text
    
    # 1. Сначала конвертируем структурные элементы, пока экранирование ещё на месте.
    
    # Жирный текст: *текст* -> **текст**
    # (?<!\\) гарантирует, что мы не трогаем экранированные звёздочки (\*)
    # (?:\\.|[^*])+ означает: "любой экранированный символ ИЛИ любой символ, кроме *"
    # Это позволяет корректно обрабатывать текст, внутри которого есть экранированные звёздочки
    text = re.sub(r'(?<!\\)\*((?:\\.|[^*])+)(?<!\\)\*', r'**\1**', text)
    
    # Зачёркнутый текст: ~текст~ -> ~~текст~~
    # Telegram использует одну тильду, а Discord требует две
    text = re.sub(r'(?<!\\)~((?:\\.|[^~])+)(?<!\\)~', r'~~\1~~', text)
    
    # 2. Убираем экранирование символов, которые Telegram требует экранировать, 
    # но Discord НЕ требует (и может отобразить слэш буквально, что выглядит грязно).
    # Мы НАМЕРЕННО не убираем слэш перед ~, *, _, `, так как Discord их понимает, 
    # и это предотвращает случайное срабатывание форматирования там, где не нужно.
    text = re.sub(r'\\([#+\-=|{}.!>])', r'\1', text)
    
    # 3. Убираем Markdown-обёртку вокруг ссылок на Discord для красивого превью (Embed).
    # Discord лучше распознаёт "голые" ссылки и разворачивает их в карточки, 
    # чем обёрнутые в [текст](ссылка).
    text = re.sub(r'\[(.*?)\]\((https://discord\.com/channels/[^)]+)\)', r'\2', text)
    text = re.sub(r'\[(.*?)\]\((https://discord\.gg/[^)]+)\)', r'\2', text)
    
    return text


async def send_to_discord(message: types.Message):
    """Формирует и отправляет сообщение из Telegram в Discord"""
    raw_text = message.md_text if message.md_text else (message.text or "")
    clean_text = format_for_discord(raw_text)
    
    discord_payload = {
        "content": clean_text,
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


@dp.channel_post(F.chat.id == TELEGRAM_CHANNEL_ID)
async def handle_channel_post(message: types.Message):
    """Обрабатывает новые посты конкретно из нашего канала"""
    # Игнорируем автофорвард сообщений из других каналов
    if message.is_automatic_forward:
        logging.info("⏭️ Пропущено сообщение с автофорвардом")
        return
    
    logging.info(f"📩 Пойман новый пост! ID чата: {message.chat.id}, пересылаем...")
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
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, asyncio.CancelledError):
        # Ловим прерывание от Ctrl+C и внутреннюю отмену задач asyncio
        print("\n👋 Бот корректно остановлен. До встречи!")
    except Exception as e:
        # На случай других непредвиденных ошибок при запуске
        print(f"\n❌ Произошла неожиданная ошибка: {e}")