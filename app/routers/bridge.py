import logging
from aiogram import Router, F, types
from app.actions import send_to_discord
from app.settings import TELEGRAM_CHANNEL_ID

bridge = Router()

@bridge.channel_post(F.chat.id == TELEGRAM_CHANNEL_ID)
async def handle_channel_post(message: types.Message):
    """Обрабатывает новые посты конкретно из нашего канала"""
    # Игнорируем автофорвард сообщений из других каналов
    if message.is_automatic_forward:
        logging.info("⏭️ Пропущено сообщение с автофорвардом")
        return
    
    logging.info(f"📩 Пойман новый пост! ID чата: {message.chat.id}, пересылаем...")
    await send_to_discord(message)