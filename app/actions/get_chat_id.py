import logging
from app.core import bot
from app.utils import extract_identifier

async def get_chat_id(raw_input: str) -> int | None:
    """Получает числовой ID чата по его имени, ссылке или ID."""
    identifier = extract_identifier(raw_input)
    logging.info(f"🔍 Поиск информации для: {raw_input} -> {identifier}")

    try:
        chat = await bot.get_chat(identifier)
        chat_id = chat.id
        
        # Формируем корректный ID (для каналов и супергрупп добавляем -100)
        if chat.type in ("channel", "supergroup") and chat_id > 0:
            chat_id = -1000000000000 - chat_id
            
        logging.info(f"✅ Успешно получен ID: {chat_id}")
        return chat_id

    except Exception as e:
        logging.error(f"❌ Ошибка получения ID чата: {e}")
        logging.info("💡 Проверьте, что бот добавлен в администраторы, или правильность идентификатора.")
        return None