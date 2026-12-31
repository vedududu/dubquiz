"""Fits 8 connected words into a 9x9 grid. Plain code, no AI.

How: put one word down, then keep adding words that cross a letter already on the grid,
like Scrabble tiles. When no word fits, take the last one back and try another (this is
called backtracking). It builds many grids for a couple of seconds and keeps the best one.
"""
import random
import time
from collections import Counter

SIZE = 9
WORDS_NEEDED = 8
MAX_PER_TOPIC = 3
MIN_PER_TOPIC = 2                      # for each main topic, so every fan gets a fair share
MAIN_TOPICS = ("sports", "entertainment", "current_affairs")
STEP = {"across": (0, 1), "down": (1, 0)}


def crossings_if_placed(cells, answer, row, col, direction):
    """How many letters this word would share with the grid, or 0 if it is not allowed here."""
    dr, dc = STEP[direction]
    end_row, end_col = row + dr * (len(answer) - 1), col + dc * (len(answer) - 1)
    if row < 0 or col < 0 or end_row >= SIZE or end_col >= SIZE:
        return 0
    # The squares just before and after the word must be empty.
    if (row - dr, col - dc) in cells or (end_row + dr, end_col + dc) in cells:
        return 0
    shared = 0
    for i, letter in enumerate(answer):
        r, c = row + dr * i, col + dc * i
        if (r, c) in cells:
            old_letter, directions = cells[(r, c)]
            if old_letter != letter or direction in directions:
                return 0
            shared += 1
        # A new letter must not touch a neighbour sideways, or it would make an accidental word.
        elif (r + dc, c + dr) in cells or (r - dc, c - dr) in cells:
            return 0
    return shared


def with_word(cells, answer, row, col, direction):
    """A copy of the grid with one more word on it."""
    dr, dc = STEP[direction]
    new = dict(cells)
    for i, letter in enumerate(answer):
        spot = (row + dr * i, col + dc * i)
        new[spot] = (letter, new.get(spot, (letter, ""))[1] + " " + direction)
    return new


def possible_moves(cells, placed, candidates, rng):
    """Every legal way to add one more word, most promising first."""
    stories = {w["story_id"] for w in placed}
    topics = Counter(w["topic"] for w in placed)
    still_owed = {t: max(0, MIN_PER_TOPIC - topics[t]) for t in MAIN_TOPICS}
    no_spare_room = sum(still_owed.values()) >= WORDS_NEEDED - len(placed)
    by_letter = {}
    for spot, (letter, _) in cells.items():
        by_letter.setdefault(letter, []).append(spot)
    moves = []
    for word in candidates:
        if word["story_id"] in stories or topics[word["topic"]] >= MAX_PER_TOPIC:
            continue
        if no_spare_room and not still_owed.get(word["topic"]):
            continue
        answer, seen = word["answer"], set()
        for i, letter in enumerate(answer):
            for r, c in by_letter.get(letter, ()):
                for d, (dr, dc) in STEP.items():
                    place = (r - dr * i, c - dc * i, d)
                    if place in seen:
                        continue
                    seen.add(place)
                    shared = crossings_if_placed(cells, answer, *place)
                    if shared:
                        # More crossings and fewer new squares leave more room for later words.
                        promise = 3 * shared - 0.5 * (len(answer) - shared) + 3 * rng.random()
                        moves.append((promise, rng.random(), word, place, shared))
    return sorted(moves, key=lambda m: m[:2], reverse=True)


def score(placed, total_shared, headline_words):
    """Best grid: the number of headline words the notebook asks for, then clues that are fun and
    well known, then some full names (such as ALIABHATT), then more crossing letters."""
    from_headlines = sum(w["found_in"] == "headline" for w in placed)
    full_names = min(sum(w.get("word_count", 1) > 1 for w in placed), 3)
    enjoyment = sum(w.get("fun", 3) + w.get("well_known", 3) for w in placed)
    return full_names * 5 + enjoyment * 2 + total_shared - 20 * abs(from_headlines - headline_words)


def search(cells, placed, total_shared, candidates, rng, budget):
    """Add words one by one. When stuck, take the last word back and try another (backtrack)."""
    if len(placed) == WORDS_NEEDED:
        return total_shared, placed, cells
    for _, _, word, (row, col, d), shared in possible_moves(cells, placed, candidates, rng)[:4]:
        if budget[0] <= 0:
            return None
        budget[0] -= 1
        found = search(with_word(cells, word["answer"], row, col, d),
                       placed + [{**word, "row": row, "col": col, "direction": d}],
                       total_shared + shared, candidates, rng, budget)
        if found:
            return found
    return None


def try_once(candidates, rng):
    """Pick a random first word near the middle, then search from there for a short while."""
    first = rng.choice(candidates)
    d = rng.choice(["across", "down"])
    line = rng.choice([2, 3, 4, 5, 6])
    start = rng.randint(0, SIZE - len(first["answer"]))
    row, col = (line, start) if d == "across" else (start, line)
    return search(with_word({}, first["answer"], row, col, d),
                  [{**first, "row": row, "col": col, "direction": d}], 0, candidates, rng, [60])


def number_words(placed):
    """Number the starting squares from top left, like a normal crossword."""
    starts = sorted({(w["row"], w["col"]) for w in placed})
    numbered = [{**w, "id": f"{starts.index((w['row'], w['col'])) + 1}{w['direction'][0].upper()}",
                 "row": w["row"] + 1, "col": w["col"] + 1} for w in placed]
    return sorted(numbered, key=lambda w: (int(w["id"][:-1]), w["id"][-1]))


def make_grid(candidates, headline_words, seconds=3, patience=20, seed=None):
    """Return (grid rows, numbered words), or None. headline_words is how many of the 8 answers
    should come from headlines; if that many do not fit together, it gets as close as it can.

    Looks for the best grid for `seconds`. If it has found none by then, keeps trying
    until `patience` seconds have passed.
    """
    rng = random.Random(seed)
    best, start = None, time.time()
    while len(candidates) >= WORDS_NEEDED and (
            time.time() - start < (seconds if best else patience)):
        result = try_once(candidates, rng)
        if result:
            total_shared, placed, cells = result
            points = score(placed, total_shared, headline_words)
            if best is None or points > best[0]:
                best = points, placed, cells
    if best is None:
        return None
    _, placed, cells = best
    rows = ["".join(cells.get((r, c), "#")[0] for c in range(SIZE)) for r in range(SIZE)]
    return rows, number_words(placed)
