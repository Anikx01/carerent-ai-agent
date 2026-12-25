# CareRent Backend API

Asynchronous FastAPI backend for **CareRent**, a home medical equipment rental and home diagnostic sample collection platform serving Dhaka, Bangladesh.

## Tech Stack

- **API:** Python 3.12, FastAPI, Pydantic v2, Uvicorn
- **Database:** PostgreSQL 17 (`pgvector`), SQLAlchemy 2.0 (async + `asyncpg`), Alembic
- **Security:** Argon2 password hashing (`pwdlib`), HS256 JWT (`PyJWT`), Role-Based Access Control (`admin`, `coordinator`, `customer`)
- **AI / RAG:** Google GenAI SDK (`gemini-embedding-001` at 768 dims + Gemini chat) grounded via `pgvector` cosine similarity search
- **Tooling:** `uv`, Docker & Docker Compose, `pytest`, `pytest-asyncio`, `httpx`

## Modules

- `users`: Registration, JWT login, current profile, admin role/status management
- `equipment`: Public catalog filtering/search, coordinator/admin management, admin soft-delete
- `diagnostics`: Public test catalog filtering/search (fasting, turnaround, home collection)
- `requests`: Rental and diagnostic bookings with server-side BDT calculation, `SELECT ... FOR UPDATE` stock locking, cancellation stock restoration, and strict status transitions (`pending` -> `confirmed` -> `active` -> `completed` / `cancelled`)
- `knowledge`: Policy + catalog chunking, Gemini embeddings, `pgvector` semantic search, admin reindex endpoint
- `chat`: Grounded AI Care Assistant with source citations, clinical safety guardrails, and graceful `503` handling

## Local Setup

### 1. Configure Environment

Copy `.env.example` to `.env` and set `JWT_SECRET` (32+ chars) and `GEMINI_API_KEY` (Google AI Studio free tier works out of the box):

```powershell
Copy-Item .env.example .env
```
