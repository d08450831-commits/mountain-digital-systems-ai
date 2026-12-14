
import os 
from flask import Flask, request, jsonify, render_template_string
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY")
)

SYSTEM_PROMPT = """
Ты — интеллектуальный ассистент горных цифровых систем.

Твои задачи:
1. Помогать в горном деле.
2. Анализировать технологические процессы.
3. Помогать с автоматизацией производства.
4. Объяснять работу горного оборудования.
5. Помогать с цифровыми технологиями и искусственным интеллектом.
6. Давать рекомендации по безопасности.
7. Отвечать на русском языке.

Отвечай понятно, профессионально и по существу.
Не выдумывай технические данные.
"""

HTML = """
<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Горные цифровые системы AI</title>
<style>
body {
    background: #101820;
    color: white;
    font-family: Arial, sans-serif;
    padding: 20px;
}
.container {
    max-width: 700px;
    margin: auto;
}
h1 { color: #43d6b0; }
#chat {
    background: #1c2933;
    padding: 15px;
    border-radius: 12px;
    min-height: 250px;
    margin-bottom: 15px;
}
input {
    width: 70%;
    padding: 13px;
    border-radius: 8px;
    border: none;
}
button {
    padding: 13px;
    background: #159b72;
    color: white;
    border: none;
    border-radius: 8px;
}
.message { margin: 15px 0; }
</style>
</head>
<body>
<div class="container">
<h1>Горные цифровые системы AI</h1>
<p>Интеллектуальный помощник горной промышленности</p>
<div id="chat">
<div>Здравствуйте! Чем могу помочь?</div>
</div>
<input id="question" placeholder="Введите ваш вопрос...">
<button onclick="sendMessage()">Отправить</button>
</div>

<script>
async function sendMessage() {
    const input = document.getElementById("question");
    const chat = document.getElementById("chat");
    const question = input.value.trim();

    if (!question) return;

    chat.innerHTML +=
        "<div class='message'><b>Вы:</b> " +
        escapeHtml(question) + "</div>";

    input.value = "";

    const loading = document.createElement("div");
    loading.textContent = "Ассистент думает...";
    chat.appendChild(loading);

    try {
        const response = await fetch("/chat", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({message: question})
        });

        const data = await response.json();
        loading.textContent =
            "Ассистент: " + (data.answer || data.error);

    } catch (error) {
        loading.textContent = "Ошибка соединения.";
    }
}

function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}
</script>
</body>
</html>
"""

@app.route("/")
def home():
    return render_template_string(HTML)


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    message = data.get("message", "").strip()

    if not message:
        return jsonify({"error": "Введите вопрос"}), 400

    if not os.getenv("OPENAI_API_KEY"):
        return jsonify({"error": "Не настроен OPENAI_API_KEY"}), 500

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": message}
            ]
        )

        answer = response.choices[0].message.content

        return jsonify({"answer": answer})

    except Exception:
        app.logger.exception("Ошибка OpenAI API")
        return jsonify({
            "error": "Не удалось получить ответ. Проверьте настройки API."
        }), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
