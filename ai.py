"""One small helper for talking to the AI model (Gemini).

Every answer is saved in cache/ai/. If a run stops halfway (for example, because the free
daily limit is used up), running it again reuses the saved answers and continues from there.
"""
import hashlib
import json
import os
import time
from pathlib import Path
from threading import Lock

import httpx2
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

load_dotenv(Path(__file__).parent / ".env")
# Full-strength models only. If one is busy we try the other, and keep waiting if we must.
# We never use the lighter "flash-lite" model, because it wrote weaker clues.
MODELS = ["gemini-3.8-flash", "gemini-3.6-flash"]
SAVED = Path(__file__).parent / "cache" / "ai"
USE_SAVED = True                      # creator.py --fresh turns this off
WAIT_UP_TO = 20 * 60                  # seconds before giving up completely
TEMPORARY = (429, 500, 503, 504)      # error codes for "busy" or "asking too fast"
_used_up = set()                      # models that have reached today's free limit
_client = None
_lock = Lock()                        # so two requests at once share one connection


def get_client():
    global _client
    with _lock:
        if _client is None:
            key = os.getenv("GEMINI_API_KEY")
            if not key:
                raise SystemExit("GEMINI_API_KEY is empty in .env")
            _client = genai.Client(api_key=key, http_options=types.HttpOptions(
                timeout=180_000, retry_options=types.HttpRetryOptions(attempts=1)))
        return _client


def ask_ai(prompt, answer_shape, attempt=0):
    """Send a prompt. Returns (data in the JSON shape we asked for, name of the model used).

    The same prompt and attempt number gives back the saved answer without using a request.
    """
    question = json.dumps([prompt, answer_shape, attempt], sort_keys=True)
    file = SAVED / f"{hashlib.sha256(question.encode()).hexdigest()[:20]}.json"
    if USE_SAVED and file.exists():
        saved = json.loads(file.read_text(encoding="utf-8"))
        print("  (using a saved AI answer, no request used)")
        return saved["reply"], saved["model"]
    reply, model = _ask_gemini(prompt, answer_shape)
    SAVED.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps({"model": model, "attempt": attempt, "reply": reply, "prompt": prompt},
                               ensure_ascii=False, indent=1), encoding="utf-8")
    return reply, model


def _ask_gemini(prompt, answer_shape):
    client = get_client()
    settings = types.GenerateContentConfig(
        response_mime_type="application/json", response_json_schema=answer_shape,
        thinking_config=types.ThinkingConfig(thinking_level="low"))
    start, pause, turn = time.time(), 5, 0
    while time.time() - start < WAIT_UP_TO:
        available = [m for m in MODELS if m not in _used_up]
        if not available:
            raise SystemExit("Today's free Gemini limit is used up. It resets at midnight US Pacific time.")
        model = available[turn % len(available)]
        turn += 1
        try:
            reply = client.models.generate_content(model=model, contents=prompt, config=settings)
            return json.loads(reply.text), model
        except errors.APIError as problem:
            if problem.code not in TEMPORARY:
                raise
            if problem.code == 429 and "PerDay" in str(problem.details):
                print(f"  {model}: today's free limit is used up", flush=True)
                _used_up.add(model)
                continue
            reason = f"error {problem.code}"
        except httpx2.TimeoutException:
            reason = "too slow"
        except (json.JSONDecodeError, TypeError):
            reason = "unreadable answer"
        print(f"  {model} is busy ({reason}), waiting {pause} seconds", flush=True)
        time.sleep(pause)
        pause = min(pause * 2, 60)
    raise SystemExit("Gemini has been busy for 20 minutes. Nothing was saved. Please try again later.")
