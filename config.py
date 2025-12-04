"""
Конфигурация бота - все настройки из переменных окружения
"""

import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass
class TelegramConfig:
    """Настройки Telegram"""
    token: str
    admin_ids: list[int]
    
    @classmethod
    def from_env(cls) -> "TelegramConfig":
        token = os.getenv("TELEGRAM_BOT_TOKEN")
        if not token:
            raise ValueError("TELEGRAM_BOT_TOKEN не установлен")
        
        admin_ids_str = os.getenv("ADMIN_IDS", "")
        admin_ids = [int(x.strip()) for x in admin_ids_str.split(",") if x.strip()]
        
        return cls(token=token, admin_ids=admin_ids)


@dataclass
class DatabaseConfig:
    """Настройки PostgreSQL"""
    host: str
    port: int
    user: str
    password: str
    database: str
    
    @classmethod
    def from_env(cls) -> "DatabaseConfig":
        return cls(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "5432")),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD", ""),
            database=os.getenv("DB_NAME", "karma_bot"),
        )
    
    @property
    def connection_string(self) -> str:
        """DSN для подключения"""
        return f"host={self.host} port={self.port} dbname={self.database} user={self.user} password={self.password}"
    
    @property
    def asyncpg_url(self) -> str:
        """URL для asyncpg"""
        return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"


@dataclass
class WayForPayConfig:
    """Настройки WayForPay"""
    merchant_account: str
    secret_key: str
    domain: str
    api_url: str = "https://api.wayforpay.com/api"
    
    @classmethod
    def from_env(cls) -> "WayForPayConfig":
        return cls(
            merchant_account=os.getenv("WAYFORPAY_MERCHANT_ACCOUNT", ""),
            secret_key=os.getenv("WAYFORPAY_SECRET_KEY", ""),
            domain=os.getenv("MERCHANT_DOMAIN", ""),
        )
    
    @property
    def is_configured(self) -> bool:
        return bool(self.merchant_account and self.secret_key and self.domain)


@dataclass
class SubscriptionConfig:
    """Настройки подписки"""
    price: int
    currency: str
    days: int
    
    @classmethod
    def from_env(cls) -> "SubscriptionConfig":
        return cls(
            price=int(os.getenv("SUBSCRIPTION_PRICE", "5")),
            currency=os.getenv("SUBSCRIPTION_CURRENCY", "EUR"),
            days=int(os.getenv("SUBSCRIPTION_DAYS", "30")),
        )


@dataclass
class RedisConfig:
    """Настройки Redis для FSM Storage"""
    host: str
    port: int
    db: int
    password: str | None
    
    @classmethod
    def from_env(cls) -> "RedisConfig":
        return cls(
            host=os.getenv("REDIS_HOST", "localhost"),
            port=int(os.getenv("REDIS_PORT", "6379")),
            db=int(os.getenv("REDIS_DB", "0")),
            password=os.getenv("REDIS_PASSWORD") or None,
        )
    
    @property
    def url(self) -> str:
        """URL для подключения к Redis"""
        auth = f":{self.password}@" if self.password else ""
        return f"redis://{auth}{self.host}:{self.port}/{self.db}"
    
    @property
    def is_configured(self) -> bool:
        """Проверка, настроен ли Redis (не localhost)"""
        return self.host != "localhost" or os.getenv("USE_REDIS", "false").lower() == "true"


@dataclass
class WebhookConfig:
    """Настройки вебхуков"""
    use_webhook: bool
    host: str
    port: int
    path: str
    
    @classmethod
    def from_env(cls) -> "WebhookConfig":
        return cls(
            use_webhook=os.getenv("USE_WEBHOOK", "false").lower() == "true",
            host=os.getenv("WEBHOOK_HOST", ""),
            port=int(os.getenv("WEBHOOK_PORT", "8080")),
            path=os.getenv("WEBHOOK_PATH", "/telegram_webhook"),
        )
    
    @property
    def url(self) -> str:
        return f"{self.host}{self.path}" if self.host else ""


@dataclass
class Config:
    """Главный конфиг"""
    telegram: TelegramConfig
    database: DatabaseConfig
    wayforpay: WayForPayConfig
    subscription: SubscriptionConfig
    webhook: WebhookConfig
    redis: RedisConfig
    
    @classmethod
    def load(cls) -> "Config":
        return cls(
            telegram=TelegramConfig.from_env(),
            database=DatabaseConfig.from_env(),
            wayforpay=WayForPayConfig.from_env(),
            subscription=SubscriptionConfig.from_env(),
            webhook=WebhookConfig.from_env(),
            redis=RedisConfig.from_env(),
        )


# Глобальный экземпляр конфига
config = Config.load()
