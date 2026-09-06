from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery
from bot.keyboards.start import get_language_keyboard, get_main_menu_keyboard

router = Router()

@router.message(CommandStart())
async def cmd_start(message: Message):
    """
    Handle /start command.
    Prompt user to select language first.
    """
    first_name = message.from_user.first_name if message.from_user else "Foydalanuvchi"
    text = (
        f"Assalomu alaykum, {first_name}!\n"
        f"Stadion Chirchiq botiga xush kelibsiz.\n\n"
        f"Iltimos, muloqot tilini tanlang:\n"
        f"Пожалуйста, выберите язык общения:"
    )
    await message.answer(text, reply_markup=get_language_keyboard())


@router.callback_query(F.data.startswith("lang_"))
async def handle_language_choice(callback: CallbackQuery):
    """Handle language selection button clicks"""
    lang = callback.data.split("_")[1] # 'uz' or 'ru'
    
    if lang == 'ru':
        welcome_text = (
            "🇷🇺 Язык успешно выбран: Русский!\n\n"
            "С помощью нашего сервиса вы можете легко находить, просматривать "
            "и бронировать футбольные стадионы в городе Чирчик.\n\n"
            "Нажмите кнопку ниже, чтобы открыть приложение:"
        )
    else:
        welcome_text = (
            "🇺🇿 Tanlangan til: O'zbekcha!\n\n"
            "Bizning xizmatimiz orqali siz Chirchiq shahridagi barcha futbol "
            "maydonlarini ko'rishingiz, bo'sh vaqtlarni tekshirishingiz va online band qilishingiz mumkin.\n\n"
            "Ilovani ochish uchun quyidagi tugmani bosing:"
        )

    await callback.message.edit_text(
        welcome_text,
        reply_markup=get_main_menu_keyboard(lang=lang)
    )
    await callback.answer()


@router.callback_query(F.data == "change_language")
async def handle_change_language(callback: CallbackQuery):
    """Allow user to switch language"""
    text = (
        "Tilni tanlang / Выберите язык:"
    )
    await callback.message.edit_text(text, reply_markup=get_language_keyboard())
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
        "ℹ️ <b>Помощь</b>\n"
        "• Бронирование стадионов через Mini App\n"
        "• Оплата через Click и Payme\n"
        "• /start - Перезапуск бота"
    )
    await message.answer(help_text, parse_mode="HTML")
