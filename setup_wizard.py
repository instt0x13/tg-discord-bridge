import asyncio
import re

from pydantic import SecretStr

from app.bot import validate_token
from app.config import generate_admin_otp, settings
from helper_console import colorize, input_masked


_TOKEN_RE = re.compile(r"^\d{6,12}:[A-Za-z0-9_-]{30,}$")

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