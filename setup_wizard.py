import asyncio
import re
from dataclasses import dataclass
from typing import Literal

import aiohttp
from pydantic import SecretStr
from aiogram import Bot
from aiogram.exceptions import (
    TelegramNetworkError,
    TelegramAPIError,
    TelegramUnauthorizedError,
)

from app.config import generate_admin_otp, settings
from helper_console import colorize, input_masked

TokenStatus = Literal["valid", "invalid", "network_error", "protocol_error"]
_TOKEN_RE = re.compile(r"^\d{6,12}:[A-Za-z0-9_-]{30,}$")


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
            username=me.username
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


def _prompt_valid_token() -> SecretStr:
    print("\n[⚠️ Токен не найден в файле .env или окружении]")
    print("   Зайди в @BotFather в Telegram, создай бота")
    print("   или выбери существующего, скопируй токен.")
    print('   Введи токен бота ("Ctrl-C" чтобы выйти).')

    while True:
        token_input = input_masked("   > ").strip()

        if not token_input:
            print("   Пустая строка...")
            continue

        if not _TOKEN_RE.match(token_input):
            print("   Он должен быть в формате 123456789:ABCdef...")
            continue

        result = asyncio.run(validate_token(token_input))
        match result.status:
            case "valid":
                bot_tag = f"@{result.username}" if result.username else "без username"
                print(f"   Токен получен... Бот: {colorize(bot_tag, color='cyan')}")
                return SecretStr(token_input)

            case "invalid":
                print(f"   Токен отклонён API: {result.error}")

            case "protocol_error":
                print(f"   Ошибка ответа Telegram: {result.error}")

            case "network_error":
                print(f"   Ошибка сети: {result.error}")


def _show_admin_otp_prompt() -> None:
    otp = generate_admin_otp()

    print("\n[⚠️ Для управления ботом, нужен админ]")
    print("   Чтобы получить админку, отправь боту_")
    command = colorize(f"/admin {otp}", color="green", bold=True)
    print(f"   эту команду: {command}")

    try:
        input("   Нажми Enter для запуска бота...")
    except KeyboardInterrupt:
        print()
        raise


def interactive_setup() -> None:
    if settings.tg_bot_token is None:
        settings.tg_bot_token = _prompt_valid_token()

    if settings.admin_user_id is None:
        _show_admin_otp_prompt()