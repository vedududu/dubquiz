# Is the finished creator better on new days?

Written by `baseline.py --unseen`. The finished creator uses the notebook from the end of the 5 learning rounds. The other starts with an empty one. Same code (fingerprint `c3c973d74057`), same news and same three fans. None of these days was used for learning, and the days and the measure below were fixed before the test was run.

The test first stopped at a free daily limit. By then Gemini had been busy, so the finished creator's puzzles for 22 and 23 December came from the weaker backup model, while the other creator had the main one. That was not a fair race, so those two were made again and only the main model is used for both creators. The first 22 December puzzle had scored 5 / 3 / 4, and the 23 December one had not been played.

Scores are words solved out of 8: Sports / Entertainment / Current affairs. Target: 5 or 6.

| News day | Finished creator | Never learns | Headline words, finished | Headline words, never learns |
|---|---|---|---|---|
| 2026-12-22 | 4 / 5 / 5 | 3 / 3 / 4 | 5 | 4 |
| 2026-12-23 | 5 / 6 / 7 | 2 / 4 / 5 | 5 | 4 |
| 2026-12-24 | 6 / 7 / 5 | 6 / 5 / 3 | 5 | 4 |
| 2026-12-25 | 5 / 4 / 4 | 5 / 5 / 5 | 5 | 4 |

## After 4 of 4 days

| | Learns | Never learns |
|---|---|---|
| Average distance from the target | 0.4 words | 0.9 words |
| Scores on target | 7 of 12 | 6 of 12 |
| Average words solved | 5.2 | 4.2 |
| Misses: the fan never read the answer | 19 | 32 |
| Misses: the clue did not lead there | 14 | 14 |

**The creator that learns was closer to the target, by 0.5 words per fan.** This is 4 puzzles for each creator, and luck alone can move one score by about 1 word, so it is evidence and not proof.
