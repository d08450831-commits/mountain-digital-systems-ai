import os
import requests
from flask import Flask, request

app = Flask(__name__)

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
OWNER_CHAT_ID = os.environ.get("OWNER_CHAT_ID")
user_requests = {}
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")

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

        if response.status_code != 200:
            print("Groq error details:", response.status_code, response.text)

        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]

    except Exception as error:
        print("Groq error:", str(error))
        return "Извините, AI временно недоступен. Попробуйте позже."

def send_message(chat_id, text):
    if not BOT_TOKEN:
        return

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    max_length = 4000

    for i in range(0, len(text), max_length):
        requests.post(
            url,
            json={
                "chat_id": chat_id,
                "text": text[i:i + max_length]
            },
            timeout=15
        )

    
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
    text = message.get("text", "").strip()

    if not chat_id or not text:
        return "OK"

    if text == "/cancel":
        user_requests.pop(chat_id, None)
        reply = "Оформление заявки отменено."

    elif text == "/contact":
        user_requests[chat_id] = {"step": "name"}
        reply = "Давайте оформим заявку!\n\nКак вас зовут?"

    elif chat_id in user_requests:
        current = user_requests[chat_id]

        if current["step"] == "name":
            current["name"] = text
            current["step"] = "contact"
            reply = "Спасибо! Теперь укажите телефон, email или другой способ связи."

        elif current["step"] == "contact":
            current["contact"] = text
            current["step"] = "task"
            reply = "Опишите, какую услугу или решение вы ищете."

        elif current["step"] == "task":
            current["task"] = text

            application = (
                "НОВАЯ ЗАЯВКА — MOUNTAIN DIGITAL SYSTEMS\n\n"
                f"Имя: {current['name']}\n"
                f"Контакт: {current['contact']}\n"
                f"Задача: {current['task']}\n"
                f"Telegram ID клиента: {chat_id}"
            )

            if OWNER_CHAT_ID:
                send_message(OWNER_CHAT_ID, application)

            user_requests.pop(chat_id, None)
            reply = "Спасибо! Ваша заявка принята. Мы рассмотрим её и свяжемся с вами."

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

    elif text == "/contact":
        reply = """ЗАЯВКА В MOUNTAIN DIGITAL SYSTEMS

Чтобы получить консультацию, отправьте одним сообщением:

1. Ваше имя.
2. Контакт для связи.
3. Какая услуга вас интересует.
4. Краткое описание задачи.

Мы поможем подобрать цифровое решение."""

    else:
        reply = ask_groq(text)

    send_message(chat_id, reply)
    return "OK"


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
