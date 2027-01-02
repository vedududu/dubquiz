"""Draws the graph in the one-page summary from the saved puzzles. No AI requests.

Run it:   python tests/draw_results.py
Result:   results/three_ways.svg
"""
import json
import sys
from itertools import accumulate
from pathlib import Path

HERE = Path(__file__).parent.parent               # the project folder
DAYS = [f"2026-12-{n:02}" for n in range(19, 2, -1) if n != 10]      # the 16 new days, in the order they were tested
WAYS = [("Never learns", "unseen-never-learned", "#8d8580"), ("Notebook", "unseen-learned", "#2b7cff"), ("Trained model", "trained", "#d6322c")]
WIDTH, HEIGHT, LEFT, RIGHT, TOP, BOTTOM, MOST = 720, 170, 24, 540, 47, 150, 36


def results(name):
    """(running total of scores on target, average distance from 5 or 6) over the 16 days."""
    days = [[p["words_solved"] for p in json.loads((HERE / "puzzles" / "tests" / f"{name}-{day}.json").read_text(encoding="utf-8"))["plays"]] for day in DAYS]
    assert all(len(scores) == 3 for scores in days)
    total = [0, *accumulate(sum(5 <= s <= 6 for s in scores) for scores in days)]
    return total, sum(max(5 - s, 0) + max(s - 6, 0) for scores in days for s in scores) / (3 * len(DAYS))


def across(day):
    return LEFT + (RIGHT - LEFT) * day / len(DAYS)


def up(score):
    return BOTTOM - (BOTTOM - TOP) * score / MOST


def main():
    found = [results(name) for _, name, _ in WAYS]
    never, notebook, trained = [total for total, _ in found]
    assert all(t > max(a, b) for t, a, b in list(zip(trained, never, notebook))[4:]) and never[-1] == notebook[-1]    # the title and the end labels say this

    body = ['<text x="0" y="14" class="title">After day 3, the trained model pulled ahead</text>',
            '<text x="0" y="32" class="note">Running total of scores on target, out of 48. Each day adds up to 3. Nothing is retrained between these days.</text>']
    for (label, _, colour), x in zip(WAYS, (428, 528, 612)):
        body.append(f'<line x1="{x}" y1="10" x2="{x + 14}" y2="10" stroke="{colour}" stroke-width="3" stroke-linecap="round"/><text x="{x + 20}" y="14">{label}</text>')
    for score in range(0, MOST + 1, 12):
        body.append(f'<line x1="{LEFT}" y1="{up(score):.1f}" x2="{RIGHT}" y2="{up(score):.1f}" stroke="{"#e4e0dd" if score else "#77706b"}"/>'
                    f'<text x="{LEFT - 6}" y="{up(score) + 4:.1f}" class="note" text-anchor="end">{score}</text>')
    body += [f'<text x="{across(day):.1f}" y="{HEIGHT - 5}" class="note" text-anchor="middle">Day {day}</text>' for day in range(1, 17, 3)]
    for (_, _, colour), (total, _) in zip(WAYS, found):
        points = " ".join(f"{across(day):.1f},{up(score):.1f}" for day, score in enumerate(total))
        body.append(f'<polyline points="{points}" fill="none" stroke="{colour}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
    for score, label, colour in ((trained[-1], "Trained model", WAYS[2][2]), (notebook[-1], "Notebook, never learns", WAYS[1][2])):
        body.append(f'<circle cx="{RIGHT}" cy="{up(score):.1f}" r="4.5" fill="{colour}" stroke="#fff" stroke-width="2"/>'
                    f'<text x="{RIGHT + 11}" y="{up(score) + 4:.1f}" class="end">{score} {label}</text>')

    words = "; ".join(f"{label}: {total[-1]} of 48 scores on target" for (label, _, _), (total, _) in zip(WAYS, found))
    (HERE / "results" / "three_ways.svg").write_text("\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="Running total over 16 days. {words}">',
        "<style>text{font:12px 'Segoe UI',Arial,sans-serif;fill:#1c1c1c}.title{font-size:15px;font-weight:700}.note{font-size:11.5px;fill:#5d5551}.end{font-weight:600}</style>",
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="#fff"/>', *body, "</svg>", ""]), encoding="utf-8")
    for (label, _, _), (total, miss) in zip(WAYS, found):
        print(f"{label:14}{miss:.2f}  {total}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
