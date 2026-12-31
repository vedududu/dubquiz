"""The self-improvement loop. ONE command plays 5 rounds with no human steps in between:

    python learn.py

Each round: make a puzzle from a new day's news, let the three fans play it, see why they missed
words, update the notebook, and use it for the next round.

Results:  puzzles/round-1.json to round-5.json   the puzzles, with how each fan played
          improvement_log.md                     scores and what the creator changed, written by this code
          notebook.json                          everything the creator has learned, for the final puzzles

If it stops halfway (for example, because a free daily limit is used up), run the same command again.
It continues from the last finished step. To start again from round 1, add --restart.
"""
import hashlib
import json
import sys
import time
from datetime import date
from pathlib import Path

import creator
import player
from check_puzzle import check
from edition import make_edition
from news_fetcher import get_news
from notebook import START, learn
from report_card import CLUE_FAILED, NEVER_READ, TARGET, report_card, words_off_target

HERE = Path(__file__).parent
ROUND_DAYS = ["2026-12-26", "2026-12-27", "2026-12-28", "2026-12-29", "2026-12-30"]
FANS = {"sports_fan": "Sports", "entertainment_fan": "Entertainment", "current_affairs_fan": "Current affairs"}
# Every file that decides how a puzzle is made, played or learned from.
CODE = ["ai.py", "check_puzzle.py", "clue_reviewer.py", "creator.py", "edition.py", "grid_maker.py", "learn.py",
        "news_fetcher.py", "notebook.py", "player.py", "report_card.py"]


def code_fingerprint():
    """A short code that changes if anyone edits any of these files. It proves that nothing was
    changed by hand between rounds."""
    text = b"".join((Path(__file__).parent / name).read_bytes().replace(b"\r\n", b"\n") for name in CODE)
    return hashlib.sha256(text).hexdigest()[:12]


def read(file):
    return json.loads(file.read_text(encoding="utf-8")) if file.exists() else None


def save(file, content):
    file.parent.mkdir(parents=True, exist_ok=True)
    # Write a copy first and swap it in, so a crash can never leave half a file.
    copy = file.with_suffix(".part")
    copy.write_text(content if isinstance(content, str) else json.dumps(content, ensure_ascii=False, indent=2), encoding="utf-8")
    copy.replace(file)


def play_round(number, day, notebook):
    """One round, step by step. Each finished step is saved, so it is never done (or paid for) twice."""
    name = f"round-{number}"
    file = HERE / "cache" / "rounds" / f"{name}.json"
    done = read(file) or {"round": number, "day": day, "notebook_before": notebook}

    if "puzzle" not in done:
        print(f"\nROUND {number}: making a puzzle from the news of {day}", flush=True)
        done["puzzle"], done["notes"] = creator.make_puzzle(date.fromisoformat(day), name, notebook)
        save(file, done)
    puzzle, notes = done["puzzle"], done["notes"]
    edition = make_edition(get_news(date.fromisoformat(day)))

    if "play_notes" not in done:
        print(f"ROUND {number}: the three fans are playing", flush=True)
        done["play_notes"] = player.play_all(puzzle, edition)      # also fills in puzzle["plays"]
        problems = check(puzzle)
        if problems:
            raise SystemExit(f"Round {number} does not pass the official checker: {problems}")
        save(HERE / "puzzles" / f"{name}.json", puzzle)
        save(HERE / "cache" / "ideas" / f"{name}.json", notes)
        save(HERE / "cache" / "plays" / f"{name}.json", done["play_notes"])
        save(file, done)

    if "notebook_after" not in done:
        print(f"ROUND {number}: learning from the scores", flush=True)
        done["report_card"] = report_card(puzzle, notes["found_in"], edition)
        done["notebook_after"], done["changes"] = learn(notebook, done["report_card"])
        save(file, done)
    print(f"ROUND {number}: solved " + ", ".join(f"{FANS[p['persona']]} {p['words_solved']}" for p in puzzle["plays"]), flush=True)
    return done


# ---------- The improvement log ----------

def scores(done):
    return [p["words_solved"] for p in done["puzzle"]["plays"]]


def headline_count(done):
    return sum(place == "headline" for place in done["notes"]["found_in"].values())


def on_target(rounds):
    all_scores = [s for r in rounds for s in scores(r)]
    return f"{sum(words_off_target(s) == 0 for s in all_scores)} of {len(all_scores)}"


def average_miss(rounds):
    """How many words a fan was away from 5 or 6, on average. 0 is perfect."""
    all_scores = [s for r in rounds for s in scores(r)]
    return sum(abs(words_off_target(s)) for s in all_scores) / len(all_scores)


def describe_round(done):
    """One entry of the log: the scores, why words were missed, and what the creator changed."""
    changes, numbers = done["changes"], done["changes"]["headline_words"]
    why = [x["why"] for x in done["report_card"]]
    out = [f"## Round {done['round']}: news of {done['day']}", "",
           "| Fan | Words solved | Result |", "|---|---|---|"]
    for p in done["puzzle"]["plays"]:
        off = words_off_target(p["words_solved"])
        result = "on target" if not off else f"{abs(off)} too few" if off < 0 else f"{off} too many"
        out.append(f"| {FANS[p['persona']]} | {p['words_solved']} of 8 | {result}{', gave up' if p['gave_up'] else ''} |")
    out += ["", f"**Why words were missed:** never read the answer: {why.count(NEVER_READ)}. "
            f"Read it, but the clue did not lead there: {why.count(CLUE_FAILED)}.", "",
            "**What the creator changed for the next puzzle:**", ""]
    if numbers["before"] == numbers["after"]:
        out.append(f"- Headline words: stays at {numbers['after']} of 8.")
    else:
        out.append(f"- Headline words: from {numbers['before']} to {numbers['after']} of 8. From all scores so far, it expects this "
                   f"to move the average from {numbers['expected_before']} to {numbers['expected_after']} words.")
    out += [f"- New clue rule: {r}" for r in changes["rules_added"]]
    out += [f"- Dropped clue rule: {r}" for r in changes["rules_dropped"]]
    if not changes["rules_added"] and not changes["rules_dropped"]:
        out.append("- Clue rules: no change.")
    out += [f"- Refused by our code: {r}" for r in changes["rules_refused"]]
    if why.count(CLUE_FAILED):
        out += ["", f"**The AI's reason for the clue rules:** {changes['what_went_wrong']}"]
    return "\n".join(out)


def write_log(rounds, fingerprint, total):
    """Written again after every round, so it is always up to date."""
    table = ["| Round | News day | " + " | ".join(FANS.values()) + " | Average | Headline words (asked / got) | Clue rules used |",
             "|---" * (len(FANS) + 5) + "|"]
    for r in rounds:
        table.append(f"| {r['round']} | {r['day']} | " + " | ".join(map(str, scores(r))) + f" | {sum(scores(r)) / len(FANS):.1f} | "
                     f"{r['notebook_before']['headline_words']} / {headline_count(r)} | {len(r['notebook_before']['clue_rules'])} |")
    out = ["# Improvement log", "", f"Written by `learn.py`. Target: each fan solves {TARGET[0]} or {TARGET[1]} of the 8 words.", "",
           *table, ""]
    if len(rounds) == total and total >= 3:
        first, last = rounds[:1], rounds[-2:]
        out += [f"- **Scores on target:** {on_target(first)} in round 1, and {on_target(last)} in the last two rounds.",
                f"- **Average distance from the target:** {average_miss(first):.1f} words in round 1, and {average_miss(last):.1f} in the last two rounds.",
                "- A fan's score can move by about 1 word through luck alone, so small changes mean little."]
    else:
        out.append(f"{len(rounds)} of {total} rounds finished.")
    out += [f"- **No hand edits:** the same code ran in every round (fingerprint `{fingerprint}`).", ""]
    out += [describe_round(r) + "\n" for r in rounds]
    book = rounds[-1]["notebook_after"]
    out += ["## The notebook now", "", f"- Headline words: {book['headline_words']} of 8", *[f"- {r}" for r in book["clue_rules"]], ""]
    save(HERE / "improvement_log.md", "\n".join(out))


# ---------- The one command ----------

def run(days, restart=False):
    folder = HERE / "cache" / "rounds"
    if restart and folder.exists():
        kept = HERE / "cache" / "older-rounds" / time.strftime("%Y-%m-%d-%H%M%S")
        kept.parent.mkdir(parents=True, exist_ok=True)
        folder.rename(kept)                                        # keep old runs, never delete them
        for puzzle in (HERE / "puzzles").glob("round-*.json"):
            puzzle.rename(kept / f"puzzle-{puzzle.name}")
        print(f"Starting again. The old run is kept in {kept.relative_to(HERE)}")
    this_run = {"days": days, "fingerprint": code_fingerprint()}
    started = read(folder / "run.json")
    if started and started != this_run:
        raise SystemExit("The code or the days have changed since this run started. All rounds must use the same code,\n"
                         "so start again with: python learn.py --restart")
    save(folder / "run.json", this_run)
    notebook, rounds = START, []
    for number, day in enumerate(days, 1):
        done = play_round(number, day, notebook)
        notebook = done["notebook_after"]
        rounds.append(done)
        write_log(rounds, this_run["fingerprint"], len(days))
        save(HERE / "notebook.json", notebook)
    print(f"\nAll {len(days)} rounds are finished. Read improvement_log.md")
    return rounds


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    unknown = [a for a in sys.argv[1:] if a != "--restart"]
    if unknown:
        sys.exit("Run it like this: python learn.py   (add --restart to start again from round 1)")
    run(ROUND_DAYS, restart="--restart" in sys.argv)
