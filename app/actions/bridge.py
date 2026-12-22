import logging
import aiohttp
from aiogram import types
from app.config import settings
from app.utils import format_for_discord

async def send_to_discord(message: types.Message):
    """Формирует и отправляет сообщение из Telegram в Discord"""

    if settings.discord_webhook_url is None:
        logging.warning(
            "DISCORD_WEBHOOK_URL не задан — отправка в Discord пропущена. "
            "Укажите URL вебхука в .env или переменных окружения "
            "(в Discord: Настройки канала -> Интеграции -> Вебхуки)."
        )
        return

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
        file = await message.bot.get_file(file_id)
        # Discord скачивает файлы по прямым ссылкам Telegram API
        file_url = f"https://api.telegram.org/file/bot{message.bot.token}/{file.file_path}"
        discord_payload["attachments"] = [{"url": file_url}]

    # Отправляем в Discord
    async with aiohttp.ClientSession() as session:
        try:
            async with session.post(settings.discord_webhook_url, json=discord_payload) as response:
                if response.status in [200, 204]:
                    logging.info("✅ Успешно отправлено в Discord!")
                else:
                    logging.error(f"❌ Ошибка Discord: {response.status} - {await response.text()}")
        except Exception as e:
            logging.error(f"❌ Ошибка сети: {e}")