import html
import aiohttp
from aiogram import Bot, types
from aiogram.exceptions import TelegramAPIError
from app.config import settings
from app.utils import normalize_telegram_chat_id

class ChatResolutionError(Exception):
    """Базовое исключение слоя получения ID чата."""


class InvalidChatFormatError(ChatResolutionError):
    """Неподдерживаемый или битый формат ввода (пусто, invite-ссылка, мусор)."""


class ChatLookupFailedError(ChatResolutionError):
    """Telegram API не смог резолвить чат (нет доступа, не найден и т.п.)."""

    def __init__(self, target: str, cause: Exception | None = None):
        super().__init__(f"Failed to resolve chat: {target}")
        self.target = target
        self.__cause__ = cause

async def get_chat_id(message: types.Message) -> int:
    """
    Возвращает числовой ID чата из пересланного сообщения или текста.
    При невозможности определить ID выбрасывает ChatResolutionError.
    """
    # Вариант 1: Пользователь переслал сообщение
    if message.forward_from_chat:
        return message.forward_from_chat.id

    # Вариант 2: Пользователь прислал текст
    if message.text:
        normalized = normalize_telegram_chat_id(message.text)

        if normalized is None:
            raise InvalidChatFormatError(message.text.strip())

        if isinstance(normalized, int):
            return normalized

        # normalized — нормализованный '@username', резолвим через API
        try:
            chat = await message.bot.get_chat(normalized)
        except TelegramAPIError as exc:
            raise ChatLookupFailedError(normalized, cause=exc) from exc

        return chat.id

    raise InvalidChatFormatError("empty_or_unsupported_message")


async def build_diagnostics_text(bot: Bot) -> str:
    """Единый текстовый отчет: базовые настройки + опциональные проверки при наличии данных."""
    token_ok = bool(settings.tg_bot_token)
    channel_id = settings.tg_channel_id
    webhook_ok = bool(settings.discord_webhook_url)
    admin_id = settings.admin_user_id

    lines = [
        "⚙️ <b>Настройки системы:</b>",
        f"• Токен: {'✅' if token_ok else '❌ Пуст'}",
        f"• Канал/чат: {f'✅ <code>{html.escape(str(channel_id))}</code>' if channel_id else '❌ Не задан'}",
        f"• Discord webhook: {'✅' if webhook_ok else '❌ Пуст'}",
        f"• Admin ID: {f'✅ <code>{admin_id}</code>' if admin_id else '❌ Не назначен'}",
    ]

    if channel_id:
        lines.append("")
        lines.append("📡 <b>Канал и права:</b>")
        try:
            me = await bot.get_me()
            chat_info = await bot.get_chat(channel_id)
            member = await bot.get_chat_member(chat_id=channel_id, user_id=me.id)

            title = html.escape(chat_info.title or chat_info.username or "N/A")
            is_admin = member.status in {"administrator", "creator"}
            role = "админ" if is_admin else member.status

            lines.extend([
                f"• Бот: @{html.escape(me.username or str(me.id))}",
                f"• Чат: {title} (<code>{chat_info.id}</code>, {html.escape(chat_info.type)})",
                f"• Доступ: {'✅' if is_admin else '❌'} <code>{html.escape(role)}</code>",
            ])
        except TelegramAPIError as exc:
            lines.append(f"• ❌ Ошибка API: <code>{html.escape(str(exc))}</code>")

    return "\n".join(lines)


async def send_test_discord(bot: Bot) -> str:
    if not settings.discord_webhook_url:
        return "❌ DISCORD_WEBHOOK_URL не задан. Сначала настрой его в '⚙️ Настройки'."

    me = await bot.get_me()
    payload = {
        "content": f"🔔 **Тест из админки: {me.first_name or me.username}**\nЕсли вы это видите, Webhook работает корректно.",
        "username": f"{me.first_name or me.username} (Admin)"
    }
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(str(settings.discord_webhook_url), json=payload) as response:
                if response.status in [200, 204]:
                    return "✅ Тестовое сообщение успешно отправлено в Discord!"
                body = html.escape(await response.text())
                return f"❌ Ошибка Discord (HTTP {response.status}):\n<code>{body}</code>"
    except Exception as e:
        return f"❌ Ошибка сети при отправке в Discord:\n<code>{html.escape(str(e))}</code>"


async def send_test_telegram(bot: Bot) -> str:
    if not settings.tg_channel_id:
        return "❌ TG_CHANNEL_ID не задан. Сначала настрой его в '⚙️ Настройки'."

    try:
        await bot.send_message(
            chat_id=settings.tg_channel_id,
            text="🔔 <b>Это тестовое сообщение из админки!</b>\nЕсли вы это видите, бот успешно пишет в канал.",
            parse_mode="HTML"
        )
        return "✅ Тестовое сообщение успешно отправлено в Telegram канал!"
    except Exception as e:
        return f"❌ Ошибка отправки в Telegram:\n<code>{html.escape(str(e))}</code>"