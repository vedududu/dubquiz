"""The player agent: three readers with different interests all play the same puzzle.

Run it:   python player.py puzzles/draft-2026-12-29.json

The players never see the answers, never change, and remember nothing between puzzles.
Each one reads full articles on their own topic and only headlines for everything else.
"""
import json
import random
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

from ai import ask_player
from check_puzzle import check
from edition import make_edition
from news_fetcher import get_news

HERE = Path(__file__).parent
PERSONAS = {
    "sports_fan": {"topic": "sports", "gives_up_after": 3,
                   "who": "a sports fan who follows cricket, football and other sports"},
    "entertainment_fan": {"topic": "entertainment", "gives_up_after": 4,
                          "who": "an entertainment fan who follows films, music and celebrities"},
    "current_affairs_fan": {"topic": "current_affairs", "gives_up_after": 6,
                            "who": "a current affairs fan who follows politics, business and tech"},
}


def answer_form(clue_ids):
    """The form the player fills in. "word" can only be a real clue number, such as 2D, because
    the AI sometimes wrote its answer there and we could not tell which clue it was for."""
    fields = {"word": {"type": "string", "enum": clue_ids}, "seen_in": {"type": "string"},
              "guess": {"type": "string"}}
    return {"type": "object", "additionalProperties": False, "required": ["answers"], "properties": {
        "answers": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                                               "required": list(fields), "properties": fields}}}}


PROMPT = """You are {who}, in India. This morning you read the newspaper below: full articles
on your favourite topic, and only the headlines of everything else. Now you are solving today's crossword.

Rules:
- Use ONLY what you read below. If you know something from elsewhere but it is not below, you do not know it.
- Start with the clue you are most sure of and finish with the one you are least sure of.
- For each clue: word = its clue number, such as {example}. seen_in = a few words copied from the newspaper that gave you the answer, or "" if
  nothing did. guess = your answer in CAPITAL letters without spaces, or "" if you have no idea.
- The answer must have exactly the number of letters shown. (4,5) means two words of 4 and 5 letters.
- Give one entry for every clue.

CLUES
{clues}

FULL ARTICLES YOU READ
{articles}

HEADLINES YOU GLANCED AT
{headlines}"""


RETRY = """You are {who}, solving a crossword. You wrote these answers, but they do not fit the boxes.
For each one, give an answer with exactly the right number of letters that still fits the clue, such as
only the surname of a full name. Use only the newspaper words shown. Write "" if nothing fits.

{misfits}"""


def clues_only(puzzle):
    """Everything a player may see of the puzzle. The answers, topics and sources stay out."""
    return [{"id": w["id"], "direction": w["direction"], "letters": len(w["answer"]), "clue": w["clue"]}
            for w in puzzle["words"]]


def reading_pack(persona, edition, day):
    """Full articles on the persona's topic, headlines for the rest, in a shuffled order."""
    mixed = edition[:]
    random.Random(str(day)).shuffle(mixed)
    mine = [s for s in mixed if s["topic"] == PERSONAS[persona]["topic"]]
    rest = [s for s in mixed if s["topic"] != PERSONAS[persona]["topic"]]
    articles = "\n\n".join(f"{s['title'].upper()}\n{s['text']}" for s in mine)
    return articles, "\n".join(f"- {s['title']}" for s in rest)


def answers_in(text):
    """Every possible answer in what this player read: one to three words in a row, joined together."""
    words = re.findall(r"[A-Z]+", text.upper())
    return {"".join(words[i:i + n]) for n in (1, 2, 3) for i in range(len(words) - n + 1)}


def one_slip_apart(a, b):
    """True if two words differ by one wrong letter, or by two neighbouring letters swapped."""
    if len(a) != len(b):
        return False
    wrong = [i for i in range(len(a)) if a[i] != b[i]]
    swapped = len(wrong) == 2 and wrong[1] == wrong[0] + 1 and a[wrong[0]] == b[wrong[1]] and a[wrong[1]] == b[wrong[0]]
    return len(wrong) == 1 or swapped


def fix_typing_slip(guess, read):
    """RMAHDAVAN becomes RMADHAVAN if this player read "R Madhavan". It uses only what the player
    read, never the answer. Short words are left alone, because one letter can make a new word."""
    if guess in read or len(guess) < 5:
        return guess
    close = [r for r in read if one_slip_apart(guess, r)]
    return close[0] if len(close) == 1 else guess


def tidy_guess(text):
    return re.sub(r"[^A-Z]", "", text.upper())


def retry_misfits(persona, entries, clues, attempt):
    """A real person sees at once that 11 letters do not fit 6 boxes. So a guess of the wrong length
    goes back once. The player is told only the number of letters, which it could already see."""
    misfits = [e for e in entries if e["guess"] and len(e["guess"]) != clues[e["word"]]["letters"]]
    if not misfits:
        return
    lines = [f"{e['word']}: {clues[e['word']]['clue']}\n  needs {clues[e['word']]['letters']} letters; you wrote "
             f"{e['guess']}, which has {len(e['guess'])}\n  newspaper: {e['seen_in']}" for e in misfits]
    reply, _ = ask_player(RETRY.format(who=PERSONAS[persona]["who"], misfits="\n".join(lines)),
                          answer_form([e["word"] for e in misfits]), attempt, persona)
    second = {r["word"]: tidy_guess(r["guess"]) for r in reply["answers"]}
    for e in misfits:
        new = second.get(e["word"], "")
        if len(new) == clues[e["word"]]["letters"]:
            e["first_said"], e["guess"] = e["guess"], new


def mark(guesses, answers, limit):
    """Go through the guesses in the player's order and stop when they give up."""
    attempts, solved, misses_in_a_row = [], 0, 0
    for word, guess in guesses:
        attempts.append({"word": word, "guess": guess})
        if guess == answers[word]:
            solved, misses_in_a_row = solved + 1, 0
        else:
            misses_in_a_row += 1
        if misses_in_a_row >= limit:
            break
    return attempts, misses_in_a_row >= limit, solved


def play(persona, puzzle, edition, attempt=0):
    """One persona plays one puzzle. Returns (play for the puzzle file, private notes)."""
    articles, headlines = reading_pack(persona, edition, puzzle["news_date"])
    clues = clues_only(puzzle)
    prompt = PROMPT.format(
        who=PERSONAS[persona]["who"], example=clues[0]["id"], articles=articles, headlines=headlines,
        clues="\n".join(f"{c['id']} ({c['direction']}, {c['letters']} letters): {c['clue']}" for c in clues))
    reply, model = ask_player(prompt, answer_form([c["id"] for c in clues]), attempt, persona)
    entries, waiting = [], [c["id"] for c in clues]
    for entry in reply["answers"]:
        if entry["word"] in waiting:                     # ignore a second answer to the same clue
            waiting.remove(entry["word"])
            entries.append({**entry, "guess": tidy_guess(entry["guess"])})
    retry_misfits(persona, entries, {c["id"]: c for c in clues}, attempt)
    guesses, notes, read = [], [], answers_in(articles + "\n" + headlines)
    for entry in entries:
        word, guess = entry["word"], fix_typing_slip(entry["guess"], read)
        # A player may only use what they read. The AI knows more than a real fan would, so if
        # the guess is nowhere in this player's newspaper, we count it as "no idea".
        allowed = guess if guess in read else ""
        guesses.append((word, allowed))
        notes.append({"word": word, "ai_said": guess, "counted_as": allowed, "seen_in": entry["seen_in"],
                      "first_said": entry.get("first_said", ""),
                      "typed": entry["guess"] if entry["guess"] != guess else ""})
    guesses += [(word, "") for word in waiting]
    # People fill in what they know first and leave "no idea" clues until last. The AI sometimes put
    # its blanks first and gave up before reaching answers it knew. The rest keep the AI's own order.
    guesses.sort(key=lambda g: g[1] == "")
    answers = {w["id"]: w["answer"] for w in puzzle["words"]}      # used only for marking
    attempts, gave_up, solved = mark(guesses, answers, PERSONAS[persona]["gives_up_after"])
    return ({"persona": persona, "attempts": attempts, "gave_up": gave_up, "words_solved": solved},
            {"persona": persona, "model": model, "guesses": notes})


def play_all(puzzle, edition, attempt=0):
    """All three play at the same time. They cannot see each other's guesses."""
    with ThreadPoolExecutor(max_workers=len(PERSONAS)) as pool:
        results = list(pool.map(lambda persona: play(persona, puzzle, edition, attempt), PERSONAS))
    puzzle["plays"] = [r[0] for r in results]
    return [r[1] for r in results]


def show(puzzle, notes):
    answers = {w["id"]: w for w in puzzle["words"]}
    for p, n in zip(puzzle["plays"], notes):
        said = {g["word"]: g for g in n["guesses"]}
        print(f"\n{p['persona']}: solved {p['words_solved']} of 8{', gave up' if p['gave_up'] else ''}")
        for a in p["attempts"]:
            w, g = answers[a["word"]], said.get(a["word"], {})
            result = "yes " if a["guess"] == w["answer"] else "MISS"
            extra = f"  (AI said {g['ai_said']}, but never read it)" if g.get("ai_said") and not a["guess"] else ""
            extra += f"  (first wrote {g['first_said']})" if g.get("first_said") else ""
            extra += f"  (spelling fixed from {g['typed']})" if g.get("typed") else ""
            print(f"  {result} {a['word']:>3} {a['guess'] or '-':<10} answer {w['answer']:<10} {w['topic']}{extra}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        sys.exit("Give a puzzle file, like this: python player.py puzzles/draft-2026-12-29.json")
    file = Path(sys.argv[1])
    puzzle = json.loads(file.read_text(encoding="utf-8"))
    stories = get_news(date.fromisoformat(puzzle["news_date"]))
    edition = make_edition(stories, must_have={w["source"]["url"] for w in puzzle["words"]})
    notes = play_all(puzzle, edition)
    show(puzzle, notes)
    file.write_text(json.dumps(puzzle, ensure_ascii=False, indent=2), encoding="utf-8")
    # What the AI really said goes in our own notes, because the puzzle file's format is fixed.
    notes_file = HERE / "cache" / "plays" / file.name
    notes_file.parent.mkdir(parents=True, exist_ok=True)
    notes_file.write_text(json.dumps(notes, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nChecker:", "PASS" if not check(puzzle) else check(puzzle))
