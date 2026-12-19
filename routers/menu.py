from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from database.db import Database
from keyboards.user_kb import categories_kb, items_kb, cart_kb

menu_router = Router()


def _build_cart_view(db: Database, cart: dict) -> tuple[str, list[dict]]:
    lines = ["<b>Ваша корзина:</b>\n"]
    resolved = []
    total = 0

    for raw_id, qty in cart.items():
        item = db.get_item_by_id(int(raw_id))
        if not item or qty <= 0:
            continue
        subtotal = item["price"] * qty
        total += subtotal
        price_fmt = f"{subtotal:,}".replace(",", " ")
        lines.append(f"• {item['name']} × {qty} = {price_fmt} сум")
        resolved.append({"id": item["id"], "name": item["name"], "qty": qty})

    total_fmt = f"{total:,}".replace(",", " ")
    lines.append(f"\n<b>Итого: {total_fmt} сум</b>")
    return "\n".join(lines), resolved


@menu_router.message(F.text == "🍕 Меню")
async def show_categories(message: Message, db: Database):
    categories = db.get_categories()
    if not categories:
        await message.answer("Меню временно пусто.")
        return
    await message.answer("Выберите категорию:", reply_markup=categories_kb(categories))


@menu_router.callback_query(F.data == "back_categories")
async def back_to_categories(call: CallbackQuery, db: Database):
    categories = db.get_categories()
    await call.message.edit_text("Выберите категорию:", reply_markup=categories_kb(categories))
    await call.answer()


@menu_router.callback_query(F.data.startswith("cat:"))
async def show_category_items(call: CallbackQuery, db: Database):
    category = call.data.split(":", 1)[1]
    items = db.get_menu_by_category(category)

    if not items:
        await call.answer("В этой категории сейчас нет доступных позиций.", show_alert=True)
        return

    text_lines = [f"<b>Категория: {category}</b>\n"]
    for item in items:
        price_fmt = f"{item['price']:,}".replace(",", " ")
        text_lines.append(f"• <b>{item['name']}</b> — {price_fmt} сум\n  <i>{item['description']}</i>")

    await call.message.edit_text(
        "\n".join(text_lines),
        reply_markup=items_kb(items),
        parse_mode="HTML",
    )
    await call.answer()


@menu_router.callback_query(F.data.startswith("add:"))
async def add_to_cart(call: CallbackQuery, db: Database, state: FSMContext):
    item_id = call.data.split(":", 1)[1]
    item = db.get_item_by_id(int(item_id))
    if not item or not item["is_available"]:
        await call.answer("Товар временно недоступен.", show_alert=True)
        return

    data = await state.get_data()
    cart = dict(data.get("cart", {}))
    cart[item_id] = cart.get(item_id, 0) + 1
    await state.update_data(cart=cart)

    await call.answer(f"Добавлено: {item['name']} (в корзине: {cart[item_id]} шт.)")


@menu_router.message(F.text == "🛒 Корзина")
async def show_cart_msg(message: Message, db: Database, state: FSMContext):
    data = await state.get_data()
    cart = data.get("cart", {})
    text, resolved = _build_cart_view(db, cart)

    if not resolved:
        await message.answer("Корзина пуста. Выберите блюда в разделе «🍕 Меню».")
        return

    await message.answer(text, reply_markup=cart_kb(resolved), parse_mode="HTML")


@menu_router.callback_query(F.data == "open_cart")
async def show_cart_call(call: CallbackQuery, db: Database, state: FSMContext):
    data = await state.get_data()
    cart = data.get("cart", {})
    text, resolved = _build_cart_view(db, cart)

    if not resolved:
        await call.answer("Корзина пуста.", show_alert=True)
        return

    await call.message.edit_text(text, reply_markup=cart_kb(resolved), parse_mode="HTML")
    await call.answer()


@menu_router.callback_query(F.data.startswith("cart_inc:") | F.data.startswith("cart_dec:"))
async def change_cart_qty(call: CallbackQuery, db: Database, state: FSMContext):
    action, item_id = call.data.split(":", 1)
    data = await state.get_data()
    cart = dict(data.get("cart", {}))

    current = cart.get(item_id, 0)
    if action == "cart_inc":
        cart[item_id] = current + 1
    else:
        if current <= 1:
            cart.pop(item_id, None)
        else:
            cart[item_id] = current - 1

    await state.update_data(cart=cart)
    text, resolved = _build_cart_view(db, cart)

    if not resolved:
        await call.message.edit_text("Корзина пуста.")
    else:
        await call.message.edit_text(text, reply_markup=cart_kb(resolved), parse_mode="HTML")
    await call.answer()


@menu_router.callback_query(F.data == "cart_clear")
async def clear_cart(call: CallbackQuery, state: FSMContext):
    await state.update_data(cart={})
    await call.message.edit_text("Корзина очищена.")
    await call.answer()


@menu_router.callback_query(F.data == "noop")
async def ignore_noop(call: CallbackQuery):
    await call.answer()


@menu_router.message(F.text == "📦 Мои заказы")
async def my_orders(message: Message, db: Database):
    orders = db.get_client_orders(message.from_user.id)
    if not orders:
        await message.answer("У вас пока нет оформленных заказов.")
        return

    lines = ["<b>Ваши последние заказы:</b>\n"]
    for o in orders:
        price_fmt = f"{o['total_price']:,}".replace(",", " ")
        lines.append(
            f"• <b>Заказ #{o['id']}</b> — {o['status']}\n"
            f"  Сумма: {price_fmt} сум | Адрес: {o['address']}"
        )
    await message.answer("\n".join(lines), parse_mode="HTML")
