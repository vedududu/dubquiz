"""Is the learning real? This makes puzzles for the same news days with a creator that never learns.

Run it after learn.py:   python tests/baseline.py
Result:                  results/comparison.md (both creators side by side) and puzzles/tests/baseline-2.json to 5

Everything is the same for both creators: the code, the news, the fans and the AI models. The only
difference is the notebook. This creator starts every round with the empty one. Before learning starts
the two are the same creator, so round 1 is shared and the comparison covers the rounds after it.

Then:    python tests/baseline.py --unseen
Result:  results/unseen_test.md: the finished creator against the one that never learns, on 4 days neither has seen.

If it stops halfway, run it again and it continues from the last finished step.
"""
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent.parent               # the project folder
sys.path.insert(0, str(HERE))                     # so that this script finds the modules there

import ai
import creator
import player
from check_puzzle import check
from edition import make_edition
from learn import FANS, average_miss, code_fingerprint, headline_count, on_target, read, save, scores
from news_fetcher import get_news
from notebook import START
from report_card import CLUE_FAILED, NEVER_READ, TARGET, report_card

UNSEEN_DAYS = ["2026-12-22", "2026-12-23", "2026-12-24", "2026-12-25"]
# What happened during the test, so that nothing is hidden. It goes into the results file.
UNSEEN_NOTE = ("The test first stopped at a free daily limit. By then Gemini had been busy, so the finished creator's puzzles for 22 and "
               "23 December came from the weaker backup model, while the other creator had the main one. That was not a fair race, so "
               "those two were made again and only the main model is used for both creators. The first 22 December puzzle had scored "
               "5 / 3 / 4, and the 23 December one had not been played.")


def learning_run():
    """The finished rounds of learn.py. Both creators must use the same code, or it is not a fair test."""
    folder = HERE / "cache" / "rounds"
    run = read(folder / "run.json")
    rounds = [read(folder / f"round-{n}.json") for n in range(1, len(run["days"]) + 1)] if run else []
    if not rounds or not all(r and "notebook_after" in r for r in rounds):
        raise SystemExit("Run python learn.py first, and let it finish all its rounds.")
    if run["fingerprint"] != code_fingerprint():
        raise SystemExit("The code has changed since learn.py ran, so this would not be a fair comparison.\n"
                         "Run python learn.py --restart first.")
    return run, rounds


def make_and_play(name, day, notebook, fingerprint, folder="tests"):
    """One puzzle by a creator with this notebook, played by the same three fans. Each finished step is saved."""
    file = HERE / "cache" / "baseline" / f"{name}-{fingerprint}.json"
    done = read(file) or {"name": name, "day": day, "notebook": notebook}
    if done.get("notebook", notebook) != notebook:
        raise SystemExit(f"{name} was made with another notebook. Move {file} away to make it again.")
    if "puzzle" not in done:
        print(f"\n{name}: making a puzzle from the news of {day}", flush=True)
        done["puzzle"], done["notes"] = creator.make_puzzle(date.fromisoformat(day), name, notebook)
        save(file, done)
    if "report_card" not in done:
        print(f"{name}: the three fans are playing", flush=True)
        edition = make_edition(get_news(date.fromisoformat(day)))
        done["play_notes"] = player.play_all(done["puzzle"], edition)
        problems = check(done["puzzle"])
        if problems:
            raise SystemExit(f"{name} does not pass the official checker: {problems}")
        done["report_card"] = report_card(done["puzzle"], done["notes"]["found_in"], edition)
        save(HERE / "puzzles" / folder / f"{name}.json", done["puzzle"])
        save(HERE / "cache" / "ideas" / f"{name}.json", done["notes"])
        save(HERE / "cache" / "plays" / f"{name}.json", done["play_notes"])
        save(file, done)
    print(f"{name}: solved " + ", ".join(f"{f} {s}" for f, s in zip(FANS.values(), scores(done))), flush=True)
    return done


def misses(rounds, why):
    return sum(x["why"] == why for r in rounds for x in r["report_card"])


def summary(a, b):
    """The totals for the creator that learns (a) and the one that never learns (b), and a plain conclusion."""
    average = lambda rounds: sum(sum(scores(r)) for r in rounds) / (len(rounds) * len(FANS))
    gap = average_miss(b) - average_miss(a)
    result = (f"The creator that learns was closer to the target, by {gap:.1f} words per fan." if gap >= 0.05 else
              f"The creator that learns was further from the target, by {-gap:.1f} words per fan." if gap <= -0.05 else
              "Both creators were equally close to the target.")
    return ["| | Learns | Never learns |", "|---|---|---|",
            f"| Average distance from the target | {average_miss(a):.1f} words | {average_miss(b):.1f} words |",
            f"| Scores on target | {on_target(a)} | {on_target(b)} |",
            f"| Average words solved | {average(a):.1f} | {average(b):.1f} |",
            f"| Misses: the fan never read the answer | {misses(a, NEVER_READ)} | {misses(b, NEVER_READ)} |",
            f"| Misses: the clue did not lead there | {misses(a, CLUE_FAILED)} | {misses(b, CLUE_FAILED)} |", "",
            f"**{result}** This is {len(a)} puzzles for each creator, and luck alone can move one score by about 1 word, "
            "so it is evidence and not proof.", ""]


def write_comparison(learned, plain, fingerprint):
    """Both creators side by side. Only the rounds after the first are compared."""
    rows = [f"| {a['round']} | {a['day']} | {' / '.join(map(str, scores(a)))} | {' / '.join(map(str, scores(b)))} | "
            f"{headline_count(a)} | {headline_count(b)} |" for a, b in zip(learned, plain)]
    out = ["# Does the learning help?", "",
           "Written by `baseline.py`. Two creators made puzzles from the same news days, for the same three fans, with the same "
           f"code (fingerprint `{fingerprint}`). One keeps a notebook. The other never learns.", "",
           f"Scores are words solved out of 8: {' / '.join(FANS.values())}. Target: {TARGET[0]} or {TARGET[1]}.", "",
           "| Round | News day | Learns | Never learns | Headline words, learns | Headline words, never learns |", "|---|---|---|---|---|---|", *rows, "",
           "Round 1 is the same puzzle for both, because nothing has been learned yet.", "",
           f"## Rounds 2 to {len(learned)}", "", *summary(learned[1:], plain[1:])]
    save(HERE / "results" / "comparison.md", "\n".join(out))


def run():
    learning, learned = learning_run()
    plain = [learned[0]] + [make_and_play(f"baseline-{n}", day, START, learning["fingerprint"]) for n, day in enumerate(learning["days"][1:], 2)]
    write_comparison(learned, plain, learning["fingerprint"])
    print("\nFinished. Read results/comparison.md")
    return learned, plain


def run_unseen():
    """The finished creator against the one that never learns, on news days that neither has seen.
    The notebook is not updated here: this only measures what was learned in the 5 rounds."""
    learning, learned = learning_run()
    fingerprint, notebook = learning["fingerprint"], learned[-1]["notebook_after"]
    if set(UNSEEN_DAYS) & set(learning["days"]):
        raise SystemExit("These days were used for learning, so they are not unseen.")
    ai.MODELS = ai.MODELS[:1]                     # both creators get the main model; if it is busy we wait for it
    results = {"learned": [], "never-learned": []}
    for i, day in enumerate(UNSEEN_DAYS):
        both = [("learned", notebook), ("never-learned", START)]
        # They take turns to go first, so a slow or busy hour at the AI service cannot favour one of them.
        for label, book in both if i % 2 == 0 else both[::-1]:
            done = make_and_play(f"unseen-{label}-{day}", day, book, fingerprint)
            if done["notes"]["model"] != ai.MODELS[0]:
                raise SystemExit(f"{done['name']} was written by {done['notes']['model']}, so the test would not be fair.")
            results[label].append(done)
        a, b = results["learned"], results["never-learned"]
        rows = [f"| {x['day']} | {' / '.join(map(str, scores(x)))} | {' / '.join(map(str, scores(y)))} | "
                f"{headline_count(x)} | {headline_count(y)} |" for x, y in zip(a, b)]
        save(HERE / "results" / "unseen_test.md", "\n".join([
            "# Is the finished creator better on new days?", "",
            "Written by `baseline.py --unseen`. The finished creator uses the notebook from the end of the 5 learning rounds. "
            f"The other starts with an empty one. Same code (fingerprint `{fingerprint}`), same news and same three fans. "
            "None of these days was used for learning, and the days and the measure below were fixed before the test was run.", "", UNSEEN_NOTE, "",
            f"Scores are words solved out of 8: {' / '.join(FANS.values())}. Target: {TARGET[0]} or {TARGET[1]}.", "",
            "| News day | Finished creator | Never learns | Headline words, finished | Headline words, never learns |", "|---|---|---|---|---|", *rows, "",
            f"## After {len(a)} of {len(UNSEEN_DAYS)} days", "", *summary(a, b)]))
    print("\nFinished. Read results/unseen_test.md")
    return results


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] not in ([], ["--unseen"]):
        sys.exit("Run it like this: python tests/baseline.py   or   python tests/baseline.py --unseen")
    run_unseen() if "--unseen" in sys.argv else run()
