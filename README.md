# Internal Wallet Service (Dino Ventures)

A high-integrity wallet service for application-specific credits (e.g. Gold Coins, Loyalty Points). Double-entry ledger, idempotent APIs, and safe concurrency handling.

## Tech Stack

- **Python 3.12**, **FastAPI** – REST API
- **PostgreSQL** – ACID storage, row-level locking
- **SQLAlchemy 2** – ORM and migrations

PostgreSQL was chosen for strong consistency, `SELECT FOR UPDATE` for locking, and proven behavior under load. FastAPI gives async-ready request handling and clear API contracts.

## Run with Docker (recommended)

**How to spin up the database and run the seed script:**  
Run `docker compose up --build`. This starts PostgreSQL; when the DB is healthy, the `seed` service runs automatically and inserts asset types, system Treasury, and two users (user1: 100 GOLD, user2: 50 GOLD). No manual seed step needed.

```bash
docker compose up --build
```

- API: http://localhost:8010 (host port in `docker-compose.yml`; change if in use)  
- Docs: http://localhost:8010/docs  
- DB: `localhost:5434`, user/pass `wallet/wallet`, database `wallet`

## Run locally (no Docker)

1. **Install dependencies** (required; includes `psycopg2` for PostgreSQL):

   ```bash
   pip install -r requirements.txt
   ```

2. Have PostgreSQL running, then set the database URL:
   - PowerShell: `$env:DATABASE_URL="postgresql://wallet:wallet@localhost:5434/wallet"`
   - Bash: `export DATABASE_URL=postgresql://wallet:wallet@localhost:5434/wallet`  
   (Use port 5434 if the DB is the one from Docker; otherwise your Postgres port.)

3. Create tables and seed:

   ```bash
   python scripts/seed.py
   ```
   Or run `./setup.sh` (Bash only).

4. Start the API:

   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8010
   ```

## Seed data

- **Asset types:** GOLD (Gold Coins), DIAMONDS, POINTS (Loyalty Points)
- **System account:** Treasury (one per asset) – source/sink for credits
- **Users:** `user1` (100 GOLD), `user2` (50 GOLD)

To use raw SQL instead of the Python seed (tables must already exist, e.g. after one app start):

```bash
psql "$DATABASE_URL" -f seed.sql
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/topup` | Credit user wallet (e.g. after payment) |
| POST | `/api/v1/bonus` | Grant free credits (e.g. referral) |
| POST | `/api/v1/spend` | Debit user wallet (in-app purchase) |
| GET | `/api/v1/balance/{user_id}/{asset_code}` | Current balance |
| GET | `/health` | Liveness |

All mutating operations require an `idempotency_key` in the body (unique per logical operation). Repeating the same key returns the same result and does not apply the operation again.

### Example

```bash
# Balance
curl http://localhost:8000/api/v1/balance/user1/GOLD

# Top-up (idempotency key must be unique per operation)
curl -X POST http://localhost:8000/api/v1/topup -H "Content-Type: application/json" \
  -d '{"idempotency_key":"topup-1","user_id":"user1","asset_code":"GOLD","amount":50}'

# Spend
curl -X POST http://localhost:8000/api/v1/spend -H "Content-Type: application/json" \
  -d '{"idempotency_key":"spend-1","user_id":"user1","asset_code":"GOLD","amount":30}'
```

## Testing

Run the test script (uses Python stdlib only; replace the URL if your API runs on another port):

```bash
python scripts/test_api.py http://localhost:8010
```

**Sample test data (after seed):**

| Action | Request body / path | Expected |
|--------|---------------------|----------|
| Get balance | `GET /api/v1/balance/user1/GOLD` | `{"account_id":4,"asset_code":"GOLD","balance":100}` |
| Get balance | `GET /api/v1/balance/user2/GOLD` | `{"account_id":5,"asset_code":"GOLD","balance":50}` |
| Top-up | `POST /api/v1/topup` `{"idempotency_key":"k1","user_id":"user1","asset_code":"GOLD","amount":25}` | `{"transaction_id":N,"type":"topup","success":true,"balance_after":125}` |
| Bonus | `POST /api/v1/bonus` `{"idempotency_key":"k2","user_id":"user2","asset_code":"GOLD","amount":10}` | `{"balance_after":60}` |
| Spend | `POST /api/v1/spend` `{"idempotency_key":"k3","user_id":"user1","asset_code":"GOLD","amount":30}` | `{"balance_after":95}` |
| Same key again (idempotent) | Same `idempotency_key` as a previous request | Same response as first time, no double apply |
| Over-spend | `POST /api/v1/spend` with `amount` &gt; balance | `400` with `"detail":"Insufficient balance"` |

## Concurrency and correctness

- **Double-entry ledger:** Every movement is two entries (debit one account, credit another); sum per transaction is zero. Balances are derived from `SUM(ledger_entries.amount)` per account.
- **Row-level locking:** For each transaction we lock the affected accounts with `SELECT ... FOR UPDATE` in a **fixed order** (by `account_id` ascending) so all threads lock in the same order and **deadlocks** are avoided.
- **Idempotency:** Clients send an `idempotency_key`. The server reserves the key in the DB before doing work. Duplicate requests with the same key get the stored response and do not run the operation again.
- **No negative balance:** Spend checks balance under the same transaction and lock before debiting; if insufficient, the transaction is aborted.

## Project structure

```
cursor-dino/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI app, routes, startup
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py           # Settings (DATABASE_URL)
│   │   └── database.py         # Engine, SessionLocal, init_db, get_db
│   ├── models/
│   │   ├── __init__.py
│   │   ├── base.py             # SQLAlchemy declarative base
│   │   ├── enums.py            # OwnerType, TransactionType
│   │   └── account.py          # AssetType, Account, LedgerTransaction, LedgerEntry, IdempotencyKey
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── wallet.py           # Request/response Pydantic models
│   ├── repositories/
│   │   ├── __init__.py
│   │   └── ledger.py           # LedgerRepository: double-entry, locking, balance
│   ├── services/
│   │   ├── __init__.py
│   │   └── wallet.py           # WalletService: topup, bonus, spend, balance, idempotency
│   └── api/
│       ├── __init__.py
│       ├── deps.py             # get_db dependency
│       └── v1/
│           ├── __init__.py     # API router aggregation
│           └── wallet.py       # Wallet REST endpoints
├── scripts/
│   ├── seed.py                 # DB init + seed data
│   └── test_api.py             # API test script
├── seed.sql                    # Optional raw SQL seed
├── setup.sh
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

---

## Assignment checklist (Internal Wallet Service)

Use this to confirm the submission meets all requirements before sending.

### Core requirements

| Requirement | Status | Where in the project |
|-------------|--------|----------------------|
| **A. Data seeding & setup** | | |
| Script to initialize DB (seed.sql or migration) | ✅ | `scripts/seed.py`, `seed.sql`, `setup.sh` |
| 1. Asset types (e.g. Gold Coins, Diamonds, Loyalty Points) | ✅ | Seed: GOLD, DIAMONDS, POINTS in `scripts/seed.py` & `seed.sql` |
| 2. At least one system wallet (Treasury/Revenue) | ✅ | Treasury account per asset in seed |
| 3. At least two users with initial balances | ✅ | user1 (100 GOLD), user2 (50 GOLD) in seed |
| **B. API endpoints** | | |
| RESTful endpoints for transactions & balance | ✅ | `POST /api/v1/topup`, `bonus`, `spend`; `GET /api/v1/balance/{user_id}/{asset_code}` |
| **C. Functional logic** | | |
| Tech: backend + relational DB with ACID | ✅ | Python, FastAPI, PostgreSQL, SQLAlchemy |
| 1. Wallet top-up (purchase → credit wallet) | ✅ | `POST /api/v1/topup` (assumes payment exists) |
| 2. Bonus/incentive (free credits) | ✅ | `POST /api/v1/bonus` |
| 3. Purchase/spend (user spends credits) | ✅ | `POST /api/v1/spend` |
| **D. Critical constraints** | | |
| Concurrency & race conditions handled | ✅ | Row-level locks (`SELECT ... FOR UPDATE`), lock order by `account_id` in `app/repositories/ledger.py` |
| Idempotency | ✅ | `idempotency_key` on all mutate endpoints; reserve-then-execute in `app/services/wallet.py` |
| **E. Deliverables** | | |
| Source code | ✅ | Repo / zip |
| seed.sql or setup script | ✅ | `seed.sql`, `scripts/seed.py`, `setup.sh` |
| README: how to spin up DB and run seed | ✅ | “Run with Docker” and “Run locally” above |
| README: technology choice and why | ✅ | “Tech Stack” and “Concurrency and correctness” above |
| README: strategy for handling concurrency | ✅ | “Concurrency and correctness” (locking, idempotency, no negative balance) |

### Brownie points

| Item | Status | Where |
|------|--------|--------|
| Deadlock avoidance | ✅ | `_lock_accounts()` in `app/repositories/ledger.py`: lock accounts by `account_id` ascending so all threads use same order |
| Ledger-based (double-entry) | ✅ | `ledger_transactions` + `ledger_entries`; every move = debit + credit; balance = `SUM(ledger_entries.amount)` |
| Containerization (Dockerfile + docker-compose) | ✅ | `Dockerfile`, `docker-compose.yml` (app, db, seed) |
| Hosting (public URL) | ⬜ | Optional; deploy to Render/Railway/AWS/etc. and add live URL to README if you do it |
