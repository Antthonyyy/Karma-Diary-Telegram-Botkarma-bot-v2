"""
Модуль работы с базой данных PostgreSQL
Использует asyncpg для асинхронных операций
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Optional
from contextlib import asynccontextmanager

import asyncpg
from asyncpg import Pool, Connection

from config import config

logger = logging.getLogger(__name__)

# Глобальный пул соединений
_pool: Optional[Pool] = None


async def init_db_pool() -> Pool:
    """Инициализация пула соединений"""
    global _pool
    
    if _pool is not None:
        return _pool
    
    _pool = await asyncpg.create_pool(
        host=config.database.host,
        port=config.database.port,
        user=config.database.user,
        password=config.database.password,
        database=config.database.database,
        min_size=2,
        max_size=10,
        command_timeout=60,
    )
    
    logger.info("Database pool initialized")
    return _pool


async def close_db_pool():
    """Закрытие пула соединений"""
    global _pool
    
    if _pool:
        await _pool.close()
        _pool = None
        logger.info("Database pool closed")


async def get_pool() -> Pool:
    """Получение пула соединений"""
    if _pool is None:
        await init_db_pool()
    return _pool


@asynccontextmanager
async def get_connection():
    """Контекстный менеджер для получения соединения"""
    pool = await get_pool()
    async with pool.acquire() as conn:
        yield conn


async def init_tables():
    """Создание таблиц в базе данных"""
    async with get_connection() as conn:
        # Таблица пользователей
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id BIGINT PRIMARY KEY,
                first_name TEXT,
                username TEXT,
                current_principle INTEGER DEFAULT 1,
                timezone_offset INTEGER DEFAULT 2,
                notification_type TEXT DEFAULT 'daily',
                notification_time TEXT DEFAULT '09:00',
                last_reminder_sent TIMESTAMP,
                subscription_end TIMESTAMP,
                payment_status TEXT DEFAULT 'inactive',
                is_active BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица записей дневника
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS diary_entries (
                id SERIAL PRIMARY KEY,
                user_id BIGINT REFERENCES users(user_id) ON DELETE CASCADE,
                principle_id INTEGER NOT NULL,
                entry_date DATE NOT NULL,
                pluses TEXT,
                minuses TEXT,
                antidote TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, entry_date, principle_id)
            )
        ''')
        
        # Таблица платежей
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS payments (
                id SERIAL PRIMARY KEY,
                user_id BIGINT REFERENCES users(user_id) ON DELETE CASCADE,
                order_reference TEXT UNIQUE NOT NULL,
                amount DECIMAL(10, 2) NOT NULL,
                currency TEXT NOT NULL,
                status TEXT DEFAULT 'pending',
                transaction_status TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP
            )
        ''')
        
        # Индексы для оптимизации
        await conn.execute('''
            CREATE INDEX IF NOT EXISTS idx_users_payment_status 
            ON users(payment_status) WHERE payment_status = 'active'
        ''')
        
        await conn.execute('''
            CREATE INDEX IF NOT EXISTS idx_diary_user_date 
            ON diary_entries(user_id, entry_date DESC)
        ''')
        
        await conn.execute('''
            CREATE INDEX IF NOT EXISTS idx_payments_order 
            ON payments(order_reference)
        ''')
        
        logger.info("Database tables initialized")


# ============== РАБОТА С ПОЛЬЗОВАТЕЛЯМИ ==============

async def get_user(user_id: int) -> Optional[dict]:
    """Получить пользователя по ID"""
    async with get_connection() as conn:
        row = await conn.fetchrow(
            "SELECT * FROM users WHERE user_id = $1",
            user_id
        )
        return dict(row) if row else None


async def create_or_update_user(
    user_id: int,
    first_name: str,
    username: str = None
) -> dict:
    """Создать или обновить пользователя"""
    async with get_connection() as conn:
        row = await conn.fetchrow('''
            INSERT INTO users (user_id, first_name, username, updated_at)
            VALUES ($1, $2, $3, CURRENT_TIMESTAMP)
            ON CONFLICT (user_id) DO UPDATE SET
                first_name = EXCLUDED.first_name,
                username = EXCLUDED.username,
                updated_at = CURRENT_TIMESTAMP
            RETURNING *
        ''', user_id, first_name, username)
        return dict(row)


async def update_user_subscription(
    user_id: int,
    subscription_end: datetime,
    status: str
):
    """Обновить статус подписки"""
    async with get_connection() as conn:
        await conn.execute('''
            UPDATE users
            SET subscription_end = $1,
                payment_status = $2,
                updated_at = CURRENT_TIMESTAMP
            WHERE user_id = $3
        ''', subscription_end, status, user_id)


async def update_user_reminder_settings(
    user_id: int,
    notification_type: str,
    notification_time: str = None
):
    """Обновить настройки напоминаний"""
    async with get_connection() as conn:
        await conn.execute('''
            UPDATE users
            SET notification_type = $1,
                notification_time = $2,
                updated_at = CURRENT_TIMESTAMP
            WHERE user_id = $3
        ''', notification_type, notification_time, user_id)


async def update_user_principle(user_id: int, principle: int):
    """Обновить текущий принцип и время последнего напоминания"""
    async with get_connection() as conn:
        await conn.execute('''
            UPDATE users
            SET current_principle = $1,
                last_reminder_sent = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE user_id = $2
        ''', principle, user_id)


async def set_user_active(user_id: int, is_active: bool):
    """Включить/выключить уведомления"""
    async with get_connection() as conn:
        await conn.execute('''
            UPDATE users
            SET is_active = $1, updated_at = CURRENT_TIMESTAMP
            WHERE user_id = $2
        ''', is_active, user_id)


async def get_active_subscribers() -> list[dict]:
    """Получить активных подписчиков для отправки напоминаний"""
    async with get_connection() as conn:
        rows = await conn.fetch('''
            SELECT * FROM users
            WHERE payment_status = 'active'
              AND is_active = TRUE
              AND subscription_end > CURRENT_TIMESTAMP
        ''')
        return [dict(row) for row in rows]


async def get_expiring_subscriptions(days: int = 3) -> list[dict]:
    """Получить подписки, истекающие через N дней"""
    async with get_connection() as conn:
        target_date = datetime.now().date() + timedelta(days=days)
        rows = await conn.fetch('''
            SELECT * FROM users
            WHERE payment_status = 'active'
              AND DATE(subscription_end) = $1
        ''', target_date)
        return [dict(row) for row in rows]


async def get_expired_subscriptions() -> list[dict]:
    """Получить истёкшие подписки (с grace period 1 день)"""
    async with get_connection() as conn:
        rows = await conn.fetch('''
            SELECT * FROM users
            WHERE payment_status = 'active'
              AND subscription_end < CURRENT_TIMESTAMP - INTERVAL '1 day'
        ''')
        return [dict(row) for row in rows]


# ============== РАБОТА С ДНЕВНИКОМ ==============

async def save_diary_entry(
    user_id: int,
    principle_id: int,
    pluses: str = None,
    minuses: str = None,
    antidote: str = None
) -> dict:
    """Сохранить или обновить запись дневника"""
    async with get_connection() as conn:
        today = datetime.now().date()
        
        row = await conn.fetchrow('''
            INSERT INTO diary_entries (user_id, principle_id, entry_date, pluses, minuses, antidote)
            VALUES ($1, $2, $3, $4, $5, $6)
            ON CONFLICT (user_id, entry_date, principle_id) DO UPDATE SET
                pluses = COALESCE($4, diary_entries.pluses),
                minuses = COALESCE($5, diary_entries.minuses),
                antidote = COALESCE($6, diary_entries.antidote)
            RETURNING *
        ''', user_id, principle_id, today, pluses, minuses, antidote)
        
        return dict(row)


async def get_user_diary_entries(user_id: int, limit: int = 10) -> list[dict]:
    """Получить последние записи дневника"""
    async with get_connection() as conn:
        rows = await conn.fetch('''
            SELECT * FROM diary_entries
            WHERE user_id = $1
            ORDER BY entry_date DESC
            LIMIT $2
        ''', user_id, limit)
        return [dict(row) for row in rows]


async def get_today_entry(user_id: int, principle_id: int) -> Optional[dict]:
    """Получить запись за сегодня"""
    async with get_connection() as conn:
        today = datetime.now().date()
        row = await conn.fetchrow('''
            SELECT * FROM diary_entries
            WHERE user_id = $1 AND entry_date = $2 AND principle_id = $3
        ''', user_id, today, principle_id)
        return dict(row) if row else None


# ============== РАБОТА С ПЛАТЕЖАМИ ==============

async def create_payment(
    user_id: int,
    order_reference: str,
    amount: float,
    currency: str
) -> dict:
    """Создать запись о платеже"""
    async with get_connection() as conn:
        row = await conn.fetchrow('''
            INSERT INTO payments (user_id, order_reference, amount, currency)
            VALUES ($1, $2, $3, $4)
            RETURNING *
        ''', user_id, order_reference, amount, currency)
        return dict(row)


async def update_payment_status(
    order_reference: str,
    status: str,
    transaction_status: str
):
    """Обновить статус платежа"""
    async with get_connection() as conn:
        await conn.execute('''
            UPDATE payments
            SET status = $1,
                transaction_status = $2,
                completed_at = CURRENT_TIMESTAMP
            WHERE order_reference = $3
        ''', status, transaction_status, order_reference)


async def get_payment_by_order(order_reference: str) -> Optional[dict]:
    """Получить платёж по order_reference"""
    async with get_connection() as conn:
        row = await conn.fetchrow(
            "SELECT * FROM payments WHERE order_reference = $1",
            order_reference
        )
        return dict(row) if row else None


async def get_user_payments(user_id: int, limit: int = 10) -> list[dict]:
    """Получить историю платежей пользователя"""
    async with get_connection() as conn:
        rows = await conn.fetch('''
            SELECT * FROM payments
            WHERE user_id = $1
            ORDER BY created_at DESC
            LIMIT $2
        ''', user_id, limit)
        return [dict(row) for row in rows]


# ============== СТАТИСТИКА ==============

async def get_user_stats(user_id: int) -> dict:
    """Получить статистику пользователя"""
    async with get_connection() as conn:
        # Общее количество записей
        total = await conn.fetchval(
            "SELECT COUNT(*) FROM diary_entries WHERE user_id = $1",
            user_id
        )
        
        # Записей за последние 7 дней
        week_ago = datetime.now().date() - timedelta(days=7)
        weekly = await conn.fetchval('''
            SELECT COUNT(*) FROM diary_entries
            WHERE user_id = $1 AND entry_date >= $2
        ''', user_id, week_ago)
        
        # Streak (последовательных дней)
        streak = await conn.fetchval('''
            WITH dates AS (
                SELECT DISTINCT entry_date
                FROM diary_entries
                WHERE user_id = $1
                ORDER BY entry_date DESC
            ),
            gaps AS (
                SELECT entry_date,
                       entry_date - (ROW_NUMBER() OVER (ORDER BY entry_date DESC))::int AS grp
                FROM dates
            )
            SELECT COUNT(*)
            FROM gaps
            WHERE grp = (SELECT grp FROM gaps ORDER BY entry_date DESC LIMIT 1)
        ''', user_id) or 0
        
        return {
            "total_entries": total,
            "weekly_entries": weekly,
            "current_streak": streak
        }
