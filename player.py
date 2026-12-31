"""The player agent: three readers with different interests all play the same puzzle.

Run it:   python player.py puzzles/draft-2026-12-29.json

The players never see the answers, never change, and remember nothing between puzzles.
Each one reads full articles on their own topic and only headlines for everything else.
"""
import json
import random
import re
import sys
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

FORM = {"type": "object", "additionalProperties": False, "required": ["answers"], "properties": {
    "answers": {"type": "array", "items": {
        "type": "object", "additionalProperties": False, "required": ["word", "seen_in", "guess"],
        "properties": {"word": {"type": "string"}, "seen_in": {"type": "string"}, "guess": {"type": "string"}}}}}}

PROMPT = """You are {who}, in India. This morning you read the newspaper below: full articles
on your favourite topic, and only the headlines of everything else. Now you are solving today's crossword.

Rules:
- Use ONLY what you read below. If you know something from elsewhere but it is not below, you do not know it.
- Start with the clue you are most sure of and finish with the one you are least sure of.
- For each clue: seen_in = a few words copied from the newspaper that gave you the answer, or "" if
  nothing did. guess = your answer in CAPITAL letters without spaces, or "" if you have no idea.
- The answer must have exactly the number of letters shown. (4,5) means two words of 4 and 5 letters.
- Give one entry for every clue.

CLUES
{clues}

FULL ARTICLES YOU READ
{articles}

HEADLINES YOU GLANCED AT
{headlines}"""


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


def was_read(guess, text):
    """True if the guess is really there in what this player read, as one to three words."""
    words = re.findall(r"[A-Z]+", text.upper())
    return any("".join(words[i:i + n]) == guess for n in (1, 2, 3) for i in range(len(words) - n + 1))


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
        who=PERSONAS[persona]["who"], articles=articles, headlines=headlines,
        clues="\n".join(f"{c['id']} ({c['direction']}, {c['letters']} letters): {c['clue']}" for c in clues))
    reply, model = ask_player(prompt, FORM, attempt)
    guesses, notes, waiting = [], [], [c["id"] for c in clues]
    for entry in reply["answers"]:
        word = entry["word"].strip().upper()
        if word not in waiting:
            continue
        waiting.remove(word)
        guess = re.sub(r"[^A-Z]", "", entry["guess"].upper())
        # A player may only use what they read. The AI knows more than a real fan would, so if
        # the guess is nowhere in this player's newspaper, we count it as "no idea".
        allowed = guess if guess and was_read(guess, articles + "\n" + headlines) else ""
        guesses.append((word, allowed))
        notes.append({"word": word, "ai_said": guess, "counted_as": allowed, "seen_in": entry["seen_in"]})
    guesses += [(word, "") for word in waiting]
    answers = {w["id"]: w["answer"] for w in puzzle["words"]}      # used only for marking
    attempts, gave_up, solved = mark(guesses, answers, PERSONAS[persona]["gives_up_after"])
    return ({"persona": persona, "attempts": attempts, "gave_up": gave_up, "words_solved": solved},
            {"persona": persona, "model": model, "guesses": notes})


def play_all(puzzle, edition, attempt=0):
    results = [play(persona, puzzle, edition, attempt) for persona in PERSONAS]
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
    print("\nChecker:", "PASS" if not check(puzzle) else check(puzzle))
