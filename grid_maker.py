"""Fits 8 connected words into a 9x9 grid. Plain code, no AI.

How: put a long word in the middle, then keep adding words that cross a letter already
on the grid, like Scrabble tiles. If it gets stuck, start again with a different order.
It builds many grids for a couple of seconds and keeps the best one.
"""
import random
import time
from collections import Counter

SIZE = 9
WORDS_NEEDED = 8
MAX_PER_TOPIC = 3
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


def add_word(cells, placed, word, row, col, direction):
    dr, dc = STEP[direction]
    for i, letter in enumerate(word["answer"]):
        spot = (row + dr * i, col + dc * i)
        old = cells.get(spot, (letter, ""))
        cells[spot] = (letter, old[1] + " " + direction)
    placed.append({**word, "row": row, "col": col, "direction": direction})


def try_once(candidates, rng):
    """One attempt. Returns (score, placed words, cells), or None if 8 words did not fit."""
    cells, placed, used_stories, topics = {}, [], set(), Counter()
    waiting = candidates[:]
    rng.shuffle(waiting)
    first = max(waiting[:6], key=lambda w: len(w["answer"]))
    direction = rng.choice(["across", "down"])
    start = (SIZE - len(first["answer"])) // 2
    add_word(cells, placed, first, *((SIZE // 2, start) if direction == "across" else (start, SIZE // 2)), direction)
    used_stories.add(first["story_id"])
    topics[first["topic"]] += 1
    total_shared = 0
    progress = True
    while progress and len(placed) < WORDS_NEEDED:
        progress = False
        for word in waiting:
            if word["story_id"] in used_stories or topics[word["topic"]] >= MAX_PER_TOPIC:
                continue
            places = []
            for (r, c), (letter, _) in cells.items():
                for i, own_letter in enumerate(word["answer"]):
                    if own_letter == letter:
                        for d, (dr, dc) in STEP.items():
                            shared = crossings_if_placed(cells, word["answer"], r - dr * i, c - dc * i, d)
                            if shared:
                                places.append((shared, rng.random(), r - dr * i, c - dc * i, d))
            if places:
                shared, _, row, col, d = max(places)
                add_word(cells, placed, word, row, col, d)
                used_stories.add(word["story_id"])
                topics[word["topic"]] += 1
                total_shared += shared
                progress = True
                if len(placed) == WORDS_NEEDED:
                    break
    if len(placed) < WORDS_NEEDED:
        return None
    # Best grid: all three main topics well covered, then some full names
    # (such as ALIABHATT), then more crossing letters.
    coverage = sum(min(topics[t], 2) for t in ("sports", "entertainment", "current_affairs"))
    full_names = min(sum(w.get("word_count", 1) > 1 for w in placed), 3)
    return coverage * 10 + full_names * 5 + total_shared, placed, cells


def number_words(placed):
    """Number the starting squares from top left, like a normal crossword."""
    starts = sorted({(w["row"], w["col"]) for w in placed})
    numbered = [{**w, "id": f"{starts.index((w['row'], w['col'])) + 1}{w['direction'][0].upper()}",
                 "row": w["row"] + 1, "col": w["col"] + 1} for w in placed]
    return sorted(numbered, key=lambda w: (int(w["id"][:-1]), w["id"][-1]))


def make_grid(candidates, seconds=2, patience=8, seed=None):
    """Return (grid rows, numbered words), or None.

    Looks for the best grid for `seconds`. If it has found none by then, keeps trying
    until `patience` seconds have passed.
    """
    rng = random.Random(seed)
    best, start = None, time.time()
    while len(candidates) >= WORDS_NEEDED and (
            time.time() - start < (seconds if best else patience)):
        result = try_once(candidates, rng)
        if result and (best is None or result[0] > best[0]):
            best = result
    if best is None:
        return None
    _, placed, cells = best
    rows = ["".join(cells.get((r, c), "#")[0] for c in range(SIZE)) for r in range(SIZE)]
    return rows, number_words(placed)
