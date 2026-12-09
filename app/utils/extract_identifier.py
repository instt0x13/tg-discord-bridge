import re

def extract_identifier(raw_input: str) -> str:
    """
    Извлекает идентификатор чата из любого формата ввода:
    - https://t.me/name
    - https://t.me/name/123
    - https://t.me/c/1234567890/123  (приватный канал)
    - @name или name
    - -1001234567890 или 1234567890
    """
    text = raw_input.strip()

    # 1. Ссылка вида https://t.me/c/1234567890/... (приватный канал)
    match = re.search(r"t\.me/c/(\d+)", text)
    if match:
        return f"-100{match.group(1)}"

    # 2. Ссылка вида https://t.me/name/123 или https://t.me/name
    match = re.search(r"t\.me/([A-Za-z0-9_]{3,})", text)
    if match:
        name = match.group(1)
        # Исключаем служебные пути
        if name not in ("c", "joinchat", "share", "addtheme", "bg", "proxy", "socks"):
            return f"@{name}"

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