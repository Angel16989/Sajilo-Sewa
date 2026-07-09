# Docker Guide

SajiloSewa runs as two containers managed by Docker Compose:

| Container | Image | Port | Role |
|-----------|-------|------|------|
| `frontend` | python:3.12-slim | 5000 | Flask UI server |
| `backend`  | python:3.12-slim | 8000 | Django AI/voice server |

---

## Prerequisites

- Docker — https://docs.docker.com/get-docker/
- Docker Compose v2 (`docker compose version`)

---

## Setup

```bash
# 1. Copy the env file and add your OpenAI key
cp backend/.env.example backend/.env
# Edit backend/.env → paste your OPENAI_API_KEY

# 2. Build and start both containers
docker compose up --build
```

Open **http://localhost:5000** in your browser.

---

## Common Commands

```bash
# Start in background
docker compose up -d

# View logs
docker compose logs -f

# View logs for one service
docker compose logs -f frontend
docker compose logs -f backend

# Stop everything
docker compose down

# Rebuild after code changes
docker compose up --build

# Remove containers + volumes (full reset)
docker compose down -v
```

---

## How Containers Communicate

In Docker the two containers talk over an internal network.
The frontend reaches the backend at `http://backend:8000` (the service name),
not `localhost:8000`. This is set automatically via the `DJANGO_BACKEND`
environment variable in `docker-compose.yml` — you don't need to change anything.

When running **without Docker** (plain `./run.sh`), `DJANGO_BACKEND` defaults
to `http://127.0.0.1:8000` automatically.

---

## Persistent Data

Two named volumes keep data between restarts:

| Volume | Contains |
|--------|----------|
| `backend_db` | Django SQLite database (chat history) |
| `uploads` | User-uploaded documents |

---

## Environment Variables

| Variable | Where set | Description |
|----------|-----------|-------------|
| `OPENAI_API_KEY` | `backend/.env` | Required for AI Q&A and voice |
| `DJANGO_BACKEND` | `docker-compose.yml` | URL the frontend uses to reach Django |
