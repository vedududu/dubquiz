"""Draws the chart in the one-page summary from the saved puzzles. No AI requests.

Run it:   python tests/draw_results.py
Result:   results/three_ways.svg
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent.parent               # the project folder
DAYS = [f"2026-12-{n:02}" for n in range(3, 20) if n != 10]      # the 16 new days of the 20-day test
WAYS = [("Never learns", "unseen-never-learned", "#8d8580"), ("Notebook", "unseen-learned", "#2b7cff"), ("Trained model", "trained", "#d6322c")]
WIDTH, HEIGHT, LEFT, GAP, BAR = 720, 112, 108, 46, 15


def results(name):
    """(scores on target, average distance from 5 or 6) over the 16 days."""
    scores = [p["words_solved"] for day in DAYS for p in json.loads((HERE / "puzzles" / "tests" / f"{name}-{day}.json").read_text(encoding="utf-8"))["plays"]]
    assert len(scores) == 3 * len(DAYS)
    return sum(5 <= s <= 6 for s in scores), sum(max(5 - s, 0) + max(s - 6, 0) for s in scores) / len(scores)


def panel(x, width, title, note, values, longest, show):
    """One group of bars, starting at x. longest is the value of a full-width bar."""
    out = [f'<text x="{x}" y="14" class="title">{title}</text><text x="{x + width}" y="14" class="note" text-anchor="end">{note}</text>']
    for row, (value, (_, _, colour)) in enumerate(zip(values, WAYS)):
        y, length = 28 + row * 28, (width - 74) * value / longest
        out.append(f'<path d="M{x} {y}h{length - 4:.1f}q4 0 4 4v{BAR - 8}q0 4 -4 4H{x}z" fill="{colour}"/>'
                   f'<text x="{x + length + 7:.1f}" y="{y + 12}" class="value">{show(value)}</text>')
    return out + [f'<line x1="{x}" y1="22" x2="{x}" y2="{HEIGHT - 7}" class="axis"/>']


def main():
    found = [results(name) for _, name, _ in WAYS]
    width = (WIDTH - LEFT - GAP) / 2
    body = [f'<text x="0" y="{28 + row * 28 + 12}" class="name">{label}</text>' for row, (label, _, _) in enumerate(WAYS)]
    body += panel(LEFT, width, "Scores on target", "more is better", [hits for hits, _ in found], 48, lambda v: f"{v} of 48")
    body += panel(LEFT + width + GAP, width, "Distance from the target", "less is better", [miss for _, miss in found], 1, lambda v: f"{v:.2f} words")
    (HERE / "results" / "three_ways.svg").write_text("\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="'
        + "; ".join(f"{label}: {hits} of 48 scores on target, {miss:.2f} words from the target" for (label, _, _), (hits, miss) in zip(WAYS, found)) + '">',
        "<style>text{font:12.5px 'Segoe UI',Arial,sans-serif;fill:#1c1c1c}.name,.title,.value{font-weight:600}.note{font-size:11.5px;fill:#5d5551}.axis{stroke:#1c1c1c}</style>",
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="#fff"/>', *body, "</svg>", ""]), encoding="utf-8")
    print([(label, hits, round(miss, 2)) for (label, _, _), (hits, miss) in zip(WAYS, found)])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
