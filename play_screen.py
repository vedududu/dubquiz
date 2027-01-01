"""A small web page that shows a puzzle and what each of the three fans guessed.

Run it:   streamlit run play_screen.py

It only reads saved files. It never calls an AI, so opening it costs nothing.
"""
import json
from html import escape
from pathlib import Path

import streamlit as st

HERE = Path(__file__).parent
FANS = {"sports_fan": "Sports fan", "entertainment_fan": "Entertainment fan",
        "current_affairs_fan": "Current affairs fan"}
TARGET = (5, 6)

STYLE = """<style>
.grid{display:grid;grid-template:repeat(9,minmax(0,1fr))/repeat(9,minmax(0,1fr));gap:2px;background:#141010;border:3px solid #141010;max-width:400px;aspect-ratio:1}
.grid div{position:relative;display:grid;place-items:center;font-weight:700;font-size:18px;color:#141010}
.grid .on{background:#fff}.grid .got{background:#a8e6bf}
.grid small{position:absolute;top:0;left:3px;font-size:10px;font-weight:600;line-height:1.3}
.wide{overflow-x:auto}.wide table{border-collapse:collapse;width:100%;font-size:15px}
.wide th,.wide td{text-align:left;vertical-align:top;padding:9px 10px;border-bottom:1px solid rgba(128,128,128,.35)}
.wide small{display:block;opacity:.75;font-size:13px}
.yes{background:rgba(46,180,100,.22)}.no{background:rgba(235,80,60,.20)}
</style>"""


def read(file):
    return json.loads(file.read_text(encoding="utf-8"))


def squares_of(word):
    """The grid squares one word covers, as (row, col) counted from 0."""
    down = word["direction"] == "down"
    return [(word["row"] - 1 + (i if down else 0), word["col"] - 1 + (0 if down else i))
            for i in range(len(word["answer"]))]


def draw_grid(puzzle, solved=None):
    """The grid with every answer, or only the words in `solved` filled in."""
    numbers = {squares_of(w)[0]: w["id"][:-1] for w in puzzle["words"]}
    filled = {sq for w in puzzle["words"] if solved and w["id"] in solved for sq in squares_of(w)}
    html = ""
    for r, row in enumerate(puzzle["grid"]):
        for c, letter in enumerate(row):
            if letter == "#":
                html += "<div></div>"
                continue
            show = solved is None or (r, c) in filled
            number = f"<small>{numbers[(r, c)]}</small>" if (r, c) in numbers else ""
            html += f"<div class='{'got' if (r, c) in filled else 'on'}'>{number}{escape(letter) if show else ''}</div>"
    return f"<div class='grid'>{html}</div>"


def cell(word, play, note_on_guess):
    """One fan's result for one clue: right, wrong, no answer, or never reached."""
    order = [a["word"] for a in play["attempts"]]
    if word["id"] not in order:
        return "<td>&ndash;<small>gave up before this one</small></td>"
    turn = order.index(word["id"])
    guess = play["attempts"][turn]["guess"]
    ai_said = note_on_guess.get("ai_said")
    note = f"guess {turn + 1}"
    if note_on_guess.get("first_said"):
        note += f": first wrote {escape(note_on_guess['first_said'])}, which did not fit"
    if note_on_guess.get("typed"):
        note += f": spelling fixed from {escape(note_on_guess['typed'])}"
    if guess == word["answer"]:
        return f"<td class='yes'>✓ {escape(guess)}<small>{note}</small></td>"
    if guess and len(guess) != len(word["answer"]):
        note += f": {len(guess)} letters, needs {len(word['answer'])}"
    elif not guess and ai_said:
        note += f": AI said {escape(ai_said)}, but this fan never read that"
    return f"<td class='no'>✗ {escape(guess) or 'no answer'}<small>{note}</small></td>"


def results_table(puzzle, plays, said):
    head = "".join(f"<th>{name}</th>" for name in FANS.values())
    rows = ""
    for w in puzzle["words"]:
        cells = "".join(cell(w, plays[fan], said.get((fan, w["id"]), {})) for fan in FANS)
        rows += (f"<tr><td><b>{w['id']}</b></td><td>{escape(w['clue'])}<small>{w['topic'].replace('_', ' ')}</small></td>"
                 f"<td><b>{escape(w['answer'])}</b></td>{cells}</tr>")
    return f"<div class='wide'><table><tr><th></th><th>Clue</th><th>Answer</th>{head}</tr>{rows}</table></div>"


def verdict(play):
    solved = play["words_solved"]
    text = "too hard" if solved < TARGET[0] else "too easy" if solved > TARGET[1] else "on target"
    return text + (", gave up" if play["gave_up"] else "")


def main():
    st.set_page_config(page_title="News crossword", layout="wide")
    st.html(STYLE)
    st.title("How the three fans played")
    # The final puzzles first, then the learning rounds, then the ones made for tests.
    files = sorted((HERE / "puzzles").rglob("*.json"), key=lambda f: ({"final": 0, "puzzles": 1}.get(f.parent.name, 2), f.stem))
    if not files:
        st.info("No puzzles yet. Make one with: python creator.py 2026-12-30")
        return
    puzzles = {f.stem: read(f) for f in files}
    names = list(puzzles)
    played = [n for n in names if any(p["attempts"] for p in puzzles[n]["plays"])]
    name = st.selectbox("Puzzle", names, index=names.index(played[0]) if played else 0,
                        format_func=lambda n: n if n in played else f"{n} (not played yet)")
    puzzle = puzzles[name]
    plays = {p["persona"]: p for p in puzzle["plays"]}

    left, right = st.columns([2, 3], gap="large")
    if name not in played:
        left.html(draw_grid(puzzle))
        right.info(f"The fans have not played this one yet. Run: python player.py puzzles/{name}.json")
        right.html("".join(f"<p><b>{w['id']}</b> {escape(w['clue'])}</p>" for w in puzzle["words"]))
        return

    with right:
        st.write("**Words solved out of 8** (target: 5 or 6)")
        for column, (fan, label) in zip(st.columns(3), FANS.items()):
            column.metric(label, plays[fan]["words_solved"])
            column.caption(verdict(plays[fan]))
        view = st.radio("Fill the grid with", ["All answers", *FANS.values()])
    solved = None
    if view != "All answers":
        fan = next(f for f, label in FANS.items() if label == view)
        answers = {w["id"]: w["answer"] for w in puzzle["words"]}
        solved = {a["word"] for a in plays[fan]["attempts"] if a["guess"] == answers[a["word"]]}
    left.html(draw_grid(puzzle, solved))

    # What the AI really said is in our private notes, because the puzzle file's format is fixed.
    notes_file = HERE / "cache" / "plays" / f"{name}.json"
    notes = read(notes_file) if notes_file.exists() else []
    said = {(n["persona"], g["word"]): g for n in notes for g in n["guesses"]}
    st.subheader("Every guess")
    st.html(results_table(puzzle, plays, said))


main()
