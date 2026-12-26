import asyncio
import logging
import sys

from app.bot import polling_bot
from setup_wizard import interactive_setup


def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        force=True
    )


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