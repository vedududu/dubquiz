# Improvement log

Written by `learn.py`. Target: each fan solves 5 or 6 of the 8 words.

| Round | News day | Sports | Entertainment | Current affairs | Average | Headline words (asked / got) | Clue rules used |
|---|---|---|---|---|---|---|---|
| 1 | 2026-12-26 | 4 | 5 | 2 | 3.7 | 4 / 4 | 0 |
| 2 | 2026-12-27 | 7 | 3 | 4 | 4.7 | 6 / 4 | 4 |
| 3 | 2026-12-28 | 8 | 6 | 5 | 6.3 | 7 / 7 | 5 |
| 4 | 2026-12-29 | 6 | 7 | 6 | 6.3 | 6 / 6 | 5 |
| 5 | 2026-12-30 | 5 | 7 | 7 | 6.3 | 6 / 6 | 3 |

- **Scores on target:** 1 of 3 in round 1, and 3 of 6 in the last two rounds.
- **Average distance from the target:** 1.3 words in round 1, and 0.5 in the last two rounds.
- A fan's score can move by about 1 word through luck alone, so small changes mean little.
- **No hand edits:** the same code ran in every round (fingerprint `463590be073e`).

## Round 1: news of 2026-12-26

| Fan | Words solved | Result |
|---|---|---|
| Sports | 4 of 8 | 1 too few, gave up |
| Entertainment | 5 of 8 | on target |
| Current affairs | 2 of 8 | 3 too few, gave up |

**Why words were missed:** never read the answer: 8. Read it, but the clue did not lead there: 5.

**What the creator changed for the next puzzle:**

- Headline words: from 4 to 6 of 8. From all scores so far, it expects this to move the average from 3.6 to 4.2 words.
- New clue rule: Avoid adding background biographical details or roles that do not appear directly in the headline.
- New clue rule: Ensure clue phrasing accurately reflects headline assertions rather than inverting them or misstating the speaker's actual argument.
- New clue rule: When cluing an official who made an announcement, include the primary occasion, purpose, or milestone featured in the news coverage.
- New clue rule: Incorporate key co-stars or major plot elements emphasized across multiple headlines rather than relying solely on post-release editing details.

**The AI's reason for the clue rules:** Clues relied on background facts or specific claims that contradicted or were absent from the headline, while another failed because it focused on a minor political figure without a strong contextual hook.

## Round 2: news of 2026-12-27

| Fan | Words solved | Result |
|---|---|---|
| Sports | 7 of 8 | 1 too many |
| Entertainment | 3 of 8 | 2 too few, gave up |
| Current affairs | 4 of 8 | 1 too few |

**Why words were missed:** never read the answer: 8. Read it, but the clue did not lead there: 2.

**What the creator changed for the next puzzle:**

- Headline words: from 6 to 7 of 8. From all scores so far, it expects this to move the average from 4.9 to 5.3 words.
- New clue rule: Match the grammatical part of speech of the target answer directly in the clue definition rather than substituting a related noun for a descriptor.

**The AI's reason for the clue rules:** The failed clue defined the answer as a 'condition' (noun) when the target word was an adjective ('warm'), obscuring the expected part of speech despite the headline's wording.

## Round 3: news of 2026-12-28

| Fan | Words solved | Result |
|---|---|---|
| Sports | 8 of 8 | 2 too many |
| Entertainment | 6 of 8 | on target |
| Current affairs | 5 of 8 | on target |

**Why words were missed:** never read the answer: 2. Read it, but the clue did not lead there: 3.

**What the creator changed for the next puzzle:**

- Headline words: from 7 to 6 of 8. From all scores so far, it expects this to move the average from 5.8 to 5.3 words.
- New clue rule: Include only specific facts, locations, or quotes that are explicitly present in the headline.
- Dropped clue rule: Match the grammatical part of speech of the target answer directly in the clue definition rather than substituting a related noun for a descriptor.

**The AI's reason for the clue rules:** The failed clues introduced specific details—such as Pune or a former captain's role—that were completely absent from the actual headlines, causing readers who only scanned the headlines to miss the connection.

## Round 4: news of 2026-12-29

| Fan | Words solved | Result |
|---|---|---|
| Sports | 6 of 8 | on target |
| Entertainment | 7 of 8 | 1 too many |
| Current affairs | 6 of 8 | on target |

**Why words were missed:** never read the answer: 4. Read it, but the clue did not lead there: 1.

**What the creator changed for the next puzzle:**

- Headline words: stays at 6 of 8.
- Dropped clue rule: When cluing an official who made an announcement, include the primary occasion, purpose, or milestone featured in the news coverage.
- Dropped clue rule: Incorporate key co-stars or major plot elements emphasized across multiple headlines rather than relying solely on post-release editing details.

**The AI's reason for the clue rules:** The failed clue required knowing specific prediction numbers and arguments from the body of the article, which were absent from the headline. Readers who only saw the headline could not connect the vague mention of a prediction to beating Australia five-nil.

## Round 5: news of 2026-12-30

| Fan | Words solved | Result |
|---|---|---|
| Sports | 5 of 8 | on target, gave up |
| Entertainment | 7 of 8 | 1 too many |
| Current affairs | 7 of 8 | 1 too many |

**Why words were missed:** never read the answer: 4. Read it, but the clue did not lead there: 1.

**What the creator changed for the next puzzle:**

- Headline words: from 6 to 5 of 8. From all scores so far, it expects this to move the average from 5.8 to 5.2 words.
- New clue rule: Include only specific facts, proper nouns, or quotes that are explicitly present in the headline.
- Dropped clue rule: Include only specific facts, locations, or quotes that are explicitly present in the headline.

**The AI's reason for the clue rules:** The failed clue included a specific brand name ('Golden Goose') that was not mentioned in the reader's headline, causing them to miss the connection.

## The notebook now

- Headline words: 5 of 8
- Avoid adding background biographical details or roles that do not appear directly in the headline.
- Ensure clue phrasing accurately reflects headline assertions rather than inverting them or misstating the speaker's actual argument.
- Include only specific facts, proper nouns, or quotes that are explicitly present in the headline.
