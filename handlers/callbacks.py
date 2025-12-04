"""
Обработчики callback кнопок
"""

import logging

from aiogram import Router, F
from aiogram.types import CallbackQuery

import texts
import keyboards as kb
import database as db
from wayforpay import create_payment_link
from utils import is_subscription_active, format_subscription_end
from config import config

logger = logging.getLogger(__name__)

router = Router(name="callbacks")


# ============== ГЛАВНОЕ МЕНЮ ==============

@router.callback_query(F.data == "main_menu")
async def callback_main_menu(callback: CallbackQuery):
    """Главное меню"""
    await callback.answer()
    await callback.message.answer(
        "📋 Головне меню:",
        reply_markup=kb.get_main_menu_keyboard()
    )


# ============== НАСТРОЙКИ НАПОМИНАНИЙ ==============

@router.callback_query(F.data == "setup_reminders")
async def callback_setup_reminders(callback: CallbackQuery):
    """Настройка напоминаний"""
    await callback.answer()
    await callback.message.answer(
        texts.SETTINGS_CHOOSE_FREQUENCY,
        parse_mode="Markdown",
        reply_markup=kb.get_reminder_frequency_keyboard()
    )


@router.callback_query(F.data.startswith("interval_"))
async def callback_set_interval(callback: CallbackQuery):
    """Установка интервала напоминаний"""
    await callback.answer()
    
    interval = callback.data.replace("interval_", "")
    user_id = callback.from_user.id
    
    await db.update_user_reminder_settings(user_id, f"every_{interval}", "08:00")
    
    await callback.message.answer(
        texts.SETTINGS_SAVED_INTERVAL.format(interval=interval),
        reply_markup=kb.get_main_menu_keyboard()
    )


@router.callback_query(F.data == "frequency_daily")
async def callback_frequency_daily(callback: CallbackQuery):
    """Выбор ежедневного времени"""
    await callback.answer()
    await callback.message.answer(
        texts.SETTINGS_CHOOSE_TIME,
        reply_markup=kb.get_time_selection_keyboard()
    )


@router.callback_query(F.data.startswith("daily_time_"))
async def callback_set_daily_time(callback: CallbackQuery):
    """Установка времени ежедневного напоминания"""
    await callback.answer()
    
    time_str = callback.data.replace("daily_time_", "")
    user_id = callback.from_user.id
    
    await db.update_user_reminder_settings(user_id, "daily", time_str)
    
    await callback.message.answer(
        texts.SETTINGS_SAVED_DAILY.format(time=time_str),
        reply_markup=kb.get_main_menu_keyboard()
    )


# ============== НАСТРОЙКИ ==============

@router.callback_query(F.data == "settings")
async def callback_settings(callback: CallbackQuery):
    """Меню настроек"""
    await callback.answer()
    
    user = await db.get_user(callback.from_user.id)
    if not user:
        await callback.message.answer(texts.USER_NOT_FOUND)
        return
    
    notif_type = user['notification_type']
    if notif_type.startswith('every_'):
        interval = notif_type.replace('every_', '')
        current_setting = f"кожні {interval} години"
    else:
        current_setting = f"щодня о {user['notification_time']}"
    
    await callback.message.answer(
        texts.SETTINGS_MENU.format(
            current_setting=current_setting,
            notifications_status="увімкнені 🔔" if user['is_active'] else "вимкнені 🔕"
        ),
        parse_mode="Markdown",
        reply_markup=kb.get_settings_keyboard(user['is_active'])
    )


@router.callback_query(F.data == "toggle_notifications")
async def callback_toggle_notifications(callback: CallbackQuery):
    """Переключение уведомлений"""
    await callback.answer()
    
    user = await db.get_user(callback.from_user.id)
    if not user:
        return
    
    new_state = not user['is_active']
    await db.set_user_active(callback.from_user.id, new_state)
    
    if new_state:
        await callback.message.answer(texts.NOTIFICATIONS_ENABLED)
    else:
        await callback.message.answer(texts.NOTIFICATIONS_DISABLED)
    
    # Обновляем меню настроек
    notif_type = user['notification_type']
    if notif_type.startswith('every_'):
        interval = notif_type.replace('every_', '')
        current_setting = f"кожні {interval} години"
    else:
        current_setting = f"щодня о {user['notification_time']}"
    
    await callback.message.answer(
        texts.SETTINGS_MENU.format(
            current_setting=current_setting,
            notifications_status="увімкнені 🔔" if new_state else "вимкнені 🔕"
        ),
        parse_mode="Markdown",
        reply_markup=kb.get_settings_keyboard(new_state)
    )


# ============== ПРОФІЛЬ ==============

@router.callback_query(F.data == "profile")
async def callback_profile(callback: CallbackQuery):
    """Профиль через callback"""
    await callback.answer()
    
    user = await db.get_user(callback.from_user.id)
    if not user:
        await callback.message.answer(texts.USER_NOT_FOUND)
        return
    
    notif_type = user['notification_type']
    if notif_type.startswith('every_'):
        interval = notif_type.replace('every_', '')
        notification_type = f"кожні {interval} години"
    else:
        notification_type = "щодня"
    
    await callback.message.answer(
        texts.PROFILE_TEMPLATE.format(
            first_name=user['first_name'],
            current_principle=user['current_principle'],
            notification_type=notification_type,
            notification_time=user['notification_time'] or 'не вказано',
            active_status="🔔" if user['is_active'] else "🔕",
            notifications_status="увімкнені" if user['is_active'] else "вимкнені",
            subscription_status="✅" if user['payment_status'] == 'active' else "❌",
            payment_status=user['payment_status'],
            subscription_end=format_subscription_end(user['subscription_end'])
        ),
        parse_mode="Markdown",
        reply_markup=kb.get_profile_keyboard()
    )


# ============== ДОВІДКА ==============

@router.callback_query(F.data == "help")
async def callback_help(callback: CallbackQuery):
    """Помощь через callback"""
    await callback.answer()
    await callback.message.answer(texts.HELP_TEXT, parse_mode="Markdown")


# ============== ЩОДЕННИК ==============

@router.callback_query(F.data == "my_diary")
async def callback_my_diary(callback: CallbackQuery):
    """Меню дневника"""
    await callback.answer()
    
    user = await db.get_user(callback.from_user.id)
    if not user or not is_subscription_active(user):
        bot_info = await callback.bot.get_me()
        payment_url = await create_payment_link(callback.from_user.id, bot_info.username)
        
        if payment_url:
            await callback.message.answer(
                texts.SUBSCRIPTION_REQUIRED,
                reply_markup=kb.get_payment_keyboard(payment_url)
            )
        return
    
    await callback.message.answer(
        texts.DIARY_MENU,
        parse_mode="Markdown",
        reply_markup=kb.get_diary_menu_keyboard()
    )


@router.callback_query(F.data == "view_history")
async def callback_view_history(callback: CallbackQuery):
    """Просмотр истории"""
    await callback.answer()
    
    from datetime import datetime
    
    entries = await db.get_user_diary_entries(callback.from_user.id, limit=5)
    
    if not entries:
        await callback.message.answer(texts.DIARY_NO_ENTRIES)
        return
    
    text = texts.DIARY_HISTORY_HEADER
    
    for entry in entries:
        pluses = f"✅ {entry['pluses'][:100]}{'...' if entry['pluses'] and len(entry['pluses']) > 100 else ''}\n" if entry['pluses'] else ""
        minuses = f"❌ {entry['minuses'][:100]}{'...' if entry['minuses'] and len(entry['minuses']) > 100 else ''}\n" if entry['minuses'] else ""
        antidote = f"💊 {entry['antidote'][:100]}{'...' if entry['antidote'] and len(entry['antidote']) > 100 else ''}\n" if entry['antidote'] else ""
        
        entry_date = entry['entry_date']
        if isinstance(entry_date, datetime):
            date_str = entry_date.strftime("%d.%m.%Y")
        else:
            date_str = str(entry_date)
        
        text += texts.DIARY_ENTRY_TEMPLATE.format(
            date=date_str,
            principle_num=entry['principle_id'],
            pluses=pluses,
            minuses=minuses,
            antidote=antidote
        )
    
    await callback.message.answer(text, parse_mode="Markdown")
