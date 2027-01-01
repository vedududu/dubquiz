# A news crossword that learns from its players

Vedant Thakur, crossword assignment for dubdub. Code: [github.com/vedududu/dubquiz](https://github.com/vedududu/dubquiz)

dubdub ships many quizzes a day, and people cannot test each one first. Here, three AI fans test every puzzle, and the creator uses what they missed to set the difficulty of the next one.

## Did it improve?

Yes, but the proof is modest. The target is 5 or 6 of 8 words for each fan. I compared it with the same creator without learning.

| Average distance from the target | Learns | Never learns |
|---|---|---|
| 4 days while it was still learning | 0.8 words | 0.8 words |
| 4 new days, after learning | **0.4 words** | 0.9 words |

While learning it only tied, because it went too far and made round 3 too easy. On new days it was closer on 3 of 4. Four days is a small test: a gap this big could be luck about 1 time in 5. In the 3 final puzzles, 8 of 9 scores were on target (5/6/3, 5/6/6 and 6/6/6).

Two things were run again: the 5 rounds, because the first run showed two bugs ([README](https://github.com/vedududu/dubquiz#results)), and two new-days puzzles, because a weaker backup AI had written them ([test results](https://github.com/vedududu/dubquiz/blob/main/results/unseen_test.md)).

## What the creator learned

Code sorts every miss into one of two kinds, and each has its own fix.

- **The fan never read the answer.** Over the 5 rounds, fans solved 52 of 60 answers from other topics' headlines, but only 2 of 24 hidden inside those articles. So it now takes 5 of 8 answers from headlines. It started at 4 and overshot to 8.
- **The fan read it, but the clue did not lead there.** AI writes a clue rule and code checks it. It ended with four, such as: use the headline's own wording, not a regional nickname.

## Key choices

- **AI only where language is needed.** It writes clues, checks them and plays. Plain code fits the grid, scores, applies the give-up rules and sets the number of headline words.
- **Every clue needs proof.** A second AI call must quote the article for each detail, and code confirms the quote is there.
- **The player uses a different company's model**, so the writer is not solving its own clues.
- **Creator and fans share the same stories**, so a miss is never just a missing article.

## What I rejected

- **You.com as the main news source.** In the same search, 4 of 10 results were real stories. Tavily gave 10 of 10.
- **A lighter, faster AI model.** Its clues were weaker, so the code waits for the better one.
- **Asking AI which name a person is known by.** It agreed with whatever answer it was shown.
- **Fixing clues by hand, or tuning until it beat the comparison.** I report the tie instead.

## Where my player is unlike a real person

- It answers all 8 clues at once and never sees the grid, so crossing letters do not help it.
- It reads every word and forgets nothing. Real fans skim.
- Its AI model knows things from training, so a guess that is not in that day's reading counts as blank. This also removes things a real fan would know from before.
- It cannot tell whether a clue is fun, so the scores measure difficulty and not enjoyment.

## Weak spots in the final puzzles

- **Final 1** has a clue about a death in a family. My filter for sad stories missed the word "demise". This puzzle replaced an earlier one (5/4/5) that had an inaccurate clue and repeated two answers from Final 2.
- **Final 3** uses the news of 1 January up to about 2:30 pm. Tavily had almost no real news for that date, so the code switched to You.com.

## Beyond prompt rules, and what comes next

I also tested a small trained model that predicts which clues each fan will solve, then picks the 8 itself (the idea behind Duolingo's Birdbrain). On the same 4 new days it came slightly closer (0.33 words against 0.42), but that could be luck, and it missed the pass mark I had set beforehand. So it is not in the final version. Its predictions do keep improving with more data, while the current method's level off. See the [trained-model branch](https://github.com/vedududu/dubquiz/tree/trained-model).

Next, I would test both on 20 or more new days, then replace the AI fans' scores with real players' scores.
