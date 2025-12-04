# Karma Diary Bot v2 🧘

Telegram бот для ведення кармічного щоденника з інтеграцією платежів WayForPay.

**Версія 2.0** - Повністю переписаний на aiogram 3.x + PostgreSQL

## 🚀 Що нового у v2

### Оновлення стека
- ✅ **aiogram 3.x** - новий синтаксис Router/Dispatcher
- ✅ **asyncpg** - асинхронна робота з PostgreSQL
- ✅ **Redis** - збереження FSM станів між перезапусками
- ✅ **Supabase ready** - готовий до хмарної БД

### Архітектурні покращення
- 📁 **Модульна структура** - розділення на логічні модулі
- ⚙️ **Конфігурація** - всі налаштування через `.env`
- 📝 **Тексти окремо** - легко редагувати без зміни коду
- 🔧 **Типізація** - dataclasses для конфігурації

### Нові можливості
- 📊 **Статистика** - streak, кількість записів
- 🔄 **Гібридний режим** - polling + HTTP сервер одночасно
- 📋 **Покращені клавіатури** - KeyboardBuilder

## 📁 Структура проекту

```
karma_bot_v2/
├── bot.py              # Головний модуль запуску
├── config.py           # Конфігурація з .env
├── database.py         # Робота з PostgreSQL (asyncpg)
├── keyboards.py        # Клавіатури (aiogram 3.x style)
├── scheduler.py        # Фонові задачі (нагадування)
├── texts.py            # ВСІ тексти повідомлень
├── utils.py            # Допоміжні функції
├── wayforpay.py        # Інтеграція з WayForPay
├── handlers/
│   ├── __init__.py     # Експорт роутерів
│   ├── commands.py     # Команди (/start, /profile, etc.)
│   ├── callbacks.py    # Callback кнопки
│   └── diary.py        # FSM для щоденника
├── requirements.txt
├── .env.example
└── README.md
```

## 🛠 Встановлення

### 1. Клонування

```bash
git clone <repo>
cd karma_bot_v2
```

### 2. Віртуальне оточення

```bash
python3.11 -m venv venv
source venv/bin/activate  # Linux/Mac
# або
venv\Scripts\activate     # Windows
```

### 3. Залежності

```bash
pip install -r requirements.txt
```

### 4. Конфігурація

```bash
cp .env.example .env
nano .env  # Заповніть своїми даними
```

### 5. База даних PostgreSQL

#### Варіант A: Локальний PostgreSQL

```bash
# Ubuntu/Debian
sudo apt install postgresql postgresql-contrib

# Створення БД
sudo -u postgres psql
CREATE DATABASE karma_bot;
CREATE USER karma_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE karma_bot TO karma_user;
\q
```

#### Варіант B: Supabase (рекомендовано)

1. Створіть проект на [supabase.com](https://supabase.com)
2. Скопіюйте Connection string з Settings → Database
3. Заповніть `.env`:

```env
DB_HOST=db.xxxxxxxxxxxxx.supabase.co
DB_PORT=5432
DB_USER=postgres
DB_PASSWORD=your_supabase_password
DB_NAME=postgres
```

### 6. Redis (опціонально, рекомендовано для продакшену)

Redis потрібен для збереження FSM станів між перезапусками бота.

#### Варіант A: Локальний Redis

```bash
# Ubuntu/Debian
sudo apt install redis-server
sudo systemctl enable redis-server
sudo systemctl start redis
```

#### Варіант B: Upstash (рекомендовано для хмари)

1. Створіть безкоштовну БД на [upstash.com](https://upstash.com)
2. Скопіюйте credentials
3. Заповніть `.env`:

```env
USE_REDIS=true
REDIS_HOST=your-redis.upstash.io
REDIS_PORT=6379
REDIS_PASSWORD=your_password
```

#### Варіант C: Без Redis

Якщо Redis не налаштований, бот використає `MemoryStorage`. Це означає, що при перезапуску бота користувачі втратять прогрес введення (наприклад, якщо вони посередині заповнення щоденника).

### 7. Запуск

```bash
python bot.py
```

## ⚙️ Конфігурація

### Telegram Bot

| Змінна | Опис | Приклад |
|--------|------|---------|
| `TELEGRAM_BOT_TOKEN` | Токен від @BotFather | `123456:ABC...` |
| `ADMIN_IDS` | ID адміністраторів | `123456,789012` |

### PostgreSQL

| Змінна | Опис | За замовчуванням |
|--------|------|------------------|
| `DB_HOST` | Хост БД | `localhost` |
| `DB_PORT` | Порт | `5432` |
| `DB_USER` | Користувач | `postgres` |
| `DB_PASSWORD` | Пароль | - |
| `DB_NAME` | Назва БД | `karma_bot` |

### Redis

| Змінна | Опис | За замовчуванням |
|--------|------|------------------|
| `USE_REDIS` | Примусово використовувати Redis | `false` |
| `REDIS_HOST` | Хост Redis | `localhost` |
| `REDIS_PORT` | Порт | `6379` |
| `REDIS_DB` | Номер БД | `0` |
| `REDIS_PASSWORD` | Пароль | - |

### WayForPay

| Змінна | Опис |
|--------|------|
| `WAYFORPAY_MERCHANT_ACCOUNT` | Merchant Account |
| `WAYFORPAY_SECRET_KEY` | Secret Key |
| `MERCHANT_DOMAIN` | Ваш домен |

### Підписка

| Змінна | Опис | За замовчуванням |
|--------|------|------------------|
| `SUBSCRIPTION_PRICE` | Ціна | `5` |
| `SUBSCRIPTION_CURRENCY` | Валюта | `EUR` |
| `SUBSCRIPTION_DAYS` | Днів підписки | `30` |

### Webhook

| Змінна | Опис | За замовчуванням |
|--------|------|------------------|
| `USE_WEBHOOK` | Режим webhook | `false` |
| `WEBHOOK_HOST` | URL сервера | - |
| `WEBHOOK_PORT` | Порт | `8080` |

## 📝 Редагування текстів

Всі тексти знаходяться у файлі `texts.py`. Заказчик може редагувати їх без зміни логіки:

```python
# texts.py

WELCOME_ACTIVE = """Вітаю, {first_name}! 👋 ✨
...
"""

# Кнопки
BTN_MY_DIARY = "📝 Мій щоденник"
BTN_SETTINGS = "⚙️ Налаштування"
```

### Доступні змінні у текстах

| Змінна | Опис |
|--------|------|
| `{first_name}` | Ім'я користувача |
| `{price}` | Ціна підписки |
| `{currency}` | Валюта |
| `{subscription_end}` | Дата закінчення |
| `{principle_title}` | Назва принципу |
| `{principle_description}` | Опис принципу |
| `{time}` | Час |
| `{interval}` | Інтервал |

## 🗄 Схема бази даних

### Таблиця `users`

```sql
CREATE TABLE users (
    user_id BIGINT PRIMARY KEY,        -- Telegram ID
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
);
```

### Таблиця `diary_entries`

```sql
CREATE TABLE diary_entries (
    id SERIAL PRIMARY KEY,
    user_id BIGINT REFERENCES users(user_id),
    principle_id INTEGER NOT NULL,
    entry_date DATE NOT NULL,
    pluses TEXT,
    minuses TEXT,
    antidote TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, entry_date, principle_id)
);
```

### Таблиця `payments`

```sql
CREATE TABLE payments (
    id SERIAL PRIMARY KEY,
    user_id BIGINT REFERENCES users(user_id),
    order_reference TEXT UNIQUE NOT NULL,
    amount DECIMAL(10, 2) NOT NULL,
    currency TEXT NOT NULL,
    status TEXT DEFAULT 'pending',
    transaction_status TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP
);
```

## 🚀 Деплой на VPS

### 1. Підготовка сервера

```bash
sudo apt update
sudo apt install python3.11 python3.11-venv nginx certbot python3-certbot-nginx
```

### 2. Копіювання файлів

```bash
sudo mkdir -p /opt/karma_bot
cd /opt/karma_bot
# Скопіюйте файли проекту
```

### 3. Systemd сервіс

Створіть `/etc/systemd/system/karma_bot.service`:

```ini
[Unit]
Description=Karma Diary Telegram Bot
After=network.target postgresql.service

[Service]
Type=simple
User=www-data
WorkingDirectory=/opt/karma_bot
Environment=PATH=/opt/karma_bot/venv/bin
EnvironmentFile=/opt/karma_bot/.env
ExecStart=/opt/karma_bot/venv/bin/python bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable karma_bot
sudo systemctl start karma_bot
```

### 4. Nginx конфіг

`/etc/nginx/sites-available/karma_bot`:

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location /wayforpay_webhook {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    location /telegram_webhook {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/karma_bot /etc/nginx/sites-enabled/
sudo certbot --nginx -d your-domain.com
sudo systemctl reload nginx
```

## 🔧 Команди бота

| Команда | Опис |
|---------|------|
| `/start` | Почати роботу |
| `/profile` | Переглянути профіль |
| `/settings` | Налаштування нагадувань |
| `/diary` | Записати в щоденник |
| `/history` | Історія записів |
| `/stop` | Призупинити нагадування |
| `/resume` | Відновити нагадування |
| `/help` | Довідка |

## 🐛 Відлагодження

```bash
# Логи бота
tail -f karma_bot.log

# Логи systemd
journalctl -u karma_bot -f

# Перевірка з'єднання з БД
python -c "import asyncio; from database import init_db_pool; asyncio.run(init_db_pool())"
```

## 📋 TODO

- [ ] Адмін-панель
- [ ] Експорт щоденника в PDF
- [ ] Групові челенджі
- [ ] Реферальна програма
- [ ] Веб-інтерфейс
- [ ] Нагадування в Telegram (scheduled messages)

## 📄 Ліцензія

MIT
