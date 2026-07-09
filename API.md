# API Reference

All API endpoints are served by the **Flask frontend** on port 5000 unless noted.  
The Django backend on port 8000 is an internal AI service — don't call it directly from external clients.

---

## Frontend API (Flask — port 5000)

### `GET /`
Renders the service selection landing page.

---

### `GET /service/<service_type>`
Renders the service guidance page.

| Param | Values | Description |
|-------|--------|-------------|
| `service_type` | `passport` | Active service. Others show a "coming soon" page. |

---

### `GET /api/search`
Search the knowledge base.

**Query params:**

| Param | Type | Required | Description |
|-------|------|----------|-------------|
| `q` | string | yes | Search query |

**Response:**
```json
{
  "results": [
    {
      "id": "tutorial_service_0",
      "title": "How to apply for an Ordinary Passport",
      "content": "...",
      "category": "Main Tutorial",
      "has_steps": true,
      "steps": [{ "content": "..." }]
    }
  ]
}
```

---

### `GET /api/requirements`
Get the document checklist for the current service.

**Query params:**

| Param | Values | Description |
|-------|--------|-------------|
| `subtype` | `new`, `renewal` | Type of application (defaults to `new`) |

**Response:**
```json
{
  "requirements": [
    {
      "document": "Original Nepali Citizenship Certificate",
      "required": true,
      "description": "Or Minor Identity Card for minors"
    }
  ]
}
```

---

### `GET /api/readiness`
Calculate document readiness score.

**Query params:**

| Param | Type | Description |
|-------|------|-------------|
| `checked` | string (repeatable) | Document names that the user has checked off |

**Response:**
```json
{
  "score": 66.67,
  "ready": 2,
  "total": 3,
  "percentage": "67%"
}
```

---

### `POST /api/query/`
Ask a question to the AI assistant. Proxies to the Django RAG backend.

**Request body (JSON):**
```json
{ "question": "What documents do I need for a new passport?" }
```

**Response:**
```json
{ "answer": "For a new passport you need: ..." }
```

> If the Django backend is down, returns a graceful error message rather than a 500.

---

### `POST /api/speak`
Convert text to speech MP3 via the Django backend.

**Form data:**

| Field | Type | Description |
|-------|------|-------------|
| `speechText` | string | Text to convert |
| `language` | `en` or `ne` | Language for TTS |

**Response:** `audio/mpeg` binary stream

---

### `POST /api/upload`
Upload a document file.

**Form data:** multipart file upload with field name `file`  
**Allowed types:** PDF, JPG, PNG, DOC, DOCX (max 16 MB)

**Response:**
```json
{
  "success": true,
  "filename": "citizenship.pdf",
  "unique_filename": "abc123_citizenship.pdf",
  "size": 204800,
  "message": "File uploaded successfully"
}
```

---

### `GET /api/files`
List uploaded files for the current session.

---

### `DELETE /api/files/<filename>`
Delete an uploaded file by its unique filename.

---

## Backend API (Django — port 8000, internal only)

### `POST /speak/`
Generate an AI response and convert it to speech.

**Form data:**

| Field | Type | Description |
|-------|------|-------------|
| `speechText` | string | User's question |
| `language` | `en` or `ne` | Response language for TTS |

**Response (JSON):**
```json
{
  "response_text": "The RAG answer...",
  "audio_base64": "<base64-encoded MP3>"
}
```

Internally this calls `core/rag_service.py → query_rag()` which uses GPT-4o with an OpenAI file_search vector store.
