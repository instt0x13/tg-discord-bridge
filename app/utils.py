import re
from urllib.parse import urlparse

def format_for_discord(text: str) -> str:
    """Адаптирует Markdown из Telegram (MarkdownV2) под формат Discord"""
    if not text:
        return text
    
    # 1. Сначала конвертируем структурные элементы, пока экранирование ещё на месте.
    
    # Жирный текст: *текст* -> **текст**
    # (?<!\\) гарантирует, что мы не трогаем экранированные звёздочки (\*)
    # (?:\\.|[^*])+ означает: "любой экранированный символ ИЛИ любой символ, кроме *"
    # Это позволяет корректно обрабатывать текст, внутри которого есть экранированные звёздочки
    text = re.sub(r'(?<!\\)\*((?:\\.|[^*])+)(?<!\\)\*', r'**\1**', text)
    
    # Зачёркнутый текст: ~текст~ -> ~~текст~~
    # Telegram использует одну тильду, а Discord требует две
    text = re.sub(r'(?<!\\)~((?:\\.|[^~])+)(?<!\\)~', r'~~\1~~', text)
    
    # 2. Убираем экранирование символов, которые Telegram требует экранировать, 
    # но Discord НЕ требует (и может отобразить слэш буквально, что выглядит грязно).
    # Мы НАМЕРЕННО не убираем слэш перед ~, *, _, `, так как Discord их понимает, 
    # и это предотвращает случайное срабатывание форматирования там, где не нужно.
    text = re.sub(r'\\([#+\-=|{}.!>])', r'\1', text)
    
    # 3. Убираем Markdown-обёртку вокруг ссылок на Discord для красивого превью (Embed).
    # Discord лучше распознаёт "голые" ссылки и разворачивает их в карточки, 
    # чем обёрнутые в [текст](ссылка).
    text = re.sub(r'\[(.*?)\]\((https://discord\.com/channels/[^)]+)\)', r'\2', text)
    text = re.sub(r'\[(.*?)\]\((https://discord\.gg/[^)]+)\)', r'\2', text)
    
    return text


_USERNAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{3,31}$")
_NUMERIC_ID_RE = re.compile(r"^-?\d+$")
_RESERVED_PATHS = frozenset({
    "c",
    "s",
    "joinchat",
    "share",
    "addtheme",
    "addstickers",
    "addemoji",
    "setlanguage",
    "bg",
    "proxy",
    "socks",
    "iv",
    "login",
})

def normalize_telegram_chat_id(raw_input: str) -> int | str | None:
    """
    Нормализует ссылку, username или ID чата Telegram в пригодный для API идентификатор:
    - https://t.me/c/1234567890/123 -> -1001234567890
    - https://t.me/username/123 -> @username
    - @username / username -> @username
    - -1001234567890 -> -1001234567890
    - нераспознанный ввод / пустая строка -> None
    """
    text = raw_input.strip()
    if not text:
        return None

    # 1. Ссылки t.me / telegram.me / telegram.dog
    normalized_url = text
    if re.match(r"^(?:https?://)?(?:www\.)?(?:t\.me|telegram\.me|telegram\.dog)/", text, re.IGNORECASE):
        if not text.lower().startswith(("http://", "https://")):
            normalized_url = f"https://{text}"

        parsed = urlparse(normalized_url)
        parts = [part for part in parsed.path.split("/") if part]

        if not parts:
            return None

        # Приватный канал: t.me/c/<internal_id>/<message_id?>
        if parts[0] == "c" and len(parts) >= 2 and parts[1].isdigit():
            return int(f"-100{parts[1]}")

        # Invite-ссылки: t.me/+hash или t.me/joinchat/hash
        if parts[0].startswith("+") or parts[0] == "joinchat":
            return None

        # Превью канала: t.me/s/<username>
        candidate = parts[1] if parts[0] == "s" and len(parts) >= 2 else parts[0]
        candidate = candidate.lstrip("@")
        if candidate.lower() not in _RESERVED_PATHS and _USERNAME_RE.match(candidate):
            return f"@{candidate}"

        return None

    # 2. Числовой ID (уже со знаком)
    if _NUMERIC_ID_RE.match(text):
        # Обычный user/chat/supergroup ID возвращаем как есть, не выдумывая -100
        return int(text)

    # 3. @username или username
    candidate = text[1:] if text.startswith("@") else text
    if _USERNAME_RE.match(candidate):
        return f"@{candidate}"

    return None