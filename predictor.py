"""A small trained model: how likely is this fan to solve this clue?

The notebook keeps one number for everyone: how many answers come from headlines. This model looks at every clue
and every fan. It learns from all results so far (logistic regression, the same idea as the first version of
Duolingo's Birdbrain), so each new round of plays makes it a little better. No AI requests are used.

pick_puzzle() builds thousands of grids from the day's approved clues, and keeps the one where the model
expects every fan to land closest to 5 or 6 solved words.
"""
import random
import re

import numpy as np

from grid_maker import number_words, try_once
from player import PERSONAS
from report_card import TARGET

FEATURES = ["own topic, answer in the headline", "own topic, answer only in the article", "other topic, answer in the headline",
            "other topic, answer only in the article", "sports fan", "entertainment fan", "clue words also in the headline",
            "clue words also in what the fan read", "length of the answer", "how well known", "how fun", "first or last name asked"]
GRIDS = 2000              # how many grids to try for each puzzle
ENJOYMENT = 0.03          # fun and well-known clues only decide between puzzles of nearly equal difficulty
COMMON = set("the a an of in on for to and with who whose which that from by at is as was his her their its after over during into last first name".split())


def main_words(text):
    """The words that carry meaning, cut to 5 letters so that "captain" and "captaincy" match."""
    return {w[:5] for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in COMMON and len(w) > 2}


def features(fan, word, story):
    """What the model sees: one row of numbers for one fan and one clue. The answer itself is never used."""
    own, headline = word["topic"] == PERSONAS[fan]["topic"], word["found_in"] == "headline"
    clue, title = main_words(re.sub(r"\(.*?\)", "", word["clue"])), main_words(story["title"])
    read = title | main_words(story["text"]) if own else title
    return [own and headline, own and not headline, not own and headline, not own and not headline,
            fan == "sports_fan", fan == "entertainment_fan",
            len(clue & title) / max(len(clue), 1), len(clue & read) / max(len(clue), 1),
            (len(word["answer"]) - 6) / 2, word.get("well_known", 4) - 4, word.get("fun", 4) - 4, "name)" in word["clue"]]


def train(rows, solved, caution=1.0):
    """Find the weights that best explain the results so far. Caution keeps them small while there is little data."""
    x, y = np.array(rows, float), np.array(solved, float)
    weights = np.zeros(x.shape[1])
    for _ in range(40):
        p = chance(weights, x)
        curve = (x * (p * (1 - p))[:, None]).T @ x + caution * np.eye(len(weights))
        weights += np.linalg.solve(curve, x.T @ (y - p) - caution * weights)
    return weights


def chance(weights, rows):
    return 1 / (1 + np.exp(-np.array(rows, float) @ weights))


def expected_miss(chances):
    """How far from 5 or 6 a fan is likely to end, given the chance of solving each of the 8 words."""
    spread = np.array([1.0])                       # the chance of every possible score, from 0 to 8
    for p in chances:
        spread = np.append(spread, 0) * (1 - p) + np.append(0, spread) * p
    return sum(s * (max(TARGET[0] - n, 0) + max(n - TARGET[1], 0)) for n, s in enumerate(spread))


def pick_puzzle(candidates, stories, weights, seed=7):
    """Returns (grid rows, words, chances for each fan), or None if no grid fits. stories: {address: story}"""
    chances = {w["answer"]: {fan: float(chance(weights, [features(fan, w, stories[w["source"]["url"]])])[0]) for fan in PERSONAS}
               for w in candidates}
    rng, best = random.Random(seed), None
    for _ in range(GRIDS):
        result = try_once(candidates, rng)
        if result:
            _, placed, cells = result
            miss = sum(expected_miss([chances[w["answer"]][fan] for w in placed]) for fan in PERSONAS) / len(PERSONAS)
            enjoyment = sum(w.get("fun", 3) + w.get("well_known", 3) for w in placed) / len(placed)
            points = -miss + ENJOYMENT * enjoyment
            if best is None or points > best[0]:
                best = points, placed, cells
    if best is None:
        return None
    _, placed, cells = best
    rows = ["".join(cells.get((r, c), "#")[0] for c in range(9)) for r in range(9)]
    words = number_words(placed)
    return rows, words, {fan: [chances[w["answer"]][fan] for w in words] for fan in PERSONAS}
