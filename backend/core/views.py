import base64
import logging
import re

from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from gtts import gTTS

from .models import Chat
from .rag_service import query_rag

logger = logging.getLogger(__name__)


def _strip_markdown(text: str) -> str:
    text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
    text = re.sub(r"\*(.*?)\*", r"\1", text)
    return text.strip()


def home(request):
    return render(request, "core/index.html")


@csrf_exempt
def speak_text(request):
    if request.method != "POST":
        return HttpResponse("Method not allowed", status=405)

    user_text = request.POST.get("speechText", "").strip()
    if not user_text:
        return JsonResponse({"error": "No text provided"}, status=400)

    language = (request.POST.get("language") or "en").strip().lower()
    tts_lang = "ne" if language == "ne" else "en"
    wants_audio = (request.POST.get("audio") or "true").strip().lower() not in {"0", "false", "no"}

    try:
        answer = query_rag(user_text)

        try:
            Chat.objects.create(user_message=user_text, bot_response=answer)
        except Exception as exc:
            logger.warning("Could not save chat history: %s", exc)

        audio_b64 = ""
        if wants_audio:
            try:
                tts = gTTS(text=_strip_markdown(answer), lang=tts_lang, slow=False)
                tts.save("voice.mp3")
                with open("voice.mp3", "rb") as f:
                    audio_b64 = base64.b64encode(f.read()).decode("utf-8")
            except Exception as exc:
                logger.warning("Could not generate speech audio: %s", exc)

        return JsonResponse({"response_text": answer, "audio_base64": audio_b64})

    except Exception as exc:
        logger.exception("speak_text error")
        return HttpResponse(f"Error: {exc}", status=500)
