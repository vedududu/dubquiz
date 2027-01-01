"""Checks that the players are steady: they play the same puzzles again, and we compare the scores.

Run it:   python tests/replay_test.py puzzles/draft-2026-12-28.json puzzles/draft-2026-12-29.json

If scores jump around when nothing has changed, the creator would be learning from luck.
  Replay 1: everything is exactly the same.
  Replay 2: the same news in a different order, as if the newspaper had been laid out differently.
The puzzle files are not changed.
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent.parent               # the project folder
sys.path.insert(0, str(HERE))                     # so that this script finds the modules there

import player
from edition import make_edition
from news_fetcher import get_news


def other_order(edition):
    return edition[::-1]


def games_of(persona, puzzles):
    """One player plays every puzzle three times. Returns a list of (first, replay 1, replay 2)."""
    results = []
    for puzzle, edition in puzzles:
        results.append([player.play(persona, puzzle, edition, 0)[0], player.play(persona, puzzle, edition, 1)[0],
                        player.play(persona, puzzle, other_order(edition), 2)[0]])
    return results


def solved_words(play, puzzle):
    answers = {w["id"]: w["answer"] for w in puzzle["words"]}
    return {a["word"] for a in play["attempts"] if a["guess"] == answers[a["word"]]}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    puzzles = []
    for name in sys.argv[1:]:
        puzzle = json.loads(Path(name).read_text(encoding="utf-8"))
        stories = get_news(date.fromisoformat(puzzle["news_date"]))
        puzzles.append((puzzle, make_edition(stories, must_have={w["source"]["url"] for w in puzzle["words"]})))
    with ThreadPoolExecutor(max_workers=3) as pool:
        table = dict(zip(player.PERSONAS, pool.map(lambda p: games_of(p, puzzles), player.PERSONAS)))
    print("\nWords solved: first play, replay 1 (same), replay 2 (news in another order)")
    changes = {1: [], 2: []}
    for persona, games in table.items():
        for (puzzle, _), plays in zip(puzzles, games):
            scores = [p["words_solved"] for p in plays]
            print(f"  {puzzle['news_date']}  {persona:<20} {scores[0]}   {scores[1]}   {scores[2]}")
            for n in (1, 2):
                flipped = solved_words(plays[0], puzzle) ^ solved_words(plays[n], puzzle)
                changes[n].append((abs(scores[n] - scores[0]), sorted(flipped)))
    for n, label in ((1, "Replay 1, same"), (2, "Replay 2, other order")):
        gaps = [gap for gap, _ in changes[n]]
        print(f"{label}: average change {sum(gaps) / len(gaps):.1f} words, biggest {max(gaps)}, "
              f"single answers that changed {sum(len(f) for _, f in changes[n])} of {8 * len(gaps)}")
