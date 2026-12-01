import asyncio
import sys
import re
import os
from aiogram import Bot
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TG_BOT_TOKEN")


def extract_identifier(raw_input: str) -> str:
    """
    Извлекает идентификатор чата из любого формата ввода:
    - https://t.me/username
    - https://t.me/username/123
    - https://t.me/c/1234567890/123  (приватный канал)
    - @username или username
    - -1001234567890 или 1234567890
    """
    text = raw_input.strip()

    # 1. Ссылка вида https://t.me/c/1234567890/... (приватный канал)
    match = re.search(r"t\.me/c/(\d+)", text)
    if match:
        return f"-100{match.group(1)}"

    # 2. Ссылка вида https://t.me/username/123 или https://t.me/username
    match = re.search(r"t\.me/([A-Za-z0-9_]{3,})", text)
    if match:
        username = match.group(1)
        # Исключаем служебные пути
        if username not in ("c", "joinchat", "share", "addtheme", "bg", "proxy", "socks"):
            return f"@{username}"

    # 3. Уже с @
    if text.startswith("@"):
        return text

    # 4. Числовой ID (с минусом или без)
    if re.match(r"^-?\d+$", text):
        num = int(text)
        # Если это положительное число и похоже на ID канала — добавляем -100
        if num > 0 and len(str(num)) >= 9:
            return str(-1000000000000 - num) if num < 1000000000000 else str(num)
        return text

    # 5. Просто имя без @
    if re.match(r"^[A-Za-z0-9_]{3,}$", text):
        return f"@{text}"

    # Не удалось распознать — вернем как есть, пусть API ругается
    return text


async def main():
    if not TELEGRAM_BOT_TOKEN:
        print("❌ Ошибка: Не найден TG_BOT_TOKEN в файле .env")
        return

    if len(sys.argv) < 2:
        print("🔍 Универсальный инструмент для получения информации о чате Telegram")
        print()
        print("Использование:")
        print("  python get_id.py <ссылка | имя | ID>")
        print()
        print("Примеры:")
        print("  python get_id.py username")
        print("  python get_id.py @username")
        print("  python get_id.py https://t.me/username/2")
        print("  python get_id.py https://t.me/c/1234567890/15")
        print("  python get_id.py -1001234567890")
        return

    raw_input = sys.argv[1]
    identifier = extract_identifier(raw_input)

    bot = Bot(token=TELEGRAM_BOT_TOKEN)
    try:
        print(f"🔍 Ищем информацию для: {raw_input}")
        print(f"📡 Распознанный идентификатор: {identifier}\n")

        chat = await bot.get_chat(identifier)

        # Определяем тип чата
        type_map = {
            "private": "👤 Пользователь",
            "group": "👥 Группа",
            "supergroup": "👥 Супергруппа",
            "channel": "📢 Канал",
        }
        chat_type = type_map.get(chat.type, chat.type)

        # Формируем корректный ID (для каналов и супергрупп добавляем -100)
        chat_id = chat.id
        if chat.type in ("channel", "supergroup") and chat_id > 0:
            chat_id = -1000000000000 - chat_id

        # Выводим всю информацию
        print("=" * 50)
        print(f"📋 Информация о чате")
        print("=" * 50)
        print(f"🆔 ID:              {chat_id}")
        print(f"📌 Тип:             {chat_type}")
        if chat.title:
            print(f"📝 Название:       {chat.title}")
        if hasattr(chat, "username") and chat.username:
            print(f"🔗 Username:       @{chat.username}")
        if hasattr(chat, "first_name") and chat.first_name:
            print(f"👤 Имя:            {chat.first_name}")
        if hasattr(chat, "last_name") and chat.last_name:
            print(f"👤 Фамилия:        {chat.last_name}")
        if hasattr(chat, "description") and chat.description:
            print(f"📄 Описание:       {chat.description[:100]}...")
        print("=" * 50)
        print(f"\n✅ Готово для .env:")
        print(f"   TG_CHANNEL_ID={chat_id}\n")

    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
        print("\n💡 Возможные причины:")
        print("   1. Бот не добавлен в администраторы канала/группы")
        print("   2. Неверный идентификатор или имя")
        print("   3. Пользователь еще не писал боту (для приватных чатов)")
        print("   4. Ссылка-приглашение (вида t.me/+abc123) — такие не поддерживаются")
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())