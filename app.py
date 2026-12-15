import os
import requests
from flask import Flask, request

app = Flask(__name__)

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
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
        reply = (
            "Добро пожаловать в MOUNTAIN DIGITAL SYSTEMS AI!\n\n"
            "Я ваш цифровой помощник.\n"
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
        reply = "Пока я отвечаю на команды. Напишите /help."

    send_message(chat_id, reply)
    return "OK"


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
