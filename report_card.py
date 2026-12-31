"""The report card: what each fan solved, what they missed, and why. Plain code, no AI.

Run it:   python report_card.py puzzles/draft-2026-12-29.json   (one or more puzzles)

There are two kinds of miss, and each needs a different fix:
- "never read it": the answer was nowhere in what this fan read. No clue could have helped,
  so the creator should take the word from a headline instead.
- "clue did not lead there": the fan did read the answer but did not give it. The clue is to blame.
"""
import json
import sys
from datetime import date
from pathlib import Path

from edition import make_edition
from news_fetcher import get_news
from player import PERSONAS, answers_in, reading_pack

HERE = Path(__file__).parent
TARGET = (5, 6)                        # how many of the 8 words each fan should solve
NEVER_READ, CLUE_FAILED = "never read it", "clue did not lead there"
GROUPS = [("own topic", "headline"), ("own topic", "deep"), ("other topic", "headline"), ("other topic", "deep")]


def words_off_target(solved):
    """0 if the score is 5 or 6. Otherwise how far away it is: minus is too hard, plus is too easy."""
    low, high = TARGET
    return min(solved - low, 0) + max(solved - high, 0)


def report_card(puzzle, found_in, edition):
    """One line for each fan and word: 3 fans x 8 words = 24 lines.

    found_in says where each answer came from: {"1A": "headline", "2D": "deep", ...}
    """
    lines = []
    headlines = [s["title"] for s in edition]
    for play in puzzle["plays"]:
        fan = play["persona"]
        read = answers_in("\n".join(reading_pack(fan, edition, puzzle["news_date"])))
        guesses = {a["word"]: a["guess"] for a in play["attempts"]}
        for w in puzzle["words"]:
            own = w["topic"] == PERSONAS[fan]["topic"]
            seen = [h for h in headlines if w["answer"] in answers_in(h)]
            solved = guesses.get(w["id"]) == w["answer"]
            lines.append({
                "fan": fan, "word": w["id"], "answer": w["answer"], "clue": w["clue"], "topic": w["topic"],
                "whose": "own topic" if own else "other topic",
                "place": found_in[w["id"]], "solved": solved,
                # None means the fan gave up before trying this clue.
                "guess": guesses.get(w["id"]),
                "saw": f"the full article: {w['source']['title']}" if own else "only headlines: " + " / ".join(seen),
                "why": "" if solved else CLUE_FAILED if w["answer"] in read else NEVER_READ})
    return lines


def find_patterns(lines):
    """Count solved words by where the answer was, and sort the misses into the two kinds."""
    groups = {}
    for whose, place in GROUPS:
        group = [x for x in lines if (x["whose"], x["place"]) == (whose, place)]
        groups[f"{whose}, {place}"] = {"solved": sum(x["solved"] for x in group), "out_of": len(group)}
    return {"groups": groups,
            "never_read": [x for x in lines if x["why"] == NEVER_READ],
            "clue_failed": [x for x in lines if x["why"] == CLUE_FAILED]}


def show(lines, patterns):
    print("\nSolved, by where the answer was:")
    for name, g in patterns["groups"].items():
        print(f"  {name:<22} {g['solved']} of {g['out_of']}")
    print(f"\nMisses: {sum(not x['solved'] for x in lines)}")
    print(f"  {len(patterns['never_read'])} {NEVER_READ}")
    print(f"  {len(patterns['clue_failed'])} {CLUE_FAILED}:")
    for x in patterns["clue_failed"]:
        said = "gave up first" if x["guess"] is None else f"said {x['guess']}" if x["guess"] else "left blank"
        print(f"    {x['fan']:<20} {x['answer']:<10} {said:<18} {x['clue']}")


def load(file):
    """Read a saved puzzle with its notes and the day's news, and make its report card."""
    puzzle = json.loads(file.read_text(encoding="utf-8"))
    notes = json.loads((HERE / "cache" / "ideas" / file.name).read_text(encoding="utf-8"))
    edition = make_edition(get_news(date.fromisoformat(puzzle["news_date"])),
                           must_have={w["source"]["url"] for w in puzzle["words"]})
    return puzzle, report_card(puzzle, notes["found_in"], edition)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        sys.exit("Give one or more puzzle files, like this: python report_card.py puzzles/draft-2026-12-29.json")
    results = [load(Path(name)) for name in sys.argv[1:]]
    for puzzle, _ in results:
        print(f"\n{puzzle['news_date']}")
        for p in puzzle["plays"]:
            off = words_off_target(p["words_solved"])
            print(f"  {p['persona']:<20} solved {p['words_solved']} of 8   "
                  f"{'on target' if not off else f'{abs(off)} too few' if off < 0 else f'{off} too many'}")
    everything = [line for _, lines in results for line in lines]
    show(everything, find_patterns(everything))
