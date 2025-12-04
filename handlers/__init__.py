"""
Модуль хендлеров бота
"""

from aiogram import Router

from .commands import router as commands_router
from .callbacks import router as callbacks_router
from .diary import router as diary_router


def get_all_routers() -> list[Router]:
    """Возвращает список всех роутеров"""
    return [
        commands_router,
        callbacks_router,
        diary_router,
    ]
