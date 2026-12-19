from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def admin_main_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="📋 Заказы", callback_data="adm_orders")
    builder.button(text="➕ Добавить позицию", callback_data="adm_add")
    builder.button(text="🍽 Управление меню", callback_data="adm_menu")
    builder.button(text="📊 Статистика бизнеса", callback_data="adm_stats")
    builder.adjust(2)
    return builder.as_markup()


def admin_orders_kb(orders: list[dict]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for order in orders:
        price_fmt = f"{order['total_price']:,}".replace(",", " ")
        builder.button(
            text=f"#{order['id']} | {order['status']} | {price_fmt} сум",
            callback_data=f"adm_order:{order['id']}",
        )
    builder.button(text="⬅️ Назад", callback_data="adm_back")
    builder.adjust(1)
    return builder.as_markup()


def admin_order_actions_kb(order_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    statuses = ["Готовится", "В пути", "Доставлен", "Отменён"]
    for st in statuses:
        builder.button(text=st, callback_data=f"adm_status:{order_id}:{st}")
    builder.button(text="⬅️ К заказам", callback_data="adm_orders")
    builder.adjust(2, 2, 1)
    return builder.as_markup()


def admin_menu_kb(items: list[dict]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for item in items:
        mark = "✅" if item["is_available"] else "⛔"
        builder.button(
            text=f"{mark} {item['name']} ({item['price']} сум)",
            callback_data=f"adm_toggle:{item['id']}",
        )
    builder.button(text="⬅️ Назад", callback_data="adm_back")
    builder.adjust(1)
    return builder.as_markup()


def admin_categories_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for cat in ["Пиццы", "Закуски", "Напитки"]:
        builder.button(text=cat, callback_data=f"adm_cat:{cat}")
    builder.adjust(3)
    return builder.as_markup()