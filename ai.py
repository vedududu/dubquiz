"""Small helpers for talking to the AI models: Gemini for clues, Groq for the players.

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
import requests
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


def _saved_or_new(prompt, answer_shape, attempt, ask):
    """Reuse the saved answer for the same prompt and attempt number, or ask and save it."""
    question = json.dumps([prompt, answer_shape, attempt], sort_keys=True)
    file = SAVED / f"{hashlib.sha256(question.encode()).hexdigest()[:20]}.json"
    if USE_SAVED and file.exists():
        saved = json.loads(file.read_text(encoding="utf-8"))
        print("  (using a saved AI answer, no request used)")
        return saved["reply"], saved["model"]
    reply, model = ask(prompt, answer_shape)
    SAVED.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps({"model": model, "attempt": attempt, "reply": reply, "prompt": prompt},
                               ensure_ascii=False, indent=1), encoding="utf-8")
    return reply, model


def ask_ai(prompt, answer_shape, attempt=0):
    """Ask Gemini (the clue writer and reviewer). Returns (data in our JSON shape, model name)."""
    return _saved_or_new(prompt, answer_shape, attempt, _ask_gemini)


def ask_player(prompt, answer_shape, attempt=0):
    """Ask the player model on Groq. A different company's model plays, so it is not simply
    solving clues written by itself. Returns (data in our JSON shape, model name)."""
    return _saved_or_new(prompt, answer_shape, attempt, _ask_groq)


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


# ---------- Groq, for the three players ----------

PLAYER_MODEL = "openai/gpt-oss-120b"   # the same model in every round, so scores can be compared
TOKENS_PER_MINUTE = 8000               # the free plan's limit
ANSWER_TOKENS = 1500
_next_free = 0.0                       # when there will be room for another request


def _ask_groq(prompt, answer_shape):
    global _next_free
    key = os.getenv("GROQ_API_KEY") or os.getenv("GROQ_API_KEY1")
    if not key:
        raise SystemExit("GROQ_API_KEY is empty in .env")
    body = {"model": PLAYER_MODEL, "temperature": 0, "seed": 7, "reasoning_effort": "low",
            "max_completion_tokens": ANSWER_TOKENS, "messages": [{"role": "user", "content": prompt}],
            "response_format": {"type": "json_schema", "json_schema": {
                "name": "answers", "strict": True, "schema": answer_shape}}}
    for _ in range(6):
        wait = _next_free - time.time()
        if wait > 0:
            print(f"  waiting {wait:.0f} seconds for Groq's per-minute limit", flush=True)
            time.sleep(wait)
        try:
            r = requests.post("https://api.groq.com/openai/v1/chat/completions", json=body,
                              headers={"Authorization": f"Bearer {key}"}, timeout=90)
        except requests.RequestException as problem:
            print(f"  Groq did not answer ({type(problem).__name__}), trying again")
            _next_free = time.time() + 10
            continue
        if r.status_code == 200:
            # A full-size request uses most of a minute's allowance, so leave a gap before the next.
            used = r.json()["usage"]["total_tokens"]
            _next_free = time.time() + 60 * used / TOKENS_PER_MINUTE + 2
            try:
                return json.loads(r.json()["choices"][0]["message"]["content"]), PLAYER_MODEL
            except (json.JSONDecodeError, TypeError):
                print("  Groq gave an unreadable answer, trying again")
                continue
        message = r.text[:300].replace(key, "[key]")
        pause = float(r.headers.get("retry-after") or 20)
        if r.status_code == 429 and pause > 600:
            raise SystemExit(f"Today's free Groq limit is used up. Try again in {pause / 60:.0f} minutes.")
        if r.status_code not in (400, 429, 500, 502, 503) or "too large" in message:
            raise SystemExit(f"Groq refused the request ({r.status_code}): {message}")
        print(f"  Groq is busy ({r.status_code}), waiting {pause:.0f} seconds")
        _next_free = time.time() + pause
    raise SystemExit("Groq is not answering. Please try again later.")
