import logging
from aiogram import Router, F, types
from app.config import settings
from app.actions.bridge import send_to_discord

router = Router()

@router.channel_post(F.chat.id == settings.tg_channel_id)
async def handle_channel_post(message: types.Message):
    """Обрабатывает новые посты конкретно из нашего канала"""

    if settings.tg_channel_id is None:
            logging.warning(
                "TG_CHANNEL_ID не задан — обработчик постов из Telegram-канала не настроен. "
                "Укажите ID канала в .env или переменных окружения (например, -1001234567890)."
            )
            return

    # Игнорируем автофорвард сообщений из других каналов
    if message.is_automatic_forward:
        logging.info("⏭️ Пропущено сообщение с автофорвардом")
        return
    
    logging.info(f"📩 Пойман новый пост! ID чата: {message.chat.id}, пересылаем...")
    await send_to_discord(message)