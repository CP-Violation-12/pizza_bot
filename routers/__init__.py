from aiogram import Router

from routers.common import common_router
from routers.admin import admin_router
from routers.menu import menu_router
from routers.order import order_router

main_router = Router()
main_router.include_router(common_router)
main_router.include_router(admin_router)
main_router.include_router(menu_router)
main_router.include_router(order_router)