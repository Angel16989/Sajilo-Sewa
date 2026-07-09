# Architecture

## Overview

SajiloSewa uses a two-server architecture: a Flask frontend for the UI and a Django backend for AI processing. The browser only talks to Flask; Flask talks to Django.

```
┌─────────────────────────────────────────────────────────────────┐
│                         User's Browser                          │
│                                                                 │
│   ┌────────────────────────────────────────────────────────┐   │
│   │  HTML + Tailwind CSS  │  Web Speech API  │  JS modules │   │
│   └────────────────────────────────────────────────────────┘   │
└──────────────────────────┬──────────────────────────────────────┘
                           │  HTTP (port 5000)
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│                   Flask Frontend  (port 5000)                    │
│                                                                  │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────────────────┐  │
│  │  Templates  │  │  ServiceMgr  │  │  Static files          │  │
│  │  base.html  │  │  search()    │  │  voice_adapter.js      │  │
│  │  index.html │  │  checklist() │  │  voice_search.js       │  │
│  │  service.   │  │  readiness() │  │  custom.css            │  │
│  │  html       │  └──────────────┘  └────────────────────────┘  │
│  └─────────────┘                                                 │
│                                                                  │
│  Routes: /  /service/<type>  /api/search  /api/requirements     │
│           /api/readiness  /api/query/  /api/speak  /api/upload  │
└──────────────────────────┬───────────────────────────────────────┘
                           │  HTTP (port 8000)
                           │  POST /speak/
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│                  Django Backend  (port 8000)                     │
│                                                                  │
│  ┌────────────┐    ┌──────────────┐    ┌───────────────────┐    │
│  │  views.py  │───▶│ rag_service  │───▶│  OpenAI API       │    │
│  │  /speak/   │    │  query_rag() │    │  Responses API    │    │
│  └────────────┘    └──────────────┘    │  GPT-4o           │    │
│        │                               │  file_search tool │    │
│        ▼                               └────────┬──────────┘    │
│  ┌───────────┐                                  │               │
│  │   gTTS    │◀─────────── AI answer ───────────┘               │
│  │  (TTS)    │                                                   │
│  └───────────┘                                                   │
│        │                                                         │
│        ▼                                                         │
│   JSON response: { response_text, audio_base64 }                │
└──────────────────────────────────────────────────────────────────┘
                           │
                           ▼
              ┌────────────────────────┐
              │   OpenAI Vector Store  │
              │  ID: vs_698d9c6c...    │
              │  Source: passport      │
              │  records.docx          │
              └────────────────────────┘
```

---

## Data Flow — User asks a question

```
1. User types or speaks a question on the landing page
2. Browser POSTs { question } to Flask  →  /api/query/
3. Flask POSTs { speechText }  to Django  →  /speak/
4. Django calls query_rag(question) in rag_service.py
5. OpenAI Responses API searches the vector store (passport knowledge)
6. GPT-4o synthesises an answer from retrieved chunks
7. gTTS converts the answer text to an MP3 file
8. Django returns { response_text, audio_base64 } to Flask
9. Flask returns { answer } to browser
10. Browser displays the answer text
```

---

## Data Flow — Search on the service page

```
1. User types in the search box (or taps the mic)
2. Browser GETs  /api/search?q=<query>  →  Flask
3. Flask's ServiceManager scans passport_checklist.json
   and passport_guide.json in-memory
4. Returns matching sections, steps, and FAQs as JSON
5. Browser renders the results cards
```

---

## Key Files

| File | Role |
|------|------|
| `frontend/app.py` | Flask routes, ServiceManager class |
| `frontend/data/passport_checklist.json` | Tutorial sections and steps |
| `frontend/data/passport_guide.json` | Services, requirements, fees, FAQs |
| `frontend/templates/base.html` | Shared HTML shell (header + footer) |
| `backend/core/rag_service.py` | OpenAI RAG call |
| `backend/core/views.py` | Django endpoint, gTTS integration |
| `backend/core/models.py` | Chat history model (SQLite) |

---

## Design Decisions

**Why two servers?**  
Django was used for the voice/AI features because the team was more familiar with it for async patterns. Flask handles the UI because it's lighter. They communicate over localhost HTTP.

**Why OpenAI file_search (RAG) over prompt stuffing?**  
The passport knowledge base document is large. RAG retrieves only the relevant chunks before sending to GPT-4o, keeping token cost low and answers accurate.

**Why no database for sessions?**  
`current_service` is stored in a Flask global for simplicity. In production this would move to a proper session store. The Django side uses SQLite only for chat history logging.
