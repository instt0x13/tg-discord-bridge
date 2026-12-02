import asyncio
import logging
import os
import html
from aiogram import Bot, Dispatcher, types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
import aiohttp
from dotenv import load_dotenv

# Загружаем переменные из .env
load_dotenv()

TG_BOT_TOKEN = os.getenv("TG_BOT_TOKEN")
TG_CHANNEL_ID = os.getenv("TG_CHANNEL_ID")
DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")

def get_test_keyboard():
    """Создает клавиатуру с кнопками для тестов"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔍 Проверить доступ и права", callback_data="test_access")],
        [InlineKeyboardButton(text="📩 Тест сообщения в Telegram", callback_data="test_tg")],
        [InlineKeyboardButton(text="🎯 Тест сообщения в Discord", callback_data="test_discord")],
        [InlineKeyboardButton(text="📊 Полный отчет", callback_data="test_full")]
    ])

bot = Bot(token=TG_BOT_TOKEN)
dp = Dispatcher()

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    me = await bot.get_me()
    # Динамическое имя бота с приставкой Test
    bot_display_name = f"{me.first_name or me.username} (Test)"
    
    await message.answer(
        f"🛠 <b>Диагностический бот: {html.escape(bot_display_name)}</b>\n\n"
        "Этот инструмент проверит все настройки и права. Выберите действие:",
        reply_markup=get_test_keyboard(),
        parse_mode="HTML"
    )

@dp.callback_query(F.data == "test_access")
async def test_access(callback: types.CallbackQuery):
    await callback.answer("Проверяю доступ...")
    try:
        me = await bot.get_me()
        chat_member = await bot.get_chat_member(chat_id=TG_CHANNEL_ID, user_id=me.id)
        chat_info = await bot.get_chat(TG_CHANNEL_ID)
        
        status_map = {
            "creator": "👑 Создатель",
            "administrator": "🛡 Администратор",
            "member": "👤 Участник (НЕ админ! Бот не сможет читать посты!)",
            "restricted": "🚫 Ограничен",
            "left": "❌ Не состоит в чате",
            "kicked": "❌ Забанен"
        }
        status_text = status_map.get(chat_member.status, chat_member.status)
        
        # Экранируем динамические данные для безопасности HTML
        chat_title = html.escape(chat_info.title or "Без названия")
        bot_name = html.escape(me.first_name or me.username)
        
        text = (
            f"✅ <b>Бот:</b> @{html.escape(me.username)} (ID: <code>{me.id}</code>)\n"
            f"✅ <b>Чат:</b> {chat_title} (ID: <code>{chat_info.id}</code>)\n"
            f"🔑 <b>Статус бота в чате:</b> {status_text}\n\n"
        )
        if chat_member.status in ["administrator", "creator"]:
            text += "✅ <b>Отлично!</b> Бот является администратором и может читать посты."
        else:
            text += "⚠️ <b>ВНИМАНИЕ:</b> Бот НЕ является администратором! Telegram не отправляет ему посты. Добавьте его в админы канала."
            
        await callback.message.edit_text(text, parse_mode="HTML", reply_markup=get_test_keyboard())
    except Exception as e:
        await callback.message.edit_text(f"❌ Ошибка проверки доступа:\n<code>{html.escape(str(e))}</code>", parse_mode="HTML", reply_markup=get_test_keyboard())

@dp.callback_query(F.data == "test_tg")
async def test_tg(callback: types.CallbackQuery):
    await callback.answer("Отправляю тест в Telegram...")
    try:
        await bot.send_message(
            chat_id=TG_CHANNEL_ID,
            text="🔔 <b>Это тестовое сообщение от диагностического бота!</b>\nЕсли вы это видите, бот успешно пишет в канал.",
            parse_mode="HTML"
        )
        await callback.message.edit_text("✅ Тестовое сообщение успешно отправлено в Telegram канал!", reply_markup=get_test_keyboard())
    except Exception as e:
        await callback.message.edit_text(f"❌ Ошибка отправки в Telegram:\n<code>{html.escape(str(e))}</code>", parse_mode="HTML", reply_markup=get_test_keyboard())

@dp.callback_query(F.data == "test_discord")
async def test_discord(callback: types.CallbackQuery):
    await callback.answer("Отправляю тест в Discord...")
    # Получаем имя бота для Discord
    me = await bot.get_me()
    bot_name = me.first_name or me.username
    
    payload = {
        "content": f"🔔 **Тест от диагностического бота: {bot_name} (Test)**\nЕсли вы это видите, Webhook работает корректно.",
        "username": f"{bot_name} (Test)"
    }
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(DISCORD_WEBHOOK_URL, json=payload) as response:
                if response.status in [200, 204]:
                    await callback.message.edit_text("✅ Тестовое сообщение успешно отправлено в Discord!", reply_markup=get_test_keyboard())
                else:
                    await callback.message.edit_text(f"❌ Ошибка Discord (HTTP {response.status}):\n<code>{html.escape(await response.text())}</code>", parse_mode="HTML", reply_markup=get_test_keyboard())
    except Exception as e:
        await callback.message.edit_text(f"❌ Ошибка сети при отправке в Discord:\n<code>{html.escape(str(e))}</code>", parse_mode="HTML", reply_markup=get_test_keyboard())

@dp.callback_query(F.data == "test_full")
async def test_full(callback: types.CallbackQuery):
    await callback.answer("Собираю полный отчет...")
    try:
        me = await bot.get_me()
        chat_info = await bot.get_chat(TG_CHANNEL_ID)
        chat_member = await bot.get_chat_member(chat_id=TG_CHANNEL_ID, user_id=me.id)
        
        status_ok = chat_member.status in ["administrator", "creator"]
        bot_display_name = f"{me.first_name or me.username} Test"
        
        report = (
            "📊 <b>ПОЛНЫЙ ОТЧЕТ О СОСТОЯНИИ СИСТЕМЫ</b>\n\n"
            f"🤖 <b>Бот:</b> {html.escape(bot_display_name)}\n\n"
            "1️⃣ <b>Переменные окружения (.env):</b>\n"
            f"   • TG_BOT_TOKEN: {'✅ Заполнен' if TG_BOT_TOKEN else '❌ Пуст'}\n"
            f"   • TG_CHANNEL_ID: {'✅ Заполнен' if TG_CHANNEL_ID else '❌ Пуст'} (<code>{html.escape(str(TG_CHANNEL_ID))}</code>)\n"
            f"   • DISCORD_WEBHOOK_URL: {'✅ Заполнен' if DISCORD_WEBHOOK_URL else '❌ Пуст'}\n\n"
            "2️⃣ <b>Информация о боте:</b>\n"
            f"   • Имя: {html.escape(me.first_name or 'N/A')}\n"
            f"   • Username: @{html.escape(me.username or 'N/A')}\n"
            f"   • ID: <code>{me.id}</code>\n\n"
            "3️⃣ <b>Информация о чате:</b>\n"
            f"   • Название: {html.escape(chat_info.title or 'N/A')}\n"
            f"   • ID: <code>{chat_info.id}</code>\n"
            f"   • Тип: {html.escape(chat_info.type)}\n\n"
            "4️⃣ <b>Права доступа:</b>\n"
            f"   • Статус: <code>{html.escape(chat_member.status)}</code>\n"
            f"   • {'✅ <b>БОТ ЯВЛЯЕТСЯ АДМИНИСТРАТОРОМ (ГОТОВ К РАБОТЕ)</b>' if status_ok else '❌ <b>БОТ НЕ ЯВЛЯЕТСЯ АДМИНИСТРАТОРОМ!</b>'}\n\n"
            "👇 Используйте кнопки выше для отправки тестовых сообщений."
        )
        await callback.message.edit_text(report, parse_mode="HTML", reply_markup=get_test_keyboard())
    except Exception as e:
        await callback.message.edit_text(f"❌ Ошибка при сборе отчета:\n<code>{html.escape(str(e))}</code>", parse_mode="HTML", reply_markup=get_test_keyboard())

async def main():
    if not all([TG_BOT_TOKEN, TG_CHANNEL_ID, DISCORD_WEBHOOK_URL]):
        print("❌ КРИТИЧЕСКАЯ ОШИБКА: Не все переменные окружения заполнены в .env!")
        print("Проверьте файл .env и убедитесь, что в нем нет пустых строк.")
        return
    
    print("🛠 Запуск диагностического бота...")
    print(f"📡 Отслеживаемый канал ID: {TG_CHANNEL_ID}")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())