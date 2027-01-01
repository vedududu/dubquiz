"""Does a trained model pick better puzzles than the notebook?

Run it:   python tests/trained_model_test.py            shows what the model expects, without any AI request
          python tests/trained_model_test.py --play     the three fans play (about 12 Groq requests)
Result:   results/trained_model_test.md

The days are the 4 unseen ones, 22 to 25 December. For each day we take the clues that the finished creator already
had approved, so the news, the clues and the fans are the same. Only the choice of 8 clues is different. The model is
trained on every saved result from other days.

Fixed before the fans played: the model is clearly better if its average distance from the target is 0.25 words or less
(the notebook had 0.42) and at least 9 of its 12 scores are on target (the notebook had 7).
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent.parent               # the project folder
sys.path.insert(0, str(HERE))                     # so that this script finds the modules there

import ai
import player
import predictor
from check_puzzle import check
from edition import make_edition
from learn import FANS, average_miss, on_target, read, save, scores
from news_fetcher import get_news
from report_card import report_card
from tests.baseline import UNSEEN_DAYS

CACHE = HERE / "cache"
PASS_MISS, PASS_ON_TARGET = 0.25, 9


def saved_games():
    """Every puzzle the fans have played in the learning rounds, the comparisons and the final run."""
    files = [f for folder in ("rounds", "baseline", "older-rounds", "older-drafts") for f in sorted((CACHE / folder).rglob("*.json"))]
    games = [g for g in map(read, files) if isinstance(g, dict) and "report_card" in g and "notes" in g]
    return sorted(games, key=lambda g: g["day"])


def stories_of(day):
    return {s["url"]: s for s in read(CACHE / "news" / f"{day}.json")}


def training_rows(games):
    rows, solved = [], []
    for g in games:
        stories, approved = stories_of(g["day"]), {c["answer"]: c for c in g["notes"]["candidates"]}
        for line in g["report_card"]:
            word = approved[line["answer"]]
            rows.append(predictor.features(line["fan"], {**word, "clue": line["clue"]}, stories[word["source"]["url"]]))
            solved.append(line["solved"])
    return rows, solved


def with_spare_key(ask):
    """If a fan's free Groq key is used up for today, go on with its spare key."""
    def asking(prompt, shape, who=""):
        try:
            return ask(prompt, shape, who)
        except SystemExit as problem:
            name = f"GROQ_KEY_{who.upper()}"
            spare = os.environ.pop(f"{name}_SPARE", None)
            if "free Groq limit" not in str(problem) or not spare:
                raise
            print(f"  {FANS[who]}: today's free limit is reached, using the spare key", flush=True)
            os.environ[name] = spare
            return ask(prompt, shape, who)
    return asking


def main(play):
    games = saved_games()
    training = [g for g in games if g["day"] not in UNSEEN_DAYS]
    weights = predictor.train(*training_rows(training))
    print(f"Trained on {len(training)} puzzles, {len(training) * 24} results, none of them from the test days")
    ai._ask_groq = with_spare_key(ai._ask_groq)
    before, after = [], []
    olds = [next(g for g in games if g["day"] == day and g.get("name") == f"unseen-learned-{day}") for day in UNSEEN_DAYS]
    with ProcessPoolExecutor(max_workers=4) as pool:           # one day on each processor core, because trying many grids is slow
        picks = list(pool.map(predictor.pick_puzzle, [g["notes"]["candidates"] for g in olds], map(stories_of, UNSEEN_DAYS), [weights] * 4))
    for day, old, (rows, words, _) in zip(UNSEEN_DAYS, olds, picks):
        stories, approved = stories_of(day), old["notes"]["candidates"]
        by_answer = {c["answer"]: c for c in approved}
        expect = lambda ws: [sum(float(predictor.chance(weights, [predictor.features(f, by_answer[w["answer"]], stories[w["source"]["url"]])])[0]) for w in ws) for f in FANS]
        keep = ("id", "direction", "row", "col", "answer", "clue", "topic", "source")
        puzzle = {"puzzle_id": f"trained-{day}", "news_date": day, "grid": rows, "words": [{k: w[k] for k in keep} for w in words],
                  "plays": [{"persona": p, "attempts": [], "gave_up": False, "words_solved": 0} for p in FANS]}
        if check(puzzle):
            raise SystemExit(f"{day} does not pass the official checker: {check(puzzle)}")
        same = len({w["answer"] for w in words} & {w["answer"] for w in old["puzzle"]["words"]})
        print(f"{day}: model expects {' / '.join(f'{x:.1f}' for x in expect(words))} for its own choice, and "
              f"{' / '.join(f'{x:.1f}' for x in expect(old['puzzle']['words']))} for the notebook's, which scored {' / '.join(map(str, scores(old)))}. {same} of 8 words are the same", flush=True)
        done = {"day": day, "puzzle": puzzle, "expected": expect(words)}
        if play:
            edition = make_edition(get_news(date.fromisoformat(day)))
            done["play_notes"] = player.play_all(puzzle, edition)
            done["report_card"] = report_card(puzzle, {w["id"]: w["found_in"] for w in words}, edition)
            save(HERE / "puzzles" / "tests" / f"trained-{day}.json", puzzle)
            save(CACHE / "trained" / f"{day}.json", done)
            print("  solved", " / ".join(map(str, scores(done))), flush=True)
        before.append(old)
        after.append(done)
    if play:
        write_results(before, after, len(training))


def write_results(before, after, puzzles):
    miss, hits = average_miss(after), sum(5 <= s <= 6 for g in after for s in scores(g))
    better = miss <= PASS_MISS and hits >= PASS_ON_TARGET
    line = lambda g: " / ".join(map(str, scores(g)))
    save(HERE / "results" / "trained_model_test.md", "\n".join([
        "# Does a trained model pick better puzzles?", "",
        "Written by `tests/trained_model_test.py`. Both used the same 4 news days, the same approved clues and the same three fans. Only the way "
        f"of choosing the 8 clues is different. The model was trained on {puzzles} puzzles ({puzzles * 24} results) from other days.", "",
        f"Scores are words solved out of 8: {' / '.join(FANS.values())}. Target: 5 or 6.", "",
        "| News day | Notebook | Trained model | The model expected |", "|---|---|---|---|",
        *[f"| {a['day']} | {line(b)} | {line(a)} | {' / '.join(f'{x:.1f}' for x in a['expected'])} |" for b, a in zip(before, after)], "",
        "| | Notebook | Trained model |", "|---|---|---|",
        f"| Average distance from the target | {average_miss(before):.2f} words | {miss:.2f} words |",
        f"| Scores on target | {on_target(before)} | {on_target(after)} |", "",
        f"**The pass mark was fixed before the fans played:** a distance of {PASS_MISS} words or less, and at least {PASS_ON_TARGET} of 12 on target. "
        f"**{'The trained model passed.' if better else 'The trained model did not pass.'}**", "",
        "The kinds of information the model looks at were chosen after looking at all earlier results, including those of these 4 days. "
        "So this is a first test, and a full one needs new days.", ""]))
    print(f"\nDistance {average_miss(before):.2f} -> {miss:.2f}, on target {on_target(before)} -> {on_target(after)}:", "PASSED" if better else "DID NOT PASS")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] not in ([], ["--play"]):
        sys.exit("Run it like this: python tests/trained_model_test.py   or with   --play")
    main("--play" in sys.argv)
