# API contract

Base URL: `/api`. All requests are JSON. Protected routes require `Authorization: Bearer <JWT>`. Swagger UI: `/docs`.

| Method | Path | Request | Result |
|---|---|---|---|
| POST | /auth/register | name, email, password | 201 user |
| POST | /auth/login | email, password | 200 access_token, token_type |
| GET | /users/me | — | 200 current user |
| GET | /groups | — | 200 list of group summaries |
| POST | /groups | name | 201 group and members |
| POST | /groups/join | join_code | 200 group and members |
| GET | /groups/{id} | — | 200 group, members, expenses |
| GET | /groups/{id}/expenses | — | 200 expense list |
| POST | /groups/{id}/expenses | description, amount, payer_id, participant_ids | 201 expense |
| GET | /expenses/{id} | — | 200 expense |
| PUT | /expenses/{id} | description, amount, payer_id, participant_ids | 200 expense |
| DELETE | /expenses/{id} | — | 204 |

Group summary: id, name, join_code, role, member_count, expense_count, total_tiyn, balance_tiyn. Group detail also returns members (user_id, name, role, balance_tiyn). GET group includes expenses to provide one consistent snapshot.

Expense: id, group_id, description, amount (integer KZT), amount_tiyn, payer_id, payer_name, created_by_id, created_at, shares (user_id, name, amount_tiyn), can_edit, can_delete. The last two fields are UI hints, not authorization.

Errors: 401 missing/invalid token, 403 modification by a non-creator, 404 unknown code or resource not visible to caller, 409 duplicate email/membership, 422 malformed or invalid input. Internal errors are not shown as stack traces in the frontend.

## Account recovery

| Method | Path | Request | Result |
|---|---|---|---|
| POST | /auth/reset-password | email, recovery_code, new_password | 200 new recovery_code |
| POST | /users/me/recovery-code | password | 200 recovery_code |
| PUT | /users/me/password | current_password, new_password | 200 access_token, token_type |

400 wrong recovery code or current password, 429 too many failed attempts (also applies to /auth/login).
