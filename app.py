from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = "secret123"


def get_db():
    conn = sqlite3.connect("tasks.db")
    conn.row_factory = sqlite3.Row
    return conn


def create_table():
    conn = get_db()
    conn.execute("""
    CREATE TABLE IF NOT EXISTS tasks(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        task TEXT,
        category TEXT,
        due_date TEXT,
        completed INTEGER DEFAULT 0
    )
    """)
    conn.commit()
    conn.close()


create_table()


@app.route("/")
def index():

    search = request.args.get("search", "")

    conn = get_db()

    if search:
        tasks = conn.execute(
            "SELECT * FROM tasks WHERE completed=0 AND task LIKE ? ORDER BY due_date",
            ('%' + search + '%',)
        ).fetchall()
    else:
        tasks = conn.execute(
            "SELECT * FROM tasks WHERE completed=0 ORDER BY due_date"
        ).fetchall()

    completed_tasks = conn.execute(
        "SELECT * FROM tasks WHERE completed=1"
    ).fetchall()

    total = conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
    done = conn.execute("SELECT COUNT(*) FROM tasks WHERE completed=1").fetchone()[0]

    conn.close()

    today = datetime.today().date()
    tomorrow = today + timedelta(days=1)

    return render_template(
        "index.html",
        tasks=tasks,
        completed_tasks=completed_tasks,
        total=total,
        done=done,
        today=today,
        tomorrow=tomorrow
    )


@app.route("/add", methods=["POST"])
def add_task():

    task = request.form["task"]
    category = request.form["category"]
    due_date = request.form["due_date"]

    conn = get_db()

    conn.execute(
        "INSERT INTO tasks (task, category, due_date) VALUES (?, ?, ?)",
        (task, category, due_date)
    )

    conn.commit()
    conn.close()

    flash("Task added successfully!")

    return redirect(url_for("index"))


@app.route("/complete/<int:id>")
def complete_task(id):

    conn = get_db()
    conn.execute("UPDATE tasks SET completed=1 WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect(url_for("index"))


@app.route("/delete/<int:id>")
def delete_task(id):

    conn = get_db()
    conn.execute("DELETE FROM tasks WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect(url_for("index"))


@app.route("/edit/<int:id>", methods=["POST"])
def edit_task(id):

    new_task = request.form["task"]

    conn = get_db()
    conn.execute("UPDATE tasks SET task=? WHERE id=?", (new_task, id))
    conn.commit()
    conn.close()

    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)