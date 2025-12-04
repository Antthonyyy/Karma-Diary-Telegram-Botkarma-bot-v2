"""
Интеграция с WayForPay для обработки платежей
"""

import hashlib
import hmac
import logging
import uuid
from datetime import datetime
from typing import Optional

import aiohttp

from config import config
import database as db

logger = logging.getLogger(__name__)


def generate_order_reference(user_id: int) -> str:
    """Генерация уникального order_reference"""
    timestamp = int(datetime.now().timestamp())
    unique_id = uuid.uuid4().hex[:8]
    return f"{user_id}_{timestamp}_{unique_id}"


def parse_order_reference(order_reference: str) -> Optional[int]:
    """Извлечь user_id из order_reference"""
    try:
        parts = order_reference.split('_')
        return int(parts[0])
    except (ValueError, IndexError):
        logger.error(f"Failed to parse order_reference: {order_reference}")
        return None


def generate_signature(data: list[str]) -> str:
    """Генерация HMAC MD5 подписи для WayForPay"""
    data_string = ";".join(data)
    return hmac.new(
        config.wayforpay.secret_key.encode(),
        data_string.encode(),
        hashlib.md5
    ).hexdigest()


async def create_payment_link(user_id: int, bot_username: str) -> Optional[str]:
    """Создание ссылки на оплату"""
    if not config.wayforpay.is_configured:
        logger.error("WayForPay not configured")
        return None
    
    order_reference = generate_order_reference(user_id)
    order_date = int(datetime.now().timestamp())
    amount = config.subscription.price
    currency = config.subscription.currency
    
    product_name = ["Кармічний щоденник"]
    product_price = [amount]
    product_count = [1]
    
    # Формируем строку для подписи
    data_to_sign = [
        config.wayforpay.merchant_account,
        order_reference,
        str(order_date),
        str(amount),
        currency,
        *product_name,
        *map(str, product_count),
        *map(str, product_price)
    ]
    
    signature = generate_signature(data_to_sign)
    
    payload = {
        "transactionType": "CREATE_INVOICE",
        "merchantAccount": config.wayforpay.merchant_account,
        "merchantDomainName": config.wayforpay.domain,
        "merchantSignature": signature,
        "apiVersion": 1,
        "orderReference": order_reference,
        "orderDate": order_date,
        "amount": amount,
        "currency": currency,
        "productName": product_name,
        "productCount": product_count,
        "productPrice": product_price,
        "clientFirstName": "User",
        "clientLastName": str(user_id),
        "returnUrl": f"https://t.me/{bot_username}",
        "serviceUrl": f"https://{config.wayforpay.domain}/wayforpay_webhook"
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                config.wayforpay.api_url,
                json=payload
            ) as response:
                result = await response.json()
                
                if result.get("reasonCode") == 1100:
                    # Сохраняем запись о платеже
                    await db.create_payment(
                        user_id=user_id,
                        order_reference=order_reference,
                        amount=amount,
                        currency=currency
                    )
                    
                    logger.info(f"Payment link created for user {user_id}: {order_reference}")
                    return result.get("invoiceUrl")
                else:
                    logger.error(f"WayForPay error: {result}")
                    return None
                    
    except Exception as e:
        logger.error(f"Error creating payment link: {e}")
        return None


def verify_callback_signature(data: dict) -> bool:
    """Проверка подписи callback от WayForPay"""
    received_signature = data.get("merchantSignature")
    
    if not received_signature:
        return False
    
    data_to_sign = [
        data.get("merchantAccount", ""),
        data.get("orderReference", ""),
        str(data.get("amount", "")),
        data.get("currency", ""),
        data.get("authCode", ""),
        data.get("cardPan", ""),
        data.get("transactionStatus", ""),
        str(data.get("reasonCode", ""))
    ]
    
    expected_signature = generate_signature(data_to_sign)
    
    return received_signature == expected_signature


def generate_callback_response(order_reference: str, status: str = "accept") -> dict:
    """Генерация ответа для WayForPay callback"""
    response_time = int(datetime.now().timestamp())
    
    signature_data = [order_reference, status, str(response_time)]
    signature = generate_signature(signature_data)
    
    return {
        "orderReference": order_reference,
        "status": status,
        "time": response_time,
        "signature": signature
    }
