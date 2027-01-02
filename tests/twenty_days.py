"""The big test: is the finished creator better than one that never learns, on 20 unseen days?

Run it:   python tests/twenty_days.py
Result:   results/twenty_day_test.md, and the puzzles in puzzles/tests/

These rules were written and saved in git before the first puzzle of this test was made:
- The 16 new days are the 16 days before 20 December 2026, leaving out 10 December, which is a final puzzle.
  With the 4 days of the earlier test, that makes 20.
- A day with too little real news, or where a creator finds no grid after 3 tries, is left out for both creators. The next
  older day takes its place, and the report says so.
- The measure is the same as before: how many words each fan is away from 5 or 6, on average.
- The main result is the 16 new days alone, because we had already seen the other 4. All 20 together come second.
- The result counts as clear if luck alone would give a gap this big in less than 1 of 20 cases. To find out, we swap
  the two creators on every possible set of days and count how often the gap is at least as big.
- The result is reported whichever way it goes.
- Afterwards, if the free limits allow it, the trained model (on the trained-model branch) also picks 8 clues for the 16 new
  days, from the clues the finished creator already had approved. It is trained only on results saved before this test, and
  compared with the finished creator by the same measure and the same mark.

What happened: on 1 January 2027 the free AI limits ran out after 10 of the 16 new days. We saw the results so far and first
decided to stop there. The next day we finished the other 6 days after all. The rules above did not change.

Only free keys are used. Several days run at the same time. If a free limit stops it, run the same command again
later and it continues from the last finished step.
"""
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path
from threading import Lock

import httpx2
import numpy as np
from google import genai
from google.genai import errors, types

HERE = Path(__file__).parent.parent               # the project folder
sys.path.insert(0, str(HERE))                     # so that this script finds the modules there

import ai
import final_run
from learn import FANS, average_miss, headline_count, save, scores
from news_fetcher import get_news
from notebook import START
from tests.baseline import UNSEEN_DAYS, learning_run, make_and_play, summary

LAST, FINAL_DAY = date(2026, 12, 19), date(2026, 12, 10)
BEFORE = [str(d) for d in (LAST - timedelta(days=n) for n in range(21)) if d != FINAL_DAY]
NEW_DAYS, SPARE_DAYS = BEFORE[:16], BEFORE[16:]   # 19 to 3 December, then 2 December and older if a day is left out
AT_ONCE = 4                                       # days worked on at the same time
PAUSED = ("The test was paused after 10 of the 16 new days, when the free AI limits ran out, and we saw the results so far. "
          "The other 6 days were finished the next day. The days, the measure and the mark did not change.")
TRIES = 12                                        # how often we come back to a day when an AI service was too busy

# ---------- The keys: each request goes to the next one in line ----------

_lock, _line, _groq_load, _groq_back, _clients = Lock(), [0], {}, {}, {}


class KeysUsedUp(SystemExit):
    """Every free key of one service has reached its limit, so waiting a few minutes will not help."""


def next_gemini_key():
    """The next free key in line, so that requests made at the same time go to different keys. Never the paid key."""
    with _lock:
        free = {n: key for n, key in ai.gemini_keys().items() if f"free key {n}" not in final_run._used_up}
        if not free:
            raise KeysUsedUp("Every free Gemini key is used up for today. They start again at 1:30 pm in India.")
        _line[0] += 1
        number = list(free)[_line[0] % len(free)]
        return f"free key {number}", free[number]


_busy = {"pause": 15, "until": 0.0}               # pause 0 means that Gemini is answering normally. We start with one request
_one_at_a_time = Lock()
LONGEST_PAUSE, WAIT_UP_TO = 5 * 60, 12 * 3600     # seconds
LONGEST_ANSWER = 10 * 60                          # seconds. ai.py allows 3 minutes, and on a busy evening Google cut answers off at that limit


def gemini_answered():
    with _lock:
        _busy.update(pause=0)


def gemini_is_busy(name, reason):
    """Everyone waits: 30 seconds first, then twice as long each time it is still busy, up to 5 minutes."""
    with _lock:
        if time.time() >= _busy["until"]:         # requests that were already on their way do not make the wait longer
            _busy["pause"] = min(max(30, 2 * _busy["pause"]), LONGEST_PAUSE)
            _busy["until"] = time.time() + _busy["pause"]
            print(f"  Gemini is busy on {name} ({reason}). Everyone waits {_busy['pause']} seconds, then one request tries again", flush=True)


def ask_gemini(prompt, shape):
    """The same request as in ai.py, always to the main model. While Gemini is busy, only one request at a time tries
    again, each time with the next key, because busy answers seem to count towards the free limit."""
    settings = types.GenerateContentConfig(response_mime_type="application/json", response_json_schema=shape,
                                           thinking_config=types.ThinkingConfig(thinking_level="low"))
    start = time.time()
    while time.time() - start < WAIT_UP_TO:
        if _busy["pause"]:
            with _one_at_a_time:
                if _busy["pause"]:                # it may be over by the time it is our turn
                    time.sleep(max(_busy["until"] - time.time(), 0))
                    reply = try_gemini(prompt, settings)
                else:
                    continue
        else:
            reply = try_gemini(prompt, settings)
        if reply is not None:
            return reply, ai.MODELS[0]
    raise SystemExit("Gemini has been busy for 12 hours. Run the same command again later, and it continues.")


def gemini(key):
    """One connection for each key, as in ai.py, but with more time for an answer."""
    with _lock:
        if key not in _clients:
            _clients[key] = genai.Client(api_key=key, http_options=types.HttpOptions(
                timeout=LONGEST_ANSWER * 1000, retry_options=types.HttpRetryOptions(attempts=1)))
        return _clients[key]


def try_gemini(prompt, settings):
    """One request with the next key. Returns the answer, or None if it has to be asked again."""
    name, key = next_gemini_key()
    start = time.time()
    try:
        reply = gemini(key).models.generate_content(model=ai.MODELS[0], contents=prompt, config=settings)
        gemini_answered()
        print(f"  Gemini answered on {name} after {time.time() - start:.0f} seconds", flush=True)
        return json.loads(reply.text)
    except errors.APIError as problem:
        if problem.code in (401, 403) or "API_KEY_INVALID" in str(problem.details):
            print(f"  {name} was refused, skipping it", flush=True)
            final_run._used_up.add(name)
        elif problem.code == 429 and "PerDay" in str(problem.details):
            print(f"  {name} has reached today's limit", flush=True)
            final_run._used_up.add(name)
        elif problem.code in ai.TEMPORARY:
            gemini_is_busy(name, f"error {problem.code} after {time.time() - start:.0f} seconds")
        else:
            raise
    except httpx2.TransportError as problem:      # too slow, the connection dropped, or no internet
        gemini_is_busy(name, f"{type(problem).__name__} after {time.time() - start:.0f} seconds")
    except (json.JSONDecodeError, TypeError):
        print(f"  {name} gave an unreadable answer, asking again", flush=True)
    return None


def ask_groq(prompt, shape, player=""):
    """The same request as in ai.py, on whichever of this fan's keys is free first: its own, its spare, or the shared one."""
    names = [f"GROQ_KEY_{player.upper()}", f"GROQ_KEY_{player.upper()}_SPARE", "GROQ_KEY_SPARE", "GROQ_API_KEY"]
    keys = {name: os.getenv(name) for name in names if os.getenv(name)}
    while True:
        with _lock:
            ready = {n: k for n, k in keys.items() if _groq_back.get(k, 0) <= time.time()}
            if ready:
                line = lambda k: ai._groq_line.setdefault(k, {"lock": Lock(), "next_free": 0.0})
                name = min(ready, key=lambda n: (_groq_load.get(ready[n], 0), max(line(ready[n])["next_free"], time.time())))
                key = ready[name]
                _groq_load[key] = _groq_load.get(key, 0) + 1
        if not ready:
            pause = min(_groq_back[k] for k in keys.values()) - time.time()
            if pause > 3 * 3600:
                raise KeysUsedUp(f"Every free Groq key for {player} is used up. Try again in {pause / 3600:.0f} hours.")
            print(f"  every Groq key for {player} is at its limit, waiting {pause / 60:.0f} minutes", flush=True)
            time.sleep(max(pause, 0) + 5)
            continue
        try:
            with line(key)["lock"]:
                return ai._groq_request(key, line(key), prompt, shape)
        except SystemExit as problem:
            minutes = re.search(r"Try again in (\d+) minutes", str(problem))
            if not minutes:
                raise
            print(f"  {name} has reached today's limit, using the next key", flush=True)
            _groq_back[key] = time.time() + 60 * int(minutes[1]) + 60
        finally:
            with _lock:
                _groq_load[key] -= 1


# ---------- The test ----------

def play_day(day, turn, creators, fingerprint):
    """Both creators make a puzzle from this day's news. They take turns to go first. Returns both results, or why not."""
    both = list(creators.items())
    try:
        done = {label: make_and_play(f"unseen-{label}-{day}", day, book, fingerprint) for label, book in (both if turn % 2 == 0 else both[::-1])}
    except (Exception, SystemExit) as problem:
        return problem
    wrong = [d["name"] for d in done.values() if d["notes"]["model"] != ai.MODELS[0]]
    return SystemExit(f"{wrong} did not come from the main model, so it would not be fair.") if wrong else done


def luck(learned, plain):
    """How often would luck alone give a gap at least this big? For every day, the two creators can swap places or not.
    We try every possible set of swaps and count."""
    gaps = np.array([average_miss([b]) - average_miss([a]) for a, b in zip(learned, plain)])
    swaps = 1 - 2 * ((np.arange(2 ** len(gaps))[:, None] >> np.arange(len(gaps))) & 1)
    return float((swaps @ gaps >= gaps.sum() - 1e-9).mean())


def part(title, learned, plain):
    """One block of the report: the totals, and the chance that it is only luck."""
    better = [average_miss([a]) - average_miss([b]) for a, b in zip(learned, plain)]
    chance = luck(learned, plain)
    return [f"## {title}", "", *summary(learned, plain)[:-2],
            f"The finished creator was closer on {sum(x < -1e-9 for x in better)} days, equally close on {sum(abs(x) < 1e-9 for x in better)} "
            f"and further on {sum(x > 1e-9 for x in better)}. Luck alone would give a gap at least this big in its favour in about "
            f"{100 * chance:.0f} of 100 cases. **{'This passes the mark of less than 5 in 100.' if chance < .05 else 'This does not pass the mark of less than 5 in 100.'}**", ""]


def write_report(results, left_out, fingerprint):
    """results: {day: {"learned": ..., "never-learned": ...}}, newest first. Written again after every finished day."""
    days = sorted(results, reverse=True)
    pick = lambda label, chosen: [results[d][label] for d in chosen]
    new = [d for d in days if d not in UNSEEN_DAYS]
    line = lambda r: " / ".join(map(str, scores(r)))
    rows = [f"| {d}{' (earlier test)' if d in UNSEEN_DAYS else ''} | {line(results[d]['learned'])} | {line(results[d]['never-learned'])} | "
            f"{average_miss([results[d]['learned']]):.2f} | {average_miss([results[d]['never-learned']]):.2f} |" for d in days]
    out = ["# Is the finished creator better? The test on 20 unseen days", "",
           "Written by `tests/twenty_days.py`, which also lists the rules. They were fixed before this test started. Both creators used the same code "
           f"(fingerprint `{fingerprint}`), news, AI models and three fans. The finished one has the notebook from the 5 learning rounds. The other has an empty one.", ""]
    if len(new) < len(NEW_DAYS):
        out += [f"**Not finished yet: {len(new)} of {len(NEW_DAYS)} new days.**", ""]
    else:
        out += [PAUSED, ""]
    if new:
        out += part(f"Main result: the {len(new)} new days", pick("learned", new), pick("never-learned", new))
    out += part(f"All {len(days)} days together", pick("learned", days), pick("never-learned", days))
    out += ["## Every day", "", f"Scores are words solved out of 8: {' / '.join(FANS.values())}. Target: 5 or 6. Distance is the average number of words away from it.", "",
            "| News day | Finished creator | Never learns | Distance, finished | Distance, never learns |", "|---|---|---|---|---|", *rows, ""]
    out += ["## Days left out", "", *([f"- {d}: {why}" for d, why in left_out.items()] or ["None."]), ""]
    save(HERE / "results" / "twenty_day_test.md", "\n".join(out))


def find_news(day):
    """Download the day's news if we do not have it. Returns why the day cannot be used, or None."""
    for _ in range(3):
        try:
            get_news(date.fromisoformat(day))
            final_run.prepare_news(day)
            return None
        except SystemExit as problem:
            reason = str(problem)
            if "usable stories" in reason:
                return "too little real news"
            time.sleep(20)
    raise SystemExit(f"{day}: {reason}")


def main():
    learning, rounds = learning_run()
    fingerprint = learning["fingerprint"]
    creators = {"learned": rounds[-1]["notebook_after"], "never-learned": START}
    ai.MODELS = ai.MODELS[:1]                     # both creators get the main model
    ai._ask_gemini, ai._ask_groq = ask_gemini, ask_groq
    results = {d: play_day(d, n, creators, fingerprint) for n, d in enumerate(UNSEEN_DAYS)}      # saved, so no requests
    left_out, days, spare = {}, [], SPARE_DAYS[:]
    for day in NEW_DAYS:
        while (why := find_news(day)):
            left_out[day] = why
            day = spare.pop(0)
        days.append(day)
    print(f"\nNews is ready for {len(days)} days: {', '.join(days)}\n", flush=True)
    todo, stop = days[:], None
    for _ in range(TRIES):
        with ThreadPoolExecutor(max_workers=AT_ONCE) as pool:
            jobs = {d: pool.submit(play_day, d, days.index(d), creators, fingerprint) for d in todo}
            for day, job in jobs.items():
                done = job.result()
                if isinstance(done, dict):
                    results[day] = done
                    write_report(results, left_out, fingerprint)
                    print(f"=== {len(results) - len(UNSEEN_DAYS)} of {len(NEW_DAYS)} new days finished ({time.strftime('%H:%M')})", flush=True)
                elif "No grid found" in str(done) and spare:
                    left_out[day] = "a creator found no grid after 3 tries"
                    new = spare.pop(0)
                    while spare and (why := find_news(new)):
                        left_out[new], new = why, spare.pop(0)
                    days[days.index(day)] = new
                else:
                    print(f"=== {day} is not finished: {type(done).__name__}: {done}", flush=True)
                    stop = done if isinstance(done, KeysUsedUp) else stop
        todo = [d for d in days if d not in results]
        if not todo or stop:
            break
        time.sleep(120)
    write_report(results, left_out, fingerprint)
    print(f"\n{'Finished' if not todo else f'Stopped with {len(todo)} days left. ' + str(stop or 'Run the same command again.')}. Read results/twenty_day_test.md", flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
