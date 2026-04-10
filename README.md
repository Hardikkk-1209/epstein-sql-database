# EPSTEIN FILES — SQL Chatbot
**100% Free · No API Keys · PostgreSQL + FastAPI + HTML**

---

## What You Get

| File | Purpose |
|------|---------|
| `backend/schema_and_seed.sql` | Run in pgAdmin to create all tables + seed data |
| `backend/main.py` | FastAPI server — keyword SQL search engine |
| `backend/requirements.txt` | Python dependencies |
| `frontend/index.html` | Chat UI — open directly in browser |

### 7 PostgreSQL Tables
| Table | Records | Content |
|-------|---------|---------|
| `associates` | 18 | Epstein's full network with descriptions and status |
| `victims` | 10 | Court identifiers, testimonies, case references |
| `properties` | 7 | All properties with values and notable events |
| `timeline_events` | 34 | Full chronology 1953–2024 with sources |
| `court_documents` | 9 | NPA, indictments, civil suits, unsealed docs |
| `financial_records` | 14 | Assets, donations, settlements in USD |
| `flights` | 15 | Flight logs with passengers and routes |

---

## Setup (3 Steps)

### Step 1 — PostgreSQL Database

1. Open **pgAdmin**
2. Right-click **Databases** → **Create** → **Database**
3. Name it: `epstein_files`
4. Click the database → click **Query Tool**
5. Open `backend/schema_and_seed.sql` → paste it all → press **F5** (Run)
6. You should see a results table showing record counts per table ✅

### Step 2 — Backend

```bash
cd backend

# Install Python packages
pip install -r requirements.txt

# Set your PostgreSQL password
# Windows:
set DB_PASSWORD=your_postgres_password

# Mac/Linux:
export DB_PASSWORD=your_postgres_password

# Start the server
uvicorn main:app --reload --port 8000
```

You should see:
```
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     Application startup complete.
```

Visit http://localhost:8000/health — should return `{"status":"ok","db":"connected"}`

### Step 3 — Frontend

Simply open `frontend/index.html` in your browser.

No server needed for the frontend.

---

## How It Works

```
You type a question
        ↓
Frontend sends POST to http://localhost:8000/query
        ↓
Backend extracts keywords from your message
        ↓
Backend detects intent (flights? financials? associates? etc.)
        ↓
Backend runs ILIKE keyword search across relevant PostgreSQL tables
        ↓
Results formatted and returned as structured answer
        ↓
Frontend renders the answer
```

**Zero AI. Zero API keys. Pure SQL search.**

---

## Verify Data in pgAdmin

After running the SQL file you can run these queries directly in pgAdmin:

```sql
-- See all associates
SELECT name, role, status FROM associates ORDER BY id;

-- See all flights
SELECT flight_date, origin, destination, passengers FROM flights ORDER BY flight_date;

-- See all financial records sorted by amount
SELECT entity, record_type, amount_usd FROM financial_records ORDER BY amount_usd DESC;

-- Search for a specific person
SELECT * FROM associates WHERE name ILIKE '%maxwell%';

-- Timeline of key events
SELECT event_date, title, category FROM timeline_events ORDER BY event_date;

-- Court documents
SELECT title, doc_type, filing_date FROM court_documents ORDER BY filing_date;
```

---

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `GET /health` | GET | Check DB connection |
| `GET /stats` | GET | Record count per table |
| `POST /query` | POST | Main search — body: `{"message": "your question"}` |
| `GET /table/{name}` | GET | Browse a full table |

---

## Common Issues

**"Cannot reach backend"** — Make sure `uvicorn main:app --reload --port 8000` is running

**"DB connection error"** — Check `DB_PASSWORD` env variable matches your PostgreSQL password

**Tables empty** — Re-run `schema_and_seed.sql` in pgAdmin Query Tool

**Port 8000 busy** — Use `uvicorn main:app --reload --port 8001` and update `API` in `frontend/index.html`
