import asyncio
import logging
from aiogram import Bot, Dispatcher
from app.settings import TELEGRAM_BOT_TOKEN
from app.routers import bridge, admin

bot = Bot(token=TELEGRAM_BOT_TOKEN)
dp = Dispatcher()

def polling_bot():
    # Сборка приложения (подключение зависимостей)
    dp.include_router(bridge)
    dp.include_router(admin)
    logging.info("🔌 Роутеры подключены")

    # Внутренний асинхронный метод запуска
    async def _run():
        logging.info("🚀 Запуск polling...")
        try:
            await dp.start_polling(bot)
        finally:
            await bot.session.close()
            logging.info("👋 Сессия бота корректно закрыта")

    # Запуск
    try:
        asyncio.run(_run())
    except KeyboardInterrupt:
        logging.info("🛑 Работа приложения остановлена вручную (KeyboardInterrupt)")
    except Exception as e:
        logging.critical(f"💥 Критическая ошибка приложения: {e}", exc_info=True)