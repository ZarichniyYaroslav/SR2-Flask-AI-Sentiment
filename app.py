
import os
import re
import psycopg

from flask import (
    Flask,
    request,
    redirect,
    render_template_string
)

from dotenv import load_dotenv
from ai_module import analyze_sentiment

load_dotenv()

app = Flask(__name__)

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL not found in .env")


# ==============================
# DATABASE CONNECTION
# ==============================

def get_connection():
    return psycopg.connect(DATABASE_URL)


def init_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                email VARCHAR(150) NOT NULL UNIQUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


# ==============================
# HTML TEMPLATE
# ==============================

HTML = """
<!DOCTYPE html>
<html lang="uk">

<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">

    <title>Flask Cloud Application</title>

    <style>
        body {
            font-family: Arial, sans-serif;
            margin: 40px;
            background: #ffffff;
            color: #222;
        }

        h1 {
            color: #111;
        }

        input, textarea, button {
            padding: 10px;
            margin: 5px;
        }

        input {
            width: 170px;
        }

        textarea {
            width: 450px;
            max-width: 90%;
            font-family: Arial;
        }

        button {
            cursor: pointer;
        }

        table {
            border-collapse: collapse;
            margin-top: 20px;
            min-width: 450px;
        }

        th, td {
            border: 1px solid #ccc;
            padding: 10px;
            text-align: center;
        }

        th {
            background: #f2f2f2;
        }

        .error {
            color: red;
        }

        .success {
            color: green;
        }

        button.delete {
            background: #e74c3c;
            color: white;
            border: none;
        }

        button.edit {
            background: #3498db;
            color: white;
            border: none;
        }

        .section {
            margin-top: 40px;
            padding: 20px;
            border: 1px solid #ddd;
            border-radius: 8px;
        }

        .ai-result {
            margin-top: 20px;
            padding: 15px;
            background: #f3f7ff;
            border-left: 5px solid #3498db;
            max-width: 500px;
        }

        .positive {
            color: green;
            font-weight: bold;
        }

        .negative {
            color: red;
            font-weight: bold;
        }

        .neutral {
            color: #555;
            font-weight: bold;
        }
    </style>
</head>

<body>

    <h1>Керування користувачами</h1>

    {% if message %}
        <p class="{{ message_type }}">{{ message }}</p>
    {% endif %}


    <!-- USER MANAGEMENT: SR1 -->

    {% if edit_user %}

        <h2>Редагування користувача</h2>

        <form method="POST" action="/edit/{{ edit_user[0] }}">

            <input
                name="name"
                value="{{ edit_user[1] }}"
                required
                maxlength="100"
            >

            <input
                name="email"
                type="email"
                value="{{ edit_user[2] }}"
                required
                maxlength="150"
            >

            <button type="submit">Зберегти зміни</button>

            <a href="/">Скасувати</a>

        </form>

    {% else %}

        <form method="POST" action="/">

            <input
                name="name"
                placeholder="Ім'я"
                required
                maxlength="100"
            >

            <input
                name="email"
                type="email"
                placeholder="Email"
                required
                maxlength="150"
            >

            <button type="submit">Додати користувача</button>

        </form>

    {% endif %}


    <h2>Список користувачів</h2>

    <table>

        <tr>
            <th>ID</th>
            <th>Ім'я</th>
            <th>Email</th>
            <th>Дія</th>
        </tr>

        {% for user in users %}

        <tr>

            <td>{{ user[0] }}</td>
            <td>{{ user[1] }}</td>
            <td>{{ user[2] }}</td>

            <td>

                <a href="/edit/{{ user[0] }}">
                    <button class="edit" type="button">
                        Редагувати
                    </button>
                </a>

                <form
                    method="POST"
                    action="/delete/{{ user[0] }}"
                    style="display:inline"
                >

                    <button class="delete" type="submit">
                        Видалити
                    </button>

                </form>

            </td>

        </tr>

        {% endfor %}

    </table>


    <!-- AI MODULE -->

    <div class="section">

        <h1>AI-аналіз тональності відгуків</h1>

        <p>
            Введіть текст відгуку, щоб штучний інтелект
            визначив його тональність.
        </p>

        <form method="POST" action="/analyze">

            <textarea
                name="review"
                placeholder="Введіть текст відгуку..."
                required
                rows="4"
            >{{ review_text or "" }}</textarea>

            <br>

            <button type="submit">
                Аналізувати
            </button>

        </form>


        {% if ai_result %}

        <div class="ai-result">

            <h2>Результат аналізу</h2>

            <p>
                Текст:
                <strong>{{ review_text }}</strong>
            </p>

            <p>
                Тональність:

                {% if ai_result.sentiment == "POSITIVE" %}

                    <span class="positive">
                        ПОЗИТИВНА
                    </span>

                {% elif ai_result.sentiment == "NEGATIVE" %}

                    <span class="negative">
                        НЕГАТИВНА
                    </span>

                {% else %}

                    <span class="neutral">
                        {{ ai_result.sentiment }}
                    </span>

                {% endif %}

            </p>

            <p>
                Впевненість моделі:
                <strong>{{ ai_result.confidence }}%</strong>
            </p>

        </div>

        {% endif %}

        {% if ai_error %}

            <p class="error">{{ ai_error }}</p>

        {% endif %}

    </div>

</body>
</html>
"""


# ==============================
# USER VALIDATION
# ==============================

def validate_user(name, email):

    if not name or not email:
        return "Заповніть усі поля."

    if not re.fullmatch(
        r"[A-Za-zА-Яа-яІіЇїЄєҐґ' -]+",
        name
    ):
        return "Ім'я містить недопустимі символи."

    if not re.fullmatch(
        r"[^\\s@]+@[^\\s@]+\\.[^\\s@]+",
        email
    ):
        return "Введіть коректну електронну адресу."

    return None


# ==============================
# MAIN PAGE
# ==============================

@app.route("/", methods=["GET", "POST"])
def index():

    message = request.args.get("message", "")
    message_type = request.args.get("type", "")

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()

        error = validate_user(name, email)

        if error:

            message = error
            message_type = "error"

        else:

            try:

                with get_connection() as conn:

                    conn.execute(
                        """
                        INSERT INTO users (name, email)
                        VALUES (%s, %s)
                        """,
                        (name, email)
                    )

                return redirect(
                    "/?message=Користувача додано&type=success"
                )

            except psycopg.errors.UniqueViolation:

                message = "Користувач із таким email вже існує."
                message_type = "error"

    with get_connection() as conn:

        users = conn.execute(
            """
            SELECT id, name, email
            FROM users
            ORDER BY id
            """
        ).fetchall()

    return render_template_string(
        HTML,
        users=users,
        message=message,
        message_type=message_type,
        edit_user=None,
        ai_result=None,
        ai_error=None,
        review_text=""
    )


# ==============================
# EDIT USER
# ==============================

@app.route("/edit/<int:user_id>", methods=["GET", "POST"])
def edit_user(user_id):

    message = ""
    message_type = ""

    with get_connection() as conn:

        user = conn.execute(
            """
            SELECT id, name, email
            FROM users
            WHERE id = %s
            """,
            (user_id,)
        ).fetchone()

        if not user:

            return redirect(
                "/?message=Користувача не знайдено&type=error"
            )

        if request.method == "POST":

            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()

            error = validate_user(name, email)

            if error:

                message = error
                message_type = "error"

            else:

                try:

                    conn.execute(
                        """
                        UPDATE users
                        SET name = %s, email = %s
                        WHERE id = %s
                        """,
                        (name, email, user_id)
                    )

                    return redirect(
                        "/?message=Дані користувача оновлено&type=success"
                    )

                except psycopg.errors.UniqueViolation:

                    message = "Такий email уже використовується."
                    message_type = "error"

        users = conn.execute(
            """
            SELECT id, name, email
            FROM users
            ORDER BY id
            """
        ).fetchall()

    return render_template_string(
        HTML,
        users=users,
        message=message,
        message_type=message_type,
        edit_user=user,
        ai_result=None,
        ai_error=None,
        review_text=""
    )


# ==============================
# DELETE USER
# ==============================

@app.route("/delete/<int:user_id>", methods=["POST"])
def delete_user(user_id):

    with get_connection() as conn:

        conn.execute(
            "DELETE FROM users WHERE id = %s",
            (user_id,)
        )

    return redirect(
        "/?message=Користувача видалено&type=success"
    )


# ==============================
# AI SENTIMENT ANALYSIS
# ==============================

@app.route("/analyze", methods=["POST"])
def analyze():

    review_text = request.form.get("review", "").strip()

    ai_result = None
    ai_error = None

    if not review_text:

        ai_error = "Введіть текст для аналізу."

    elif len(review_text) > 2000:

        ai_error = "Текст не повинен перевищувати 2000 символів."

    else:

        try:

            ai_result = analyze_sentiment(review_text)

        except Exception as error:

            ai_error = "Помилка AI-аналізу: " + str(error)

    with get_connection() as conn:

        users = conn.execute(
            """
            SELECT id, name, email
            FROM users
            ORDER BY id
            """
        ).fetchall()

    return render_template_string(
        HTML,
        users=users,
        message="",
        message_type="",
        edit_user=None,
        ai_result=ai_result,
        ai_error=ai_error,
        review_text=review_text
    )


if __name__ == "__main__":

    init_db()

    app.run(debug=True)
