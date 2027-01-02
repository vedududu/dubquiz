# Does a trained model pick better puzzles?

Written by `tests/trained_model_test.py`. Both used the same 4 news days, the same approved clues and the same three fans. Only the way of choosing the 8 clues is different. The model was trained on 18 puzzles (432 results) from other days.

Scores are words solved out of 8: Sports / Entertainment / Current affairs. Target: 5 or 6.

| News day | Notebook | Trained model | The model expected |
|---|---|---|---|
| 2026-12-22 | 4 / 5 / 5 | 4 / 4 / 4 | 5.6 / 5.5 / 5.7 |
| 2026-12-23 | 5 / 6 / 7 | 4 / 6 / 5 | 5.6 / 5.5 / 5.3 |
| 2026-12-24 | 6 / 7 / 5 | 6 / 6 / 5 | 5.3 / 5.6 / 4.4 |
| 2026-12-25 | 5 / 4 / 4 | 6 / 6 / 6 | 5.7 / 5.6 / 5.4 |

| | Notebook | Trained model |
|---|---|---|
| Average distance from the target | 0.42 words | 0.33 words |
| Scores on target | 7 of 12 | 8 of 12 |

**The pass mark was fixed before the fans played:** a distance of 0.25 words or less, and at least 9 of 12 on target. **The trained model did not pass.**

The kinds of information the model looks at were chosen after looking at all earlier results, including those of these 4 days. So this is a first test, and a full one needs new days.
