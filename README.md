# Shared Expense Tracker

CSS 225 Web Programming Fundamentals · Topic 15

A web application for shared expenses. A user creates a group or joins one with an invite code, records purchases, and selects the payer and participants. The system splits each amount equally, saves the shares and calculates balances. The currency is KZT. No payments are made through the site.

## 1. Quick start with Docker Compose

Requires Docker Desktop. From the project root:

```bash
docker compose up --build
```

Open http://localhost:8000. Swagger is at http://localhost:8000/docs. Migrations run automatically and no `.env` file is needed.

In a second terminal:

```bash
docker compose exec app python -m app.seed
docker compose run --rm --build tests
docker compose down
```

The first command adds the demo users `alice@example.com`, `bob@example.com` and `carol@example.com` (password `demo-pass-123`) with one group and three expenses. The second runs the tests. The third stops the containers; `docker compose down -v` also deletes all data.

To change the defaults, copy the root `.env.example` to `.env`. Use only letters and digits in the database password. The default password is for local use and the database port is not published.

## 2. Manual setup without Docker

Requires Python 3.11+ (3.12 recommended), PostgreSQL 14+ and a browser.

Create two databases, one statement at a time:

```sql
CREATE DATABASE expenses;
```

```sql
CREATE DATABASE expenses_test;
```

Windows PowerShell, from the project root:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
```

In `backend/.env`, set your PostgreSQL password in both database URLs and use the generated string as `JWT_SECRET`. Encode special characters in the password for the URL (for example `@` becomes `%40`). Never commit `.env`.

On macOS or Linux use `python3 -m venv .venv`, `source .venv/bin/activate`, `pip install -r requirements.txt` and `cp .env.example .env`, then `python` in place of `.\.venv\Scripts\python.exe`.

Apply migrations and start the server from `backend`:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

Open http://127.0.0.1:8000/. FastAPI serves both the API and the static pages, so do not open the HTML files directly. Stop the server with Ctrl+C.

## 3. Account recovery

- After registration the user receives a one-time recovery code. Only its Argon2 hash is stored.
- **Forgot password?** on the login page accepts email, recovery code and a new password, then issues a new code.
- The **Account** page changes the password or creates a new code (current password required). Existing accounts create their first code there.
- A password change or reset invalidates all earlier tokens.
- Five failed attempts block further tries for 15 minutes. The counter is kept in memory, so it resets on restart.
- A user who loses both the password and the code cannot recover the account.

## 4. Demonstration scenario

1. Register Alice and create the group Apartment 24. Copy the invite code.
2. Open a private window, register Bob and join with the code. Check the Members tab and the You label.
3. As Alice, add Groceries for 101 ₸, paid by Alice, two participants. Balances are +50.5 ₸ and −50.5 ₸. Change the amount and check the balances. Bob cannot edit this expense.
4. Add a third user after the expense exists. Their balance is 0 and saved shares do not change. Delete the expense as its creator and check the empty state.
5. Create another expense, reload the page and restart the backend. The data remains in PostgreSQL.
6. Log out, choose Forgot password? and set a new password with the recovery code.

## 5. Tests

With `TEST_DATABASE_URL` set, from `backend`:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m alembic check
```

Tests apply Alembic to the separate `expenses_test` database and roll back each test transaction. SQLite is not used. The second command checks that models and migrations match.

Integration scripts are in `integration`. Create a third empty database `expenses_browser_test` and point `DATABASE_URL` to it in a separate terminal:

```powershell
$env:DATABASE_URL = "postgresql+psycopg://postgres:postgres@localhost:5432/expenses_browser_test"
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe ..\integration\http_check.py
.\.venv\Scripts\python.exe -m pip install playwright
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe ..\integration\smoke_test.py
```

Replace `postgres:postgres` with your PostgreSQL user and password if they differ. The HTTP check uses port 8766 and the browser scenario uses port 8765. They leave test accounts behind, so use only a disposable database. See `docs/INTEGRATION_CHECKS.md` for results and the manual checklist.

## 6. Architecture

- `frontend/`: login, register, reset password, groups, group and account pages; CSS; vanilla JavaScript with Fetch API and async/await. Only the token is stored in the browser.
- `backend/app/routers/`: HTTP endpoints. `schemas/`: Pydantic v2. `models/`: SQLAlchemy 2.x. `services/`: rules and calculations.
- `backend/alembic/`: migrations for five tables. `backend/docs/ERD.md`: ER diagram. `backend/tests/`: automated tests.
- `docs/API_CONTRACT.md`: API contract.

A balance is the amount paid minus the sum of saved shares. Expenses are entered in whole tenge and stored as integer tiyn. When 100 ₸ is split three ways, the shares are 33.34, 33.33 and 33.33 ₸. The remainder is assigned by ascending user ID, so the shares always add up to the expense. A new member does not change old shares. Editing an expense recalculates only its own shares.

Any group member can add an expense and choose any member as payer. Only the creator can edit or delete it; a manager has no extra rights over other users’ records. The server checks the JWT, membership and authorship. Unique constraints, foreign keys and group row locks protect consistency. Passwords are hashed with Argon2id and JWT (HS256) lasts 60 minutes. A public deployment would also need HTTPS and secret management.

## 7. Contributions and AI-use statement

| Role | Components from the original archive and final adaptation |
|---|---|
| Student 1 | User model, SQLAlchemy approach, Alembic, constraints, ERD and test database, adapted to five expense tables. |
| Student 2 | Assigned FastAPI, business rules, security and tests. The received archive had no real backend, so these parts were written during final integration. |
| Student 3 | Original four pages, shared design, forms, responsive layout and UI handlers, moved from chores to expenses. |
| Student 4 | Original Fetch API, auth.js, common.js, page scripts, states and integration checks, adapted to the expense API. |

The original archive contained a Dormitory Shared Chores project, not a finished Shared Expense Tracker. The final version reuses the available team components, while the domain and the missing backend were built with ChatGPT. AI was used for analysis, adaptation, code, tests and documentation. Claude was used to add account recovery, Docker support, demo data, the presentation and the English documentation. Team members must review the project and be able to explain their parts. The table shows assigned roles and available files; it does not prove authorship of missing sources.

The team uses GitHub instead of GitLab. The archive has no `.git` history, so no commits or pull requests were created automatically. Without the teacher’s approval, GitHub remains a deviation from the GitLab requirement.
