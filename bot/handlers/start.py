from html import escape

from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery

from bot.config import is_admin
from bot.keyboards.start import (
    SUPPORTED_LANGUAGES,
    get_language_keyboard,
    get_main_menu_keyboard,
    is_webapp_url_valid,
)

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message):
    """
    Handle /start command.
    Prompt user to select language first.
    """
    first_name = message.from_user.first_name if message.from_user else "Foydalanuvchi"
    text = (
        # Ism HTML parse_mode'da xato bermasligi uchun escape qilinadi (masalan, "<", "&")
        f"Assalomu alaykum, {escape(first_name)}!\n"
        f"Stadion Chirchiq botiga xush kelibsiz.\n\n"
        f"Iltimos, muloqot tilini tanlang:\n"
        f"Пожалуйста, выберите язык общения:"
    )
    await message.answer(text, reply_markup=get_language_keyboard())


@router.callback_query(F.data.in_({f"lang_{code}" for code in SUPPORTED_LANGUAGES}))
async def handle_language_choice(callback: CallbackQuery):
    """Handle language selection button clicks"""
    lang = callback.data.removeprefix("lang_")  # 'uz' or 'ru'

    if lang == 'ru':
        welcome_text = (
            "🇷🇺 Язык успешно выбран: Русский!\n\n"
            "С помощью нашего сервиса вы можете легко находить, просматривать "
            "и бронировать футбольные стадионы в городе Чирчик.\n\n"
        )
        welcome_text += (
            "Нажмите кнопку ниже, чтобы открыть приложение:"
            if is_webapp_url_valid()
            else "⚠️ Мини-приложение временно недоступно."
        )
    else:
        welcome_text = (
            "🇺🇿 Tanlangan til: O'zbekcha!\n\n"
            "Bizning xizmatimiz orqali siz Chirchiq shahridagi barcha futbol "
            "maydonlarini ko'rishingiz, bo'sh vaqtlarni tekshirishingiz va online band qilishingiz mumkin.\n\n"
        )
        welcome_text += (
            "Ilovani ochish uchun quyidagi tugmani bosing:"
            if is_webapp_url_valid()
            else "⚠️ Mini App hozircha mavjud emas."
        )

    role = 'ADMIN' if is_admin(callback.from_user.id) else 'CUSTOMER'
    reply_markup = get_main_menu_keyboard(lang=lang, role=role)
    # Eski (48 soatdan oshgan) xabarlarni tahrirlab bo'lmaydi — u holda yangi xabar yuboramiz
    if isinstance(callback.message, Message):
        await callback.message.edit_text(welcome_text, reply_markup=reply_markup)
    else:
        await callback.bot.send_message(callback.from_user.id, welcome_text, reply_markup=reply_markup)
    await callback.answer()


@router.callback_query(F.data == "change_language")
async def handle_change_language(callback: CallbackQuery):
    """Allow user to switch language"""
    text = "Tilni tanlang / Выберите язык:"
    if isinstance(callback.message, Message):
        await callback.message.edit_text(text, reply_markup=get_language_keyboard())
    else:
        await callback.bot.send_message(callback.from_user.id, text, reply_markup=get_language_keyboard())
    await callback.answer()


@router.message(Command("help"))
async def cmd_help(message: Message):
    """Handle /help command"""
    help_text = (
        "ℹ️ <b>Stadion Chirchiq Yordam</b>\n\n"
        "• Mini App orqali stadionlarni bron qilish\n"
        "• Click va Payme orqali to'lov\n"
        "• /start - Botni qayta ishga tushirish\n"
        "• Savollar bo'yicha: @chirchiq_support\n\n"
        "ℹ️ <b>Помощь</b>\n\n"
        "• Бронирование стадионов через Mini App\n"
        "• Оплата через Click и Payme\n"
        "• /start - Перезапуск бота\n"
        "• По вопросам: @chirchiq_support"
    )
    await message.answer(help_text)


@router.message(Command("myid"))
async def cmd_my_id(message: Message):
    """Foydalanuvchiga o'z Telegram ID'sini ko'rsatadi (ADMIN_TELEGRAM_IDS ga qo'shish uchun)"""
    if not message.from_user:
        return
    user_id = message.from_user.id
    status = "✅ Siz adminsiz / Вы администратор" if is_admin(user_id) else "👤 Oddiy foydalanuvchi / Пользователь"
    await message.answer(f"🆔 Telegram ID: <code>{user_id}</code>\n{status}")
