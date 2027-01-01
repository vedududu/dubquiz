# A news crossword that learns from its players

Two AI agents. The **creator** turns one day's news into a 9x9 crossword with 8 connected words. The **player** solves it as three different fans. After each puzzle, the creator looks at what the fans missed and changes how it makes the next one. No person steps in between rounds.

The target is a puzzle where each fan solves 5 or 6 of the 8 words.

**Does the learning help?** We tested it on 4 news days that were not used for learning:

| | After learning | Never learns |
|---|---|---|
| Average distance from the target | **0.4 words** | 0.9 words |
| Scores on target | 7 of 12 | 6 of 12 |

It came closer on 3 of the 4 days. That is good evidence, not proof: see [Results](#results).

**The 3 final puzzles** are in [puzzles/final](puzzles/final), made from the news of 10 December, 20 December and 1 January. 8 of their 9 scores are on target. The [one-page summary](SUMMARY.md) covers the choices, the results and the weak spots.

## Look at it without any keys

You need Python 3.12.

```
git clone https://github.com/vedududu/dubquiz.git
cd dubquiz
python -m venv .venv
.venv\Scripts\activate            (Mac or Linux: source .venv/bin/activate)
pip install -r requirements.txt
```

See every puzzle, and every guess each fan made:

```
streamlit run play_screen.py
```

Then open http://localhost:8501. It only reads saved files, so it costs nothing.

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
| `python final_run.py 2026-12-10 2026-12-20` | Makes the final puzzles with the finished creator. It refuses days that were used for learning or testing. If Tavily has too little real news for a day, it uses You.com, which needs `YOU_API_KEY`. |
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
| 5. Final | `final_run.py` | The final puzzles, from days the creator has never seen |
| Helpers | `ai.py` | Talks to Gemini and Groq, and saves every answer |
| | `check_puzzle.py` | The official checker |
| | `play_screen.py` | The page that shows the puzzles |

| Folder or file | What is in it |
|---|---|
| `puzzles/final/` | **The 3 final puzzles** |
| `puzzles/` | The 5 puzzles from the learning rounds |
| `puzzles/tests/` | Puzzles made only for the two comparisons |
| `tests/` | `baseline.py` compares with a creator that never learns. `replay_test.py` checks that the fans' scores are steady. |
| `results/` | The reports of the two comparisons |
| `improvement_log.md`, `notebook.json` | What `learn.py` writes: the log, and what the creator has learned |

The code is not split into folders on purpose. `learn.py` takes a fingerprint of 11 files to prove that the same code ran in every round, and the improvement log shows it. Moving those files would mean editing them, and the fingerprint would no longer match.

## Results

All three files are written by the code.

- **[improvement_log.md](improvement_log.md): the 5 learning rounds.** Scores went from 5 / 3 / 6 in round 1 to 6 / 6 / 6 in round 5, with a puzzle that was too easy in round 3 on the way.
- **[comparison.md](results/comparison.md): the same days, with a creator that never learns.** Over rounds 2 to 5 this was a tie. The creator that never learns was usually too hard, while ours was still learning and made round 3 too easy.
- **[unseen_test.md](results/unseen_test.md): the finished creator on 4 new days.** This is the table at the top. We fixed the days and the measure before running it.

We also tried a small trained model that picks the clues itself. It came a little closer, but it missed the pass mark we set beforehand, so it is not used here. It is on the [trained-model branch](https://github.com/vedududu/dubquiz/tree/trained-model).

Each test is only 4 puzzles for each creator, and luck alone can move one fan's score by about 1 word.

We ran the 5 rounds twice. The first run showed two bugs: a clue that gave away part of a name, and headlines that were cut short. We fixed them and started again from round 1. The first run's results are [in the history](https://github.com/vedududu/dubquiz/tree/3c55591).

The news articles are not in this repo, because they belong to their publishers. The code downloads them again when you run it.
