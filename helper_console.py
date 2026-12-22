import re
import sys
import getpass
from pydantic import SecretStr


def input_masked(prompt: str, mask: str = "•") -> str:
    """Безопасный ввод с маскировкой символов (кроссплатформенный)."""
    if not sys.stdin.isatty():
        return getpass.getpass(prompt)

    print(prompt, end="", flush=True)
    chars: list[str] = []

    if sys.platform == "win32":
        import msvcrt

        while True:
            ch = msvcrt.getwch()
            if ch in ("\r", "\n"):
                print()
                break
            if ch == "\x03":  # Ctrl+C
                print()
                raise KeyboardInterrupt
            if ch == "\b":  # Backspace
                if chars:
                    chars.pop()
                    print("\b \b", end="", flush=True)
            elif ch == "\x00" or ch == "\xe0":  # стрелки/функциональные клавиши
                msvcrt.getwch()
            else:
                chars.append(ch)
                print(mask, end="", flush=True)
    else:
        import termios
        import tty

        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            while True:
                ch = sys.stdin.read(1)
                if ch in ("\r", "\n"):
                    print()
                    break
                if ch == "\x03":  # Ctrl+C
                    print()
                    raise KeyboardInterrupt
                if ch in ("\x7f", "\b"):  # Backspace
                    if chars:
                        chars.pop()
                        sys.stdout.write("\b \b")
                        sys.stdout.flush()
                elif ch == "\x1b":  # escape-последовательности (стрелки и т.д.)
                    sys.stdin.read(2)
                elif ch >= " ":
                    chars.append(ch)
                    sys.stdout.write(mask)
                    sys.stdout.flush()
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)

    return "".join(chars)


def prompt_for_token() -> SecretStr | None:
    """Запрашивает токен у пользователя с валидацией. Возвращает SecretStr или None при выходе."""
    print("⚠️ Токен не найден в файле .env!")
    print("💡 Подсказка: зайди в @BotFather в Telegram, создай бота или выбери существующего, скопируй токен.")
    
    while True:
        token_input = input_masked("👉 Введи токен бота (или 'exit', чтобы сдаться): ").strip()
        
        if token_input.lower() in ('exit', 'выход', 'q', 'quit'):
            print("❌ Без токена я работать не буду.")
            return None
        
        if not token_input:
            print("⚠️ Пустая строка — это не токен. Попробуй ещё раз.")
            continue
        
        if not re.match(r"^\d{6,12}:[A-Za-z0-9_-]{30,}$", token_input):
            print("⚠️ Этот токен выглядит подозрительно.")
            print("  Он должен быть в формате 123456789:ABCdef...")
            print("  Убедись, что скопировал всё, включая цифры до двоеточия.")
            continue
        
        return SecretStr(token_input)