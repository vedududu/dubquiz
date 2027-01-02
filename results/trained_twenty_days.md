# The trained model on new days

Written by `tests/trained_twenty_days.py`. All three creators used the same news and the same three fans. The trained model chose its 8 clues from the ones the notebook creator already had approved, so between those two only the choice is different. It was trained on 26 puzzles (624 results), all saved before this test started.

The test was paused after 10 of the 16 new days, when the free AI limits ran out, and we saw the results so far. The other 6 days were finished the next day. The days, the measure and the mark did not change.

## The 16 days that all three finished

| | Average distance from the target | Scores on target |
|---|---|---|
| Never learns | 0.88 words | 20 of 48 |
| Notebook | 0.77 words | 20 of 48 |
| Trained model | 0.35 words | 34 of 48 |

## Could it be luck?

The mark we set beforehand, for all 16 days, was less than 5 in 100. The trained model passes it against the notebook.

| The trained model against | Days | Closer / equal / further | Luck alone would give this gap |
|---|---|---|---|
| never learns | 16 | 12 / 2 / 2 | about 1 in 100 |
| the notebook | 16 | 11 / 3 / 2 | about 2 in 100 |

## Every day

Scores are words solved out of 8: Sports / Entertainment / Current affairs. Target: 5 or 6.

| News day | Never learns | Notebook | Trained model | The model expected |
|---|---|---|---|---|
| 2026-12-19 | 4 / 6 / 5 | 5 / 7 / 6 | 5 / 6 / 6 | 4.9 / 5.6 / 5.8 |
| 2026-12-18 | 6 / 6 / 3 | 5 / 4 / 3 | 6 / 4 / 5 | 5.7 / 4.6 / 4.5 |
| 2026-12-17 | 6 / 3 / 5 | 5 / 4 / 5 | 3 / 3 / 4 | 5.7 / 5.8 / 5.8 |
| 2026-12-16 | 5 / 4 / 4 | 7 / 4 / 4 | 6 / 5 / 5 | 5.6 / 4.9 / 4.8 |
| 2026-12-15 | 4 / 0 / 5 | 5 / 4 / 4 | 6 / 6 / 6 | 5.8 / 5.3 / 5.4 |
| 2026-12-14 | 5 / 6 / 4 | 6 / 3 / 4 | 5 / 5 / 4 | 5.3 / 5.3 / 4.8 |
| 2026-12-13 | 3 / 4 / 4 | 6 / 7 / 4 | 5 / 4 / 4 | 4.9 / 5.6 / 5.0 |
| 2026-12-12 | 5 / 4 / 2 | 4 / 7 / 5 | 6 / 6 / 6 | 5.5 / 5.4 / 5.3 |
| 2026-12-11 | 4 / 4 / 4 | 5 / 4 / 2 | 5 / 5 / 5 | 5.4 / 5.3 / 5.5 |
| 2026-12-09 | 4 / 3 / 5 | 5 / 7 / 6 | 4 / 5 / 6 | 5.7 / 5.4 / 5.7 |
| 2026-12-08 | 5 / 4 / 5 | 3 / 3 / 3 | 5 / 4 / 6 | 5.3 / 5.1 / 5.3 |
| 2026-12-07 | 4 / 3 / 3 | 3 / 5 / 5 | 4 / 3 / 5 | 5.7 / 5.3 / 5.2 |
| 2026-12-06 | 3 / 5 / 4 | 7 / 5 / 6 | 5 / 6 / 5 | 5.5 / 5.7 / 5.4 |
| 2026-12-05 | 5 / 4 / 4 | 7 / 5 / 5 | 6 / 6 / 6 | 5.3 / 5.5 / 5.5 |
| 2026-12-04 | 5 / 3 / 4 | 4 / 5 / 5 | 5 / 4 / 5 | 5.5 / 5.4 / 5.2 |
| 2026-12-03 | 5 / 6 / 5 | 3 / 4 / 4 | 4 / 5 / 4 | 5.1 / 5.1 / 5.0 |
