# A news crossword that learns from its players

Vedant Thakur, crossword assignment for dubdub. Code: [github.com/vedududu/dubquiz](https://github.com/vedududu/dubquiz)

dubdub ships many quizzes a day, and people cannot test each one first. Here, three AI fans test every puzzle, and the creator learns from what they missed.

## Did it improve?

Yes, with the trained model. The target is 5 or 6 of 8 words for each fan. I built two ways to learn and tested them against never learning.

- **Notebook:** the creator changes its own rules after each puzzle. The one command runs this for 5 rounds.
- **Trained model:** it learns from 624 earlier results how likely each fan is to solve a clue. Then it picks the best 8 of the notebook creator's clues (the idea behind Duolingo's Birdbrain).

| Same 16 new days | Average distance from the target | Scores on target |
|---|---|---|
| Never learns | 0.88 words | 20 of 48 |
| Notebook | 0.77 words | 20 of 48 |
| Trained model | **0.35 words** | **34 of 48** |
| Trained model, learning in a loop from nothing | 0.48 words | 31 of 48 |

**The notebook helps only a little**, and that could be luck. In its 5 rounds it only tied with no learning. **The trained model is the real gain.** Luck would give its lead over the notebook 2 times in 100. I had set the mark at 5 ([all results](https://github.com/vedududu/dubquiz/blob/main/results/trained_twenty_days.md)).

**In a learning loop,** the model starts from nothing and trains again after each puzzle. It beat the notebook on 13 of 16 days, but luck would give that gap 7 times in 100, so it missed my mark. Later rounds were not better ([every round](https://github.com/vedududu/dubquiz/blob/main/results/model_loop.md)).

I paused the main test after 10 of the 16 days, at the free AI limits, and saw the results so far. The rules did not change. An earlier 4-day test of the model [missed its mark](https://github.com/vedududu/dubquiz/blob/main/results/trained_model_test.md).

The notebook creator made the 3 final puzzles before this. 8 of 9 scores are on target (5/6/3, 5/6/6, 6/6/6). I ran the 5 rounds twice, because the first run showed [two bugs](https://github.com/vedududu/dubquiz#results).

## What the notebook learned from two kinds of misses

- **The fan never read the answer.** Fans solved 52 of 60 answers from other topics' headlines, but only 2 of 24 hidden inside those articles. So it now takes 5 of 8 answers from headlines. It started at 4.
- **The fan read it, but the clue did not lead there.** AI writes a clue rule and code checks it. It ended with four, such as: use the headline's own wording, not a regional nickname.

## Key choices

- **AI only where language is needed.** It writes clues, checks them and plays. Plain code does the grid, scores and give-up rules.
- **Every clue needs proof.** A second AI call must quote the article for each detail, and code confirms the quote is there.
- **The player uses a different company's model**, so the writer is not solving its own clues.

## What I rejected

- **You.com as the main news source.** In the same search, 4 of 10 results were real stories. Tavily gave 10 of 10.
- **A lighter, faster AI model.** Its clues were weaker, so the code waits for the better one.
- **Fixing clues by hand, or tuning until I won.** I report the weak results instead.

## Where my player is unlike a real person

- It answers all 8 clues at once and never sees the grid, so crossing letters do not help it.
- It reads every word and forgets nothing. Real fans skim.
- Its AI model knows things from training, so a guess that is not in that day's reading counts as blank.
- It cannot tell whether a clue is fun, so the scores measure difficulty and not enjoyment.

## Weak spots in the final puzzles

- **Final 1** has a clue about a death in a family. My filter for sad stories missed it. The puzzle replaced an earlier one (5/4/5) that had an inaccurate clue and repeated two answers from Final 2.
- **Final 3** uses the news of 1 January up to about 2:30 pm. Tavily had little for that date, so the code used You.com.

## What comes next

Start the loop with all earlier results instead of nothing, and test it on new days, because its predictions [improve with more data](https://github.com/vedududu/dubquiz/blob/main/results/learning_curve.md). Then replace the AI fans' scores with real players' scores.
