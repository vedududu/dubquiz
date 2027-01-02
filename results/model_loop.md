# The learning loop with the trained model

Written by `learn_model.py`, which also lists the rules. They were saved in git before round 1. The model started knowing nothing and was trained again after every round. Both creators chose from the same approved clues, so only the choice is different.

Distance is how many words a fan was away from 5 or 6, on average. Lower is better.

| | Notebook | Model that learns in the loop | Model trained once, before these days |
|---|---|---|---|
| Rounds 1 to 8: distance | 0.83 | 0.33 | 0.33 |
| Rounds 9 to 16: distance | 0.71 | 0.62 | 0.38 |
| **All 16 rounds**: distance | 0.77 | 0.48 | 0.35 |
| All 16 rounds: scores on target | 20 of 48 | 31 of 48 | 34 of 48 |

**Against the notebook:** closer on 13 days, equal on 0, further on 3. Luck alone would give a gap this big in about 7 of 100 cases. The mark we set beforehand was less than 5, so it **does not pass**.

**Is it learning?** Its own prediction of a fan's score was wrong by 0.8 words in rounds 1 to 8, and by 1.0 in rounds 9 to 16.

## Every round

Scores are words solved out of 8: Sports / Entertainment / Current affairs. Target: 5 or 6.

| Round | News day | Trained on | The model expected | The fans solved | Notebook, same clues |
|---|---|---|---|---|---|
| 1 | 2026-12-03 | 0 results | 4.0 / 4.0 / 4.0 | 6 / 5 / 4 | 3 / 4 / 4 |
| 2 | 2026-12-04 | 24 results | 5.7 / 5.2 / 5.3 | 6 / 6 / 5 | 4 / 5 / 5 |
| 3 | 2026-12-05 | 48 results | 5.5 / 5.7 / 5.0 | 6 / 7 / 3 | 7 / 5 / 5 |
| 4 | 2026-12-06 | 72 results | 5.8 / 6.0 / 4.5 | 6 / 6 / 6 | 7 / 5 / 6 |
| 5 | 2026-12-07 | 96 results | 5.6 / 5.7 / 5.6 | 5 / 6 / 7 | 3 / 5 / 5 |
| 6 | 2026-12-08 | 120 results | 5.6 / 5.5 / 5.1 | 6 / 5 / 4 | 3 / 3 / 3 |
| 7 | 2026-12-09 | 144 results | 5.6 / 5.4 / 5.0 | 6 / 6 / 6 | 5 / 7 / 6 |
| 8 | 2026-12-11 | 168 results | 5.6 / 5.5 / 5.0 | 6 / 3 / 5 | 5 / 4 / 2 |
| 9 | 2026-12-12 | 192 results | 5.7 / 5.5 / 5.6 | 6 / 6 / 7 | 4 / 7 / 5 |
| 10 | 2026-12-13 | 216 results | 5.9 / 5.4 / 5.0 | 3 / 5 / 3 | 6 / 7 / 4 |
| 11 | 2026-12-14 | 240 results | 5.6 / 5.3 / 5.0 | 4 / 5 / 4 | 6 / 3 / 4 |
| 12 | 2026-12-15 | 264 results | 5.5 / 5.6 / 5.2 | 5 / 5 / 6 | 5 / 4 / 4 |
| 13 | 2026-12-16 | 288 results | 5.8 / 5.3 / 5.4 | 5 / 4 / 5 | 7 / 4 / 4 |
| 14 | 2026-12-17 | 312 results | 5.4 / 5.5 / 5.3 | 3 / 3 / 4 | 5 / 4 / 5 |
| 15 | 2026-12-18 | 336 results | 6.1 / 5.2 / 4.2 | 6 / 4 / 4 | 5 / 4 / 3 |
| 16 | 2026-12-19 | 360 results | 5.4 / 5.5 / 5.3 | 5 / 6 / 6 | 5 / 7 / 6 |

## What the model learned

Above 0 means that it makes a clue easier, below 0 harder. 0 means that it has no opinion.

| What it looks at | Before round 1 | After round 1 | After round 16 |
|---|---|---|---|
| own topic, answer in the headline | +0.0 | +0.3 | +0.4 |
| own topic, answer only in the article | +0.0 | +0.6 | +0.9 |
| other topic, answer in the headline | +0.0 | +0.4 | -0.0 |
| other topic, answer only in the article | +0.0 | -1.1 | -3.6 |
| sports fan | +0.0 | +0.5 | +0.3 |
| entertainment fan | +0.0 | +0.2 | +0.2 |
| clue words also in the headline | +0.0 | +0.4 | +0.5 |
| clue words also in what the fan read | +0.0 | +0.7 | +1.9 |
| length of the answer | +0.0 | -0.2 | +0.3 |
| how well known | +0.0 | -0.0 | +0.4 |
| how fun | +0.0 | +0.2 | +0.2 |
| first or last name asked | +0.0 | -0.3 | -0.1 |

**No hand edits:** the same code ran in every round (fingerprint `8ccf7684891a`).
