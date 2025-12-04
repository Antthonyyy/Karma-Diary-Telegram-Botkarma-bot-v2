"""
Обработчики команд бота
"""

import logging
from datetime import datetime

from aiogram import Router, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

import texts
import keyboards as kb
import database as db
from wayforpay import create_payment_link
from config import config
from utils import is_subscription_active, format_subscription_end

logger = logging.getLogger(__name__)

router = Router(name="commands")


@router.message(CommandStart())
async def cmd_start(message: Message):
    """Обработчик команды /start"""
    user_id = message.from_user.id
    first_name = message.from_user.first_name or "Користувач"
    username = message.from_user.username
    
    # Создаём/обновляем пользователя
    await db.create_or_update_user(user_id, first_name, username)
    user = await db.get_user(user_id)
    
    if is_subscription_active(user):
        # Активная подписка
        await message.answer(
            texts.WELCOME_ACTIVE.format(first_name=first_name),
            reply_markup=kb.get_instruction_keyboard()
        )
        
        # Через 10 секунд показываем продолжение
        import asyncio
        await asyncio.sleep(10)
        
        await message.answer(
            texts.WELCOME_CONTINUE,
            reply_markup=kb.get_continue_keyboard()
        )
    else:
        # Нужна оплата
        bot_info = await message.bot.get_me()
        payment_url = await create_payment_link(user_id, bot_info.username)
        
        if payment_url:
            await message.answer(
                texts.WELCOME_PAYMENT_REQUIRED.format(
                    first_name=first_name,
                    price=config.subscription.price,
                    currency=config.subscription.currency
                ),
                reply_markup=kb.get_payment_keyboard(payment_url)
            )
        else:
            await message.answer(texts.PAYMENT_ERROR)


@router.message(Command("profile"))
async def cmd_profile(message: Message):
    """Показать профиль пользователя"""
    user = await db.get_user(message.from_user.id)
    
    if not user:
        await message.answer(texts.USER_NOT_FOUND)
        return
    
    # Форматируем тип напоминаний
    notif_type = user['notification_type']
    if notif_type.startswith('every_'):
        interval = notif_type.replace('every_', '')
        notification_type = f"кожні {interval} години"
    else:
        notification_type = "щодня"
    
    await message.answer(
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


@router.message(Command("settings"))
async def cmd_settings(message: Message):
    """Настройки пользователя"""
    user = await db.get_user(message.from_user.id)
    
    if not user:
        await message.answer(texts.USER_NOT_FOUND)
        return
    
    # Форматируем текущие настройки
    notif_type = user['notification_type']
    if notif_type.startswith('every_'):
        interval = notif_type.replace('every_', '')
        current_setting = f"кожні {interval} години"
    else:
        current_setting = f"щодня о {user['notification_time']}"
    
    await message.answer(
        texts.SETTINGS_MENU.format(
            current_setting=current_setting,
            notifications_status="увімкнені 🔔" if user['is_active'] else "вимкнені 🔕"
        ),
        parse_mode="Markdown",
        reply_markup=kb.get_settings_keyboard(user['is_active'])
    )


@router.message(Command("help"))
async def cmd_help(message: Message):
    """Справка"""
    await message.answer(texts.HELP_TEXT, parse_mode="Markdown")


@router.message(Command("stop"))
async def cmd_stop(message: Message):
    """Приостановить уведомления"""
    await db.set_user_active(message.from_user.id, False)
    await message.answer(texts.NOTIFICATIONS_PAUSED)


@router.message(Command("resume"))
async def cmd_resume(message: Message):
    """Возобновить уведомления"""
    await db.set_user_active(message.from_user.id, True)
    await message.answer(texts.NOTIFICATIONS_RESUMED)


@router.message(Command("diary"))
async def cmd_diary(message: Message):
    """Начать запись в дневник"""
    user = await db.get_user(message.from_user.id)
    
    if not user or not is_subscription_active(user):
        bot_info = await message.bot.get_me()
        payment_url = await create_payment_link(message.from_user.id, bot_info.username)
        
        if payment_url:
            await message.answer(
                texts.SUBSCRIPTION_REQUIRED,
                reply_markup=kb.get_payment_keyboard(payment_url)
            )
        return
    
    principle = texts.PRINCIPLES[user['current_principle']]
    
    await message.answer(
        texts.DIARY_CURRENT_PRINCIPLE.format(
            principle_title=principle['title'],
            principle_description=principle['description']
        ),
        parse_mode="Markdown",
        reply_markup=kb.get_principle_keyboard(principle['url'])
    )


@router.message(Command("history"))
async def cmd_history(message: Message):
    """Показать историю записей"""
    entries = await db.get_user_diary_entries(message.from_user.id, limit=5)
    
    if not entries:
        await message.answer(texts.DIARY_NO_ENTRIES)
        return
    
    text = texts.DIARY_HISTORY_HEADER
    
    for entry in entries:
        pluses = f"✅ {entry['pluses'][:100]}{'...' if entry['pluses'] and len(entry['pluses']) > 100 else ''}\n" if entry['pluses'] else ""
        minuses = f"❌ {entry['minuses'][:100]}{'...' if entry['minuses'] and len(entry['minuses']) > 100 else ''}\n" if entry['minuses'] else ""
        antidote = f"💊 {entry['antidote'][:100]}{'...' if entry['antidote'] and len(entry['antidote']) > 100 else ''}\n" if entry['antidote'] else ""
        
        text += texts.DIARY_ENTRY_TEMPLATE.format(
            date=entry['entry_date'].strftime("%d.%m.%Y") if isinstance(entry['entry_date'], datetime) else str(entry['entry_date']),
            principle_num=entry['principle_id'],
            pluses=pluses,
            minuses=minuses,
            antidote=antidote
        )
    
    await message.answer(text, parse_mode="Markdown")
