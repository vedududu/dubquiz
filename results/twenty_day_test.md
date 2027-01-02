# Is the finished creator better? The test on 20 unseen days

Written by `tests/twenty_days.py`, which also lists the rules. They were fixed before this test started. Both creators used the same code (fingerprint `c3c973d74057`), news, AI models and three fans. The finished one has the notebook from the 5 learning rounds. The other has an empty one.

The test was paused after 10 of the 16 new days, when the free AI limits ran out, and we saw the results so far. The other 6 days were finished the next day. The days, the measure and the mark did not change.

## Main result: the 16 new days

| | Learns | Never learns |
|---|---|---|
| Average distance from the target | 0.8 words | 0.9 words |
| Scores on target | 20 of 48 | 20 of 48 |
| Average words solved | 4.8 | 4.2 |
| Misses: the fan never read the answer | 95 | 127 |
| Misses: the clue did not lead there | 60 | 53 |

The finished creator was closer on 9 days, equally close on 1 and further on 6. Luck alone would give a gap at least this big in its favour in about 35 of 100 cases. **This does not pass the mark of less than 5 in 100.**

## All 20 days together

| | Learns | Never learns |
|---|---|---|
| Average distance from the target | 0.7 words | 0.9 words |
| Scores on target | 27 of 60 | 26 of 60 |
| Average words solved | 4.9 | 4.2 |
| Misses: the fan never read the answer | 114 | 159 |
| Misses: the clue did not lead there | 74 | 67 |

The finished creator was closer on 12 days, equally close on 1 and further on 7. Luck alone would give a gap at least this big in its favour in about 19 of 100 cases. **This does not pass the mark of less than 5 in 100.**

## Every day

Scores are words solved out of 8: Sports / Entertainment / Current affairs. Target: 5 or 6. Distance is the average number of words away from it.

| News day | Finished creator | Never learns | Distance, finished | Distance, never learns |
|---|---|---|---|---|
| 2026-12-25 (earlier test) | 5 / 4 / 4 | 5 / 5 / 5 | 0.67 | 0.00 |
| 2026-12-24 (earlier test) | 6 / 7 / 5 | 6 / 5 / 3 | 0.33 | 0.67 |
| 2026-12-23 (earlier test) | 5 / 6 / 7 | 2 / 4 / 5 | 0.33 | 1.33 |
| 2026-12-22 (earlier test) | 4 / 5 / 5 | 3 / 3 / 4 | 0.33 | 1.67 |
| 2026-12-19 | 5 / 7 / 6 | 4 / 6 / 5 | 0.33 | 0.33 |
| 2026-12-18 | 5 / 4 / 3 | 6 / 6 / 3 | 1.00 | 0.67 |
| 2026-12-17 | 5 / 4 / 5 | 6 / 3 / 5 | 0.33 | 0.67 |
| 2026-12-16 | 7 / 4 / 4 | 5 / 4 / 4 | 1.00 | 0.67 |
| 2026-12-15 | 5 / 4 / 4 | 4 / 0 / 5 | 0.67 | 2.00 |
| 2026-12-14 | 6 / 3 / 4 | 5 / 6 / 4 | 1.00 | 0.33 |
| 2026-12-13 | 6 / 7 / 4 | 3 / 4 / 4 | 0.67 | 1.33 |
| 2026-12-12 | 4 / 7 / 5 | 5 / 4 / 2 | 0.67 | 1.33 |
| 2026-12-11 | 5 / 4 / 2 | 4 / 4 / 4 | 1.33 | 1.00 |
| 2026-12-09 | 5 / 7 / 6 | 4 / 3 / 5 | 0.33 | 1.00 |
| 2026-12-08 | 3 / 3 / 3 | 5 / 4 / 5 | 2.00 | 0.33 |
| 2026-12-07 | 3 / 5 / 5 | 4 / 3 / 3 | 0.67 | 1.67 |
| 2026-12-06 | 7 / 5 / 6 | 3 / 5 / 4 | 0.33 | 1.00 |
| 2026-12-05 | 7 / 5 / 5 | 5 / 4 / 4 | 0.33 | 0.67 |
| 2026-12-04 | 4 / 5 / 5 | 5 / 3 / 4 | 0.33 | 1.00 |
| 2026-12-03 | 3 / 4 / 4 | 5 / 6 / 5 | 1.33 | 0.00 |

## Days left out

None.
