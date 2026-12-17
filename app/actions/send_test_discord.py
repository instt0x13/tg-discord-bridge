import html
import aiohttp
from aiogram import Bot
from app.settings import DISCORD_WEBHOOK_URL

async def send_test_discord(bot: Bot) -> str:
    """Отправляет тестовое сообщение через Discord Webhook. Возвращает (текст_ответа, parse_mode)"""
    me = await bot.get_me()
    bot_name = me.first_name or me.username

    payload = {
        "content": f"🔔 **Тест из админки: {bot_name}**\nЕсли вы это видите, Webhook работает корректно.",
        "username": f"{bot_name} (Admin)"
    }
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(DISCORD_WEBHOOK_URL, json=payload) as response:
                if response.status in [200, 204]:
                    return "✅ Тестовое сообщение успешно отправлено в Discord!"
                body = html.escape(await response.text())
                return f"❌ Ошибка Discord (HTTP {response.status}):\n<code>{body}</code>"
    except Exception as e:
        return f"❌ Ошибка сети при отправке в Discord:\n<code>{html.escape(str(e))}</code>"