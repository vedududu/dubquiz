"""Is the learning real? This makes puzzles for the same news days with a creator that never learns.

Run it after learn.py:   python baseline.py
Result:                  comparison.md (both creators side by side) and puzzles/baseline-2.json to baseline-5.json

Everything is the same for both creators: the code, the news, the fans and the AI models. The only
difference is the notebook. This creator starts every round with the empty one. Before learning starts
the two are the same creator, so round 1 is shared and the comparison covers the rounds after it.

If it stops halfway, run it again and it continues from the last finished step.
"""
import sys
from datetime import date
from pathlib import Path

import creator
import player
from check_puzzle import check
from edition import make_edition
from learn import FANS, average_miss, code_fingerprint, headline_count, on_target, read, save, scores
from news_fetcher import get_news
from notebook import START
from report_card import CLUE_FAILED, NEVER_READ, TARGET, report_card

HERE = Path(__file__).parent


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


def play_without_learning(number, day, fingerprint):
    """One puzzle by the creator with the empty notebook, played by the same three fans."""
    name = f"baseline-{number}"
    file = HERE / "cache" / "baseline" / f"{name}-{fingerprint}.json"
    done = read(file) or {"round": number, "day": day}
    if "puzzle" not in done:
        print(f"\nROUND {number}, never learns: making a puzzle from the news of {day}", flush=True)
        done["puzzle"], done["notes"] = creator.make_puzzle(date.fromisoformat(day), name, START)
        save(file, done)
    if "report_card" not in done:
        print(f"ROUND {number}, never learns: the three fans are playing", flush=True)
        edition = make_edition(get_news(date.fromisoformat(day)))
        done["play_notes"] = player.play_all(done["puzzle"], edition)
        problems = check(done["puzzle"])
        if problems:
            raise SystemExit(f"{name} does not pass the official checker: {problems}")
        done["report_card"] = report_card(done["puzzle"], done["notes"]["found_in"], edition)
        save(HERE / "puzzles" / f"{name}.json", done["puzzle"])
        save(HERE / "cache" / "ideas" / f"{name}.json", done["notes"])
        save(HERE / "cache" / "plays" / f"{name}.json", done["play_notes"])
        save(file, done)
    print(f"ROUND {number}, never learns: solved " + ", ".join(f"{f} {s}" for f, s in zip(FANS.values(), scores(done))), flush=True)
    return done


def misses(rounds, why):
    return sum(x["why"] == why for r in rounds for x in r["report_card"])


def write_comparison(learned, plain, fingerprint):
    """Both creators side by side. Only the rounds after the first are compared."""
    rows = [f"| {a['round']} | {a['day']} | {' / '.join(map(str, scores(a)))} | {' / '.join(map(str, scores(b)))} | "
            f"{headline_count(a)} | {headline_count(b)} |" for a, b in zip(learned, plain)]
    a, b = learned[1:], plain[1:]
    average = lambda rounds: sum(sum(scores(r)) for r in rounds) / (len(rounds) * len(FANS))
    gap = average_miss(b) - average_miss(a)
    result = (f"The creator that learns was closer to the target, by {gap:.1f} words per fan." if gap >= 0.05 else
              f"The creator that learns was further from the target, by {-gap:.1f} words per fan." if gap <= -0.05 else
              "Both creators were equally close to the target.")
    out = ["# Does the learning help?", "",
           "Written by `baseline.py`. Two creators made puzzles from the same news days, for the same three fans, with the same "
           f"code (fingerprint `{fingerprint}`). One keeps a notebook. The other never learns.", "",
           f"Scores are words solved out of 8: {' / '.join(FANS.values())}. Target: {TARGET[0]} or {TARGET[1]}.", "",
           "| Round | News day | Learns | Never learns | Headline words, learns | Headline words, never learns |", "|---|---|---|---|---|---|", *rows, "",
           "Round 1 is the same puzzle for both, because nothing has been learned yet.", "",
           f"## Rounds 2 to {len(learned)}", "", "| | Learns | Never learns |", "|---|---|---|",
           f"| Scores on target | {on_target(a)} | {on_target(b)} |",
           f"| Average distance from the target | {average_miss(a):.1f} words | {average_miss(b):.1f} words |",
           f"| Average words solved | {average(a):.1f} | {average(b):.1f} |",
           f"| Misses: the fan never read the answer | {misses(a, NEVER_READ)} | {misses(b, NEVER_READ)} |",
           f"| Misses: the clue did not lead there | {misses(a, CLUE_FAILED)} | {misses(b, CLUE_FAILED)} |", "",
           f"**{result}** This is {len(a)} puzzles for each creator, and luck alone can move one score by about 1 word, "
           "so it is evidence and not proof.", ""]
    save(HERE / "comparison.md", "\n".join(out))


def run():
    learning, learned = learning_run()
    plain = [learned[0]] + [play_without_learning(n, day, learning["fingerprint"]) for n, day in enumerate(learning["days"][1:], 2)]
    write_comparison(learned, plain, learning["fingerprint"])
    print("\nFinished. Read comparison.md")
    return learned, plain


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    run()
