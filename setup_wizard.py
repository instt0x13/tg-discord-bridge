import asyncio
import re
from dataclasses import dataclass
from typing import Literal

import aiohttp
from pydantic import SecretStr

from app.config import generate_admin_otp, settings
from helper_console import colorize, input_masked

TokenStatus = Literal["valid", "invalid", "network_error", "protocol_error"]
_TOKEN_RE = re.compile(r"^\d{6,12}:[A-Za-z0-9_-]{30,}$")


@dataclass(frozen=True)
class TokenValidationResult:
    status: TokenStatus
    username: str | None = None
    error: str | None = None
    http_status: int | None = None


async def validate_token(token: str) -> TokenValidationResult:
    """Проверяет токен через Telegram API (метод getMe) без побочных эффектов в консоли."""
    url = f"https://api.telegram.org/bot{token}/getMe"
    timeout = aiohttp.ClientTimeout(total=5)
    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(url) as resp:
                try:
                    data = await resp.json()
                except Exception:
                    return TokenValidationResult(
                        status="protocol_error",
                        http_status=resp.status,
                        error=f"Некорректный JSON-ответ (HTTP {resp.status})",
                    )

                if resp.status == 200 and data.get("ok"):
                    result = data.get("result") or {}
                    return TokenValidationResult(
                        status="valid",
                        username=result.get("username"),
                        http_status=resp.status,
                    )

                desc = data.get("description") or f"HTTP {resp.status}"
                return TokenValidationResult(
                    status="invalid",
                    error=desc,
                    http_status=resp.status,
                )

    except (aiohttp.ClientError, TimeoutError) as e:
        return TokenValidationResult(
            status="network_error",
            error=str(e) or e.__class__.__name__,
        )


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
                print(f"   Токен валиден! Бот: {colorize(bot_tag, color='cyan')}")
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
    command = colorize(f"/admin {otp}", color="yellow", bold=True)
    print(f"   эту команду: {command}")

    try:
        input("   Нажми Enter для запуска бота...")
    except KeyboardInterrupt:
        print()
        raise


def interactive_setup() -> None:
    if settings.tg_bot_token is None:
        settings.tg_bot_token = _prompt_valid_token()
        print("   Токен получен...")

    if settings.admin_user_id is None:
        _show_admin_otp_prompt()