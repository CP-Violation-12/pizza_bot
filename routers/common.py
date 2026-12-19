from aiogram import Router, F
from aiogram.filters import CommandStart, Command, StateFilter
from aiogram.types import Message
from aiogram.fsm.context import FSMContext

from config import ADMIN_IDS
from database.db import Database
from keyboards.user_kb import main_menu_kb

common_router = Router()


@common_router.message(CommandStart())
async def cmd_start(message: Message, db: Database, state: FSMContext):
    await state.set_state(None)

    user = message.from_user
    db.save_client(user.id, user.username, user.full_name)

    is_admin = user.id in ADMIN_IDS
    await message.answer(
        f"Добро пожаловать в Los Pollos Hermanos Pizza, {user.full_name}.\n\n"
        "Мы готовим фирменную пиццу, блюда из курицы и напитки по единым стандартам качества.\n"
        "Используйте меню ниже для выбора блюд и оформления доставки.",
        reply_markup=main_menu_kb(is_admin),
    )


@common_router.message(Command("help"))
@common_router.message(F.text == "ℹ️ О заведении")
async def cmd_about(message: Message):
    await message.answer(
        "<b>Los Pollos Hermanos Pizza</b>\n\n"
        "• Время работы: ежедневно с 10:00 до 23:00\n"
        "• Среднее время доставки: 35–45 минут\n"
        "• Команды: /start — главное меню, /help — справка\n\n"
        "Для заказа выберите блюда в разделе «🍕 Меню» и перейдите в «🛒 Корзина».",
        parse_mode="HTML",
    )


@common_router.message(StateFilter("*"), F.text == "❌ Отмена")
async def cancel_any_state(message: Message, state: FSMContext):
    await state.set_state(None)
    is_admin = message.from_user.id in ADMIN_IDS
    await message.answer("Действие отменено.", reply_markup=main_menu_kb(is_admin))