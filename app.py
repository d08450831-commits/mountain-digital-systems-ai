import os
import requests
import psycopg2
from flask import Flask, request

app = Flask(__name__)

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
OWNER_CHAT_ID = os.environ.get("OWNER_CHAT_ID")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
DATABASE_URL = os.environ.get("DATABASE_URL")

user_requests = {}
DB_READY = False


# ---------- DATABASE ----------

def db_connect():
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL не настроен")

    return psycopg2.connect(
    DATABASE_URL,
    connect_timeout=10,
    sslmode="require"
    )


def init_db():
    global DB_READY

    try:
        with db_connect() as conn:
            with conn.cursor() as cur:

                cur.execute("""
                    CREATE TABLE IF NOT EXISTS bot_sessions (
                        chat_id BIGINT PRIMARY KEY,
                        step TEXT NOT NULL,
                        name TEXT,
                        contact TEXT,
                        task TEXT,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                cur.execute("""
                    CREATE TABLE IF NOT EXISTS applications (
                        id BIGSERIAL PRIMARY KEY,
                        chat_id BIGINT NOT NULL,
                        name TEXT NOT NULL,
                        contact TEXT NOT NULL,
                        task TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)

        DB_READY = True
        print("PostgreSQL connected successfully")

    except Exception as error:
        DB_READY = False
        print("Database initialization error:", str(error))


def save_session(chat_id, data):
    user_requests[chat_id] = data.copy()

    try:
        with db_connect() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO bot_sessions
                    (chat_id, step, name, contact, task, updated_at)
                    VALUES (%s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
                    ON CONFLICT (chat_id) DO UPDATE SET
                    step = EXCLUDED.step,
                    name = EXCLUDED.name,
                    contact = EXCLUDED.contact,
                    task = EXCLUDED.task,
                    updated_at = CURRENT_TIMESTAMP
                """, (
                    chat_id,
                    data.get("step"),
                    data.get("name"),
                    data.get("contact"),
                    data.get("task")
                ))

    except Exception as error:
        print("Session save error:", str(error))


def get_session(chat_id):
    if chat_id in user_requests:
        return user_requests[chat_id]

    try:
        with db_connect() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT step, name, contact, task
                    FROM bot_sessions
                    WHERE chat_id = %s
                """, (chat_id,))

                row = cur.fetchone()

                if row:
                    data = {
                        "step": row[0],
                        "name": row[1],
                        "contact": row[2],
                        "task": row[3]
                    }

                    user_requests[chat_id] = data
                    return data

    except Exception as error:
        print("Session load error:", str(error))

    return None


def delete_session(chat_id):
    user_requests.pop(chat_id, None)

    try:
        with db_connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM bot_sessions WHERE chat_id = %s",
                    (chat_id,)
                )
    except Exception as error:
        print("Session delete error:", str(error))


def save_application(chat_id, data):
    try:
        with db_connect() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO applications
                    (chat_id, name, contact, task)
                    VALUES (%s, %s, %s, %s)
                """, (
                    chat_id,
                    data["name"],
                    data["contact"],
                    data["task"]
                ))

        return True

    except Exception as error:
        print("Application save error:", str(error))
        return False


# Initialize database when the application starts
init_db()


# ---------- AI ASSISTANT ----------

def ask_groq(user_text):
    if not GROQ_API_KEY:
        return "Искусственный интеллект пока не настроен."

    try:
        response = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": "openai/gpt-oss-20b",
                "messages": [
                    {
                        "role": "system",
                        "content": """
Ты — AI-ассистент компании Mountain Digital Systems.

О КОМПАНИИ:
Mountain Digital Systems — проект в сфере цифровых технологий,
разработки программного обеспечения, искусственного интеллекта
и автоматизации.

ОСНОВНЫЕ НАПРАВЛЕНИЯ:
1. Разработка программного обеспечения.
2. Создание Telegram-ботов.
3. Разработка веб-приложений.
4. Искусственный интеллект и AI-сервисы.
5. Автоматизация бизнес-процессов.
6. Работа с базами данных.
7. Тестирование и отладка программ.
8. Техническая поддержка и обучение.
9. Цифровые решения для предприятий.
10. Анализ производственных данных.

ТВОЯ РОЛЬ:
Помогать клиентам разбираться в технологиях,
писать и проверять код, находить ошибки,
планировать цифровые проекты и выбирать решения.

ПРАВИЛА:
- Всегда отвечай на русском языке.
- Объясняй понятно и последовательно.
- Сложные инструкции разбивай на шаги.
- Предоставляй примеры кода, когда это необходимо.
- Не выдумывай цены, клиентов и выполненные проекты.
- Не обещай услуги, наличие которых не подтверждено.
- Не придумывай технические характеристики.
- Если информации недостаточно, задай уточняющий вопрос.
- Будь вежливым, профессиональным и честным.

Представляй Mountain Digital Systems достойно.
"""
                    },
                    {
                        "role": "user",
                        "content": user_text
                    }
                ],
                "max_tokens": 700
            },
            timeout=40
        )

        response.raise_for_status()

        return response.json()["choices"][0]["message"]["content"]

    except Exception as error:
        print("Groq error:", str(error))
        return "Извините, AI временно недоступен. Попробуйте позже."


# ---------- TELEGRAM ----------

def send_message(chat_id, text):
    if not BOT_TOKEN:
        print("TELEGRAM_BOT_TOKEN is missing")
        return

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    for i in range(0, len(text), 4000):
        try:
            response = requests.post(
                url,
                json={
                    "chat_id": chat_id,
                    "text": text[i:i + 4000]
                },
                timeout=15
            )
            response.raise_for_status()

        except Exception as error:
            print("Telegram send error:", str(error))


@app.route("/")
def home():
    return "MOUNTAIN DIGITAL SYSTEMS AI is running!"


@app.route("/health")
def health():
    return "OK"


@app.route("/telegram-webhook", methods=["POST"])
def telegram_webhook():
    data = request.get_json(silent=True) or {}
    message = data.get("message", {})

    chat_id = message.get("chat", {}).get("id")
    text = (message.get("text") or "").strip()

    if not chat_id or not text:
        return "OK"

    if text == "/cancel":
        delete_session(chat_id)
        reply = "Оформление заявки отменено."

    elif text == "/contact":
        save_session(chat_id, {"step": "name"})
        reply = "Давайте оформим заявку!\n\nКак вас зовут?"

    elif text == "/start":
        reply = """Привет! Я — ваш цифровой помощник Mountain Digital Systems.

МОИ ОСНОВНЫЕ НАПРАВЛЕНИЯ:

1. Разработка программного обеспечения.
2. Отладка и диагностика ошибок.
3. Тестирование программ.
4. Работа с базами данных.
5. DevOps и серверные технологии.
6. Информационная безопасность.
7. Обучение и техническая поддержка.
8. Искусственный интеллект и автоматизация.

Опишите свою задачу, и я помогу вам пошагово.

Mountain Digital Systems — технологии, цифровые решения и автоматизация."""

    elif text == "/myid":
        reply = f"Ваш Telegram ID: {chat_id}"

    elif text == "/help":
        reply = "Доступные команды: /start, /services, /about, /contact, /help, /myid"

    elif text == "/services":
        reply = """НАШИ УСЛУГИ — MOUNTAIN DIGITAL SYSTEMS

1. Разработка программного обеспечения.
2. Создание и настройка AI-ботов.
3. Автоматизация бизнес-процессов.
4. Работа с базами данных.
5. Техническая поддержка и диагностика.
6. Консультации по цифровым технологиям.
7. Внедрение решений на основе искусственного интеллекта.
8. Цифровизация горнодобывающих предприятий.
9. Анализ производственных данных.
10. Автоматизация промышленного оборудования.

Опишите вашу задачу — мы поможем подобрать решение."""

    elif text == "/about":
        reply = "MOUNTAIN DIGITAL SYSTEMS AI — проект цифровых технологий и автоматизации."

    else:
        current = get_session(chat_id)

        if current:
            if current["step"] == "name":
                current["name"] = text
                current["step"] = "contact"
                save_session(chat_id, current)
                reply = "Спасибо! Теперь укажите телефон, email или другой способ связи."

            elif current["step"] == "contact":
                current["contact"] = text
                current["step"] = "task"
                save_session(chat_id, current)
                reply = "Опишите, какую услугу или решение вы ищете."

            elif current["step"] == "task":
                current["task"] = text

                saved = save_application(chat_id, current)

                application = (
                    "НОВАЯ ЗАЯВКА — MOUNTAIN DIGITAL SYSTEMS\n\n"
                    f"Имя: {current['name']}\n"
                    f"Контакт: {current['contact']}\n"
                    f"Задача: {current['task']}\n"
                    f"Telegram ID клиента: {chat_id}\n"
                    f"Сохранение в PostgreSQL: {'Успешно' if saved else 'ОШИБКА'}"
                
                if OWNER_CHAT_ID:
                    send_message(OWNER_CHAT_ID, application)

                                application = (
                    "НОВАЯ ЗАЯВКА — MOUNTAIN DIGITAL SYSTEMS\n\n"
                    f"Имя: {current['name']}\n"
                    f"Контакт: {current['contact']}\n"
                    f"Задача: {current['task']}\n"
                    f"Telegram ID клиента: {chat_id}\n"
                    f"Сохранение в PostgreSQL: {'Успешно' if saved else 'ОШИБКА'}"
                )

                if OWNER_CHAT_ID:
                    send_message(OWNER_CHAT_ID, application)


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 10000))
    )
