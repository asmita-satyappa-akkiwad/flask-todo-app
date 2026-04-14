# Flask Todo App

A full-stack Todo List Web Application built using Flask, SQLite, and REST APIs with user authentication.

---

## Features

- 🔐 User Authentication (Signup / Login / Logout)
- ✅ Per-user tasks — each user sees only their own tasks
- ➕ Add, Edit, Delete tasks
- ☑️ Mark tasks as completed
- 📅 Due date highlighting
- 🔍 Search tasks
- 🏷️ Task categories (Study, Work, Personal)
- 🌙 Dark mode toggle
- 📊 Task progress tracking
- 🔗 REST API endpoints

---

## REST API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/tasks` | Get all tasks for logged-in user |
| POST | `/api/tasks` | Add a new task |
| PUT | `/api/tasks/<id>` | Update a task |
| DELETE | `/api/tasks/<id>` | Delete a task |

---

## Technologies Used

- Python
- Flask
- SQLite
- HTML, CSS
- Werkzeug (password hashing)

---

## Project Structure

```
flask-todo-app/
├── app.py
├── tasks.db
├── templates/
│   ├── index.html
│   ├── login.html
│   └── signup.html
├── static/
│   └── style.css
└── README.md
```

---

## How to Run the Project

1. Install dependencies

```
pip install flask werkzeug
```

2. Run the application

```
python app.py
```

3. Open the browser and go to

```
http://127.0.0.1:5000
```

---

## Author

Asmita Satyappa Akkiwad
