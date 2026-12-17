import html
from aiogram import Bot
from app.settings import TELEGRAM_CHANNEL_ID, DISCORD_WEBHOOK_URL, TELEGRAM_BOT_TOKEN

async def build_full_report(bot: Bot) -> str:
    """Собирает полный диагностический отчет о состоянии системы"""
    try:
        me = await bot.get_me()
        chat_info = await bot.get_chat(TELEGRAM_CHANNEL_ID)
        chat_member = await bot.get_chat_member(chat_id=TELEGRAM_CHANNEL_ID, user_id=me.id)

        status_ok = chat_member.status in ["administrator", "creator"]
        bot_display_name = f"{me.first_name or me.username} Admin"

        return (
            "📊 <b>ПОЛНЫЙ ОТЧЕТ О СОСТОЯНИИ СИСТЕМЫ</b>\n\n"
            f"🤖 <b>Бот:</b> {html.escape(bot_display_name)}\n\n"
            "1️⃣ <b>Переменные окружения (.env):</b>\n"
            f"   • TG_BOT_TOKEN: {'✅ Заполнен' if bool(TELEGRAM_BOT_TOKEN) else '❌ Пуст'}\n"
            f"   • TG_CHANNEL_ID: {'✅ Заполнен' if bool(TELEGRAM_CHANNEL_ID) else '❌ Пуст'} (<code>{html.escape(str(TELEGRAM_CHANNEL_ID))}</code>)\n"
            f"   • DISCORD_WEBHOOK_URL: {'✅ Заполнен' if bool(DISCORD_WEBHOOK_URL) else '❌ Пуст'}\n\n"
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