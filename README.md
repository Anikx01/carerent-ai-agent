# CareRent Dhaka — Home Healthcare & AI Care Agent

CareRent is a full-stack medical equipment rental and home diagnostic booking platform for Dhaka, built with **FastAPI**, **async SQLAlchemy**, **PostgreSQL + `pgvector`**, and a **Google Gemini tool-calling AI agent**.

It combines transactional healthcare booking workflows (atomic stock tracking, server-side BDT pricing, JWT + RBAC) with a live RAG and tool-calling care assistant that checks real-time inventory, estimates rental quotes, retrieves policies, and enforces clinical safety guardrails.

---

## Live Deployment

- **Web Application:** https://carerent-ai-agent.onrender.com/
- **Interactive API Docs (Swagger UI):** https://carerent-ai-agent.onrender.com/docs
- **Database & `pgvector` Health Check:** https://carerent-ai-agent.onrender.com/api/v1/health/db

> **Note:** Hosted on Render's Free Tier. If the service has been idle for 15+ minutes, the first request may take ~50 seconds to wake up.

---

## Demo Accounts

Use the **Sign In** quick-fill buttons in the UI (or `POST /api/v1/auth/login` in Swagger), or create a new customer account via **Sign Up** (`POST /api/v1/auth/register`).

| Role            | Email                         | Password        | Permissions                                                                                            |
| :-------------- | :---------------------------- | :-------------- | :----------------------------------------------------------------------------------------------------- |
| **Customer**    | `customer@carerent.com.bd`    | `Customer@1234` | Browse catalogs, create/cancel own bookings, use authenticated AI agent (`/api/v1/chat/me`)            |
| **Coordinator** | `coordinator@carerent.com.bd` | `Coord@1234`    | View all customer requests and update order statuses (`confirmed`, `active`, `completed`, `cancelled`) |
| **Admin**       | `admin@carerent.com.bd`       | `Admin@1234`    | Full order lifecycle management and user administration (`/api/v1/users`)                              |

---

## Core Features

- **Gemini Tool-Calling Agent + `pgvector` RAG**
  - **Public Agent (`POST /api/v1/chat`):** Queries live PostgreSQL stock, computes exact BDT rental quotes (daily/monthly rate + refundable deposit + delivery fee), checks diagnostic fasting rules, and retrieves Dhaka delivery/bKash/Nagad refund policies via `pgvector` cosine similarity search.
  - **Authenticated Agent (`POST /api/v1/chat/me`):** JWT-protected mode that scopes tool calls strictly to the logged-in user's bookings and order statuses.
  - **Clinical Safety Guardrails:** Refuses to prescribe medical dosages or oxygen flow rates (`L/min`) and directs patients to a physician or emergency care.
- **Medical Equipment Rentals**
  - Filterable Dhaka catalog (8 seeded items with daily/monthly BDT rates, refundable deposits, delivery fees, and prescription flags).
  - Server-side cost calculation and atomic stock deduction on booking, with automatic stock restoration upon cancellation.
- **Home Diagnostic Collection**
  - Filterable lab test catalog (8 seeded tests with sample types, turnaround hours, and fasting requirements).
  - Multi-test selection with automatic total calculation plus a flat **150 BDT** home collection fee.
- **Authentication & RBAC**
  - Password hashing, JWT (`HS256`) access tokens, and role-based route protection (`customer`, `coordinator`, `admin`).
- **MCP Server Integration**
  - Exposes CareRent catalog, quote, and knowledge tools via `app/mcp_server.py`.

---

## Tech Stack

| Layer                        | Technology                                                                    |
| :--------------------------- | :---------------------------------------------------------------------------- |
| **Backend API**              | FastAPI, Python 3.12+, `uv`, Pydantic v2                                      |
| **Database & Vector Search** | PostgreSQL, async SQLAlchemy (`asyncpg`), Alembic, `pgvector`                 |
| **AI & Embeddings**          | Google Gemini API (`gemini-3.5-flash-lite`, `gemini-embedding-001`, 768 dims) |
| **Frontend UI**              | Single-page HTML, Tailwind CSS, Vanilla JavaScript (`app/static/index.html`)  |
| **Auth & Security**          | JWT (`HS256`), Role-Based Access Control (RBAC)                               |
| **Testing & Deployment**     | `pytest`, Docker, Render                                                      |

---

## Project Structure

```text
CareRent/
├── alembic/                  # Database migrations
├── app/
│   ├── api/v1/               # Versioned API router aggregator
│   ├── core/                 # Settings (config.py), JWT security, exception handlers
│   ├── db/                   # Async SQLAlchemy engine, session, base models
│   ├── modules/              # Domain modules (users, equipment, diagnostics, requests, knowledge, chat)
│   ├── static/index.html     # CareRent web interface
│   ├── main.py               # FastAPI entrypoint
│   └── mcp_server.py         # Model Context Protocol (MCP) tool server
├── scripts/
│   ├── seed.py               # Seeds demo users, equipment, diagnostics, and sample requests
│   └── ingest_knowledge.py   # Generates Gemini embeddings and indexes 22 pgvector chunks
├── tests/                    # Automated API & workflow tests
├── Dockerfile                # Production container configuration
└── pyproject.toml            # Dependencies managed with uv
```
