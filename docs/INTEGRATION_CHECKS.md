# Checks before submission

## Completed

- Alembic upgrade head and alembic check on PostgreSQL: passed.
- Automated tests on a separate PostgreSQL database: 24 passed.
- HTTP integration without mocks: passed, including static files, API, concurrent join requests (200 and 409), data after a backend restart and deletion.
- Browser scenario with Chromium: passed, including group create and join, expense CRUD, balances, mobile size and logout.
- Account recovery in the browser: passed at desktop and mobile widths.

## Manual checklist

| Check | Expected result |
|---|---|
| Docker | `docker compose up --build` starts the app; the tests service passes |
| Login and registration | Valid forms work; wrong password and duplicate email are rejected |
| Recovery | The code resets the password once; a wrong code is rejected |
| Protected API | 401 without a valid JWT |
| Create and join | Invalid code shows an error; joining twice gives 409 |
| Expense CRUD | Add, view, edit, delete, balances update |
| Participants | At least one; payer and participants are group members |
| Another user’s expense | No edit buttons; a direct request is rejected |
| Old shares | A new member does not change them and has balance 0 |
| Restart | Records remain after reload and server restart |
| Rounding | 100 ₸ for three is 33.34 + 33.33 + 33.33 |
| Network error | Stop the backend, see the error and Try again |
| States | Loading, empty list, form errors, success message |
| Mobile | No horizontal scrolling at 390 px; keyboard tabs and Escape in dialogs |
| Security | No .env, tokens or real passwords in Git; names are shown as text |
| Repository | Branches, merge or pull requests and reviews by all students |
