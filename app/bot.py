import asyncio
import logging
import aiohttp

from typing import Literal
from dataclasses import dataclass
from aiogram import Bot, Dispatcher
from aiogram.exceptions import (
    TelegramAPIError,
    TelegramNetworkError,
    TelegramUnauthorizedError,
)
from app.config import settings
from app.routers import bridge_router, admin_router


TokenStatus = Literal["valid", "invalid", "network_error", "protocol_error"]

@dataclass(frozen=True)
class TokenValidationResult:
    status: TokenStatus
    username: str | None = None
    error: str | None = None

async def validate_token(token: str, timeout: float = 5.0) -> TokenValidationResult:
    """Проверяет токен через aiogram Bot.get_me() без побочных эффектов в консоли."""
    bot = Bot(token=token)
    try:
        me = await asyncio.wait_for(bot.get_me(), timeout=timeout)
        return TokenValidationResult(
            status="valid",
            username=me.username,
        )
    except TelegramUnauthorizedError as e:
        return TokenValidationResult(
            status="invalid",
            error=str(e) or "Unauthorized (401)",
        )
    except TelegramAPIError as e:
        return TokenValidationResult(
            status="protocol_error",
            error=str(e) or e.__class__.__name__,
        )
    except (TelegramNetworkError, aiohttp.ClientError, TimeoutError) as e:
        return TokenValidationResult(
            status="network_error",
            error=str(e) or e.__class__.__name__,
        )
    finally:
        await bot.session.close()


async def polling_bot():
    logging.info("🚀 Запуск polling-цикла бота...")
    
    # Инициализация клиента
    bot = Bot(token=settings.tg_bot_token.get_secret_value())
    logging.info("🤖 Клиент Telegram-бота инициализирован")

    # Сборка диспетчера и роутеров
    dp = Dispatcher()
    dp.include_router(admin_router)
    dp.include_router(bridge_router)
    logging.info("🧩 Роутеры подключены; ожидание входящих событий...")

    try:
        # Основной цикл получения обновлений
        await dp.start_polling(bot)
    finally:
        logging.info("🧹 Завершение работы: закрываем сессию Telegram-бота...")
        await bot.session.close()
        logging.info("✅ Сессия бота закрыта")
