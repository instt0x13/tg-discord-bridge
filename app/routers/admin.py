import logging
from aiogram import Router, F, types
from aiogram.filters import Command, BaseFilter
from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardRemove,
)
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from pydantic import ValidationError

from app.config import clear_admin_otp, get_admin_otp, settings
from app.actions.admin import (
    ChatLookupFailedError,
    ChatResolutionError,
    InvalidChatFormatError,
    get_chat_id,
    build_diagnostics_text,
    send_test_discord,
    send_test_telegram,
)

router = Router()

# ==========================================
# 🔒 ГЛОБАЛЬНАЯ ЗАЩИТА РОУТЕРА С OTP
# ==========================================
class IsAdminFilter(BaseFilter):
    async def __call__(self, event: types.Message | types.CallbackQuery) -> bool:
        if settings.admin_user_id is not None:
            return event.from_user.id == settings.admin_user_id
        
        otp = get_admin_otp()
        if not otp:
            return False

        if isinstance(event, types.Message) and event.text:
            text = event.text.strip()
            if text == f"/admin {otp}":
                return True
        
        return False

router.message.filter(IsAdminFilter())
router.callback_query.filter(IsAdminFilter())
# ==========================================

class AdminStates(StatesGroup):
    waiting_for_chat_id = State()
    waiting_for_webhook = State()

def get_main_keyboard() -> ReplyKeyboardMarkup:
    """Основная клавиатура админки"""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="⚙️ Настройки и диагностика")],
            [KeyboardButton(text="📩 Тест Telegram"), KeyboardButton(text="🎯 Тест Discord")]
        ],
        resize_keyboard=True,
        input_field_placeholder="Выберите действие..."
    )

def get_diagnostics_inline_keyboard() -> InlineKeyboardMarkup:
    """Inline-клавиатура для интерактивного изменения настроек"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📝 Изменить ID чата", callback_data="admin_set_chat_id")],
        [InlineKeyboardButton(text="🔗 Изменить Discord Webhook", callback_data="admin_set_webhook")],
        [InlineKeyboardButton(text="🔄 Обновить статус", callback_data="admin_diagnostics_refresh")]
    ])

@router.message(Command("admin"))
async def cmd_admin(message: types.Message):
    if settings.admin_user_id is None:
        otp = get_admin_otp()
        text = message.text.strip()
        
        if otp and text == f"/admin {otp}":
            settings.admin_user_id = message.from_user.id
            clear_admin_otp()
            
            await message.answer(
                "✅ <b>ПОЗДРАВЛЯЮ!</b>\n"
                "Ты успешно прошел аутентификацию и теперь администратор этого бота. 😎\n",
                parse_mode="HTML"
            )
        else:
            logging.error("❌ Неверный пароль активации.")
            return

    await message.answer(
        f"🛠 <b>Панель управления</b>\n\n"
        f"Выберите действие из меню ниже:",
        reply_markup=get_main_keyboard(),
        parse_mode="HTML"
    )

@router.message(F.text == "⚙️ Настройки и диагностика")
async def show_diagnostics(message: types.Message):
    text = await build_diagnostics_text(message.bot)
    await message.answer(text, reply_markup=get_diagnostics_inline_keyboard(), parse_mode="HTML")

@router.callback_query(F.data == "admin_diagnostics_refresh")
async def refresh_diagnostics(callback: types.CallbackQuery):
    await callback.answer("Обновляю данные...")
    text = await build_diagnostics_text(callback.bot)
    await callback.message.edit_text(text, reply_markup=get_diagnostics_inline_keyboard(), parse_mode="HTML")

@router.callback_query(F.data == "admin_set_chat_id")
async def start_set_chat_id(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer("Ожидаю данные...")
    await callback.message.edit_text(
        "📝 <b>Ввод ID чата/канала</b>\n\n"
        "Отправь мне:\n"
        "1. Ссылку <code>https://t.me/c/1234567890/123 | https://t.me/username/123</code>\n"
        "2. Юзернейм <code>@username | username</code>\n"
        "3. Можно код <code>-1001234567890</code>\n"
        "4. Или просто <b>пересланное сообщение</b> из нужного чата.\n\n"
        "Чтобы отменить, нажми /admin",
        reply_markup=None,
        parse_mode="HTML"
    )
    await state.set_state(AdminStates.waiting_for_chat_id)

@router.message(AdminStates.waiting_for_chat_id)
async def process_set_chat_id(message: types.Message, state: FSMContext):
    try:
        new_chat_id = await get_chat_id(message)
    except InvalidChatFormatError:
        await message.answer(
            "⚠️ Не удалось распознать формат.\n"
            "Пришлите:\n"
            "• ссылку вида <code>t.me/channel</code> или <code>t.me/c/123456/1</code>\n"
            "• <code>@username</code>\n"
            "• числовой ID (например, <code>-1001234567890</code>)\n"
            "• или перешлите сообщение из канала.\n\n"
            "<i>Примечание: invite-ссылки (<code>+</code> / <code>joinchat</code>) напрямую не разбираются.</i>",
            parse_mode="HTML",
        )
        return
    except ChatLookupFailedError as exc:
        await message.answer(
            f"❌ Не удалось получить ID для <code>{exc.target}</code> через Telegram API.\n"
            "Возможные причины:\n"
            "1. Канал/чат не существует или к нему нет доступа.\n"
            "2. Для приватного канала бот должен быть в нём или нужен пересланный пост.\n"
            "Попробуйте переслать любое сообщение из этого канала.",
            parse_mode="HTML",
        )
        return
    except ChatResolutionError:
        await message.answer(
            "❌ Не удалось определить ID чата. Попробуйте переслать сообщение из канала.",
            parse_mode="HTML",
        )
        return

    settings.tg_channel_id = new_chat_id
    await state.clear()

    await message.answer(
        f"✅ Сохранено! Новый ID чата: <code>{new_chat_id}</code>",
        parse_mode="HTML",
    )

    diag_text = await build_diagnostics_text(message.bot)
    await message.answer(
        diag_text,
        reply_markup=get_diagnostics_inline_keyboard(),
        parse_mode="HTML",
    )

@router.callback_query(F.data == "admin_set_webhook")
async def start_set_webhook(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer("Ожидаю ссылку...")
    await callback.message.edit_text(
        "🔗 <b>Ввод Discord Webhook URL</b>\n\n"
        "Отправь мне полную ссылку на вебхук Discord.\n"
        "Пример: `https://discord.com/api/webhooks/123456789/abcdefg...`\n\n"
        "Чтобы отменить, нажми /admin",
        reply_markup=None,
        parse_mode="HTML"
    )
    await state.set_state(AdminStates.waiting_for_webhook)

@router.message(AdminStates.waiting_for_webhook)
async def process_set_webhook(message: types.Message, state: FSMContext):
    if not message.text:
        await message.answer("⚠️ Я жду текстовую ссылку. Отправь URL вебхука.")
        return

    url = message.text.strip()
    try:
        # Пытаемся присвоить, Pydantic сам валидирует это как HttpUrl
        settings.discord_webhook_url = url
        await message.answer(f"✅ Webhook успешно сохранен и провалидирован!\n<code>{url}</code>", parse_mode="HTML")
    except ValidationError:
        await message.answer(
            "❌ <b>Ошибка валидации!</b>\n"
            "Эта ссылка не похожа на настоящий Discord Webhook URL.\n"
            "Убедись, что она начинается с `https://discord.com/api/webhooks/` или `https://discordapp.com/api/webhooks/`",
            parse_mode="HTML"
        )
    
    await state.clear()
    text = await build_diagnostics_text(message.bot)
    await message.answer(text, reply_markup=get_diagnostics_inline_keyboard(), parse_mode="HTML")

@router.message(F.text == "📩 Тест Telegram")
async def test_tg(message: types.Message):
    await message.answer("⏳ Отправляю тестовое сообщение в Telegram...", reply_markup=ReplyKeyboardRemove())
    text = await send_test_telegram(message.bot)
    await message.answer(text, parse_mode="HTML", reply_markup=get_main_keyboard())

@router.message(F.text == "🎯 Тест Discord")
async def test_discord(message: types.Message):
    await message.answer("⏳ Отправляю тестовое сообщение в Discord...", reply_markup=ReplyKeyboardRemove())
    text = await send_test_discord(message.bot)
    await message.answer(text, parse_mode="HTML", reply_markup=get_main_keyboard())