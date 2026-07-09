# SajiloSewa — E-Governance Guidance Platform

> **Sajilo** (सजिलो) means *easy* in Nepali. **Sewa** (सेवा) means *service*.

SajiloSewa is an AI-powered civic guidance platform that helps citizens of Nepal navigate government services — starting with passport applications. It combines a clean web interface, intelligent document checklist, voice search, and an AI assistant backed by OpenAI's RAG (Retrieval-Augmented Generation).

---

## Features

| Feature | Description |
|---------|-------------|
| **Service Guidance** | Step-by-step instructions for passport applications |
| **Document Checklist** | Interactive list of required documents with readiness score |
| **Smart Search** | Keyword search over the knowledge base |
| **AI Assistant** | Ask any question — answered using official passport documentation |
| **Voice Input** | Speak your question; transcribed via Web Speech API |
| **Text-to-Speech** | AI responses read aloud in English or Nepali |
| **File Upload** | Upload and review your documents before visiting the office |
| **Bilingual** | English and Nepali language toggle |

---

## Tech Stack

```
Frontend  →  Flask 3.x   (Python)   — UI server on port 5000
Backend   →  Django 6.x  (Python)   — AI/voice server on port 8000
AI        →  OpenAI Responses API   — GPT-4o with file_search (RAG)
TTS       →  gTTS                   — Google Text-to-Speech
Speech    →  Web Speech API         — Browser-native STT
Styling   →  Tailwind CSS (CDN)     — Utility-first CSS
```

---

## Quick Start

```bash
# 1. Clone and enter the project
git clone <repo-url>
cd sajilo-sewa

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set up environment variables
cp backend/.env.example backend/.env
# → Edit backend/.env and add your OPENAI_API_KEY

# 4. Apply database migrations
cd backend && python manage.py migrate && cd ..

# 5. Start both servers
./run.sh
```

Then open **http://localhost:5000** in your browser.

> See [SETUP.md](SETUP.md) for detailed instructions.

---

## Project Structure

```
sajilo-sewa/
├── README.md            ← You are here
├── SETUP.md             ← Installation guide
├── API.md               ← API endpoint reference
├── ARCHITECTURE.md      ← System design overview
├── CONTRIBUTING.md      ← How to add features or services
├── CHANGELOG.md         ← Version history
├── requirements.txt     ← All Python dependencies
├── run.sh               ← Start both servers
├── .gitignore
│
├── frontend/            ← Flask UI server (port 5000)
│   ├── app.py           ← Main Flask application
│   ├── data/            ← Knowledge base JSON files
│   ├── static/          ← CSS, JS, images
│   └── templates/       ← Jinja2 HTML templates
│
└── backend/             ← Django AI/voice server (port 8000)
    ├── manage.py
    ├── voicechat/       ← Django project config
    └── core/            ← Main app (views, models, RAG)
```

---

## Services

| Service | Status |
|---------|--------|
| Passport | ✅ Live |
| Citizenship | 🔜 Coming soon |
| PAN Registration | 🔜 Coming soon |
| Birth/Marriage Records | 🔜 Coming soon |

---

## Branch Flow

```
develop  →  test  →  prod  →  main
```

| Branch | Purpose |
|--------|---------|
| `main` | Docs + skeleton only — always clean |
| `develop` | Daily work / dump |
| `test` | Verification before promoting |
| `prod` | Stable, deployable code |

See [BRANCHES.md](BRANCHES.md) for full workflow.

---

## Built At

Protobytes Hackathon 2025 — Team: Aayam, Aman, Dilasha, Manu
