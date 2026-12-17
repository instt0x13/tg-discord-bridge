import html
from aiogram import Bot
from app.settings import TELEGRAM_CHANNEL_ID

STATUS_MAP = {
    "creator": "👑 Создатель",
    "administrator": "🛡 Администратор",
    "member": "👤 Участник (НЕ админ! Бот не сможет читать посты!)",
    "restricted": "🚫 Ограничен",
    "left": "❌ Не состоит в чате",
    "kicked": "❌ Забанен"
}


async def check_channel_access(bot: Bot) -> str:
    """Проверяет права бота в целевом Telegram-канале"""
    try:
        me = await bot.get_me()
        chat_member = await bot.get_chat_member(chat_id=TELEGRAM_CHANNEL_ID, user_id=me.id)
        chat_info = await bot.get_chat(TELEGRAM_CHANNEL_ID)

        status_text = STATUS_MAP.get(chat_member.status, chat_member.status)
        chat_title = html.escape(chat_info.title or "Без названия")

        text = (
            f"✅ <b>Бот:</b> @{html.escape(me.username)} (ID: <code>{me.id}</code>)\n"
            f"✅ <b>Чат:</b> {chat_title} (ID: <code>{chat_info.id}</code>)\n"
            f"🔑 <b>Статус бота в чате:</b> {status_text}\n\n"
        )
        if chat_member.status in ["administrator", "creator"]:
            text += "✅ <b>Отлично!</b> Бот является администратором."
        else:
            text += "⚠️ <b>ВНИМАНИЕ:</b> Бот НЕ является администратором! Добавь его в админы канала."

        return text
    except Exception as e:
        return f"❌ Ошибка проверки доступа:\n<code>{html.escape(str(e))}</code>"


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