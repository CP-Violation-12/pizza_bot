from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from database.db import Database
from filters.is_admin import IsAdmin
from states.admin_states import AddMenuState
from keyboards.user_kb import cancel_kb, main_menu_kb
from keyboards.admin_kb import (
    admin_main_kb,
    admin_orders_kb,
    admin_order_actions_kb,
    admin_menu_kb,
    admin_categories_kb,
)

admin_router = Router()
admin_router.message.filter(IsAdmin())
admin_router.callback_query.filter(IsAdmin())


@admin_router.message(Command("admin"))
@admin_router.message(F.text == "⚙️ Панель управления")
async def open_admin_panel(message: Message):
    await message.answer(
        "<b>Панель управления Los Pollos Hermanos Pizza</b>\nВыберите раздел:",
        reply_markup=admin_main_kb(),
        parse_mode="HTML",
    )


@admin_router.callback_query(F.data == "adm_back")
async def back_to_admin(call: CallbackQuery):
    await call.message.edit_text(
        "<b>Панель управления Los Pollos Hermanos Pizza</b>\nВыберите раздел:",
        reply_markup=admin_main_kb(),
        parse_mode="HTML",
    )
    await call.answer()


@admin_router.callback_query(F.data == "adm_stats")
async def show_stats(call: CallbackQuery, db: Database):
    stats = db.get_stats()
    rev_fmt = f"{stats['total_revenue']:,}".replace(",", " ")
    avg_fmt = f"{stats['avg_check']:,}".replace(",", " ")

    await call.message.edit_text(
        "<b>Финансовые и операционные показатели:</b>\n\n"
        f"👥 Клиентов в базе: {stats['clients_count']}\n"
        f"📦 Выполнено/активно заказов: {stats['total_orders']}\n"
        f"💰 Общая выручка: {rev_fmt} сум\n"
        f"🧾 Средний чек: {avg_fmt} сум\n"
        f"🏆 Лидер продаж: {stats['top_item']}",
        reply_markup=admin_main_kb(),
        parse_mode="HTML",
    )
    await call.answer()


@admin_router.callback_query(F.data == "adm_orders")
async def list_orders(call: CallbackQuery, db: Database):
    orders = db.get_recent_orders(limit=10)
    if not orders:
        await call.answer("Заказов пока нет.", show_alert=True)
        return
    await call.message.edit_text("Последние 10 заказов:", reply_markup=admin_orders_kb(orders))
    await call.answer()


@admin_router.callback_query(F.data.startswith("adm_order:"))
async def inspect_order(call: CallbackQuery, db: Database):
    order_id = int(call.data.split(":", 1)[1])
    o = db.get_order_by_id(order_id)
    if not o:
        await call.answer("Заказ не найден.", show_alert=True)
        return

    items = db.get_order_items(order_id)
    items_str = "\n".join(f"• {i['name']} × {i['quantity']} ({i['price_at_order']} сум)" for i in items)
    price_fmt = f"{o['total_price']:,}".replace(",", " ")

    text = (
        f"<b>Заказ #{o['id']}</b> (Статус: {o['status']})\n\n"
        f"👤 Клиент: {o['customer_name']}\n"
        f"📞 Телефон: {o['phone']}\n"
        f"📍 Адрес: {o['address']}\n"
        f"💳 Оплата: {o['payment_method']} | Скидка: {o['discount']}%\n\n"
        f"<b>Позиции:</b>\n{items_str}\n\n"
        f"<b>Итого: {price_fmt} сум</b>"
    )
    await call.message.edit_text(
        text,
        reply_markup=admin_order_actions_kb(order_id),
        parse_mode="HTML",
    )
    await call.answer()


@admin_router.callback_query(F.data.startswith("adm_status:"))
async def change_order_status(call: CallbackQuery, db: Database, bot: Bot):
    _, raw_id, new_status = call.data.split(":", 2)
    order_id = int(raw_id)

    client_id = db.update_order_status(order_id, new_status)
    if client_id is None:
        await call.answer("Заказ не найден.", show_alert=True)
        return

    try:
        await bot.send_message(
            client_id,
            f"📢 Статус вашего заказа <b>#{order_id}</b> изменён: <b>{new_status}</b>",
            parse_mode="HTML",
        )
    except Exception:
        pass
    await call.answer(f"Статус заказа #{order_id}: {new_status}")
    orders = db.get_recent_orders(limit=10)
    await call.message.edit_text("Последние 10 заказов:", reply_markup=admin_orders_kb(orders))


@admin_router.callback_query(F.data == "adm_menu")
async def manage_menu(call: CallbackQuery, db: Database):
    items = db.get_all_menu()
    await call.message.edit_text(
        "Нажмите на позицию, чтобы включить или убрать из стоп-листа:",
        reply_markup=admin_menu_kb(items),
    )
    await call.answer()


@admin_router.callback_query(F.data.startswith("adm_toggle:"))
async def toggle_menu_item(call: CallbackQuery, db: Database):
    item_id = int(call.data.split(":", 1)[1])
    db.toggle_item(item_id)
    items = db.get_all_menu()
    await call.message.edit_text(
        "Нажмите на позицию, чтобы включить или убрать из стоп-листа:",
        reply_markup=admin_menu_kb(items),
    )
    await call.answer("Статус позиции обновлён.")


@admin_router.callback_query(F.data == "adm_add")
async def start_add_item(call: CallbackQuery, state: FSMContext):
    await state.set_state(AddMenuState.waiting_for_category)
    await call.message.edit_text("Выберите категорию для нового блюда:", reply_markup=admin_categories_kb())
    await call.answer()


@admin_router.callback_query(AddMenuState.waiting_for_category, F.data.startswith("adm_cat:"))
async def add_item_category(call: CallbackQuery, state: FSMContext):
    category = call.data.split(":", 1)[1]
    await state.update_data(new_category=category)
    await state.set_state(AddMenuState.waiting_for_name)
    await call.message.answer(f"Категория: {category}\nВведите название блюда:", reply_markup=cancel_kb())
    await call.answer()


@admin_router.message(AddMenuState.waiting_for_name, F.text)
async def add_item_name(message: Message, state: FSMContext):
    await state.update_data(new_name=message.text.strip())
    await state.set_state(AddMenuState.waiting_for_description)
    await message.answer("Введите описание и состав блюда:")


@admin_router.message(AddMenuState.waiting_for_description, F.text)
async def add_item_desc(message: Message, state: FSMContext):
    await state.update_data(new_desc=message.text.strip())
    await state.set_state(AddMenuState.waiting_for_price)
    await message.answer("Введите цену в сумах (только целое число, например 72000):")


@admin_router.message(AddMenuState.waiting_for_price, F.text)
async def add_item_price(message: Message, db: Database, state: FSMContext):
    raw_price = message.text.strip().replace(" ", "")
    if not raw_price.isdigit() or int(raw_price) <= 0:
        await message.answer("Введите корректную цену цифрами, больше нуля.")
        return

    data = await state.get_data()
    new_id = db.add_menu_item(
        category=data["new_category"],
        name=data["new_name"],
        description=data["new_desc"],
        price=int(raw_price),
    )
    await state.set_state(None)
    await message.answer(
        f"✅ Позиция «{data['new_name']}» (ID {new_id}) добавлена в меню.",
        reply_markup=main_menu_kb(is_admin=True),
    )