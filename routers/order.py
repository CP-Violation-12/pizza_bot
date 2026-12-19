import re
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, ReplyKeyboardRemove
from aiogram.fsm.context import FSMContext

from config import ADMIN_IDS
from database.db import Database
from states.order_states import OrderState
from keyboards.user_kb import (
    cancel_kb,
    phone_kb,
    address_kb,
    promo_kb,
    payment_kb,
    confirm_kb,
    main_menu_kb,
)

order_router = Router()

PROMO_CODES = {
    "SAYMYNAME": 10,
}


@order_router.callback_query(F.data == "checkout")
async def start_checkout(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    if not data.get("cart"):
        await call.answer("Корзина пуста.", show_alert=True)
        return

    await state.set_state(OrderState.waiting_for_name)
    await call.message.answer(
        "Оформление заказа (шаг 1 из 5).\nВведите ваше имя:",
        reply_markup=cancel_kb(),
    )
    await call.answer()


@order_router.message(OrderState.waiting_for_name, F.text)
async def process_name(message: Message, state: FSMContext):
    name = message.text.strip()
    if len(name) < 2:
        await message.answer("Пожалуйста, введите корректное имя (минимум 2 символа).")
        return

    await state.update_data(customer_name=name)
    await state.set_state(OrderState.waiting_for_phone)
    await message.answer(
        "Шаг 2 из 5.\nОтправьте ваш номер телефона (текстом или кнопкой ниже):",
        reply_markup=phone_kb(),
    )


@order_router.message(OrderState.waiting_for_phone, F.contact | F.text)
async def process_phone(message: Message, state: FSMContext):
    if message.contact:
        phone = message.contact.phone_number
    else:
        raw = message.text.strip()
        digits = re.sub(r"\D", "", raw)
        if len(digits) < 9:
            await message.answer("Некорректный номер. Введите номер полностью (например, +998901234567):")
            return
        phone = raw

    await state.update_data(phone=phone)
    await state.set_state(OrderState.waiting_for_address)
    await message.answer(
        "Шаг 3 из 5.\nУкажите адрес доставки или отправьте геолокацию:",
        reply_markup=address_kb(),
    )


@order_router.message(OrderState.waiting_for_address, F.location | F.text)
async def process_address(message: Message, state: FSMContext):
    if message.location:
        lat = message.location.latitude
        lon = message.location.longitude
        address = f"Геолокация: {lat:.5f}, {lon:.5f}"
    else:
        address = message.text.strip()
        if len(address) < 5:
            await message.answer("Пожалуйста, укажите более подробный адрес (улица, дом, ориентир).")
            return

    await state.update_data(address=address)
    await state.set_state(OrderState.waiting_for_promo)
    await message.answer(
        "Шаг 4 из 5.\nЕсли у вас есть промокод, введите его сейчас или нажмите «Пропустить»:",
        reply_markup=promo_kb(),
    )


@order_router.message(OrderState.waiting_for_promo, F.text)
async def process_promo(message: Message, state: FSMContext):
    text = message.text.strip()
    discount = 0

    if text.lower() != "пропустить":
        code = text.upper()
        if code in PROMO_CODES:
            discount = PROMO_CODES[code]
            await message.answer(
                f"Промокод {code} активирован. Ваша скидка: {discount}%.",
                reply_markup=ReplyKeyboardRemove(),
            )
        else:
            await message.answer("Промокод не найден. Попробуйте другой или нажмите «Пропустить».")
            return
    else:
        await message.answer("Переходим к выбору оплаты.", reply_markup=ReplyKeyboardRemove())

    await state.update_data(discount=discount)
    await state.set_state(OrderState.waiting_for_payment)
    await message.answer(
        "Шаг 5 из 5.\nВыберите способ оплаты:",
        reply_markup=payment_kb(),
    )


@order_router.callback_query(OrderState.waiting_for_payment, F.data.startswith("pay:"))
async def process_payment(call: CallbackQuery, db: Database, state: FSMContext):
    payment_method = call.data.split(":", 1)[1]
    await state.update_data(payment_method=payment_method)
    data = await state.get_data()

    cart = data.get("cart", {})
    discount = data.get("discount", 0)
    subtotal = 0
    item_lines = []

    for raw_id, qty in cart.items():
        item = db.get_item_by_id(int(raw_id))
        if item and qty > 0:
            line_sum = item["price"] * qty
            subtotal += line_sum
            item_lines.append(f"• {item['name']} × {qty}")

    total = subtotal - int(subtotal * discount / 100)
    total_fmt = f"{total:,}".replace(",", " ")

    summary = (
        "<b>Проверьте данные заказа:</b>\n\n"
        f"👤 Имя: {data['customer_name']}\n"
        f"📞 Телефон: {data['phone']}\n"
        f"📍 Адрес: {data['address']}\n"
        f"💳 Оплата: {payment_method}\n"
        f"🎟 Скидка: {discount}%\n\n"
        "<b>Состав:</b>\n" + "\n".join(item_lines) +
        f"\n\n<b>К оплате: {total_fmt} сум</b>"
    )

    await state.set_state(OrderState.waiting_for_confirm)
    await call.message.edit_text(summary, reply_markup=confirm_kb(), parse_mode="HTML")
    await call.answer()


@order_router.callback_query(OrderState.waiting_for_confirm, F.data == "confirm_order")
async def confirm_order(call: CallbackQuery, db: Database, state: FSMContext, bot: Bot):
    data = await state.get_data()
    raw_cart = data.get("cart", {})
    cart = {int(k): int(v) for k, v in raw_cart.items()}

    order_id, total_price = db.create_order(
        client_id=call.from_user.id,
        customer_name=data["customer_name"],
        phone=data["phone"],
        address=data["address"],
        payment_method=data["payment_method"],
        cart=cart,
        discount_percent=data.get("discount", 0),
    )
    db.update_client_phone(call.from_user.id, data["phone"])
    await state.clear()

    is_admin = call.from_user.id in ADMIN_IDS
    price_fmt = f"{total_price:,}".replace(",", " ")

    await call.message.edit_text(
        f"✅ <b>Заказ #{order_id} успешно оформлен!</b>\n"
        f"Сумма к оплате: {price_fmt} сум.\n"
        "Оператор и кухня уже получили заявку.",
        parse_mode="HTML",
    )
    await call.message.answer("Возврат в главное меню:", reply_markup=main_menu_kb(is_admin))

    for admin_id in ADMIN_IDS:
        try:
            await bot.send_message(
                admin_id,
                f"🔔 <b>Новый заказ #{order_id}</b>\n"
                f"Клиент: {data['customer_name']} ({data['phone']})\n"
                f"Адрес: {data['address']}\n"
                f"Оплата: {data['payment_method']}\n"
                f"Сумма: {price_fmt} сум",
                parse_mode="HTML",
            )
        except Exception:
            pass

    await call.answer()


@order_router.callback_query(OrderState.waiting_for_confirm, F.data == "cancel_order")
async def cancel_order_confirm(call: CallbackQuery, state: FSMContext):
    await state.set_state(None)
    is_admin = call.from_user.id in ADMIN_IDS
    await call.message.edit_text("Оформление заказа отменено. Товары остались в корзине.")
    await call.message.answer("Главное меню:", reply_markup=main_menu_kb(is_admin))
    await call.answer()
