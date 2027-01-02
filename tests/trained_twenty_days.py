"""The trained model on the 16 new days of the 20-day test.

Run it:   python tests/trained_twenty_days.py            shows its choices, without any AI request
          python tests/trained_twenty_days.py --play     the three fans play them (Groq only, free keys)
Result:   results/trained_twenty_days.md

For each day it picks 8 clues from the ones the finished creator already had approved, so only the choice differs.
It is trained only on results saved before the test started (cache/saved-before-20-days.txt) and is not updated during it.
The measure and the mark were fixed beforehand, in tests/twenty_days.py, which also says why the test was paused.
"""
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent.parent               # the project folder
sys.path.insert(0, str(HERE))                     # so that this script finds the modules there

import ai
import player
import predictor
from check_puzzle import check
from edition import make_edition
from learn import FANS, average_miss, code_fingerprint, on_target, read, save, scores
from news_fetcher import get_news
from report_card import report_card
from tests import trained_model_test as first_test, twenty_days
from tests.baseline import UNSEEN_DAYS

CACHE = HERE / "cache"


def training_games():
    files = [HERE / line.strip() for line in (CACHE / "saved-before-20-days.txt").read_text().splitlines() if line.strip()]
    return [g for g in map(read, files) if isinstance(g, dict) and "report_card" in g and "notes" in g]


def play_day(day, old, picked):
    """The fans play the model's choice for one day. Saved, so it is never played twice."""
    file = CACHE / "trained" / f"twenty-{day}.json"
    if (done := read(file)):
        return done
    rows, words, chances = picked
    keep = ("id", "direction", "row", "col", "answer", "clue", "topic", "source")
    puzzle = {"puzzle_id": f"trained-{day}", "news_date": day, "grid": rows, "words": [{k: w[k] for k in keep} for w in words],
              "plays": [{"persona": p, "attempts": [], "gave_up": False, "words_solved": 0} for p in FANS]}
    if check(puzzle):
        raise SystemExit(f"{day} does not pass the official checker: {check(puzzle)}")
    edition = make_edition(get_news(date.fromisoformat(day)))
    done = {"day": day, "puzzle": puzzle, "expected": [sum(chances[f]) for f in FANS], "play_notes": player.play_all(puzzle, edition)}
    done["report_card"] = report_card(puzzle, {w["id"]: w["found_in"] for w in words}, edition)
    save(HERE / "puzzles" / "tests" / f"trained-{day}.json", puzzle)
    save(file, done)
    print(f"=== trained {day}: solved {' / '.join(map(str, scores(done)))}, the finished creator had {' / '.join(map(str, scores(old)))}", flush=True)
    return done


def against(name, after, other):
    """One row of the report: on how many days was the trained model closer to the target, and could that be luck?"""
    gaps = [average_miss([a]) - average_miss([b]) for a, b in zip(after, other)]
    return (f"| {name} | {len(gaps)} | {sum(g < -1e-9 for g in gaps)} / {sum(abs(g) < 1e-9 for g in gaps)} / {sum(g > 1e-9 for g in gaps)} | "
            f"about {100 * twenty_days.luck(after, other):.0f} in 100 |")


def main(play):
    fingerprint, games = code_fingerprint(), training_games()
    olds = [g for f in sorted((CACHE / "baseline").glob(f"unseen-learned-*-{fingerprint}.json"), reverse=True)
            if (g := read(f))["day"] not in UNSEEN_DAYS and "report_card" in g]
    days = [g["day"] for g in olds]
    assert not set(days) & {g["day"] for g in games}, "a test day is in the training results"
    weights = predictor.train(*first_test.training_rows(games))
    print(f"Trained on {len(games)} puzzles, {len(games) * 24} results. Test days: {len(days)}", flush=True)
    todo = [(day, old) for day, old in zip(days, olds) if not (CACHE / "trained" / f"twenty-{day}.json").exists()]      # the rest is saved
    with ProcessPoolExecutor(max_workers=4) as pool:
        chosen = pool.map(predictor.pick_puzzle, [g["notes"]["candidates"] for _, g in todo], [first_test.stories_of(d) for d, _ in todo], [weights] * len(todo))
        picks = {day: pick for (day, _), pick in zip(todo, chosen)}
    for day, old in todo:
        pick = picks[day]
        same = len({w["answer"] for w in pick[1]} & {w["answer"] for w in old["puzzle"]["words"]})
        print(f"{day}: expects {' / '.join(f'{sum(pick[2][f]):.1f}' for f in FANS)}; {same} of 8 words are the same", flush=True)
    if not play:
        return
    ai._ask_groq = twenty_days.ask_groq
    with ThreadPoolExecutor(max_workers=3) as pool:
        after = list(pool.map(play_day, days, olds, [picks.get(d) for d in days]))
    never = [read(CACHE / "baseline" / f"unseen-never-learned-{day}-{fingerprint}.json") for day in days]
    all_three = [n for n, g in enumerate(never) if g and "report_card" in g]      # the days that all three creators finished
    some = lambda games: [games[n] for n in all_three]
    line = lambda g: " / ".join(map(str, scores(g)))
    row = lambda name, games: f"| {name} | {average_miss(games):.2f} words | {on_target(games)} |"
    save(HERE / "results" / "trained_twenty_days.md", "\n".join([
        "# The trained model on new days", "",
        "Written by `tests/trained_twenty_days.py`. All three creators used the same news and the same three fans. The trained model chose its 8 clues from the ones "
        f"the notebook creator already had approved, so between those two only the choice is different. It was trained on {len(games)} puzzles "
        f"({len(games) * 24} results), all saved before this test started.", "",
        *([twenty_days.PAUSED] if len(days) == 16 else [f"**Not finished yet: {len(days)} of 16 new days.**"]), "",
        f"## The {len(all_three)} days that all three finished", "",
        "| | Average distance from the target | Scores on target |", "|---|---|---|",
        row("Never learns", some(never)), row("Notebook", some(olds)), row("Trained model", some(after)), "",
        "## Could it be luck?", "",
        "The mark we set beforehand, for all 16 days, was less than 5 in 100." + (f" The trained model {'passes' if twenty_days.luck(after, olds) < .05 else 'does not pass'} it against the notebook." if len(days) == 16 else ""), "",
        "| The trained model against | Days | Closer / equal / further | Luck alone would give this gap |", "|---|---|---|---|",
        against("never learns", some(after), some(never)), against("the notebook", some(after), some(olds)), "",
        "## Every day", "", f"Scores are words solved out of 8: {' / '.join(FANS.values())}. Target: 5 or 6.", "",
        "| News day | Never learns | Notebook | Trained model | The model expected |", "|---|---|---|---|---|",
        *[f"| {a['day']} | {line(never[n]) if n in all_three else 'not finished'} | {line(olds[n])} | {line(a)} | {' / '.join(f'{x:.1f}' for x in a['expected'])} |"
          for n, a in enumerate(after)], ""]))
    print(f"Finished. Distance {average_miss(olds):.2f} -> {average_miss(after):.2f}. Read results/trained_twenty_days.md", flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main("--play" in sys.argv)
