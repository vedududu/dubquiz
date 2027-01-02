"""A small web page where you can solve a puzzle yourself, then see what each of the three fans guessed.
A second screen, "Brand quizzes", is a demo of sponsored quizzes, made by brand_quiz.py.

Run it:   streamlit run play_screen.py

It only reads saved files. It never calls an AI, so opening it costs nothing.
The crossword you type into is solve.html, and the drawings of the fans are in the art folder.
"""
import base64
import json
from datetime import date
from html import escape
from pathlib import Path

import streamlit as st

HERE = Path(__file__).parent
FANS = {"sports_fan": "Sports fan", "entertainment_fan": "Entertainment fan",
        "current_affairs_fan": "Current affairs fan"}
GIVES_UP_AFTER = {"sports_fan": 3, "entertainment_fan": 4, "current_affairs_fan": 6}       # misses in a row
INTRO = {"sports_fan": "Three misses in a row and I'm out!", "entertainment_fan": "I give it four misses, then I'm gone.",
         "current_affairs_fan": "I can take six misses."}
TARGET = (5, 6)
MORE = "More puzzles"
NEWS, BRAND = "News crosswords", "Brand quizzes (demo)"
COUPON_AT = 5                         # words to solve for the sample coupon, the same as the lower end of the target

STYLE = """<style>
.stApp{background:radial-gradient(#f2b50b 1.7px,transparent 2px) 0 0/13px 13px #ffd23f}
.stApp [data-testid=stHeader]{background:none}
.stMainBlockContainer{max-width:1240px;padding-top:1.4rem}
.stApp h3{font-family:"Arial Black","Segoe UI Black",Impact,sans-serif}
.stApp [data-baseweb=tab] p,.stApp [role=tab] p{font-size:18px;font-weight:700}
.panel{background:#fff;border:4px solid #141010;box-shadow:7px 7px 0 #141010;padding:16px;margin:0 8px 10px 0;color:#141010}
.fan{display:block;width:100%}
.stApp [data-testid=stButtonGroup] button{background:#fff;border:3px solid #141010;box-shadow:3px 3px 0 #141010;color:#141010;font-size:15px;font-weight:700;padding:7px 15px;margin:0 6px 6px 0}
.stApp [data-testid=stButtonGroup] button:hover{background:#cfe6ff}.stApp [data-testid=stButtonGroup] button[aria-checked=true],.stApp [data-testid=stButtonGroup] button[aria-checked=true]:hover{background:#d6322c;color:#fff}
.stApp [role=tab][aria-selected=true] p{color:#a11d18}.stApp [data-testid=stCaptionContainer] p{color:#141010;opacity:1}.stApp [data-testid=stCaptionContainer]{opacity:1}
.bubble{position:relative;background:#fff;border:3px solid #141010;border-radius:16px;padding:8px 12px;font-weight:700;font-size:14px;line-height:1.3;color:#141010}
.bubble::after{content:"";position:absolute;left:50%;bottom:-11px;width:15px;height:15px;background:#fff;border:solid #141010;border-width:0 3px 3px 0;transform:rotate(45deg)}
.banner{display:grid;grid-template-columns:minmax(0,7fr) minmax(0,6fr);gap:24px;align-items:end;background:#2b7cff;border:4px solid #141010;box-shadow:7px 7px 0 #141010;padding:14px 24px 0;margin:0 8px 6px 0;overflow:hidden}
.banner h1{margin:0;padding:0;font:clamp(34px,4.3vw,54px)/1 "Arial Black","Segoe UI Black",Impact,sans-serif;color:#fff;-webkit-text-stroke:8px #141010;paint-order:stroke fill;text-shadow:5px 5px 0 #141010;rotate:-2deg}
.banner .about{font-size:18px;line-height:1.4;color:#fff;font-weight:700;margin:14px 0 26px}
.fans{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;align-items:end}
.fans .bubble{margin-bottom:12px;text-align:center}.banner .fan{max-width:118px;margin:0 auto -4px}
.cards .panel{display:grid;grid-template-columns:120px minmax(0,1fr);gap:14px;align-items:end;padding-bottom:0}.cards .fan{margin-bottom:-2px}
.cards b{display:block;font:44px/1 "Arial Black","Segoe UI Black",Impact,sans-serif}.cards p{margin:0 0 14px;line-height:1.35}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:14px}
.grid{display:grid;grid-template:repeat(9,minmax(0,1fr))/repeat(9,minmax(0,1fr));gap:3px;background:#141010;border:4px solid #141010;box-shadow:7px 7px 0 #141010;max-width:430px;aspect-ratio:1;margin:0 8px 12px 0}
.grid div{position:relative;display:grid;place-items:center;font:20px/1 "Arial Black","Segoe UI Black",Impact,sans-serif;color:#141010}
.grid .on{background:#fff}.grid .got{background:#8fe3ae}
.grid small{position:absolute;top:2px;left:3px;font:700 10px/1 "Trebuchet MS",Arial,sans-serif}
.wide{overflow-x:auto}.wide table{border-collapse:collapse;width:100%;font-size:15px}
.wide th,.wide td{text-align:left;vertical-align:top;padding:9px 10px;border:2px solid #141010}.wide th{background:#cfe6ff}
.wide small{display:block;color:#4b4340;font-size:13px}
.yes{background:#c9f2d6}.no{background:#ffd5ce}
.banner.brand{background:#12806a;align-items:center;grid-template-columns:minmax(0,1fr) auto}.stamp{font:clamp(26px,3vw,40px)/1 "Arial Black","Segoe UI Black",Impact,sans-serif;color:#141010;background:#ffd23f;border:4px solid #141010;padding:10px 18px;rotate:6deg;margin:0 12px 14px 0}
@media(max-width:800px){.banner{grid-template-columns:minmax(0,1fr);gap:0;padding:18px 12px 0}.banner .about{font-size:16px;margin:14px 0 18px}.fans{gap:8px}.fans .bubble{font-size:13px;padding:6px 8px}}
</style>"""


def read(file):
    return json.loads(file.read_text(encoding="utf-8"))


def drawing(who):
    return (HERE / "art" / f"{who}.svg").read_text(encoding="utf-8")


def picture(fan, sad=False):
    """A fan as an image, smiling or sad. Streamlit removes drawings that are written directly into a page."""
    svg = drawing(fan).replace('class="smile"' if sad else 'class="frown"', 'display="none"')
    return f"<img class='fan' alt='{FANS[fan]}' src='data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}'>"


def brand_banner():
    return ("<div class='banner brand'><div><h1>Brand quizzes</h1><p class='about'>Solve 8 clues about a brand. "
            f"Get {COUPON_AT} right to unlock a sample coupon.</p></div><div class='stamp'>Demo</div></div>")


def banner():
    fans = "".join(f"<div><div class='bubble'>{escape(INTRO[fan])}</div>{picture(fan)}</div>" for fan in FANS)
    return ("<div class='banner'><div><h1>News crossword</h1><p class='about'>Solve 8 clues from one day's news. "
            f"Then see if you beat three AI fans.</p></div><div class='fans'>{fans}</div></div>")


def label(name, puzzle):
    """final-1 becomes "Final 1, news of 10 Dec"."""
    day = date.fromisoformat(puzzle["news_date"])
    number = name.split("-")[-1]
    kind = (f"Final {number}" if name.startswith("final-") else f"Learning round {number}" if name.startswith("round-") else
            f"Never learns, round {number}" if name.startswith("baseline-") else "Test, finished creator" if name.startswith("unseen-learned") else
            "Test, never learns" if name.startswith("unseen-never") else "Test, trained model" if name.startswith("trained-") else
            f"Trained model, loop round {int(name.split('-')[1])}" if name.startswith("loop-") else "Draft" if name.startswith("draft-") else name)
    return f"{kind}, news of {day.day} {day:%b}"


def squares_of(word):
    """The grid squares one word covers, as (row, col) counted from 0."""
    down = word["direction"] == "down"
    return [(word["row"] - 1 + (i if down else 0), word["col"] - 1 + (0 if down else i))
            for i in range(len(word["answer"]))]


def solved_by(puzzle, play):
    """The clue numbers this fan got right."""
    answers = {w["id"]: w["answer"] for w in puzzle["words"]}
    return [a["word"] for a in play["attempts"] if a["guess"] == answers[a["word"]]]


# ---------- Tab 1: solve it yourself ----------

def solve_page(puzzle, plays):
    """The crossword to type into: solve.html with this puzzle put inside it."""
    data = {"grid": puzzle["grid"],
            "words": [{**{k: w[k] for k in ("id", "direction", "row", "col", "answer", "clue")},
                       "title": w["source"]["title"], "url": w["source"]["url"]} for w in puzzle["words"]],
            "fans": [{"key": fan, "name": name, "solved": solved_by(puzzle, plays[fan]), "gave_up": plays[fan]["gave_up"],
                      "gives_up_after": GIVES_UP_AFTER[fan]} for fan, name in FANS.items() if fan in plays and plays[fan]["attempts"]],
            "art": {who: drawing(who) for who in ("you", *FANS)}}
    if "brand" in puzzle:
        data["brand"] = {"name": puzzle["brand"], "needed": COUPON_AT, "code": f"DEMO-{puzzle['brand'].upper().replace(' ', '')}"}
    # "<" is written as a code, so no text from the news can ever be read as part of the page.
    safe = json.dumps(data).replace("<", "\\u003c")
    return (HERE / "solve.html").read_text(encoding="utf-8").replace("PUZZLE_DATA;", safe + ";", 1)


# ---------- Tab 2: how the fans played ----------

def fan_card(fan, play):
    solved = play["words_solved"]
    verdict = ("The puzzle was too hard for me." if solved < TARGET[0] else "Too easy for me!" if solved > TARGET[1] else "Just right for me.")
    if play["gave_up"]:
        verdict += f" I gave up after {GIVES_UP_AFTER[fan]} misses in a row."
    return (f"<div class='panel'>{picture(fan, sad=play['gave_up'] or solved < TARGET[0])}"
            f"<div><b>{solved} of 8</b><p><strong>{FANS[fan]}</strong><br>{verdict}</p></div></div>")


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
    return f"<div class='panel wide'><table><tr><th></th><th>Clue</th><th>Answer</th>{head}</tr>{rows}</table></div>"


def fans_page(name, puzzle, plays):
    st.html(f"<div class='cards'>{''.join(fan_card(fan, plays[fan]) for fan in FANS)}</div>")
    st.write("We want every fan to solve 5 or 6 of the 8 words.")
    left, right = st.columns([2, 3], gap="large")
    with right:
        view = st.radio("Fill the grid with", ["All answers", *FANS.values()])
        st.caption("Pick a fan to see only the words they solved.")
    fan = next((f for f, title in FANS.items() if title == view), None)
    left.html(draw_grid(puzzle, solved_by(puzzle, plays[fan]) if fan else None))

    # What the AI really said is in our private notes, because the puzzle file's format is fixed.
    notes_file = HERE / "cache" / "plays" / f"{name}.json"
    notes = read(notes_file) if notes_file.exists() else []
    said = {(n["persona"], g["word"]): g for n in notes for g in n["guesses"]}
    st.subheader("Every guess")
    st.html(results_table(puzzle, plays, said))


# ---------- The page ----------

def choose_puzzle(puzzles):
    """Buttons for the final puzzles, and a list for all the others."""
    finals = [n for n in puzzles if n.startswith("final-")]
    others = [n for n in puzzles if n not in finals]
    title = lambda n: n if n == MORE else label(n, puzzles[n])
    if not finals:
        return st.selectbox(MORE, others, format_func=title)
    picked = st.pills("Choose a puzzle", finals + [MORE] * bool(others), default=finals[0], format_func=title) or finals[0]
    return st.selectbox("Puzzles from the learning rounds and the tests", others, format_func=title) if picked == MORE else picked


def brands_screen(quizzes):
    """The demo of sponsored quizzes. Nobody but you plays these, and they have nothing to do with the learning."""
    st.html(brand_banner())
    name = st.pills("Choose a brand", list(quizzes), default=list(quizzes)[0], format_func=lambda n: quizzes[n]["brand"]) or list(quizzes)[0]
    quiz = quizzes[name]
    st.caption(f"A demo of how a quiz could earn money: a brand pays for the quiz, and good players get its coupon. {quiz['brand']} is not "
               f"involved, and the coupon is not real. The facts come from Wikipedia, read on {date.fromisoformat(quiz['news_date']):%d %B %Y}.")
    st.iframe(solve_page(quiz, {}), height=760)


def main():
    st.set_page_config(page_title="News crossword", layout="wide")
    st.html(STYLE)
    quizzes = {f.stem: read(f) for f in sorted((HERE / "brands").glob("*.json"))}
    if quizzes and st.pills("Screen", [NEWS, BRAND], default=NEWS, label_visibility="collapsed") == BRAND:
        return brands_screen(quizzes)
    st.html(banner())
    # The final puzzles first, then the learning rounds, then the ones made for tests.
    files = sorted((HERE / "puzzles").rglob("*.json"), key=lambda f: ({"final": 0, "puzzles": 1}.get(f.parent.name, 2), f.stem))
    if not files:
        st.info("No puzzles yet. Make one with: python creator.py 2026-12-30")
        return
    puzzles = {f.stem: read(f) for f in files}
    name = choose_puzzle(puzzles)
    puzzle = puzzles[name]
    plays = {p["persona"]: p for p in puzzle["plays"]}
    solve, fans = st.tabs(["Solve it yourself", "How the three fans played"])
    with solve:
        st.iframe(solve_page(puzzle, plays), height=760)    # solve.html then sets the exact height itself
    with fans:
        if any(p["attempts"] for p in puzzle["plays"]):
            fans_page(name, puzzle, plays)
        else:
            st.info(f"The fans have not played this one yet. Run: python player.py puzzles/{name}.json")


main()
