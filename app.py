import os
import requests
from flask import Flask, request

app = Flask(__name__)

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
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
                        "content": "Ты русскоязычный AI-помощник Mountain Digital Systems. Отвечай понятно, профессионально и не выдумывай технические данные."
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

    requests.post(
        url,
        json={"chat_id": chat_id, "text": text},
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

    if text == "/start":
        reply = """Привет! Я — ваш цифровой помощник Mountain Digital Systems.

Я помогу вам разобраться с технологиями, программированием, автоматизацией и искусственным интеллектом.

МОИ ОСНОВНЫЕ НАПРАВЛЕНИЯ:

1. Разработка программного обеспечения
Написание, доработка и оптимизация программного кода.

2. Отладка и диагностика
Поиск ошибок, анализ логов и помощь в устранении сбоев.

3. Тестирование
Разработка тестов и проверка качества программ.

4. Базы данных
SQL, PostgreSQL, MySQL, MongoDB и оптимизация запросов.

5. DevOps и системное администрирование
Серверы, облачные технологии, Docker и автоматизация.

6. Информационная безопасность
Рекомендации по защите данных и безопасности систем.

7. Обучение и наставничество
Пошаговые инструкции, объяснение технологий и помощь новичкам.

8. Общая техническая поддержка
Выбор технологий, планирование проектов и решение технических задач.

КАК НАЧАТЬ?

Опишите свою задачу или проблему.
Задайте конкретный вопрос.
При необходимости предоставьте фрагмент кода или описание проекта.

Я постараюсь помочь вам пошагово.

Mountain Digital Systems — технологии, цифровые решения и автоматизация."""
            "/services — наши услуги\n"
            "/about — о проекте\n"
            "/contact — контакты\n"
            "/help — помощь"
        )
    elif text == "/help":
        reply = "Доступные команды: /start, /services, /about, /contact, /help"
    elif text == "/services":
        reply = "Мы предлагаем цифровые решения, автоматизацию и AI-сервисы."
    elif text == "/about":
        reply = "MOUNTAIN DIGITAL SYSTEMS AI — проект цифровых технологий и автоматизации."
    elif text == "/contact":
        reply = "Связаться с нами можно через этот Telegram-бот."
    else:
        reply = ask_groq(text)

    send_message(chat_id, reply)
    return "OK"


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
