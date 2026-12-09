from aiogram import Bot
from app.settings import TELEGRAM_BOT_TOKEN
from aiogram import Dispatcher

bot = Bot(token=TELEGRAM_BOT_TOKEN)
dp = Dispatcher()