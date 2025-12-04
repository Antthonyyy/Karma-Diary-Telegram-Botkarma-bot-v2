"""
Планировщик задач - отправка напоминаний и проверка подписок
"""

import asyncio
import logging
from datetime import datetime, timedelta

from aiogram import Bot

import texts
import keyboards as kb
import database as db
from wayforpay import create_payment_link
from config import config

logger = logging.getLogger(__name__)


class Scheduler:
    """Планировщик фоновых задач"""
    
    def __init__(self, bot: Bot):
        self.bot = bot
        self._tasks: list[asyncio.Task] = []
        self._running = False
    
    async def start(self):
        """Запуск планировщика"""
        if self._running:
            return
        
        self._running = True
        
        self._tasks = [
            asyncio.create_task(self._reminder_loop()),
            asyncio.create_task(self._subscription_check_loop()),
        ]
        
        logger.info("Scheduler started")
    
    async def stop(self):
        """Остановка планировщика"""
        self._running = False
        
        for task in self._tasks:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        
        self._tasks.clear()
        logger.info("Scheduler stopped")
    
    async def _reminder_loop(self):
        """Цикл отправки напоминаний"""
        logger.info("Reminder loop started")
        
        while self._running:
            try:
                await self._send_reminders()
            except Exception as e:
                logger.error(f"Error in reminder loop: {e}")
            
            await asyncio.sleep(60)  # Проверяем каждую минуту
    
    async def _subscription_check_loop(self):
        """Цикл проверки подписок"""
        logger.info("Subscription check loop started")
        
        while self._running:
            try:
                await self._check_expiring_subscriptions()
                await self._check_expired_subscriptions()
            except Exception as e:
                logger.error(f"Error in subscription check loop: {e}")
            
            await asyncio.sleep(3600)  # Проверяем каждый час
    
    async def _send_reminders(self):
        """Отправка напоминаний пользователям"""
        now = datetime.now()
        current_hour = now.hour
        current_minute = now.minute
        
        # Работаем только с 8:00 до 21:00
        if current_hour < 8 or current_hour >= 21:
            return
        
        subscribers = await db.get_active_subscribers()
        
        for user in subscribers:
            try:
                should_send = await self._should_send_reminder(user, current_hour, current_minute)
                
                if should_send:
                    await self._send_principle_reminder(user)
                    
            except Exception as e:
                logger.error(f"Error sending reminder to user {user['user_id']}: {e}")
    
    async def _should_send_reminder(self, user: dict, current_hour: int, current_minute: int) -> bool:
        """Проверка, нужно ли отправлять напоминание"""
        notif_type = user['notification_type']
        notif_time = user['notification_time']
        
        if notif_type.startswith('every_'):
            # Интервальные напоминания
            try:
                interval = int(notif_type.split('_')[1])
            except (IndexError, ValueError):
                return False
            
            start_hour = 8
            hours_since_start = current_hour - start_hour
            
            # Проверяем, что час кратен интервалу и минута = 0
            if hours_since_start >= 0 and hours_since_start % interval == 0 and current_minute == 0:
                return True
        
        elif notif_type == 'daily' and notif_time:
            # Ежедневные напоминания
            try:
                target_hour, target_minute = map(int, notif_time.split(':'))
                if current_hour == target_hour and current_minute == target_minute:
                    return True
            except ValueError:
                pass
        
        return False
    
    async def _send_principle_reminder(self, user: dict):
        """Отправка напоминания о принципе"""
        user_id = user['user_id']
        current_principle = user['current_principle']
        
        principle = texts.PRINCIPLES[current_principle]
        
        message_text = texts.REMINDER_TEMPLATE.format(
            principle_title=principle['title'],
            principle_description=principle['description']
        )
        
        try:
            await self.bot.send_message(
                user_id,
                message_text,
                parse_mode="Markdown",
                reply_markup=kb.get_reminder_keyboard(principle['url'])
            )
            
            # Переключаем на следующий принцип
            next_principle = current_principle + 1 if current_principle < 10 else 1
            await db.update_user_principle(user_id, next_principle)
            
            logger.info(f"Reminder sent to user {user_id}, principle {current_principle}")
            
        except Exception as e:
            logger.error(f"Failed to send reminder to user {user_id}: {e}")
    
    async def _check_expiring_subscriptions(self):
        """Проверка истекающих подписок (за 3 дня)"""
        users = await db.get_expiring_subscriptions(days=3)
        
        for user in users:
            try:
                await self.bot.send_message(
                    user['user_id'],
                    texts.SUBSCRIPTION_EXPIRY_REMINDER
                )
                logger.info(f"Expiry reminder sent to user {user['user_id']}")
            except Exception as e:
                logger.error(f"Failed to send expiry reminder to {user['user_id']}: {e}")
    
    async def _check_expired_subscriptions(self):
        """Проверка истёкших подписок"""
        users = await db.get_expired_subscriptions()
        bot_info = await self.bot.get_me()
        
        for user in users:
            try:
                # Обновляем статус
                await db.update_user_subscription(
                    user['user_id'],
                    user['subscription_end'],
                    'expired'
                )
                
                # Отправляем сообщение с кнопкой оплаты
                payment_url = await create_payment_link(user['user_id'], bot_info.username)
                
                if payment_url:
                    await self.bot.send_message(
                        user['user_id'],
                        texts.SUBSCRIPTION_EXPIRED,
                        reply_markup=kb.get_payment_keyboard(payment_url)
                    )
                
                logger.info(f"Subscription expired for user {user['user_id']}")
                
            except Exception as e:
                logger.error(f"Failed to handle expired subscription for {user['user_id']}: {e}")
