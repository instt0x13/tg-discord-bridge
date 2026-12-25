import sys
import getpass


def colorize(text: str, color: str = "green", bold: bool = False) -> str:
    """Окрашивает текст в терминале."""
    colors = {
        "red": "\033[31m",
        "green": "\033[32m",
        "yellow": "\033[33m",
        "blue": "\033[34m",
        "cyan": "\033[36m",
        "white": "\033[37m",
    }
    
    code = colors.get(color, "")
    bold_code = "\033[1m" if bold else ""
    reset = "\033[0m"
    
    return f"{bold_code}{code}{text}{reset}"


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