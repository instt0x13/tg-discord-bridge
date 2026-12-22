import asyncio
import logging
import sys

from app.config import settings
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
        settings.save()
        print("✅ Токен успешно сохранён в .env. Запускаю бота...")
    
    # Запуск event loop
    try:
        asyncio.run(polling_bot())
    except KeyboardInterrupt:
        logging.info("🛑 Polling остановлен по сигналу прерывания (Ctrl+C)")
    except Exception as e:
        logging.critical("💥 Необработанная ошибка при работе polling: %s", e, exc_info=True)