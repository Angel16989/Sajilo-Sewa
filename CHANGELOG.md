# Changelog

All notable changes to SajiloSewa are documented here.

---

## [1.1.0] — 2026-07-09  *(Current — on `develop`)*

### Added
- Branching strategy: `develop → test → prod → main` (see BRANCHES.md)
- Dockerized with `frontend/Dockerfile`, `backend/Dockerfile`, `docker-compose.yml`
- `DOCKER.md`, `BRANCHES.md` documentation
- Clean project restructure with proper folder layout
- `base.html` template — header/footer shared across all pages
- `SETUP.md`, `API.md`, `ARCHITECTURE.md`, `CONTRIBUTING.md` documentation
- `run.sh` startup script to launch both servers in one command
- `voice_search.js` — mic button integration for service page
- `/api/query/` endpoint — AI Q&A from the landing page
- Graceful degradation for `/api/query/` when Django backend is offline

### Fixed
- **Critical**: `app.run()` placed before route definitions caused no routes to register on startup
- **Critical**: Duplicate `@app.route('/')` decorator caused Flask `AssertionError` on startup
- Wrong data file paths (`data/` → `passport_files_json/`)
- `ServiceManager.search_content()` referenced `tutorial['data']` key that doesn't exist in actual JSON
- Django `rag_service.py` used invalid model name `gpt-5.2` → fixed to `gpt-4o`
- `{{ csrf_token }}` Django template tag used inside a Flask/Jinja2 template
- Missing static files (`voice_adapter.js`, `voice_search.js`) for Flask

### Changed
- Data files renamed: `partport checking data .json` → `passport_checklist.json` (no typos, no spaces)
- `get_document_requirements()` now reads real data from JSON `required_documents.within_nepal` field
- Config/Upload settings moved above routes in `app.py` so they apply at startup

---

## [1.0.0] — 2025-06-19  *(Hackathon submission)*

### Added
- Flask frontend with landing page and passport service page
- Django backend with OpenAI RAG (file_search vector store)
- Document checklist with readiness score
- Keyword search over passport knowledge base
- File upload for document review
- Voice input (Web Speech API) and TTS output (gTTS)
- Bilingual support (English / Nepali)

### Known Issues at Submission
- Multiple structural bugs in `frontend/app.py` (fixed in v1.1.0)
- Model name typo in `rag_service.py` (fixed in v1.1.0)
