import asyncio
import logging
import sys

from app.config import generate_admin_otp, settings
from app.bot import polling_bot
from helper_console import prompt_for_token

def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        force=True
    )

if __name__ == "__main__":
    setup_logging()
    
    if settings.tg_bot_token is None:
        token = prompt_for_token()
        if token is None:
            sys.exit(1)
        
        settings.tg_bot_token = token
        print("✅ Токен получен.")

    # ДЛЯ ПЕРВИЧНОЙ НАСТРОЙКИ АДМИНКИ
    if settings.admin_user_id is None:
        otp = generate_admin_otp()

        print("🚨 РЕЖИМ ПЕРВИЧНОЙ НАСТРОЙКИ (БОТ ЗАБЛОКИРОВАН)")
        print(f"💡 OTP: {otp} (сгорит после активации)")
        print("💡 Введи эту команду для получения админки")
        print(f"👉 Команда для бота: /admin {otp}")
        input("Скопируй команду и нажми Enter для запуска бота...\n")

    # Запуск event loop
    print("Запускаю бота...")
    try:
        asyncio.run(polling_bot())
    except KeyboardInterrupt:
        logging.info("🛑 Polling остановлен по сигналу прерывания (Ctrl+C)")
    except Exception as e:
        logging.critical("💥 Необработанная ошибка при работе polling: %s", e, exc_info=True)