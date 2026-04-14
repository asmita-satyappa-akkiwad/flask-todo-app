from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
import sqlite3
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)
app.secret_key = "secret123"


# ─────────────────────────────────────────
# DB SETUP
# ─────────────────────────────────────────

def get_db():
    conn = sqlite3.connect("tasks.db")
    conn.row_factory = sqlite3.Row
    return conn


def create_tables():
    conn = get_db()
    conn.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL
    )
    """)
    conn.execute("""
    CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        task TEXT NOT NULL,
        category TEXT,
        due_date TEXT,
        completed INTEGER DEFAULT 0,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
    """)
    conn.commit()
    conn.close()


create_tables()


# ─────────────────────────────────────────
# AUTH DECORATOR
# ─────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please login first.")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


# ─────────────────────────────────────────
# AUTH ROUTES
# ─────────────────────────────────────────

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        if not username or not password:
            flash("All fields are required.")
            return redirect(url_for("signup"))

        hashed = generate_password_hash(password)
        conn = get_db()
        try:
            conn.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, hashed))
            conn.commit()
            flash("Account created! Please login.")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("Username already exists. Try another.")
            return redirect(url_for("signup"))
        finally:
            conn.close()

    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("index"))
        else:
            flash("Invalid username or password.")
            return redirect(url_for("login"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.")
    return redirect(url_for("login"))


# ─────────────────────────────────────────
# MAIN PAGE
# ─────────────────────────────────────────

@app.route("/")
@login_required
def index():
    search = request.args.get("search", "")
    user_id = session["user_id"]
    conn = get_db()

    if search:
        tasks = conn.execute(
            "SELECT * FROM tasks WHERE user_id=? AND completed=0 AND task LIKE ? ORDER BY due_date",
            (user_id, '%' + search + '%')
        ).fetchall()
    else:
        tasks = conn.execute(
            "SELECT * FROM tasks WHERE user_id=? AND completed=0 ORDER BY due_date",
            (user_id,)
        ).fetchall()

    completed_tasks = conn.execute(
        "SELECT * FROM tasks WHERE user_id=? AND completed=1",
        (user_id,)
    ).fetchall()

    total = conn.execute("SELECT COUNT(*) FROM tasks WHERE user_id=?", (user_id,)).fetchone()[0]
    done = conn.execute("SELECT COUNT(*) FROM tasks WHERE user_id=? AND completed=1", (user_id,)).fetchone()[0]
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
        tomorrow=tomorrow,
        username=session["username"]
    )


# ─────────────────────────────────────────
# REST API ROUTES
# ─────────────────────────────────────────

@app.route("/api/tasks", methods=["GET"])
@login_required
def api_get_tasks():
    user_id = session["user_id"]
    conn = get_db()
    tasks = conn.execute(
        "SELECT * FROM tasks WHERE user_id=?", (user_id,)
    ).fetchall()
    conn.close()
    return jsonify([dict(t) for t in tasks])


@app.route("/api/tasks", methods=["POST"])
@login_required
def api_add_task():
    data = request.get_json()
    user_id = session["user_id"]
    task = data.get("task")
    category = data.get("category", "General")
    due_date = data.get("due_date", "")

    if not task:
        return jsonify({"error": "Task is required"}), 400

    conn = get_db()
    conn.execute(
        "INSERT INTO tasks (user_id, task, category, due_date) VALUES (?, ?, ?, ?)",
        (user_id, task, category, due_date)
    )
    conn.commit()
    conn.close()
    return jsonify({"message": "Task added successfully"}), 201


@app.route("/api/tasks/<int:id>", methods=["PUT"])
@login_required
def api_update_task(id):
    data = request.get_json()
    user_id = session["user_id"]
    conn = get_db()

    task = conn.execute(
        "SELECT * FROM tasks WHERE id=? AND user_id=?", (id, user_id)
    ).fetchone()

    if not task:
        conn.close()
        return jsonify({"error": "Task not found"}), 404

    new_task = data.get("task", task["task"])
    new_category = data.get("category", task["category"])
    new_due_date = data.get("due_date", task["due_date"])
    new_completed = data.get("completed", task["completed"])

    conn.execute(
        "UPDATE tasks SET task=?, category=?, due_date=?, completed=? WHERE id=? AND user_id=?",
        (new_task, new_category, new_due_date, new_completed, id, user_id)
    )
    conn.commit()
    conn.close()
    return jsonify({"message": "Task updated successfully"})


@app.route("/api/tasks/<int:id>", methods=["DELETE"])
@login_required
def api_delete_task(id):
    user_id = session["user_id"]
    conn = get_db()

    task = conn.execute(
        "SELECT * FROM tasks WHERE id=? AND user_id=?", (id, user_id)
    ).fetchone()

    if not task:
        conn.close()
        return jsonify({"error": "Task not found"}), 404

    conn.execute("DELETE FROM tasks WHERE id=? AND user_id=?", (id, user_id))
    conn.commit()
    conn.close()
    return jsonify({"message": "Task deleted successfully"})


# ─────────────────────────────────────────
# FORM-BASED ROUTES (for HTML frontend)
# ─────────────────────────────────────────

@app.route("/add", methods=["POST"])
@login_required
def add_task():
    task = request.form["task"]
    category = request.form["category"]
    due_date = request.form["due_date"]
    user_id = session["user_id"]

    conn = get_db()
    conn.execute(
        "INSERT INTO tasks (user_id, task, category, due_date) VALUES (?, ?, ?, ?)",
        (user_id, task, category, due_date)
    )
    conn.commit()
    conn.close()
    flash("Task added successfully!")
    return redirect(url_for("index"))


@app.route("/complete/<int:id>")
@login_required
def complete_task(id):
    conn = get_db()
    conn.execute("UPDATE tasks SET completed=1 WHERE id=? AND user_id=?", (id, session["user_id"]))
    conn.commit()
    conn.close()
    return redirect(url_for("index"))


@app.route("/delete/<int:id>")
@login_required
def delete_task(id):
    conn = get_db()
    conn.execute("DELETE FROM tasks WHERE id=? AND user_id=?", (id, session["user_id"]))
    conn.commit()
    conn.close()
    return redirect(url_for("index"))


@app.route("/edit/<int:id>", methods=["POST"])
@login_required
def edit_task(id):
    new_task = request.form["task"]
    conn = get_db()
    conn.execute("UPDATE tasks SET task=? WHERE id=? AND user_id=?", (new_task, id, session["user_id"]))
    conn.commit()
    conn.close()
    return redirect(url_for("index"))


@app.route("/about")
def about():
    return render_template("about.html")


if __name__ == "__main__":
    app.run(debug=True)