"""The final run: the finished creator makes the puzzles we send, from news it has never seen.

Run it with one to three days, in the order of the puzzles:
    python final_run.py 2026-12-10 2026-12-20 2027-01-01
Result:  puzzles/final/final-1.json, final-2.json and final-3.json, each played by the three fans

The notebook is only read here. Nothing is learned from these puzzles. You can start with one or two days
and add the next later: finished puzzles are kept as they are.
"""
import html
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime

import httpx2
import requests
from google.genai import errors, types

import ai
from creator import show
from edition import make_edition
from learn import ROUND_DAYS, code_fingerprint, read, save
from news_fetcher import INDIA_TIME, get_news
from tests.baseline import HERE, UNSEEN_DAYS, make_and_play

# ---------- Which Gemini key to use: free keys in turn, the paid key only when all of them are used up ----------

PAID_KEY = "GEMINI_API_KEY_paid"       # optional, in .env
PAID_LIMIT = 25                        # a hard stop, counted over all runs in cache/paid-usage.json
PRICE = {"in": 1.50, "out": 7.50}      # dollars per million tokens for gemini-3.8-flash, January 2027
GIVE_UP_AFTER = 20 * 60                # seconds of Gemini being busy
_used_up, _turn = set(), 0


def pay_for(usage):
    """Write down one paid request, so that we always know what was spent."""
    file = HERE / "cache" / "paid-usage.json"
    rows = (read(file) or []) + [{"in": usage.prompt_token_count or 0,
                                  "out": (usage.candidates_token_count or 0) + (usage.thoughts_token_count or 0)}]
    save(file, rows)
    spent = sum(r["in"] * PRICE["in"] + r["out"] * PRICE["out"] for r in rows) / 1e6
    print(f"  used the paid key: request {len(rows)} of {PAID_LIMIT}, about ${spent:.2f} so far in total", flush=True)


def choose_key():
    """The next free key in line, or the paid key if every free one is used up. Returns (name, key)."""
    free = {f"free key {n}": key for n, key in ai.gemini_keys().items() if f"free key {n}" not in _used_up}
    if free:
        name = list(free)[_turn % len(free)]
        return name, free[name]
    paid = os.getenv(PAID_KEY)
    if not paid or "the paid key" in _used_up:
        raise SystemExit("Every Gemini key is used up for today. The free limit resets at midnight US Pacific time.")
    if len(read(HERE / "cache" / "paid-usage.json") or []) >= PAID_LIMIT:
        raise SystemExit(f"Stopped: the limit of {PAID_LIMIT} paid requests is reached.")
    return "the paid key", paid


def ask_gemini(prompt, answer_shape):
    """The same request as in ai.py, always to the main model. If Gemini is busy, we wait a little and go on with
    the next key. We do not try all keys at once, because busy answers seem to count towards the free limit."""
    global _turn
    settings = types.GenerateContentConfig(
        response_mime_type="application/json", response_json_schema=answer_shape,
        thinking_config=types.ThinkingConfig(thinking_level="low"))
    start, pause = time.time(), 5
    while time.time() - start < GIVE_UP_AFTER:
        name, key = choose_key()
        try:
            reply = ai.get_client(name, key).models.generate_content(model=ai.MODELS[0], contents=prompt, config=settings)
            _turn += 1
            if name == "the paid key":
                pay_for(reply.usage_metadata)
            return json.loads(reply.text), ai.MODELS[0]
        except errors.APIError as problem:
            if problem.code in (401, 403) or "API_KEY_INVALID" in str(problem.details):
                print(f"  {name} was refused, skipping it", flush=True)
                _used_up.add(name)
                continue
            if problem.code == 429 and "PerDay" in str(problem.details):
                print(f"  {name} has reached today's limit", flush=True)
                _used_up.add(name)
                continue
            if problem.code not in ai.TEMPORARY:
                raise
            reason = f"error {problem.code}"
        except httpx2.TimeoutException:
            reason = "too slow"
        except (json.JSONDecodeError, TypeError):
            reason = "unreadable answer"
        _turn += 1
        print(f"  Gemini is busy on {name} ({reason}). Waiting {pause} seconds, then trying the next key", flush=True)
        time.sleep(pause)
        pause = min(pause * 2, 60)
    raise SystemExit("Gemini has been busy for 20 minutes. Run the same command again later, and it continues.")


# ---------- The final puzzles ----------

FEWEST_STORIES = 20     # a normal day gives about 25


def check_days(days):
    """The days must be new to the creator. Today is allowed: the puzzle then uses the news up to now."""
    if not 1 <= len(days) <= 3 or len(set(days)) != len(days):
        raise SystemExit("Give one to three different days, like this: python final_run.py 2026-12-10 2026-12-20 2027-01-01")
    for day in days:
        if day in ROUND_DAYS + UNSEEN_DAYS:
            raise SystemExit(f"{day} was already used for learning or testing. Choose a day the creator has never seen.")
        if date.fromisoformat(day) > datetime.now(INDIA_TIME).date():
            raise SystemExit(f"{day} is in the future.")


def letters(text):
    return re.sub(r"[^a-z0-9]", "", text.lower())


def full_headline(story):
    """You.com shortens a long headline to "King box office Day 8: Rs 432 crore and counting for Shah Rukh ...". Every
    fan reads the headlines, so we take the whole one from the publisher's page, if it starts with the same words."""
    short = re.sub(r"\s*(?:\.\.\.|…)\s*$", "", story["title"] or "")
    if short == (story["title"] or "") or not story["url"]:
        return story["title"]
    try:
        page = requests.get(story["url"], headers={"User-Agent": "Mozilla/5.0 (compatible; date-check)"}, timeout=(5, 8)).text
    except requests.RequestException:
        return story["title"]
    found = [m[1] for tag in re.findall(r"<meta[^>]+og:title[^>]*>", page) if (m := re.search(r'content="([^"]+)"', tag) or re.search(r"content='([^']+)'", tag))]
    found += re.findall(r"<title[^>]*>([^<]+)</title>", page)
    return next((w for w in (html.unescape(x).strip() for x in found) if letters(w).startswith(letters(short))), story["title"])


def complete_headlines(day):
    file = HERE / "cache" / "raw" / f"{day}.json"
    stories = read(file) or []
    with ThreadPoolExecutor(max_workers=16) as pool:
        titles = list(pool.map(full_headline, stories))
    if titles != [s["title"] for s in stories]:
        save(file, [{**s, "title": title} for s, title in zip(stories, titles)])


def prepare_news(day):
    """Make sure there is enough real news before we ask Gemini. For 31 December and 1 January, Tavily returned event
    tickets and TV schedules that only mention the date. The fetcher rightly refused them, and no stories were left.
    Then we use You.com, the fetcher's own backup, by hiding the Tavily key from it for a moment."""
    enough = lambda: len(make_edition(get_news(date.fromisoformat(day)))) >= FEWEST_STORIES
    if enough():
        return
    print("Tavily has too little real news for this day, so we use You.com", flush=True)
    tavily, os.environ["TAVILY_API_KEY"] = os.getenv("TAVILY_API_KEY", ""), ""
    try:
        for attempt in range(3):
            try:
                get_news(date.fromisoformat(day), refresh=True)
                break
            except SystemExit as problem:             # one slow search stops the whole download, so try again
                print(f"  {problem}", flush=True)
    finally:
        os.environ["TAVILY_API_KEY"] = tavily
    complete_headlines(day)
    if not enough():
        raise SystemExit(f"Fewer than {FEWEST_STORIES} usable stories for {day}, too few for a good puzzle. Choose another day.")


def run(days):
    check_days(days)
    fingerprint, notebook = code_fingerprint(), read(HERE / "notebook.json")
    log = HERE / "improvement_log.md"
    if not notebook or not log.exists() or fingerprint not in log.read_text(encoding="utf-8"):
        raise SystemExit("The code is not the same as in improvement_log.md. Run python learn.py --restart first.")
    ai._ask_gemini = ask_gemini
    puzzles = []
    for number, day in enumerate(days, 1):
        name = f"final-{number}"
        earlier = read(HERE / "cache" / "baseline" / f"{name}-{fingerprint}.json")
        if earlier and earlier["day"] != day:
            raise SystemExit(f"{name} was already made from the news of {earlier['day']}, not {day}.")
        if not earlier:
            prepare_news(day)
        done = make_and_play(name, day, notebook, fingerprint, folder="final")
        show(done["puzzle"], done["notes"])
        puzzles.append(done)
    print("\nFinished:", ", ".join(f"puzzles/final/final-{n}.json" for n in range(1, len(days) + 1)))
    return puzzles


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    run(sys.argv[1:])
