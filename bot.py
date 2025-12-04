"""
Karma Diary Bot - aiogram 3.x + PostgreSQL
Главный модуль запуска бота
"""

import asyncio
import logging
from datetime import datetime, timedelta

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.storage.redis import RedisStorage
from aiohttp import web
from redis.asyncio import Redis

from config import config
import database as db
from handlers import get_all_routers
from scheduler import Scheduler
from wayforpay import verify_callback_signature, generate_callback_response, parse_order_reference
import texts

# ============== ЛОГИРОВАНИЕ ==============

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('karma_bot.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


# ============== FSM STORAGE ==============

async def get_storage():
    """
    Создание FSM Storage.
    Использует Redis если настроен, иначе MemoryStorage.
    """
    if config.redis.is_configured:
        try:
            redis_client = Redis(
                host=config.redis.host,
                port=config.redis.port,
                db=config.redis.db,
                password=config.redis.password,
                decode_responses=True,
            )
            # Проверяем подключение
            await redis_client.ping()
            
            storage = RedisStorage(redis=redis_client)
            logger.info(f"Using RedisStorage at {config.redis.host}:{config.redis.port}")
            return storage
        except Exception as e:
            logger.warning(f"Failed to connect to Redis: {e}. Falling back to MemoryStorage")
    
    logger.info("Using MemoryStorage (FSM states will be lost on restart)")
    return MemoryStorage()


# ============== WAYFORPAY WEBHOOK ==============

async def wayforpay_webhook(request):
    """Обработчик вебхука от WayForPay"""
    try:
        data = await request.json()
        logger.info(f"WayForPay webhook received: {data}")
        
        # Проверяем подпись
        if not verify_callback_signature(data):
            logger.error("Invalid WayForPay signature")
            return web.Response(text="Invalid signature", status=400)
        
        order_reference = data.get("orderReference")
        transaction_status = data.get("transactionStatus")
        
        # Обновляем статус платежа
        await db.update_payment_status(order_reference, transaction_status, transaction_status)
        
        if transaction_status == "Approved":
            user_id = parse_order_reference(order_reference)
            
            if user_id:
                # Активируем подписку
                subscription_end = datetime.now() + timedelta(days=config.subscription.days)
                await db.update_user_subscription(user_id, subscription_end, "active")
                
                # Уведомляем пользователя
                try:
                    bot = request.app['bot']
                    await bot.send_message(
                        user_id,
                        texts.PAYMENT_SUCCESS.format(
                            subscription_end=subscription_end.strftime("%d.%m.%Y")
                        )
                    )
                except Exception as e:
                    logger.error(f"Failed to notify user {user_id} about payment: {e}")
            else:
                logger.error(f"Could not parse user_id from order_reference: {order_reference}")
        
        # Формируем ответ для WayForPay
        response = generate_callback_response(order_reference)
        return web.json_response(response)
        
    except Exception as e:
        logger.error(f"Error in WayForPay webhook: {e}")
        return web.Response(text="Error", status=500)


# ============== ЗАПУСК БОТА ==============

async def on_startup(bot: Bot, scheduler: Scheduler):
    """Действия при запуске"""
    logger.info("Bot starting...")
    
    # Инициализация БД
    await db.init_db_pool()
    await db.init_tables()
    
    # Запуск планировщика
    await scheduler.start()
    
    # Установка webhook (если используется)
    if config.webhook.use_webhook and config.webhook.url:
        await bot.set_webhook(config.webhook.url)
        logger.info(f"Webhook set to {config.webhook.url}")
    
    logger.info("Bot started successfully")


async def on_shutdown(bot: Bot, scheduler: Scheduler):
    """Действия при остановке"""
    logger.info("Bot shutting down...")
    
    # Остановка планировщика
    await scheduler.stop()
    
    # Удаление webhook
    if config.webhook.use_webhook:
        await bot.delete_webhook()
    
    # Закрытие пула БД
    await db.close_db_pool()
    
    logger.info("Bot stopped")


async def run_polling():
    """Запуск в режиме polling"""
    # Создаём бота
    bot = Bot(
        token=config.telegram.token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    
    # Создаём storage (Redis или Memory)
    storage = await get_storage()
    
    # Создаём диспетчер
    dp = Dispatcher(storage=storage)
    
    # Регистрируем роутеры
    for router in get_all_routers():
        dp.include_router(router)
    
    # Создаём планировщик
    scheduler = Scheduler(bot)
    
    # Запуск
    await on_startup(bot, scheduler)
    
    try:
        await dp.start_polling(bot, skip_updates=True)
    finally:
        await on_shutdown(bot, scheduler)
        
        # Закрываем Redis если использовался
        if isinstance(storage, RedisStorage):
            await storage.close()


async def run_webhook():
    """Запуск в режиме webhook"""
    # Создаём бота
    bot = Bot(
        token=config.telegram.token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    
    # Создаём storage (Redis или Memory)
    storage = await get_storage()
    
    # Создаём диспетчер
    dp = Dispatcher(storage=storage)
    
    # Регистрируем роутеры
    for router in get_all_routers():
        dp.include_router(router)
    
    # Создаём планировщик
    scheduler = Scheduler(bot)
    
    # Создаём aiohttp приложение
    app = web.Application()
    app['bot'] = bot
    app['dp'] = dp
    
    # Добавляем роут для WayForPay webhook
    app.router.add_post('/wayforpay_webhook', wayforpay_webhook)
    
    # Настраиваем webhook для Telegram (если используется aiogram webhook)
    from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
    
    webhook_handler = SimpleRequestHandler(dispatcher=dp, bot=bot)
    webhook_handler.register(app, path=config.webhook.path)
    setup_application(app, dp, bot=bot)
    
    # Запуск
    await on_startup(bot, scheduler)
    
    # Запускаем сервер
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host="0.0.0.0", port=config.webhook.port)
    await site.start()
    
    logger.info(f"Webhook server started on port {config.webhook.port}")
    
    try:
        # Держим сервер запущенным
        while True:
            await asyncio.sleep(3600)
    finally:
        await on_shutdown(bot, scheduler)
        await runner.cleanup()
        
        # Закрываем Redis если использовался
        if isinstance(storage, RedisStorage):
            await storage.close()


async def run_hybrid():
    """
    Гибридный режим: polling для Telegram + HTTP сервер для WayForPay
    Рекомендуется для разработки
    """
    # Создаём бота
    bot = Bot(
        token=config.telegram.token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    
    # Создаём storage (Redis или Memory)
    storage = await get_storage()
    
    # Создаём диспетчер
    dp = Dispatcher(storage=storage)
    
    # Регистрируем роутеры
    for router in get_all_routers():
        dp.include_router(router)
    
    # Создаём планировщик
    scheduler = Scheduler(bot)
    
    # Создаём aiohttp приложение для WayForPay
    app = web.Application()
    app['bot'] = bot
    app.router.add_post('/wayforpay_webhook', wayforpay_webhook)
    
    # Запуск HTTP сервера
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host="0.0.0.0", port=config.webhook.port)
    await site.start()
    
    logger.info(f"WayForPay webhook server started on port {config.webhook.port}")
    
    # Startup
    await on_startup(bot, scheduler)
    
    try:
        # Запускаем polling
        await dp.start_polling(bot, skip_updates=True)
    finally:
        await on_shutdown(bot, scheduler)
        await runner.cleanup()
        
        # Закрываем Redis если использовался
        if isinstance(storage, RedisStorage):
            await storage.close()


def main():
    """Точка входа"""
    if config.webhook.use_webhook:
        logger.info("Starting in webhook mode")
        asyncio.run(run_webhook())
    else:
        logger.info("Starting in hybrid mode (polling + HTTP server)")
        asyncio.run(run_hybrid())


if __name__ == '__main__':
    main()
