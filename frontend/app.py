from flask import Flask, render_template, request, jsonify, send_file
import json
import os
import uuid
from typing import Any

import requests
from io import BytesIO
from werkzeug.utils import secure_filename

DJANGO_BACKEND = os.getenv("DJANGO_BACKEND", "http://127.0.0.1:8001")
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg", "doc", "docx"}

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = UPLOAD_DIR
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB

os.makedirs(UPLOAD_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# Knowledge-base helpers
# ---------------------------------------------------------------------------

def _load_json(filename: str) -> dict:
    path = os.path.join(DATA_DIR, filename)
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


class PassportService:
    """Wraps the two passport JSON knowledge-base files."""

    def __init__(self) -> None:
        self.checklist = _load_json("passport_checklist.json")
        self.guide = _load_json("passport_guide.json")

    # --- search ---

    def search(self, query: str) -> list[dict[str, Any]]:
        q = query.lower()
        results: list[dict[str, Any]] = []

        # Tutorial sections from checklist
        for section in self.checklist.get("tutorials", {}).get("sections", []):
            if q in f"{section.get('title','')} {section.get('content','')}".lower():
                results.append({
                    "id": section["id"],
                    "title": section.get("title", ""),
                    "content": section.get("content", ""),
                    "category": section.get("category", ""),
                    "has_steps": section.get("has_steps", False),
                    "steps": section.get("steps", []),
                })

        # Passport services from guide
        for svc in self.guide.get("passport_services", []):
            haystack = f"{svc.get('title','')} {svc.get('type','')}".lower()
            if q in haystack:
                results.append({
                    "id": svc.get("id", ""),
                    "title": svc.get("title", ""),
                    "content": " ".join(
                        s.get("description", "") for s in svc.get("steps", [])
                    ),
                    "category": svc.get("type", "Passport Service"),
                    "has_steps": True,
                    "steps": [{"content": s.get("description", "")} for s in svc.get("steps", [])],
                })

        # FAQs
        for faq in self.guide.get("faqs", []):
            if q in f"{faq.get('question','')} {faq.get('answer','')}".lower():
                results.append({
                    "id": f"faq_{len(results)}",
                    "title": faq.get("question", ""),
                    "content": faq.get("answer", ""),
                    "category": "FAQ",
                    "has_steps": False,
                    "steps": [],
                })

        return results

    # --- document requirements ---

    def requirements(self) -> list[dict[str, Any]]:
        docs = self.guide.get("required_documents", {}).get("within_nepal", [])
        if docs:
            return [{"document": d, "required": True, "description": ""} for d in docs]

        # Fallback when JSON is missing the field
        return [
            {"document": "Application form (barcode + QR code)", "required": True, "description": "Printed or digital copy"},
            {"document": "Original Nepali Citizenship Certificate", "required": True, "description": "Or Minor Identity Card for children"},
            {"document": "Previous passport (if applicable)", "required": False, "description": "Current or expired"},
            {"document": "National Identity Card", "required": False, "description": "Card or number"},
            {"document": "Revenue payment receipt", "required": True, "description": "Bank voucher or cash receipt"},
        ]


def _allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# Module-level service instance, created on first /service/passport visit.
_passport: PassportService | None = None


def _get_passport() -> PassportService:
    global _passport
    if _passport is None:
        _passport = PassportService()
    return _passport


# ---------------------------------------------------------------------------
# Routes — pages
# ---------------------------------------------------------------------------

SERVICES = [
    {"name": "passport",    "title": "Passport",              "icon": "fa-passport",       "color": "blue",   "description": "Passport application guidance",           "available": True},
    {"name": "citizenship", "title": "Citizenship",           "icon": "fa-id-card",        "color": "green",  "description": "Citizenship application guidance",         "available": False},
    {"name": "pan",         "title": "PAN Registration",      "icon": "fa-file-invoice",   "color": "purple", "description": "PAN card registration guidance",           "available": False},
    {"name": "birth",       "title": "Birth / Marriage",      "icon": "fa-certificate",    "color": "pink",   "description": "Birth and marriage registration guidance", "available": False},
]


@app.get("/")
def index():
    return render_template("index.html", services=SERVICES)


@app.get("/service/<service_type>")
def service_page(service_type: str):
    if service_type == "passport":
        _get_passport()  # warm up
        return render_template("service.html", service=service_type)
    return render_template("coming_soon.html", service=service_type)


# ---------------------------------------------------------------------------
# Routes — API
# ---------------------------------------------------------------------------

@app.get("/api/search")
def api_search():
    query = request.args.get("q", "").strip()
    if not query:
        return jsonify({"error": "Missing query parameter 'q'"}), 400
    return jsonify({"results": _get_passport().search(query)})


@app.get("/api/requirements")
def api_requirements():
    return jsonify({"requirements": _get_passport().requirements()})


@app.get("/api/readiness")
def api_readiness():
    checked = set(request.args.getlist("checked"))
    reqs = _get_passport().requirements()
    required = [r for r in reqs if r["required"]]
    done = sum(1 for r in required if r["document"] in checked)
    pct = round(done / len(required) * 100) if required else 0
    return jsonify({"score": pct, "ready": done, "total": len(required), "percentage": f"{pct}%"})


@app.post("/api/query/")
def api_query():
    body = request.get_json(force=True, silent=True) or {}
    question = (body.get("question") or "").strip()
    if not question:
        return jsonify({"error": "Missing 'question' field"}), 400
    try:
        r = requests.post(
            f"{DJANGO_BACKEND}/speak/",
            data={"speechText": question, "language": "en", "audio": "false"},
            timeout=120,
        )
        r.raise_for_status()
        return jsonify({"answer": r.json().get("response_text", "No answer returned.")})
    except Exception as exc:
        return jsonify({"answer": f"AI service unavailable: {exc}"}), 200


@app.post("/api/speak")
def api_speak():
    text = request.form.get("speechText", "").strip()
    language = request.form.get("language", "en")
    if not text:
        return jsonify({"error": "Missing 'speechText'"}), 400
    try:
        r = requests.post(
            f"{DJANGO_BACKEND}/speak/",
            data={"speechText": text, "language": language},
            timeout=30,
        )
        return send_file(BytesIO(r.content), mimetype="audio/mpeg", download_name="voice.mp3")
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.post("/api/upload")
def api_upload():
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400
    file = request.files["file"]
    if not file.filename:
        return jsonify({"error": "No file selected"}), 400
    if not _allowed_file(file.filename):
        return jsonify({"error": "File type not allowed"}), 400

    safe_name = secure_filename(file.filename)
    unique_name = f"{uuid.uuid4().hex}_{safe_name}"
    path = os.path.join(UPLOAD_DIR, unique_name)
    file.save(path)
    return jsonify({"success": True, "filename": safe_name, "unique_filename": unique_name, "size": os.path.getsize(path)})


@app.get("/api/files")
def api_list_files():
    files = []
    for name in os.listdir(UPLOAD_DIR):
        fp = os.path.join(UPLOAD_DIR, name)
        if os.path.isfile(fp):
            original = "_".join(name.split("_")[1:]) if "_" in name else name
            files.append({"original_name": original, "unique_filename": name, "size": os.path.getsize(fp)})
    return jsonify({"files": files})


@app.delete("/api/files/<filename>")
def api_delete_file(filename: str):
    path = os.path.join(UPLOAD_DIR, secure_filename(filename))
    if not os.path.exists(path):
        return jsonify({"error": "File not found"}), 404
    os.remove(path)
    return jsonify({"success": True})


# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
