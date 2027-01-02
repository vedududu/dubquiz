# A news crossword that learns from its players

Two AI agents. The **creator** turns one day's news into a 9x9 crossword with 8 connected words. The **player** solves it as three different fans. After each puzzle, the creator looks at what the fans missed and changes how it makes the next one. No person steps in between rounds.

The target is a puzzle where each fan solves 5 or 6 of the 8 words.

**Play it in your browser:** [dubquiz-vedu.streamlit.app](https://dubquiz-vedu.streamlit.app/). Solve a puzzle, then see if you beat the three fans. If the page is asleep, press the button to wake it.

**Does the learning help?** We compared two ways of learning with a creator that never learns, on the same 16 new days:

| | Average distance from the target | Scores on target |
|---|---|---|
| Never learns | 0.88 words | 20 of 48 |
| Notebook: the creator changes its own rules after each puzzle | 0.77 words | 20 of 48 |
| Trained model: predicts who will solve which clue, then picks the 8 | **0.35 words** | **34 of 48** |
| The same model in a learning loop, starting from nothing | 0.48 words | 31 of 48 |

The trained model is clearly ahead, and it passed the mark we had set before the test. The loop is ahead of the notebook too, but it just missed that mark: see [Results](#results).

**The 3 final puzzles** are in [puzzles/final](puzzles/final), made by the notebook creator from the news of 10 December, 20 December and 1 January. 8 of their 9 scores are on target. The [one-page summary](SUMMARY.md) covers the choices, the results and the weak spots.

## Run the page on your own computer, without any keys

You need Python 3.12.

```
git clone https://github.com/vedududu/dubquiz.git
cd dubquiz
python -m venv .venv
.venv\Scripts\activate            (Mac or Linux: source .venv/bin/activate)
pip install -r requirements.txt
```

Solve a puzzle yourself, then compare your score with the three fans:

```
streamlit run play_screen.py --server.address localhost
```

Then open http://localhost:8501. The second tab shows every guess each fan made. The page only reads saved files, so it costs nothing.

The buttons at the top also open **Brand quizzes**, a small demo of sponsored quizzes: 8 clues about a brand, and a sample coupon if you solve 5. The brands are not involved and the coupon is not real. The facts come from Wikipedia. It is separate from the 3 final puzzles and from the learning.

Check a puzzle file with the official checker:

```
python check_puzzle.py puzzles/final/final-1.json
```

## Run the agents yourself

Copy `.env.example` to a new file called `.env` and fill in three keys. All three services have a free plan.

| Key | Used for |
|---|---|
| `GEMINI_API_KEY` | Writing and checking clues |
| `GROQ_API_KEY` | Playing the puzzles |
| `TAVILY_API_KEY` | Fetching the news |

`YOU_API_KEY` is optional. It is the backup if Tavily fails.

### The one command

```
python learn.py
```

It plays 5 rounds, each on a different day's news, and updates the creator's notebook after every round.

- **It writes:** `improvement_log.md`, `notebook.json` and `puzzles/round-1.json` to `round-5.json`. These replace the ones in this repo, and `git checkout .` brings ours back.
- **It takes:** about 25 minutes, with roughly 15 Gemini requests, 15 to 30 Groq requests and 55 news searches.
- **If it stops**, for example at a free daily limit, run the same command again. It continues from the last finished step and never repeats a request it already has an answer to.
- **To start again from round 1:** `python learn.py --restart`

Your scores will differ from ours, because the AI writes new clues each time.

### The other commands

| Command | What it does |
|---|---|
| `python tests/baseline.py` | Makes puzzles for the same days with a creator that never learns, and compares the two. Run `learn.py` first. |
| `python tests/baseline.py --unseen` | Compares the finished creator with the one that never learns, on 4 days not used for learning. Run `learn.py` first. |
| `python tests/twenty_days.py` | The same comparison on more unseen days. It uses free keys only, and the rules are at the top of the file. |
| `python tests/trained_twenty_days.py --play` | Lets the trained model pick 8 clues for those days, and the three fans play them. It needs the saved results of the earlier tests, which are not in this repo. |
| `python learn_model.py` | The learning loop with the trained model: it picks 8 clues, the fans play, and it is trained again, for 16 rounds. Add a date, such as `2027-01-02`, for one more round. It also needs the saved results of the earlier tests. |
| `python final_run.py 2026-12-10 2026-12-20` | Makes the final puzzles with the finished creator. It refuses days that were used for learning or testing. If Tavily has too little real news for a day, it uses You.com, which needs `YOU_API_KEY`. |
| `python brand_quiz.py "Royal Enfield"` | Makes a brand quiz, with up to 12 Gemini requests. Refused clues go back to the AI with the reason. |
| `python creator.py 2026-12-30` | Makes one puzzle for one day, without the notebook |
| `python player.py puzzles/draft-2026-12-30.json` | Lets the three fans play that puzzle |
| `python report_card.py puzzles/draft-2026-12-30.json` | Shows what each fan missed, and why |

## How it works

1. **Fetch the news** for one day, and confirm each story's date on the publisher's own page.
2. **Pick about 25 stories.** The creator and the fans use the same ones, so a fan never misses a word only because we did not have the article.
3. **Write clues.** Gemini suggests 60 words with clues. Code removes any that break a rule, then a second Gemini call must quote the article to support each part of a clue.
4. **Fit the grid.** Plain code tries many layouts and keeps the best one. No AI.
5. **Play.** Each fan reads full articles on their own topic and only headlines for the rest. They never see the answers, remember nothing and never change.
6. **Learn.** Code sorts every miss into one of two kinds, and each has its own fix:

| Why the fan missed the word | What changes |
|---|---|
| They never read the answer | Code works out how many words should come from headlines, which every fan reads |
| They read it, but the clue did not lead there | AI writes a clearer clue rule, and code checks the rule before it is allowed in |

Both go into `notebook.json`, which the creator reads before the next puzzle.

**The trained model** is a second way to learn, in `predictor.py`. It looks at every fan and every clue: is the answer in a headline, is it the fan's own topic, how many clue words appear in what the fan read? From the earlier results it learns how likely the fan is to solve that clue. Then it tries 2,000 grids from the day's approved clues and keeps the one where it expects each fan to solve 5 or 6. `learn_model.py` runs it in a loop, where it is trained again after every puzzle. What it has learned is in `model.json`. `learn.py` and the final puzzles do not use it.

## Where everything is

The code files sit in the main folder, in the order they run:

| Step | File | Job |
|---|---|---|
| 1. News | `news_fetcher.py` | Downloads one day's news and checks each story's date |
| | `edition.py` | Picks the day's stories, shared by the creator and the fans |
| 2. Creator | `creator.py` | Writes the clues |
| | `clue_reviewer.py` | Checks every clue against its article |
| | `grid_maker.py` | Fits 8 connected words into the grid |
| 3. Player | `player.py` | The three fans and their give-up rules |
| 4. Learning | `report_card.py` | Finds out why words were missed |
| | `notebook.py` | Turns that into changes for the next puzzle |
| | **`learn.py`** | **The one command: runs steps 1 to 4 for 5 rounds** |
| Trained model | `predictor.py` | Predicts which clues each fan will solve, and picks the 8 |
| | `learn_model.py` | The learning loop with this model |
| 5. Final | `final_run.py` | The final puzzles, from days the creator has never seen |
| Extra | `brand_quiz.py` | The demo of sponsored quizzes |
| Helpers | `ai.py` | Talks to Gemini and Groq, and saves every answer |
| | `check_puzzle.py` | The official checker |
| | `play_screen.py` | The page where you solve a puzzle and see how the fans played |
| | `solve.html`, `art/` | The crossword inside that page, and the drawings of the fans |

| Folder or file | What is in it |
|---|---|
| `puzzles/final/` | **The 3 final puzzles** |
| `puzzles/` | The 5 puzzles from the learning rounds |
| `puzzles/tests/` | Puzzles made only for the tests |
| `puzzles/loop/` | The 16 puzzles from the trained model's learning loop |
| `brands/` | The brand quizzes (demo) |
| `tests/` | `baseline.py` compares with a creator that never learns. `replay_test.py` checks that the fans' scores are steady. `twenty_days.py` is the bigger test on new days. `trained_model_test.py`, `trained_twenty_days.py` and `learning_curve.py` test the trained model. `draw_results.py` draws the graph in the summary. |
| `results/` | The reports of all the tests |
| `improvement_log.md`, `notebook.json` | What `learn.py` writes: the log, and what the creator has learned |
| `model.json` | What the trained model has learned in its loop, written by `learn_model.py` |

The code is not split into folders on purpose. `learn.py` takes a fingerprint of 11 files to prove that the same code ran in every round, and the improvement log shows it. Moving those files would mean editing them, and the fingerprint would no longer match.

## Results

All these files are written by the code.

- **[improvement_log.md](improvement_log.md): the 5 learning rounds.** Scores went from 5 / 3 / 6 in round 1 to 6 / 6 / 6 in round 5, with a puzzle that was too easy in round 3 on the way.
- **[comparison.md](results/comparison.md): the same days, with a creator that never learns.** Over rounds 2 to 5 this was a tie. The creator that never learns was usually too hard, while ours was still learning and made round 3 too easy.
- **[unseen_test.md](results/unseen_test.md): the finished creator on 4 new days.** It was closer on 3 of the 4 days (0.4 words from the target against 0.9). We fixed the days and the measure before running it.
- **[twenty_day_test.md](results/twenty_day_test.md): the notebook on 16 more new days.** With more days, its lead became smaller (0.77 against 0.88), and luck alone could explain it.
- **[trained_model_test.md](results/trained_model_test.md): the first test of the trained model, on 4 days.** It came a little closer than the notebook, but missed the pass mark we had set.
- **[trained_twenty_days.md](results/trained_twenty_days.md): the trained model on the same 16 days.** This is the table at the top. Luck alone would give its lead over no learning in about 1 of 100 cases, and its lead over the notebook in about 2 of 100. The mark we had set was 5 in 100.
- **[model_loop.md](results/model_loop.md): the trained model in a learning loop, on the same 16 days.** It started knowing nothing. It was closer than the notebook on 13 of 16 days, but luck alone would give that gap in about 7 of 100 cases, so it did not pass the mark of 5. Rounds 9 to 16 were not better than rounds 1 to 8. The rules were [saved before round 1](https://github.com/vedududu/dubquiz/commit/bf55cc3).
- **[learning_curve.md](results/learning_curve.md): does the trained model get better with more data?** Yes, while the notebook's averages level off.

**The test on 16 new days was paused once.** The free AI limits ran out after 10 days, and we saw the results so far. The other 6 days were finished the next day. The rules were [saved before it started](https://github.com/vedududu/dubquiz/commit/96379ac) and did not change.

We ran the 5 rounds twice. The first run showed two bugs: a clue that gave away part of a name, and headlines that were cut short. We fixed them and started again from round 1. The first run's results are [in the history](https://github.com/vedududu/dubquiz/tree/3c55591).

The news articles are not in this repo, because they belong to their publishers. The code downloads them again when you run it.
