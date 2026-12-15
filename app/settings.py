from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    tg_bot_token: str
    tg_channel_id: int
    discord_webhook_url: str
    admin_user_id: int

    model_config = SettingsConfigDict(
        env_file=".env", 
        env_file_encoding="utf-8", 
        case_sensitive=False # Позволяет писать в .env и TG_BOT_TOKEN, и tg_bot_token
    )

settings = Settings()
TELEGRAM_BOT_TOKEN  = settings.tg_bot_token
TELEGRAM_CHANNEL_ID = settings.tg_channel_id
DISCORD_WEBHOOK_URL = settings.discord_webhook_url
ADMIN_USER_ID       = settings.admin_user_id