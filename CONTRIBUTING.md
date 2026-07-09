# Contributing

## Adding a New Government Service

The fastest way to extend SajiloSewa is to add a new service (e.g., citizenship, PAN card).

### Step 1 — Add data files

Create a JSON file in `frontend/data/` following the structure of `passport_checklist.json`:

```json
{
  "metadata": { "title": "Citizenship Guidance", "version": "1.0" },
  "tutorials": {
    "sections": [
      {
        "id": "cit_001",
        "title": "How to Apply for Citizenship",
        "category": "Process",
        "content": "...",
        "has_steps": true,
        "steps": [{ "step": "A", "content": "..." }]
      }
    ]
  },
  "faqs": [{ "question": "...", "answer": "..." }]
}
```

### Step 2 — Register the service in Flask

In `frontend/app.py`, update `ServiceManager.load_data()`:

```python
elif self.service_type == 'citizenship':
    with open(os.path.join(self.data_path, 'citizenship_checklist.json'), 'r') as f:
        self.data['checking'] = json.load(f)
```

And update `get_document_requirements()` to return the requirements for the new service.

### Step 3 — Enable it on the landing page

In `frontend/app.py` `index()`, change `available` to `True` for your service:

```python
{'name': 'citizenship', 'title': 'Citizenship', '...', 'available': True},
```

### Step 4 — Add a service template (optional)

If the service needs a custom layout, create `frontend/templates/citizenship.html` extending `base.html`.  
Otherwise the default `service.html` template handles it automatically.

### Step 5 — Add knowledge to the vector store (for AI)

Upload your new documents to the OpenAI vector store so the AI can answer questions about them:

```bash
cd backend
python create_vector_store.py   # or upload to existing store via API
```

---

## Code Style

- **Python**: Follow PEP 8. Keep functions short and named clearly.
- **HTML/JS**: Keep template logic minimal — heavy logic belongs in Python.
- **Comments**: Only where the *why* is non-obvious.
- **No framework churn**: Stick to Flask + Django. Don't add new frameworks for small features.

---

## Running Tests

Currently the project has no automated test suite (hackathon project). If you add tests, put them in:

```
frontend/tests/
backend/core/tests.py    ← Django standard location
```

---

## Branching

See [BRANCHES.md](BRANCHES.md) for the full branching strategy.  
Short version: always work on `develop`, never push directly to `main` or `prod`.

---

## Reporting Issues

Open a GitHub issue with:
1. What you expected to happen
2. What actually happened
3. Steps to reproduce
4. Your OS, Python version, and browser
