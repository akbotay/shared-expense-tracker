# Final Project Report
## Shared Expense Tracker

**Course:** CSS 225 Web Programming Fundamentals  
**Topic:** 15, Shared Expense Tracker  
**Team:** 4 students  
**Date:** 16 December 2026

### 1. Description and goal

Shared Expense Tracker records shared expenses of friends, students and other groups. Instead of counting by hand, users record purchases with a payer and participants. The system calculates equal shares and shows who has a positive or negative balance.

A user can create a group, invite friends with a unique code, view members, add an expense, view its shares, and edit or delete their own records. The application does not make bank transfers; it only records what members owe each other.

### 2. Features and architecture

| Component | Implementation |
|---|---|
| Frontend | Responsive pages for login, registration, password reset, groups, group details and account. HTML, CSS, vanilla JavaScript. |
| Integration | Fetch API, async/await, HTTP status handling, data from the API. |
| Backend | Python and FastAPI with separate routers, schemas, models and services; Pydantic v2. |
| Database | PostgreSQL, SQLAlchemy 2.x, Alembic. |
| Security | Argon2id, expiring JWT, server-side membership and authorship checks, logout, recovery codes, limit on failed attempts. |
| UX | Forms, dialogs, search, Expenses / Balances / Members tabs, loading, empty, error and success states. |
| Deployment | Docker Compose with application and PostgreSQL containers. |

Data flows from the browser to FastAPI, SQLAlchemy and PostgreSQL, and returns as JSON. Amounts, names, groups and debts are not hardcoded in HTML. The browser stores only the authentication token.

### 3. Database and business logic

There are five tables: users, groups, memberships, expenses and expense_shares. Relations and constraints are shown in `backend/docs/ERD.md`. Database constraints keep memberships and invite codes unique. Foreign keys prevent linking an expense or share to a member of another group. An expense and its shares are written in one transaction. Changes inside a group are serialized by locking the group row.

The single currency is the Kazakhstani tenge. An expense is a positive whole number. PostgreSQL stores integer tiyn, so floating-point errors cannot occur. Splitting 100 ₸ among 3 participants gives 33.34, 33.33 and 33.33 ₸; participants with the lowest IDs receive the remaining tiyn.

**Balance = amount the member paid − sum of their saved shares.**

For example, Alice pays 12,000 ₸ for three people. Each share is 4,000 ₸, so Alice has +8,000 ₸ and the others −4,000 ₸ each. Group balances always add up to 0.

A new member does not change old shares. When the creator edits an expense, only its shares are recalculated. All members can add expenses, only the creator can change them, and outsiders cannot see the group.

### 4. Verification results

| Check | Result |
|---|---|
| Alembic upgrade head and check | Passed; schema matches the models. |
| Automated backend tests | **24 passed** on a separate PostgreSQL database. |
| Authentication, CRUD, validation | Registration, login, 400, 401, 403, 404, 409, 422, 429 and expense CRUD. |
| Business rules | Rounding, zero total balance, invalid payer or participant, unchanged shares after joining. |
| Database constraints | Unique membership, positive amount, members belong to the group. |
| Real HTTP requests | Passed, including concurrent join (200 and 409) and data after a server restart. |
| Browser scenario | Passed on desktop and mobile sizes with Chromium. |
| Account recovery | Reset, change password and new code checked by tests and in the browser. |

Tests use a real PostgreSQL server without SQLite or a mock API. There is one non-critical deprecation warning about TestClient and httpx.

### 5. How to run

Run `docker compose up --build` and open http://localhost:8000. Manual setup, tests and demo data are described in `README.md`.

### 6. Contributions, integration and AI use

The original archive held models, a migration and frontend integration for Dormitory Shared Chores, and no real FastAPI backend. The final version was adapted to topic 15 while keeping the design, pages, UI components and the approach to models, migrations and API integration. Assigned roles: Student 1, database; Student 2, server and rules; Student 3, layout and UI; Student 4, integration and checks. GitHub history should confirm each member’s actual contribution.

ChatGPT was used to analyse the sources, adapt and extend the project, test it and prepare documentation. Claude was used to add account recovery, Docker support, demo data, the presentation and the English documentation. Team members must understand the code and verify it at the defence. Using GitHub instead of GitLab needs the teacher’s approval. The project is delivered as an archive without new commits or pull requests.

### 7. Conclusion

The application implements the topic’s business logic: protected accounts, groups joined by code, expense CRUD, payer and participant selection, exact equal splitting and saved balances.
