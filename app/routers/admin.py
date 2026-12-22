import html
from aiogram import Router, F, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from app.config import settings
from app.actions.admin import (
    build_full_report,
    check_channel_access,
    send_test_discord,
    send_test_telegram,
)

router = Router()

# Строгий фильтр: роутер реагирует ТОЛЬКО на сообщения и колбэки от админа
router.message.filter(F.from_user.id == settings.admin_user_id)
router.callback_query.filter(F.from_user.id == settings.admin_user_id)

def get_test_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔍 Проверить доступ и права", callback_data="test_access")],
        [InlineKeyboardButton(text="📩 Тест сообщения в Telegram", callback_data="test_tg")],
        [InlineKeyboardButton(text="🎯 Тест сообщения в Discord", callback_data="test_discord")],
        [InlineKeyboardButton(text="📊 Полный отчет", callback_data="test_full")]
    ])

@router.message(Command("admin"))
async def cmd_admin(message: types.Message):
    me = await message.bot.get_me()
    bot_display_name = f"{me.first_name or me.username} (Admin)"

    await message.answer(
        f"🛠 <b>Панель управления: {html.escape(bot_display_name)}</b>\n\n"
        "Выберите действие для диагностики:",
        reply_markup=get_test_keyboard(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "test_access")
async def test_access(callback: types.CallbackQuery):
    await callback.answer("Проверяю доступ...")
    text = await check_channel_access(callback.bot)
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=get_test_keyboard())


@router.callback_query(F.data == "test_tg")
async def test_tg(callback: types.CallbackQuery):
    await callback.answer("Отправляю тест в Telegram...")
    text = await send_test_telegram(callback.bot)
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=get_test_keyboard())


@router.callback_query(F.data == "test_discord")
async def test_discord(callback: types.CallbackQuery):
    await callback.answer("Отправляю тест в Discord...")
    text = await send_test_discord(callback.bot)
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=get_test_keyboard())


@router.callback_query(F.data == "test_full")
async def test_full(callback: types.CallbackQuery):
    await callback.answer("Собираю полный отчет...")
    report = await build_full_report(callback.bot)
    await callback.message.edit_text(report, parse_mode="HTML", reply_markup=get_test_keyboard())