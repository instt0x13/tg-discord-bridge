import asyncio
import logging
import re
import sys
import aiohttp

from dataclasses import dataclass
from typing import Literal
from pydantic import SecretStr

from app.config import generate_admin_otp, settings
from app.bot import polling_bot
from helper_console import colorize, input_masked


def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        force=True
    )


TokenStatus = Literal["valid", "invalid", "network_error", "protocol_error"]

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

    except aiohttp.ClientError as e:
        return TokenValidationResult(
            status="network_error",
            error=str(e) or e.__class__.__name__,
        )


def interactive_setup():
    if settings.tg_bot_token is None:
        print("\n[⚠️ Токен не найден в файле .env или окружении]")
        print("   Зайди в @BotFather в Telegram, создай бота")
        print("   или выбери существующего, скопируй токен.")
        print("   Введи токен бота (\"Ctrl-C\" чтобы выйти).")

        while True:
            token_input = input_masked("   > ").strip()
            
            if not token_input:
                print("   Пустая строка...")
                continue
            
            if not re.match(r"^\d{6,12}:[A-Za-z0-9_-]{30,}$", token_input):
                print("   Он должен быть в формате 123456789:ABCdef...")
                continue

            result = asyncio.run(validate_token(token_input))
            match result.status:
                case "valid":
                    bot_tag = f"@{result.username}" if result.username else "без username"
                    print(f"   Токен валиден! Бот: {colorize(bot_tag, color='cyan')}")
                    token = SecretStr(token_input)
                    break

                case "invalid":
                    print(f"   Токен отклонён API: {result.error}")
                    continue

                case "protocol_error":
                    print(f"   Ошибка ответа Telegram: {result.error}")
                    continue

                case "network_error":
                    print(f"   Ошибка сети: {result.error}")
                    continue
            
            token = SecretStr(token_input)
            break
        
        settings.tg_bot_token = token
        print("   Токен получен...")

    # ДЛЯ ПЕРВИЧНОЙ НАСТРОЙКИ АДМИНКИ
    if settings.admin_user_id is None:
        otp = generate_admin_otp()

        print("\n[⚠️ Для управления ботом, нужен админ]")
        print("   Чтобы получить админку, отправь боту_")
        command = colorize(f"/admin {otp}", color="yellow", bold=True)
        print(f"   эту команду: {command}")
        
        try:
            input("   Нажми Enter для запуска бота...")
        except KeyboardInterrupt:
            print()
            raise KeyboardInterrupt


if __name__ == "__main__":
    # Настройка логов
    setup_logging()

    # Интерактивная настройка бота и админки
    try:
        interactive_setup()
    except KeyboardInterrupt:
        print("\n...отменено пользователем.")
        sys.exit(1)

    # Запуск event loop
    print("\nЗапускаю бота...")
    try:
        asyncio.run(polling_bot())
    except KeyboardInterrupt:
        logging.info("🛑 Polling остановлен по сигналу прерывания (Ctrl+C)")
    except Exception as e:
        logging.critical("💥 Необработанная ошибка при работе polling: %s", e, exc_info=True)