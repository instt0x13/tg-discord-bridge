import asyncio
import logging
import re
import sys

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

if __name__ == "__main__":
    setup_logging()
    
    try:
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