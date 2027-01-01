# Does the trained model get better with more data?

Written by `tests/learning_curve.py` from 26 saved puzzles (624 results). Each row is the average of 150 tries: train on some random puzzles, then predict 6 others. The number is the prediction error, so lower is better.

| Trained on (puzzles) | Notebook's averages | Trained model |
|---|---|---|
| 2 | 0.37 | 0.39 |
| 4 | 0.35 | 0.34 |
| 8 | 0.34 | 0.32 |
| 12 | 0.33 | 0.30 |
| 16 | 0.32 | 0.29 |
| 20 | 0.32 | 0.28 |

With very little data the notebook predicts better. After that the model pulls ahead and keeps improving, while the notebook levels off.
