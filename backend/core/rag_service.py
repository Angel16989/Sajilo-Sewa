import json
import logging
import os
import re
from concurrent.futures import ThreadPoolExecutor, TimeoutError, as_completed
from pathlib import Path

import requests

logger = logging.getLogger(__name__)

FRONTEND_DATA_DIR = Path(__file__).resolve().parents[2] / "frontend" / "data"
CONFIGURED_MODELS = [
    model.strip()
    for model in os.getenv("SAJILO_LOCAL_MODELS", "").split(",")
    if model.strip()
]
USE_ALL_MODELS = os.getenv("SAJILO_USE_ALL_MODELS", "").lower() in {"1", "true", "yes"}
SYNTHESIS_MODEL = os.getenv("SAJILO_SYNTHESIS_MODEL", "qwen2.5-coder:3b")
LOCAL_MODEL_HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
if not LOCAL_MODEL_HOST.startswith(("http://", "https://")):
    LOCAL_MODEL_HOST = f"http://{LOCAL_MODEL_HOST}"
LOCAL_MODEL_HOST = LOCAL_MODEL_HOST.rstrip("/")
MODEL_TIMEOUT_SECONDS = int(os.getenv("SAJILO_MODEL_TIMEOUT_SECONDS", "35"))
ORCHESTRATION_TIMEOUT_SECONDS = int(os.getenv("SAJILO_ORCHESTRATION_TIMEOUT_SECONDS", "60"))
WEB_SAFE_MODEL_ORDER = ["qwen2.5-coder:3b", "deepseek-r1:1.5b", "gemma3:4b"]


def _load_json(filename: str) -> dict:
    with open(FRONTEND_DATA_DIR / filename, "r", encoding="utf-8") as file:
        return json.load(file)


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", (text or "").lower()))


FAQ_STOPWORDS = {
    "a", "an", "and", "are", "can", "do", "does", "for", "how", "i", "if",
    "in", "is", "it", "me", "my", "of", "or", "passport", "the", "to",
    "what", "when", "where", "while", "why", "you", "your",
}


def _important_tokens(text: str) -> set[str]:
    return {token for token in _tokens(text) if token not in FAQ_STOPWORDS}


def _format_list(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items)


def _faq_answer(question: str) -> str:
    try:
        guide = _load_json("passport_guide.json")
    except OSError:
        return ""

    query_words = _important_tokens(question)
    if not query_words:
        return ""
    best_answer = ""
    best_score = 0

    for faq in guide.get("faqs", []):
        faq_question = faq.get("question", "")
        faq_answer = faq.get("answer", "")
        score = len(query_words & _important_tokens(f"{faq_question} {faq_answer}"))
        score += 3 * len(query_words & _important_tokens(faq_question))
        if score > best_score:
            best_score = score
            best_answer = faq_answer

    return best_answer if best_score >= 1 else ""


def _local_passport_answer(question: str) -> str:
    try:
        guide = _load_json("passport_guide.json")
        checklist = _load_json("passport_checklist.json")
    except OSError:
        return "I do not have the local passport guide files available right now."

    normalized = (question or "").lower()

    if any(word in normalized for word in ["document", "required", "requirement", "need", "bring"]):
        docs = guide.get("required_documents", {})
        if "abroad" in normalized or "embassy" in normalized:
            title = "For a passport application from abroad, prepare:"
            items = docs.get("from_abroad", [])
        elif "minor" in normalized or "child" in normalized or "children" in normalized:
            title = "For a minor passport application, prepare:"
            items = docs.get("minors", [])
        else:
            title = "For a passport application within Nepal, prepare:"
            items = docs.get("within_nepal", [])
        if items:
            return f"{title}\n{_format_list(items)}"

    if any(word in normalized for word in ["fee", "fees", "cost", "price", "revenue", "payment"]):
        fees = []
        for item in guide.get("passport_fees", []):
            fee_info = item.get("fees", {})
            fees.append(
                f"- {item.get('category')}: 34 pages NPR {fee_info.get('34_pages')}, "
                f"66 pages NPR {fee_info.get('66_pages')}"
            )
        if fees:
            return "Passport fees listed in the local guide are:\n" + "\n".join(fees)

    if "where" in normalized and "apply" in normalized:
        return (
            "You can apply inside Nepal at District or Area Administration Offices. "
            "If you are outside Nepal, apply through the Nepali Embassy or Consulate "
            "in your country of residence."
        )

    if any(word in normalized for word in ["how", "process", "step", "steps", "apply"]):
        process = next(
            (item for item in guide.get("passport_services", []) if item.get("id") == "ordinary_passport"),
            None,
        )
        if process:
            steps = [
                f"- {step.get('title')}: {step.get('description')}"
                for step in process.get("steps", [])
            ]
            return "Ordinary passport application process:\n" + "\n".join(steps)

    query_words = _tokens(question)
    best_match = None
    best_score = 0

    for faq in guide.get("faqs", []):
        faq_question = faq.get("question", "")
        text = f"{faq_question} {faq.get('answer', '')}"
        score = len(query_words & _tokens(text)) + (3 * len(query_words & _tokens(faq_question)))
        if score > best_score:
            best_score = score
            best_match = faq.get("answer")

    for section in checklist.get("tutorials", {}).get("sections", []):
        text = f"{section.get('title', '')} {section.get('category', '')} {section.get('content', '')}"
        score = len(query_words & _tokens(text))
        if score > best_score + 2 and section.get("content"):
            best_score = score
            best_match = section["content"][:900].strip()

    if best_match and best_score > 0:
        return best_match

    return "I do not have that information in the local passport guide."


def _has_structured_intent(question: str) -> bool:
    intent_words = {
        "document", "documents", "required", "requirement", "requirements", "need", "bring",
        "fee", "fees", "cost", "costs", "price", "revenue", "payment",
        "where", "apply", "process", "step", "steps",
    }
    return bool(intent_words & _tokens(question))


def _knowledge_chunks() -> list[dict[str, str]]:
    guide = _load_json("passport_guide.json")
    checklist = _load_json("passport_checklist.json")
    chunks: list[dict[str, str]] = []

    for category, docs in guide.get("required_documents", {}).items():
        chunks.append({"priority": "1", "title": f"Required documents: {category.replace('_', ' ')}", "content": _format_list(docs)})

    for item in guide.get("passport_fees", []):
        fee_info = item.get("fees", {})
        chunks.append({
            "priority": "1",
            "title": f"Passport fee: {item.get('category')}",
            "content": f"34 pages: NPR {fee_info.get('34_pages')}; 66 pages: NPR {fee_info.get('66_pages')}",
        })

    for service in guide.get("passport_services", []):
        parts = []
        for field in ("inside_nepal", "outside_nepal"):
            if service.get(field):
                parts.append(service[field])
        for step in service.get("steps", []):
            parts.append(f"{step.get('title')}: {step.get('description')}")
        chunks.append({"priority": "1", "title": service.get("title", "Passport service"), "content": "\n".join(parts)})

    for faq in guide.get("faqs", []):
        chunks.append({"priority": "0", "title": faq.get("question", "FAQ"), "content": faq.get("answer", "")})

    for section in checklist.get("tutorials", {}).get("sections", []):
        content = (section.get("content") or "").strip()
        if content:
            chunks.append({"priority": "3", "title": section.get("category") or "Passport guide", "content": content[:900]})

    return chunks


def _local_context(question: str) -> str:
    query_words = _tokens(question)
    scored = []
    chunks = _knowledge_chunks()
    for index, chunk in enumerate(chunks):
        title_score = len(query_words & _tokens(chunk["title"]))
        content_score = len(query_words & _tokens(chunk["content"]))
        score = content_score + (3 * title_score)
        if score:
            scored.append((score, index, chunk))
    if not scored:
        scored = [(0, index, chunk) for index, chunk in enumerate(chunks[:5])]
    selected = [
        chunk
        for _, _, chunk in sorted(
            scored,
            key=lambda item: (-item[0], item[2].get("priority", "9"), item[1]),
        )[:5]
    ]
    return "\n\n".join(f"{chunk['title']}:\n{chunk['content']}" for chunk in selected)


def _strip_thinking(text: str) -> str:
    return re.sub(r"<think>.*?</think>", "", text or "", flags=re.DOTALL).strip()


def _available_models() -> list[str]:
    if CONFIGURED_MODELS:
        return CONFIGURED_MODELS

    try:
        response = requests.get(f"{LOCAL_MODEL_HOST}/api/tags", timeout=5)
        response.raise_for_status()
        models = [
            item.get("name") or item.get("model")
            for item in response.json().get("models", [])
        ]
        return [model for model in models if model]
    except Exception as exc:
        logger.warning("Could not discover Ollama models: %s", exc)
        return ["qwen2.5-coder:3b"]


def _orchestration_models() -> list[str]:
    models = _available_models()
    if USE_ALL_MODELS or CONFIGURED_MODELS:
        return models

    preferred = [model for model in WEB_SAFE_MODEL_ORDER if model in models]
    if preferred:
        return preferred[:2]
    return models[:2]


def _generate_with_model(model: str, prompt: str, *, num_predict: int = 220) -> str:
    response = requests.post(
        f"{LOCAL_MODEL_HOST}/api/generate",
        json={
            "model": model,
            "stream": False,
            "prompt": prompt,
            "options": {
                "temperature": 0.2,
                "num_ctx": 4096,
                "num_predict": num_predict,
            },
        },
        timeout=MODEL_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    return _strip_thinking(response.json().get("response", ""))


def _answer_prompt(question: str, context: str, model: str) -> str:
    return f"""You are one member of a local SajiloSewa model ensemble.
Answer only from the passport guide context below.
Preserve exact numbers, document names, and requirements.
If the context does not contain the answer, say: I do not have that information in the local guide.

Passport guide context:
{context}

Question: {question}

Answer from {model}:"""


def _score_candidate(answer: str, context: str) -> int:
    answer_words = _tokens(answer)
    context_words = _tokens(context)
    if not answer_words:
        return -1
    unsupported = len(answer_words - context_words)
    supported = len(answer_words & context_words)
    return supported - unsupported


def _ask_model(model: str, question: str, context: str) -> dict[str, str]:
    answer = _generate_with_model(model, _answer_prompt(question, context, model))
    return {"model": model, "answer": answer}


def _synthesize_answers(question: str, context: str, candidates: list[dict[str, str]]) -> str:
    if not candidates:
        return ""

    models = _available_models()
    synthesis_model = SYNTHESIS_MODEL if SYNTHESIS_MODEL in models else candidates[0]["model"]
    joined_candidates = "\n\n".join(
        f"Model: {item['model']}\nAnswer:\n{item['answer']}"
        for item in candidates
    )
    prompt = f"""You are the final local SajiloSewa answer synthesizer.
Use the passport guide context as the source of truth.
Compare the model answers, keep only facts supported by the context, and return one concise final answer.
Preserve exact numbers, document names, and requirements.
Do not mention model names.

Passport guide context:
{context}

Question: {question}

Candidate model answers:
{joined_candidates}

Final answer:"""

    try:
        final_answer = _generate_with_model(synthesis_model, prompt, num_predict=240)
        if final_answer:
            return final_answer
    except Exception as exc:
        logger.warning("Synthesis model unavailable, choosing best candidate: %s", exc)

    ranked = sorted(
        candidates,
        key=lambda item: _score_candidate(item["answer"], context),
        reverse=True,
    )
    return ranked[0]["answer"]


def _query_local_model_orchestra(question: str) -> str:
    context = _local_context(question)
    models = _orchestration_models()
    candidates: list[dict[str, str]] = []

    with ThreadPoolExecutor(max_workers=max(1, len(models))) as executor:
        future_to_model = {
            executor.submit(_ask_model, model, question, context): model
            for model in models
        }
        try:
            for future in as_completed(future_to_model, timeout=ORCHESTRATION_TIMEOUT_SECONDS):
                model = future_to_model[future]
                try:
                    result = future.result()
                    answer = result.get("answer", "").strip()
                    if answer:
                        candidates.append(result)
                except Exception as exc:
                    logger.warning("Local model %s failed: %s", model, exc)
        except TimeoutError:
            logger.warning("Local model orchestration timed out")

    return _synthesize_answers(question, context, candidates)


def query_rag(question: str) -> str:
    if _has_structured_intent(question):
        return _local_passport_answer(question)

    faq_answer = _faq_answer(question)
    if faq_answer:
        return faq_answer

    try:
        answer = _query_local_model_orchestra(question)
        if answer:
            return answer
    except Exception as exc:
        logger.warning("Local model unavailable, using deterministic passport guide fallback: %s", exc)

    return _local_passport_answer(question)
