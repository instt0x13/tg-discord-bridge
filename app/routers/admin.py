import html
import aiohttp
from aiogram import Router, F, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from app.settings import TELEGRAM_CHANNEL_ID, DISCORD_WEBHOOK_URL, ADMIN_USER_ID, TELEGRAM_BOT_TOKEN

admin = Router()

# Строгий фильтр: роутер реагирует ТОЛЬКО на сообщения и колбэки от админа
admin.message.filter(F.from_user.id == ADMIN_USER_ID)
admin.callback_query.filter(F.from_user.id == ADMIN_USER_ID)

def get_test_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔍 Проверить доступ и права", callback_data="test_access")],
        [InlineKeyboardButton(text="📩 Тест сообщения в Telegram", callback_data="test_tg")],
        [InlineKeyboardButton(text="🎯 Тест сообщения в Discord", callback_data="test_discord")],
        [InlineKeyboardButton(text="📊 Полный отчет", callback_data="test_full")]
    ])

@admin.message(Command("admin"))
async def cmd_admin(message: types.Message):
    me = await message.bot.get_me()
    bot_display_name = f"{me.first_name or me.username} (Admin)"
    
    await message.answer(
        f"🛠 <b>Панель управления: {html.escape(bot_display_name)}</b>\n\n"
        "Выберите действие для диагностики:",
        reply_markup=get_test_keyboard(),
        parse_mode="HTML"
    )

@admin.callback_query(F.data == "test_access")
async def test_access(callback: types.CallbackQuery):
    await callback.answer("Проверяю доступ...")
    try:
        me = await callback.bot.get_me()
        chat_member = await callback.bot.get_chat_member(chat_id=TELEGRAM_CHANNEL_ID, user_id=me.id)
        chat_info = await callback.bot.get_chat(TELEGRAM_CHANNEL_ID)
        
        status_map = {
            "creator": "👑 Создатель",
            "administrator": "🛡 Администратор",
            "member": "👤 Участник (НЕ админ! Бот не сможет читать посты!)",
            "restricted": "🚫 Ограничен",
            "left": "❌ Не состоит в чате",
            "kicked": "❌ Забанен"
        }
        status_text = status_map.get(chat_member.status, chat_member.status)
        chat_title = html.escape(chat_info.title or "Без названия")
        
        text = (
            f"✅ <b>Бот:</b> @{html.escape(me.username)} (ID: <code>{me.id}</code>)\n"
            f"✅ <b>Чат:</b> {chat_title} (ID: <code>{chat_info.id}</code>)\n"
            f"🔑 <b>Статус бота в чате:</b> {status_text}\n\n"
        )
        if chat_member.status in ["administrator", "creator"]:
            text += "✅ <b>Отлично!</b> Бот является администратором."
        else:
            text += "⚠️ <b>ВНИМАНИЕ:</b> Бот НЕ является администратором! Добавь его в админы канала."
            
        await callback.message.edit_text(text, parse_mode="HTML", reply_markup=get_test_keyboard())
    except Exception as e:
        await callback.message.edit_text(f"❌ Ошибка проверки доступа:\n<code>{html.escape(str(e))}</code>", parse_mode="HTML", reply_markup=get_test_keyboard())

@admin.callback_query(F.data == "test_tg")
async def test_tg(callback: types.CallbackQuery):
    await callback.answer("Отправляю тест в Telegram...")
    try:
        await callback.bot.send_message(
            chat_id=TELEGRAM_CHANNEL_ID,
            text="🔔 <b>Это тестовое сообщение из админки!</b>\nЕсли вы это видите, бот успешно пишет в канал.",
            parse_mode="HTML"
        )
        await callback.message.edit_text("✅ Тестовое сообщение успешно отправлено в Telegram канал!", reply_markup=get_test_keyboard())
    except Exception as e:
        await callback.message.edit_text(f"❌ Ошибка отправки в Telegram:\n<code>{html.escape(str(e))}</code>", parse_mode="HTML", reply_markup=get_test_keyboard())

@admin.callback_query(F.data == "test_discord")
async def test_discord(callback: types.CallbackQuery):
    await callback.answer("Отправляю тест в Discord...")
    me = await callback.bot.get_me()
    bot_name = me.first_name or me.username
    
    payload = {
        "content": f"🔔 **Тест из админки: {bot_name}**\nЕсли вы это видите, Webhook работает корректно.",
        "username": f"{bot_name} (Admin)"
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

@admin.callback_query(F.data == "test_full")
async def test_full(callback: types.CallbackQuery):
    await callback.answer("Собираю полный отчет...")
    try:
        me = await callback.bot.get_me()
        chat_info = await callback.bot.get_chat(TELEGRAM_CHANNEL_ID)
        chat_member = await callback.bot.get_chat_member(chat_id=TELEGRAM_CHANNEL_ID, user_id=me.id)
        
        status_ok = chat_member.status in ["administrator", "creator"]
        bot_display_name = f"{me.first_name or me.username} Admin"
        
        report = (
            "📊 <b>ПОЛНЫЙ ОТЧЕТ О СОСТОЯНИИ СИСТЕМЫ</b>\n\n"
            f"🤖 <b>Бот:</b> {html.escape(bot_display_name)}\n\n"
            "1️⃣ <b>Переменные окружения (.env):</b>\n"
            f"   • TG_BOT_TOKEN: {'✅ Заполнен' if bool(TELEGRAM_BOT_TOKEN) else '❌ Пуст'}\n"
            f"   • TG_CHANNEL_ID: {'✅ Заполнен' if bool(TELEGRAM_CHANNEL_ID) else '❌ Пуст'} (<code>{html.escape(str(TELEGRAM_CHANNEL_ID))}</code>)\n"
            f"   • DISCORD_WEBHOOK_URL: {'✅ Заполнен' if bool(DISCORD_WEBHOOK_URL) else '❌ Пуст'}\n\n"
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
            f"   • {'✅ <b>БОТ ЯВЛЯЕТСЯ АДМИНИСТРАТОРОМ (ГОТОВ К РАБОТЕ)</b>' if status_ok else '❌ <b>БОТ НЕ ЯВЛЯЕТСЯ АДМИНИСТРАТОРОМ!</b>'}\n"
        )
        await callback.message.edit_text(report, parse_mode="HTML", reply_markup=get_test_keyboard())
    except Exception as e:
        await callback.message.edit_text(f"❌ Ошибка при сборе отчета:\n<code>{html.escape(str(e))}</code>", parse_mode="HTML", reply_markup=get_test_keyboard())