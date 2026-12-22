import html
import logging
import aiohttp
from aiogram import Bot
from app.config import settings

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
        chat_member = await bot.get_chat_member(chat_id=settings.tg_channel_id, user_id=me.id)
        chat_info = await bot.get_chat(settings.tg_channel_id)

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

async def build_full_report(bot: Bot) -> str:
    """Собирает полный диагностический отчет о состоянии системы"""
    try:
        me = await bot.get_me()
        chat_info = await bot.get_chat(settings.tg_channel_id)
        chat_member = await bot.get_chat_member(chat_id=settings.tg_channel_id, user_id=me.id)

        status_ok = chat_member.status in ["administrator", "creator"]
        bot_display_name = f"{me.first_name or me.username} Admin"

        return (
            "📊 <b>ПОЛНЫЙ ОТЧЕТ О СОСТОЯНИИ СИСТЕМЫ</b>\n\n"
            f"🤖 <b>Бот:</b> {html.escape(bot_display_name)}\n\n"
            "1️⃣ <b>Переменные окружения (.env):</b>\n"
            f"   • TG_BOT_TOKEN: {'✅ Заполнен' if bool(settings.tg_bot_token) else '❌ Пуст'}\n"
            f"   • TG_CHANNEL_ID: {'✅ Заполнен' if bool(settings.tg_channel_id) else '❌ Пуст'} (<code>{html.escape(str(settings.tg_channel_id))}</code>)\n"
            f"   • DISCORD_WEBHOOK_URL: {'✅ Заполнен' if bool(settings.discord_webhook_url) else '❌ Пуст'}\n\n"
            "2️⃣ <b>Информация о боте:</b>\n"
            f"   • Имя: {html.escape(me.first_name or 'N/A')}\n"
            f"   • Username: @{html.escape(me.username or 'N/A')}\n"
            f"   • ID: <code>{me.id}</code>\n\n"
            "3️⃣ <b>Информация о чате:</b>\n"
            f"   • Название: {html.escape(chat_info.title or 'N/A')}\n"
            f"   • ID: <code>{chat_info.id}</code>\n"
            f"   • Тип: {html.escape(chat_info.type)}\n\n"
            "4️⃣ <b>Права доступа:</b>\n"
            f"   • Статус: <code>{html.escape(chat_member.status)}</code>\n"
            f"   • {'✅ <b>БОТ ЯВЛЯЕТСЯ АДМИНИСТРАТОРОМ (ГОТОВ К РАБОТЕ)</b>' if status_ok else '❌ <b>БОТ НЕ ЯВЛЯЕТСЯ АДМИНИСТРАТОРОМ!</b>'}\n"
        )
    except Exception as e:
        return f"❌ Ошибка при сборе отчета:\n<code>{html.escape(str(e))}</code>"

async def send_test_discord(bot: Bot) -> str:
    """Отправляет тестовое сообщение через Discord Webhook. Возвращает (текст_ответа, parse_mode)"""

    if settings.discord_webhook_url is None:
        logging.warning(
            "DISCORD_WEBHOOK_URL не задан — отправка тестового сообщения в Discord пропущена. "
            "Укажите URL вебхука в .env или переменных окружения "
        )
        return

    me = await bot.get_me()
    bot_name = me.first_name or me.username

    payload = {
        "content": f"🔔 **Тест из админки: {bot_name}**\nЕсли вы это видите, Webhook работает корректно.",
        "username": f"{bot_name} (Admin)"
    }
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(settings.discord_webhook_url, json=payload) as response:
                if response.status in [200, 204]:
                    return "✅ Тестовое сообщение успешно отправлено в Discord!"
                body = html.escape(await response.text())
                return f"❌ Ошибка Discord (HTTP {response.status}):\n<code>{body}</code>"
    except Exception as e:
        return f"❌ Ошибка сети при отправке в Discord:\n<code>{html.escape(str(e))}</code>"

async def send_test_telegram(bot: Bot) -> str:
    """Отправляет тестовое сообщение в Telegram-канал"""

    if settings.tg_channel_id is None:
        logging.warning(
            "TG_CHANNEL_ID не задан — отправка тестового сообщения в чат пропущена. "
            "Укажите id чата в .env или переменных окружения "
        )
        return

    try:
        await bot.send_message(
            chat_id=settings.tg_channel_id,
            text="🔔 <b>Это тестовое сообщение из админки!</b>\nЕсли вы это видите, бот успешно пишет в канал.",
            parse_mode="HTML"
        )
        return "✅ Тестовое сообщение успешно отправлено в Telegram канал!"
    except Exception as e:
        return f"❌ Ошибка отправки в Telegram:\n<code>{html.escape(str(e))}</code>"