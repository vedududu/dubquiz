"""The learning loop with the trained model: pick 8 clues, let the fans play, learn from the results, next day.

Run it:   python learn_model.py                  16 rounds, one for each new day of the 20-day test, oldest first
          python learn_model.py 2027-01-02       the same, and then a round for each day you add
Result:   results/model_loop.md (written by this code), model.json (what the model knows now), puzzles/loop/

In learn.py the notebook learns. Here the notebook stays as it was after its 5 rounds and still guides how clues are
written. Only the model learns, so we can see what the model adds. It starts knowing nothing: in round 1 it thinks that
every fan has a 50% chance with every clue. After each round it is trained again on all 24 results of every round so far.

Fixed and saved in git before the first round was played:
- The days, and their order. The clues are the ones the notebook creator already had approved for these days.
- Main question: over all 16 rounds, is it closer to the target than the notebook was with the same clues? It counts as
  clear if luck alone would give such a gap in less than 5 of 100 cases, counted as in tests/twenty_days.py.
- Second question: is it learning? We show rounds 1 to 8 and 9 to 16 apart. This one has no pass mark.
- The result is reported whichever way it goes, and the three final puzzles stay as they are.
Not hidden: a model trained once on 26 older puzzles had already played these 16 days, and we had seen its results.
Nothing in predictor.py was changed after that.

If a free limit stops it, run the same command again and it continues from the last finished step.
"""
import hashlib
import sys
from datetime import date

import numpy as np

import ai
import creator
import player
import predictor
from check_puzzle import check
from edition import make_edition
from learn import CODE, FANS, HERE, average_miss, code_fingerprint, on_target, read, save, scores
from news_fetcher import get_news
from report_card import report_card
from tests.twenty_days import ask_groq, luck

DAYS = [f"2026-12-{n:02}" for n in range(3, 20) if n != 10]      # 10 December is a final puzzle
CACHE = HERE / "cache"


def fingerprint():
    """Changes if anyone edits a file that decides how this loop works. Written down with every round."""
    text = b"".join((HERE / name).read_bytes().replace(b"\r\n", b"\n") for name in [*CODE, "predictor.py", "learn_model.py"])
    return hashlib.sha256(text).hexdigest()[:12]


def notebook_round(day):
    """The notebook creator's own puzzle for this day, if it was made and played in the 20-day test."""
    return read(CACHE / "baseline" / f"unseen-learned-{day}-{code_fingerprint()}.json")


def approved_clues(day, number):
    """All clues that the notebook creator wrote and our checks approved. Saved ones are used again, for free."""
    notebook, old = read(HERE / "notebook.json"), notebook_round(day)
    if old and old["notebook"] == notebook:
        return old["notes"]["candidates"]
    return creator.make_puzzle(date.fromisoformat(day), f"loop-{number}", notebook)[1]["candidates"]


def play_round(number, day, weights):
    """One round: pick, play, mark. Saved when it is finished, so it is never played twice."""
    file = CACHE / "model-rounds" / f"{number:02}-{day}.json"
    if (done := read(file)):
        return done
    print(f"\nROUND {number}: {day}", flush=True)
    clues, edition = approved_clues(day, number), make_edition(get_news(date.fromisoformat(day)))
    stories = {s["url"]: s for s in edition}
    picked = predictor.pick_puzzle(clues, stories, weights)
    if not picked:
        raise SystemExit(f"No grid fits the clues of {day}. Leave this day out.")
    grid, words, chances = picked
    keep = ("id", "direction", "row", "col", "answer", "clue", "topic", "source")
    puzzle = {"puzzle_id": f"loop-{number}", "news_date": day, "grid": grid, "words": [{k: w[k] for k in keep} for w in words]}
    notes = player.play_all(puzzle, edition)                       # also fills in puzzle["plays"]
    if check(puzzle):
        raise SystemExit(f"Round {number} does not pass the official checker: {check(puzzle)}")
    by_answer = {w["answer"]: w for w in words}
    card = report_card(puzzle, {w["id"]: w["found_in"] for w in words}, edition)
    lesson = [(predictor.features(x["fan"], by_answer[x["answer"]], stories[by_answer[x["answer"]]["source"]["url"]]), x["solved"]) for x in card]
    done = {"round": number, "day": day, "puzzle": puzzle, "expected": [sum(chances[fan]) for fan in FANS], "play_notes": notes,
            "report_card": card, "rows": [[float(v) for v in row] for row, _ in lesson], "solved": [s for _, s in lesson], "code": fingerprint()}
    save(HERE / "puzzles" / "loop" / f"loop-{number:02}-{day}.json", puzzle)
    save(file, done)
    print(f"ROUND {number}: expected {' / '.join(f'{x:.1f}' for x in done['expected'])}, solved {' / '.join(map(str, scores(done)))}", flush=True)
    return done


def learn_from(rounds):
    """Train the model again on every result so far. With no results, every weight is 0, which means a 50% chance."""
    if not rounds:
        return np.zeros(len(predictor.FEATURES))
    return predictor.train([row for r in rounds for row in r["rows"]], [s for r in rounds for s in r["solved"]])


# ---------- The report ----------

def wrong_by(rounds):
    """How many words the model's own prediction of a score was wrong by, on average."""
    return np.mean([abs(e - s) for r in rounds for e, s in zip(r["expected"], scores(r))])


def write_report(rounds, books):
    """Written again after every round. books: the weights before round 1, after round 1, and so on."""
    line = lambda r: " / ".join(map(str, scores(r)))
    old = {r["day"]: notebook_round(r["day"]) for r in rounds}
    once = {r["day"]: read(CACHE / "trained" / f"twenty-{r['day']}.json") for r in rounds}
    test = [r for r in rounds if r["day"] in DAYS]
    of = lambda games, chosen: [games[r["day"]] for r in chosen]
    out = ["# The learning loop with the trained model", "",
           "Written by `learn_model.py`, which also lists the rules. They were saved in git before round 1. The model started knowing nothing and was "
           "trained again after every round. Both creators chose from the same approved clues, so only the choice is different.", ""]
    if len(test) < len(DAYS):
        out += [f"**Not finished yet: {len(test)} of {len(DAYS)} rounds.**", ""]
    else:
        half, chance = len(DAYS) // 2, luck(test, of(old, test))
        gaps = [average_miss([r]) - average_miss([old[r["day"]]]) for r in test]
        out += ["Distance is how many words a fan was away from 5 or 6, on average. Lower is better.", "",
                "| | Notebook | Model that learns in the loop | Model trained once, before these days |", "|---|---|---|---|"]
        for name, part in (("Rounds 1 to 8", test[:half]), ("Rounds 9 to 16", test[half:]), ("**All 16 rounds**", test)):
            out.append(f"| {name}: distance | {average_miss(of(old, part)):.2f} | {average_miss(part):.2f} | {average_miss(of(once, part)):.2f} |")
        out += [f"| All 16 rounds: scores on target | {on_target(of(old, test))} | {on_target(test)} | {on_target(of(once, test))} |", "",
                f"**Against the notebook:** closer on {sum(g < -1e-9 for g in gaps)} days, equal on {sum(abs(g) < 1e-9 for g in gaps)}, further on "
                f"{sum(g > 1e-9 for g in gaps)}. Luck alone would give a gap this big in about {100 * chance:.0f} of 100 cases. "
                f"The mark we set beforehand was less than 5, so it **{'passes' if chance < .05 else 'does not pass'}**.", "",
                f"**Is it learning?** Its own prediction of a fan's score was wrong by {wrong_by(test[:half]):.1f} words in rounds 1 to 8, "
                f"and by {wrong_by(test[half:]):.1f} in rounds 9 to 16.", ""]
    out += ["## Every round", "", f"Scores are words solved out of 8: {' / '.join(FANS.values())}. Target: 5 or 6.", "",
            "| Round | News day | Trained on | The model expected | The fans solved | Notebook, same clues |", "|---|---|---|---|---|---|",
            *[f"| {r['round']} | {r['day']} | {24 * n} results | {' / '.join(f'{x:.1f}' for x in r['expected'])} | {line(r)} | "
              f"{line(old[r['day']]) if old[r['day']] else '-'} |" for n, r in enumerate(rounds)], "",
            "## What the model learned", "", "Above 0 means that it makes a clue easier, below 0 harder. 0 means that it has no opinion.", "",
            f"| What it looks at | Before round 1 | After round 1 | After round {len(rounds)} |", "|---|---|---|---|",
            *[f"| {name} | {books[0][n]:+.1f} | {books[1][n]:+.1f} | {books[-1][n]:+.1f} |" for n, name in enumerate(predictor.FEATURES)], ""]
    codes = sorted({r["code"] for r in rounds})
    out += [f"**No hand edits:** the same code ran in every round (fingerprint `{codes[0]}`)." if len(codes) == 1 else
            f"The code changed between rounds (fingerprints {', '.join(codes)}).", ""]
    save(HERE / "results" / "model_loop.md", "\n".join(out))


def run(days):
    rounds, books = [], [learn_from([])]
    for number, day in enumerate(days, 1):
        rounds.append(play_round(number, day, books[-1]))
        books.append(learn_from(rounds))
        save(HERE / "model.json", {"trained_on": f"{len(rounds)} puzzles, {24 * len(rounds)} results",
                                   "weights": {name: round(float(w), 3) for name, w in zip(predictor.FEATURES, books[-1])}})
        write_report(rounds, books)
    print(f"\nAll {len(rounds)} rounds are finished. Read results/model_loop.md", flush=True)
    return rounds


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        more = [str(date.fromisoformat(a)) for a in sys.argv[1:]]
    except ValueError:
        sys.exit("Run it like this: python learn_model.py   (or add days, such as 2027-01-02)")
    if len(set(DAYS + more)) != len(DAYS + more):
        sys.exit("One of these days is already part of the loop.")
    ai._ask_groq = ask_groq                                        # each fan uses its spare key if its own is used up
    run(DAYS + more)
