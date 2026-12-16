# ER diagram — Shared Expense Tracker

```mermaid
erDiagram
    USERS ||--o{ MEMBERSHIPS : joins
    GROUPS ||--o{ MEMBERSHIPS : contains
    GROUPS ||--o{ EXPENSES : contains
    MEMBERSHIPS ||--o{ EXPENSES : payer
    MEMBERSHIPS ||--o{ EXPENSES : creator
    EXPENSES ||--|{ EXPENSE_SHARES : splits
    MEMBERSHIPS ||--o{ EXPENSE_SHARES : participant
    USERS {
        int id PK
        string name
        string email UK
        string password_hash
        string recovery_code_hash
        int token_version
        datetime created_at
    }
    GROUPS {
        int id PK
        string name
        string join_code UK
        datetime created_at
    }
    MEMBERSHIPS {
        int id PK
        int user_id FK
        int group_id FK
        string role
        datetime joined_at
    }
    EXPENSES {
        int id PK
        int group_id FK
        string description
        bigint amount_tiyn
        int payer_id FK
        int created_by_id FK
        datetime created_at
    }
    EXPENSE_SHARES {
        int expense_id PK,FK
        int user_id PK,FK
        int group_id FK
        bigint amount_tiyn
    }
```

- Memberships: UNIQUE(user_id, group_id).
- Expenses: payer_id + group_id and created_by_id + group_id reference memberships(user_id, group_id). The description cannot be blank and amount_tiyn is positive. UNIQUE(id, group_id).
- Expense shares: composite primary key (expense_id, user_id); composite foreign keys (expense_id, group_id) and (user_id, group_id) prevent cross-group allocation. Amount is nonnegative. Expense deletion cascades to all its shares.
- The service calculates shares in integer tiyn (100 per KZT) and writes the expense and shares in the same database transaction. Joining a group changes only memberships.
