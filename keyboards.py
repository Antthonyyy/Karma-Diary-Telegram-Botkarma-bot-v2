"""
Клавиатуры бота - aiogram 3.x style
Использует InlineKeyboardBuilder для гибкого создания клавиатур
"""

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

import texts


def get_main_menu_keyboard() -> InlineKeyboardMarkup:
    """Главное меню"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text=texts.BTN_MY_DIARY, callback_data="my_diary"),
        InlineKeyboardButton(text=texts.BTN_SETTINGS, callback_data="settings")
    )
    builder.row(
        InlineKeyboardButton(text=texts.BTN_PROFILE, callback_data="profile"),
        InlineKeyboardButton(text=texts.BTN_HELP, callback_data="help")
    )
    
    return builder.as_markup()


def get_payment_keyboard(payment_url: str) -> InlineKeyboardMarkup:
    """Кнопка оплаты"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text=texts.BTN_PAY_SUBSCRIPTION, url=payment_url)
    )
    return builder.as_markup()


def get_instruction_keyboard() -> InlineKeyboardMarkup:
    """Кнопка просмотра инструкции"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text=texts.BTN_WATCH_INSTRUCTION, url=texts.INSTRUCTION_URL)
    )
    return builder.as_markup()


def get_continue_keyboard() -> InlineKeyboardMarkup:
    """Кнопки после инструкции"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text=texts.BTN_SETUP_REMINDERS, callback_data="setup_reminders")
    )
    builder.row(
        InlineKeyboardButton(text=texts.BTN_MAIN_MENU, callback_data="main_menu")
    )
    return builder.as_markup()


def get_reminder_frequency_keyboard() -> InlineKeyboardMarkup:
    """Выбор частоты напоминаний"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text=texts.BTN_EVERY_2H, callback_data="interval_2"),
        InlineKeyboardButton(text=texts.BTN_EVERY_3H, callback_data="interval_3")
    )
    builder.row(
        InlineKeyboardButton(text=texts.BTN_EVERY_4H, callback_data="interval_4"),
        InlineKeyboardButton(text=texts.BTN_DAILY, callback_data="frequency_daily")
    )
    builder.row(
        InlineKeyboardButton(text=texts.BTN_BACK, callback_data="main_menu")
    )
    
    return builder.as_markup()


def get_time_selection_keyboard() -> InlineKeyboardMarkup:
    """Выбор времени для ежедневных напоминаний"""
    builder = InlineKeyboardBuilder()
    
    # Генерируем кнопки с 8:00 до 21:00
    times = [f"{hour:02d}:00" for hour in range(8, 22)]
    
    for time in times:
        builder.button(
            text=time,
            callback_data=f"daily_time_{time}"
        )
    
    # Размещаем по 4 кнопки в ряд
    builder.adjust(4)
    
    # Добавляем кнопку "Назад"
    builder.row(
        InlineKeyboardButton(text=texts.BTN_BACK, callback_data="setup_reminders")
    )
    
    return builder.as_markup()


def get_settings_keyboard(is_active: bool) -> InlineKeyboardMarkup:
    """Меню настроек"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(
            text=texts.BTN_CHANGE_REMINDERS,
            callback_data="setup_reminders"
        )
    )
    
    toggle_text = texts.BTN_TOGGLE_OFF if is_active else texts.BTN_TOGGLE_ON
    builder.row(
        InlineKeyboardButton(text=toggle_text, callback_data="toggle_notifications")
    )
    
    builder.row(
        InlineKeyboardButton(text=texts.BTN_BACK, callback_data="main_menu")
    )
    
    return builder.as_markup()


def get_diary_menu_keyboard() -> InlineKeyboardMarkup:
    """Меню дневника"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text=texts.BTN_NEW_ENTRY, callback_data="write_pluses")
    )
    builder.row(
        InlineKeyboardButton(text=texts.BTN_HISTORY, callback_data="view_history")
    )
    builder.row(
        InlineKeyboardButton(text=texts.BTN_BACK, callback_data="main_menu")
    )
    
    return builder.as_markup()


def get_principle_keyboard(principle_url: str) -> InlineKeyboardMarkup:
    """Клавиатура для принципа дня"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text=texts.BTN_EXAMPLES, url=principle_url)
    )
    builder.row(
        InlineKeyboardButton(text=texts.BTN_WRITE_DIARY, callback_data="write_pluses")
    )
    
    return builder.as_markup()


def get_reminder_keyboard(principle_url: str) -> InlineKeyboardMarkup:
    """Клавиатура для напоминания"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text=texts.BTN_EXAMPLES, url=principle_url)
    )
    builder.row(
        InlineKeyboardButton(text=texts.BTN_WRITE_DIARY, callback_data="write_pluses")
    )
    
    return builder.as_markup()


def get_skip_keyboard(callback_data: str) -> InlineKeyboardMarkup:
    """Кнопка пропуска"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text=texts.BTN_SKIP, callback_data=callback_data)
    )
    return builder.as_markup()


def get_profile_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура профиля"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text=texts.BTN_SETTINGS, callback_data="settings")
    )
    builder.row(
        InlineKeyboardButton(text=texts.BTN_BACK, callback_data="main_menu")
    )
    return builder.as_markup()
