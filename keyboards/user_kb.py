from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder


def main_menu_kb(is_admin: bool = False) -> ReplyKeyboardMarkup:
    rows = [
        [KeyboardButton(text="🍕 Меню"), KeyboardButton(text="🛒 Корзина")],
        [KeyboardButton(text="📦 Мои заказы"), KeyboardButton(text="ℹ️ О заведении")],
    ]
    if is_admin:
        rows.append([KeyboardButton(text="⚙️ Панель управления")])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def categories_kb(categories: list[str]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for cat in categories:
        builder.button(text=cat, callback_data=f"cat:{cat}")
    builder.adjust(2)
    return builder.as_markup()


def items_kb(items: list[dict]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for item in items:
        price_fmt = f"{item['price']:,}".replace(",", " ")
        builder.button(
            text=f"+ {item['name']} — {price_fmt} сум",
            callback_data=f"add:{item['id']}",
        )
    builder.button(text="⬅️ К категориям", callback_data="back_categories")
    builder.button(text="🛒 Перейти в корзину", callback_data="open_cart")
    builder.adjust(1)
    return builder.as_markup()


def cart_kb(cart_items: list[dict]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for entry in cart_items:
        item_id = entry["id"]
        builder.row(
            InlineKeyboardButton(text="➖", callback_data=f"cart_dec:{item_id}"),
            InlineKeyboardButton(text=f"{entry['name']} ({entry['qty']} шт.)", callback_data="noop"),
            InlineKeyboardButton(text="➕", callback_data=f"cart_inc:{item_id}"),
        )
    builder.row(
        InlineKeyboardButton(text="🗑 Очистить", callback_data="cart_clear"),
        InlineKeyboardButton(text="✅ Оформить заказ", callback_data="checkout"),
    )
    return builder.as_markup()


def cancel_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="❌ Отмена")]],
        resize_keyboard=True,
    )


def phone_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📱 Отправить контакт", request_contact=True)],
            [KeyboardButton(text="❌ Отмена")],
        ],
        resize_keyboard=True,
    )


def address_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📍 Отправить геолокацию", request_location=True)],
            [KeyboardButton(text="❌ Отмена")],
        ],
        resize_keyboard=True,
    )


def promo_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Пропустить")],
            [KeyboardButton(text="❌ Отмена")],
        ],
        resize_keyboard=True,
    )


def payment_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="💵 Наличные курьеру", callback_data="pay:Наличные")
    builder.button(text="💳 Банковская карта", callback_data="pay:Карта")
    builder.button(text="📱 Click / Payme", callback_data="pay:Click / Payme")
    builder.adjust(1)
    return builder.as_markup()


def confirm_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Подтвердить заказ", callback_data="confirm_order")
    builder.button(text="❌ Отменить", callback_data="cancel_order")
    builder.adjust(1)
    return builder.as_markup()