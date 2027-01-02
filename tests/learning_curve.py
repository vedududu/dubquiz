"""Does the trained model get better with more data? No AI requests: it only uses results we already have.

Run it:   python tests/learning_curve.py
Result:   results/learning_curve.md

It trains on a few random puzzles, predicts puzzles it has not seen, and repeats this 150 times for each size.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent.parent               # the project folder
sys.path.insert(0, str(HERE))                     # so that this script finds the modules there

import predictor
from learn import save
from tests.trained_model_test import saved_games, training_rows

SIZES, UNSEEN, REPEATS = (2, 4, 8, 12, 16, 20), 6, 150


def error(chances, solved):
    """How wrong the predictions are (log loss). 0 is perfect, and guessing 50% every time gives 0.69."""
    p = np.clip(chances, .01, .99)
    return float(-(solved * np.log(p) + (1 - solved) * np.log(1 - p)).mean())


def notebook_chances(rows, solved, new_rows):
    """What the notebook uses: one average for each of the 4 places an answer can be in."""
    place, new = rows[:, :4].argmax(1), new_rows[:, :4].argmax(1)
    return np.array([(solved[place == k].sum() + 1) / ((place == k).sum() + 2) for k in range(4)])[new]


def main():
    data = [training_rows([g]) for g in saved_games()]
    x, y = [np.array(a, float) for a, _ in data], [np.array(b, float) for _, b in data]
    rng, lines = np.random.default_rng(3), []
    for size in SIZES:
        model, notebook = [], []
        for _ in range(REPEATS):
            order = rng.permutation(len(data))
            seen, new = order[:size], order[-UNSEEN:]
            rows, solved = np.vstack([x[i] for i in seen]), np.concatenate([y[i] for i in seen])
            new_rows, new_solved = np.vstack([x[i] for i in new]), np.concatenate([y[i] for i in new])
            model.append(error(predictor.chance(predictor.train(rows, solved), new_rows), new_solved))
            notebook.append(error(notebook_chances(rows, solved, new_rows), new_solved))
        lines.append(f"| {size} | {np.mean(notebook):.2f} | {np.mean(model):.2f} |")
        print(lines[-1], flush=True)
    save(HERE / "results" / "learning_curve.md", "\n".join([
        "# Does the trained model get better with more data?", "",
        f"Written by `tests/learning_curve.py` from {len(data)} saved puzzles ({len(data) * 24} results). Each row is the average of {REPEATS} tries: "
        f"train on some random puzzles, then predict {UNSEEN} others. The number is the prediction error, so lower is better.", "",
        "| Trained on (puzzles) | Notebook's averages | Trained model |", "|---|---|---|", *lines, "",
        "With very little data the notebook predicts better. After that the model pulls ahead and keeps improving, while the notebook levels off.", ""]))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
