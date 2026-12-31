# Improvement log

Written by `learn.py`. Target: each fan solves 5 or 6 of the 8 words.

| Round | News day | Sports | Entertainment | Current affairs | Average | Headline words (asked / got) | Clue rules used |
|---|---|---|---|---|---|---|---|
| 1 | 2026-12-26 | 5 | 3 | 6 | 4.7 | 4 / 4 | 0 |
| 2 | 2026-12-27 | 5 | 4 | 4 | 4.3 | 6 / 6 | 2 |
| 3 | 2026-12-28 | 8 | 7 | 8 | 7.7 | 8 / 8 | 4 |
| 4 | 2026-12-29 | 7 | 6 | 7 | 6.7 | 6 / 6 | 4 |
| 5 | 2026-12-30 | 6 | 6 | 6 | 6.0 | 6 / 4 | 4 |

- **Scores on target:** 2 of 3 in round 1, and 4 of 6 in the last two rounds.
- **Average distance from the target:** 0.7 words in round 1, and 0.3 in the last two rounds.
- A fan's score can move by about 1 word through luck alone, so small changes mean little.
- **No hand edits:** the same code ran in every round (fingerprint `c3c973d74057`).

## Round 1: news of 2026-12-26

| Fan | Words solved | Result |
|---|---|---|
| Sports | 5 of 8 | on target, gave up |
| Entertainment | 3 of 8 | 2 too few, gave up |
| Current affairs | 6 of 8 | on target |

**Why words were missed:** never read the answer: 8. Read it, but the clue did not lead there: 2.

**What the creator changed for the next puzzle:**

- Headline words: from 4 to 6 of 8. From all scores so far, it expects this to move the average from 4.4 to 5.5 words.
- New clue rule: For headline-only readers, ensure all key clue details match information present directly in the headline.
- New clue rule: Ensure clues referencing specific details or comparisons rely on facts explicitly stated in the full article.

**The AI's reason for the clue rules:** The first clue failed because the reader missed the detail about Zimbabwe which was absent from the headline they read. The second clue failed because it referred to movie release dates and details not mentioned in the article the reader saw, leading them to guess an incorrect movie.

## Round 2: news of 2026-12-27

| Fan | Words solved | Result |
|---|---|---|
| Sports | 5 of 8 | on target, gave up |
| Entertainment | 4 of 8 | 1 too few |
| Current affairs | 4 of 8 | 1 too few |

**Why words were missed:** never read the answer: 4. Read it, but the clue did not lead there: 7.

**What the creator changed for the next puzzle:**

- Headline words: from 6 to 8 of 8. From all scores so far, it expects this to move the average from 4.9 to 5.7 words.
- New clue rule: Make the answer a prominent proper noun or main subject rather than a secondary common noun or subtitle format.
- New clue rule: When a headline mentions multiple people, ensure defining descriptors in the clue do not inadvertently match or favor another named individual.
- New clue rule: Use the headline's exact phrasing or location cues rather than regional aliases not mentioned in the headline.
- Dropped clue rule: Ensure clues referencing specific details or comparisons rely on facts explicitly stated in the full article.

**The AI's reason for the clue rules:** Clues failed when they required outside background knowledge absent from headlines, clued generic nouns instead of the prominent proper nouns readers naturally recall, or contained details that pointed more strongly to a different person mentioned in the headline.

## Round 3: news of 2026-12-28

| Fan | Words solved | Result |
|---|---|---|
| Sports | 8 of 8 | 2 too many |
| Entertainment | 7 of 8 | 1 too many |
| Current affairs | 8 of 8 | 2 too many |

**Why words were missed:** never read the answer: 0. Read it, but the clue did not lead there: 1.

**What the creator changed for the next puzzle:**

- Headline words: from 8 to 6 of 8. From all scores so far, it expects this to move the average from 6.5 to 5.5 words.
- Clue rules: no change.

**The AI's reason for the clue rules:** The failed clue relied on background knowledge ('former captain') and specific article details ('outside the dressing room') absent from the headline, leaving the headline-only reader unable to identify the target person over other salient headline words.

## Round 4: news of 2026-12-29

| Fan | Words solved | Result |
|---|---|---|
| Sports | 7 of 8 | 1 too many |
| Entertainment | 6 of 8 | on target |
| Current affairs | 7 of 8 | 1 too many |

**Why words were missed:** never read the answer: 4. Read it, but the clue did not lead there: 0.

**What the creator changed for the next puzzle:**

- Headline words: stays at 6 of 8.
- Clue rules: no change.

## Round 5: news of 2026-12-30

| Fan | Words solved | Result |
|---|---|---|
| Sports | 6 of 8 | on target |
| Entertainment | 6 of 8 | on target |
| Current affairs | 6 of 8 | on target |

**Why words were missed:** never read the answer: 6. Read it, but the clue did not lead there: 0.

**What the creator changed for the next puzzle:**

- Headline words: from 6 to 5 of 8. From all scores so far, it expects this to move the average from 6.0 to 5.5 words.
- Clue rules: no change.

## The notebook now

- Headline words: 5 of 8
- For headline-only readers, ensure all key clue details match information present directly in the headline.
- Make the answer a prominent proper noun or main subject rather than a secondary common noun or subtitle format.
- When a headline mentions multiple people, ensure defining descriptors in the clue do not inadvertently match or favor another named individual.
- Use the headline's exact phrasing or location cues rather than regional aliases not mentioned in the headline.
