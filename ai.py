"""Small helpers for talking to the AI models: Gemini for clues, Groq for the players.

Every answer is saved in cache/ai/. If a run stops halfway (for example, because the free
daily limit is used up), running it again reuses the saved answers and continues from there.
"""
import hashlib
import json
import os
import time
from itertools import count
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
_used_up = set()                      # (key number, model) pairs that have reached today's free limit
_clients = {}                         # one connection for each key
_calls = count()                      # each request starts with the next key, to share out the work
_lock = Lock()                        # so two requests at once share one connection


def gemini_keys():
    """All the Gemini keys in .env, by number: GEMINI_API_KEY (as 0) and GEMINI_API_KEY1 to 9.
    One key is enough. With more, a key that reaches its daily limit is replaced by the next."""
    keys = {n: os.getenv(f"GEMINI_API_KEY{n or ''}") for n in range(10)}
    keys = {n: key for n, key in keys.items() if key}
    if not keys:
        raise SystemExit("GEMINI_API_KEY is empty in .env")
    return keys


def get_client(number, key):
    with _lock:
        if number not in _clients:
            _clients[number] = genai.Client(api_key=key, http_options=types.HttpOptions(
                timeout=180_000, retry_options=types.HttpRetryOptions(attempts=1)))
        return _clients[number]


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


def ask_player(prompt, answer_shape, attempt=0, player=""):
    """Ask the player model on Groq. A different company's model plays, so it is not simply
    solving clues written by itself. Returns (data in our JSON shape, model name).

    player is who is asking, such as "sports_fan", so that each one can use its own key.
    """
    return _saved_or_new(prompt, answer_shape, attempt,
                         lambda prompt, shape: _ask_groq(prompt, shape, player))


def _ask_gemini(prompt, answer_shape):
    keys, first = gemini_keys(), next(_calls)
    order = [list(keys)[(first + i) % len(keys)] for i in range(len(keys))]
    settings = types.GenerateContentConfig(
        response_mime_type="application/json", response_json_schema=answer_shape,
        thinking_config=types.ThinkingConfig(thinking_level="low"))
    start, pause, turn = time.time(), 5, 0
    while time.time() - start < WAIT_UP_TO:
        available = [(n, m) for n in order for m in MODELS if (n, m) not in _used_up]
        if not available:
            raise SystemExit("Every Gemini key is used up or refused for today. The free limit resets at midnight US Pacific time.")
        # If a key is used up, stay with the same model on the next key. If a model is busy, it is
        # busy for every key, so change the model.
        wanted = MODELS[turn % len(MODELS)]
        number, model = next((a for a in available if a[1] == wanted), available[0])
        try:
            reply = get_client(number, keys[number]).models.generate_content(model=model, contents=prompt, config=settings)
            return json.loads(reply.text), model
        except errors.APIError as problem:
            if problem.code in (401, 403) or "API_KEY_INVALID" in str(problem.details):
                print(f"  Gemini key {number} was refused, skipping it", flush=True)
                _used_up.update((number, m) for m in MODELS)
                continue
            if problem.code not in TEMPORARY:
                raise
            if problem.code == 429 and "PerDay" in str(problem.details):
                print(f"  {model}: today's free limit is used up for key {number}", flush=True)
                _used_up.add((number, model))
                continue
            reason = f"error {problem.code}"
        except httpx2.TimeoutException:
            reason = "too slow"
        except (json.JSONDecodeError, TypeError):
            reason = "unreadable answer"
        turn += 1
        print(f"  {model} is busy ({reason}), waiting {pause} seconds", flush=True)
        time.sleep(pause)
        pause = min(pause * 2, 60)
    raise SystemExit("Gemini has been busy for 20 minutes. Nothing was saved. Please try again later.")


# ---------- Groq, for the three players ----------

PLAYER_MODEL = "openai/gpt-oss-120b"   # the same model in every round, so scores can be compared
TOKENS_PER_MINUTE = 8000               # the free plan's limit
ANSWER_TOKENS = 1500
_groq_line = {}                        # for each key: a lock, and when it has room for another request


def _ask_groq(prompt, answer_shape, player=""):
    """Each player uses its own key, such as GROQ_KEY_SPORTS_FAN, so they can all play at the same
    time. A player without its own key uses GROQ_API_KEY, and players who share a key take turns."""
    key = os.getenv(f"GROQ_KEY_{player.upper()}") or os.getenv("GROQ_API_KEY")
    if not key:
        raise SystemExit(f"No Groq key in .env. Add GROQ_API_KEY, or GROQ_KEY_{player.upper()}")
    with _lock:
        line = _groq_line.setdefault(key, {"lock": Lock(), "next_free": 0.0})
    with line["lock"]:
        return _groq_request(key, line, prompt, answer_shape)


def _groq_request(key, line, prompt, answer_shape):
    body = {"model": PLAYER_MODEL, "temperature": 0, "seed": 7, "reasoning_effort": "low",
            "max_completion_tokens": ANSWER_TOKENS, "messages": [{"role": "user", "content": prompt}],
            "response_format": {"type": "json_schema", "json_schema": {
                "name": "answers", "strict": True, "schema": answer_shape}}}
    for _ in range(6):
        wait = line["next_free"] - time.time()
        if wait > 0:
            print(f"  waiting {wait:.0f} seconds for Groq's per-minute limit", flush=True)
            time.sleep(wait)
        try:
            r = requests.post("https://api.groq.com/openai/v1/chat/completions", json=body,
                              headers={"Authorization": f"Bearer {key}"}, timeout=90)
        except requests.RequestException as problem:
            print(f"  Groq did not answer ({type(problem).__name__}), trying again")
            line["next_free"] = time.time() + 10
            continue
        if r.status_code == 200:
            # A full-size request uses most of a minute's allowance, so leave a gap before the next.
            used = r.json()["usage"]["total_tokens"]
            line["next_free"] = time.time() + 60 * used / TOKENS_PER_MINUTE + 2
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
        line["next_free"] = time.time() + pause
    raise SystemExit("Groq is not answering. Please try again later.")
