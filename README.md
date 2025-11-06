# Smart Habit Tracker API — Phase 1: Authentication

This is the **first phase** of the Smart Habit Tracker project.
It provides a **user authentication system** built with **FastAPI + SQLModel + JWT**.
Mobile and web clients can register, log in, manage their profile, and delete their account.

---

## ✅ Features (Phase 1)

* User Registration (`/auth/register`)
* User Login with JWT (`/auth/login`)
* Secure Profile Access (`/auth/me`)
* Update Profile (`PUT /auth/me`)
* Delete Account (`DELETE /auth/me`)
* Passwords stored with **bcrypt hashing**
* **JWT-based authentication** with expiration
* **CORS enabled** for mobile clients
* SQLite for local development (can be swapped with PostgreSQL)

---

## ⚙️ Setup & Installation

### 1. Clone the repo

```bash
git clone https://github.com/kodecampteam/smart-habit-tracker.git
cd smart-habit-tracker
```

### 2. Create a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate   # Mac/Linux
.venv\Scripts\activate      # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the app

```bash
uvicorn app.main:app --reload --port 8000
```

Visit 👉 [https://smart-habit-be.onrender.com/docs](https://smart-habit-be.onrender.com/docs) for interactive API docs.

---

## 🔑 API Endpoints (Phase 1)

### Auth Routes

| Method | Endpoint         | Description              |
| ------ | ---------------- | ------------------------ |
| POST   | `/auth/register` | Register a new user      |
| POST   | `/auth/login`    | Login & receive JWT      |
| GET    | `/auth/me`       | Get current user profile |
| PUT    | `/auth/me`       | Update profile           |
| DELETE | `/auth/me`       | Delete account           |

---

## 📌 Next Steps (Future Phases)

* Habit CRUD endpoints
* Habit progress tracking
* Streaks calculation
* Middleware (logging & rate limiting)
* Alembic migrations for production

---

## 🛡️ Tech Stack

* [FastAPI](https://fastapi.tiangolo.com/)
* [SQLModel](https://sqlmodel.tiangolo.com/)
* [Passlib](https://passlib.readthedocs.io/)
* [Python-JOSE](https://python-jose.readthedocs.io/)
* [SQLite / PostgreSQL](https://www.postgresql.org/)

---

✨ **Phase 1 complete** → Authentication ready.
Next: build **habit tracking, progress, and streaks** 🚀
