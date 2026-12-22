import logging
from aiogram import Bot, Dispatcher
from app.config import settings
from app.routers import bridge_router, admin_router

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
