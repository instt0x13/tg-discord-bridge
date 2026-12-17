import html
from aiogram import Bot
from app.settings import TELEGRAM_CHANNEL_ID

async def send_test_telegram(bot: Bot) -> str:
    """Отправляет тестовое сообщение в Telegram-канал"""
    try:
        await bot.send_message(
            chat_id=TELEGRAM_CHANNEL_ID,
            text="🔔 <b>Это тестовое сообщение из админки!</b>\nЕсли вы это видите, бот успешно пишет в канал.",
            parse_mode="HTML"
        )
        return "✅ Тестовое сообщение успешно отправлено в Telegram канал!"
    except Exception as e:
        return f"❌ Ошибка отправки в Telegram:\n<code>{html.escape(str(e))}</code>"