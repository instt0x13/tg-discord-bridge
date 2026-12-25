import re
from pathlib import Path
import secrets
import string
from typing import Annotated, Any

from pydantic import Field, HttpUrl, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_TG_BOT_TOKEN_RE = re.compile(r"^\d{6,12}:[A-Za-z0-9_-]{30,}$")
_DISCORD_WEBHOOK_HOSTS = {
    "discord.com",
    "www.discord.com",
    "ptb.discord.com",
    "canary.discord.com",
    "discordapp.com",
}

# =================================
# 🔒 РАБОТА С ОДНОРАЗОВЫМ ПАРОЛЕМ
# =================================
_admin_otp: str | None = None

def generate_admin_otp() -> str:
    """Генерирует криптографически стойкий одноразовый пароль (8 символов)."""
    global _admin_otp
    if settings.admin_user_id is not None:
        raise RuntimeError("Администратор уже назначен. Генерация OTP невозможна.")
    
    alphabet = string.ascii_uppercase + string.digits
    _admin_otp = ''.join(secrets.choice(alphabet) for _ in range(8))
    return _admin_otp

def get_admin_otp() -> str | None:
    """Возвращает текущий OTP, если он существует."""
    return _admin_otp

def clear_admin_otp() -> None:
    """Безвозвратно уничтожает OTP после успешной активации."""
    global _admin_otp
    _admin_otp = None
# ==========================================

def _strip_empty(value: object) -> object:
    if isinstance(value, str):
        stripped = value.strip()
        return None if stripped == "" else stripped
    return value


class Settings(BaseSettings):
    tg_bot_token: SecretStr | None = None
    tg_channel_id: Annotated[int | None, Field(ne=0)] = None
    discord_webhook_url: HttpUrl | None = None
    admin_user_id: Annotated[int | None, Field(gt=0)] = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("tg_bot_token", "discord_webhook_url", mode="before")
    @classmethod
    def normalize_optional_str(cls, value: object) -> object:
        return _strip_empty(value)

    @field_validator("tg_channel_id", "admin_user_id", mode="before")
    @classmethod
    def normalize_optional_int(cls, value: object) -> object:
        return _strip_empty(value)

    @field_validator("tg_bot_token")
    @classmethod
    def validate_tg_bot_token(cls, value: SecretStr | None) -> SecretStr | None:
        if value is None:
            return None
        token = value.get_secret_value()
        if not _TG_BOT_TOKEN_RE.match(token):
            raise ValueError("Invalid Telegram bot token format")
        return value

    @field_validator("discord_webhook_url")
    @classmethod
    def validate_discord_webhook_url(cls, value: HttpUrl | None) -> HttpUrl | None:
        if value is None:
            return None
        host = (value.host or "").lower()
        path = value.path or ""
        if host not in _DISCORD_WEBHOOK_HOSTS or not path.startswith("/api/webhooks/"):
            raise ValueError("discord_webhook_url must be a valid Discord webhook URL")
        return value

    def _get_env_path(self) -> Path:
        """Возвращает путь к файлу .env. Если его нет, создаёт пустой."""
        path = Path(".env")
        if not path.exists():
            path.touch()
        return path

    def _set_env_value(self, key: str, value: Any) -> None:
        """Универсальный метод для сохранения значения ключа в .env"""
        path = self._get_env_path()
        lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
        
        # Преобразуем значение в строку, None превращаем в пустую строку (для очистки)
        str_value = "" if value is None else str(value)
        new_line = f"{key}={str_value}"

        for i, line in enumerate(lines):
            if line.startswith(f"{key}="):
                lines[i] = new_line
                break
        else:
            # Если ключа не было, добавляем в конец
            lines.append(new_line)

        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def save(self) -> None:
        """Сохраняет все текущие настройки в файл .env одним махом."""
        mapping = {
            "TG_BOT_TOKEN": self.tg_bot_token.get_secret_value() if self.tg_bot_token else None,
            "TG_CHANNEL_ID": self.tg_channel_id,
            "DISCORD_WEBHOOK_URL": str(self.discord_webhook_url) if self.discord_webhook_url else None,
            "ADMIN_USER_ID": self.admin_user_id,
        }
        for env_key, value in mapping.items():
            self._set_env_value(env_key, value)


settings = Settings()