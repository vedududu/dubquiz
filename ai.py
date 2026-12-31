"""One small helper for talking to the AI model (Gemini)."""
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
# Tried in this order. If one is overloaded, we move to the next for the rest of the run.
MODELS = ["gemini-3.8-flash", "gemini-3.5-flash-lite"]
TEMPORARY = (429, 500, 503, 504)      # error codes for "busy" or "asking too fast"
_client = None
_lock = Lock()                        # so two requests at once share one connection
_too_busy = set()


def get_client():
    global _client
    with _lock:
        if _client is None:
            key = os.getenv("GEMINI_API_KEY")
            if not key:
                raise SystemExit("GEMINI_API_KEY is empty in .env")
            _client = genai.Client(api_key=key, http_options=types.HttpOptions(
                timeout=45_000, retry_options=types.HttpRetryOptions(attempts=1)))
        return _client


def ask_ai(prompt, answer_shape):
    """Send a prompt. Returns (data in the JSON shape we asked for, name of the model used)."""
    client = get_client()
    settings = types.GenerateContentConfig(
        response_mime_type="application/json", response_json_schema=answer_shape,
        thinking_config=types.ThinkingConfig(thinking_level="low"))
    for model in MODELS:
        is_last = model == MODELS[-1]
        if model in _too_busy and not is_last:
            continue
        for wait in ((5, 15, 30, None) if is_last else (None,)):
            problem_name = None
            try:
                reply = client.models.generate_content(model=model, contents=prompt, config=settings)
                return json.loads(reply.text), model
            except errors.APIError as problem:
                if problem.code not in TEMPORARY:
                    raise
                problem_name = f"error {problem.code}"
            except httpx2.TimeoutException:
                problem_name = "too slow"
            except (json.JSONDecodeError, TypeError):
                problem_name = "unreadable answer"
            if wait:
                print(f"  {model}: {problem_name}, trying again in {wait} seconds")
                time.sleep(wait)
        print(f"  {model}: {problem_name}, giving up on it for this run")
        _too_busy.add(model)
    raise SystemExit("Gemini is not answering right now. Please try again in a few minutes.")
