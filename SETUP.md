# Setup Guide

## Prerequisites

| Tool | Minimum Version | Check |
|------|----------------|-------|
| Python | 3.12+ | `python3 --version` |
| pip | Latest | `python3 -m pip --version` |
| OpenAI API key | — | [platform.openai.com](https://platform.openai.com) |

---

## 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

This installs Flask, Django, OpenAI SDK, gTTS, and everything else in one shot.

---

## 2. Configure Environment Variables

```bash
cp backend/.env.example backend/.env
```

Open `backend/.env` and fill in:

```env
OPENAI_API_KEY=sk-proj-...your-key-here...
```

The vector store ID is already pre-configured with the passport knowledge base.  
If you want to rebuild it from scratch, run:

```bash
cd backend
python create_vector_store.py
# Copy the printed ID and paste it into core/rag_service.py → VECTOR_STORE_ID
```

---

## 3. Apply Database Migrations

Django needs a local SQLite database for chat history:

```bash
cd backend
python manage.py migrate
cd ..
```

---

## 4. Run the Application

**Option A — Use the startup script (recommended):**

```bash
chmod +x run.sh
./run.sh
```

**Option B — Run servers manually in two terminals:**

```bash
# Terminal 1 — AI/voice backend (Django)
cd backend && python manage.py runserver 8000

# Terminal 2 — UI frontend (Flask)
cd frontend && python app.py
```

---

## 5. Open in Browser

| Server | URL | Purpose |
|--------|-----|---------|
| Frontend | http://localhost:5000 | Main UI — start here |
| Backend | http://localhost:8000 | AI/voice API (internal) |

---

## Development Tips

- Flask runs in debug mode by default — it auto-reloads on file changes.
- Django also watches for changes with `StatReloader`.
- The frontend calls the backend at `http://127.0.0.1:8000`. If you change the Django port, update `DJANGO_BACKEND` in `frontend/app.py`.
- The OpenAI vector store is read-only at runtime; `create_vector_store.py` only needs to run once.

---

## Troubleshooting

**`ModuleNotFoundError: No module named 'flask'`**  
→ Run `pip install -r requirements.txt` again. If using a venv, make sure it's activated.

**`OPENAI_API_KEY not found`**  
→ Check that `backend/.env` exists and the key is correct. The `.env` must be in the `backend/` directory.

**Voice button not working**  
→ Web Speech API requires HTTPS or `localhost`. Make sure you're opening `http://localhost:5000`, not an IP address.

**Django port 8000 already in use**  
→ `lsof -ti:8000 | xargs kill` then restart.
