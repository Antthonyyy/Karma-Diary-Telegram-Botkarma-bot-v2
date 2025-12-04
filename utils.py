"""
Вспомогательные функции
"""

from datetime import datetime
from typing import Optional


def is_subscription_active(user: Optional[dict]) -> bool:
    """Проверка активности подписки"""
    if not user:
        return False
    
    if user.get('payment_status') != 'active':
        return False
    
    subscription_end = user.get('subscription_end')
    if not subscription_end:
        return False
    
    try:
        if isinstance(subscription_end, datetime):
            sub_end = subscription_end
        else:
            sub_end = datetime.fromisoformat(str(subscription_end))
        
        return datetime.now() < sub_end
    except (ValueError, TypeError):
        return False


def format_subscription_end(subscription_end) -> str:
    """Форматирование даты окончания подписки"""
    if not subscription_end:
        return "не активна"
    
    try:
        if isinstance(subscription_end, datetime):
            return subscription_end.strftime("%d.%m.%Y")
        else:
            dt = datetime.fromisoformat(str(subscription_end))
            return dt.strftime("%d.%m.%Y")
    except (ValueError, TypeError):
        return "невідомо"


def format_notification_type(notification_type: str, notification_time: str = None) -> str:
    """Форматирование типа напоминаний"""
    if notification_type.startswith('every_'):
        interval = notification_type.replace('every_', '')
        return f"кожні {interval} години"
    else:
        return f"щодня о {notification_time}" if notification_time else "щодня"
