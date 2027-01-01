# A news crossword that learns from its players

Two AI agents. The **creator** turns one day's news into a 9x9 crossword with 8 connected words. The **player** solves it as three different fans. After each puzzle, the creator looks at what the fans missed and changes how it makes the next one. No person steps in between rounds.

The target is a puzzle where each fan solves 5 or 6 of the 8 words.

**Does the learning help?** We tested it on 4 news days that were not used for learning:

| | After learning | Never learns |
|---|---|---|
| Average distance from the target | **0.4 words** | 0.9 words |
| Scores on target | 7 of 12 | 6 of 12 |

It came closer on 3 of the 4 days. That is good evidence, not proof: see [Results](#results).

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
python check_puzzle.py puzzles/round-5.json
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
| `python baseline.py` | Makes puzzles for the same days with a creator that never learns, and compares the two. Run `learn.py` first. |
| `python baseline.py --unseen` | Compares the finished creator with the one that never learns, on 4 days not used for learning. Run `learn.py` first. |
| `python final_run.py 2026-12-21 2026-12-31` | Makes the final puzzles with the finished creator. It refuses days that were used for learning or testing. |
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

| File | Job |
|---|---|
| `learn.py` | The one command: 5 rounds and the improvement log |
| `news_fetcher.py`, `edition.py` | Fetch the news and pick the day's stories |
| `creator.py`, `clue_reviewer.py`, `grid_maker.py` | Write clues, check them, fit the grid |
| `player.py` | The three fans and their give-up rules |
| `report_card.py`, `notebook.py` | Find out why words were missed, and learn from it |
| `baseline.py` | The comparison with a creator that never learns |
| `final_run.py` | The final puzzles, from days the creator has never seen |
| `ai.py` | Talks to Gemini and Groq, and saves every answer |
| `play_screen.py` | The page that shows the puzzles |

## Results

All three files are written by the code.

- **[improvement_log.md](improvement_log.md): the 5 learning rounds.** Scores went from 5 / 3 / 6 in round 1 to 6 / 6 / 6 in round 5, with a puzzle that was too easy in round 3 on the way.
- **[comparison.md](comparison.md): the same days, with a creator that never learns.** Over rounds 2 to 5 this was a tie. The creator that never learns was usually too hard, while ours was still learning and made round 3 too easy.
- **[unseen_test.md](unseen_test.md): the finished creator on 4 new days.** This is the table at the top. We fixed the days and the measure before running it.

Each test is only 4 puzzles for each creator, and luck alone can move one fan's score by about 1 word.

We ran the 5 rounds twice. The first run showed two bugs: a clue that gave away part of a name, and headlines that were cut short. We fixed them and started again from round 1. The first run's results are [in the history](https://github.com/vedududu/dubquiz/tree/3c55591).

The news articles are not in this repo, because they belong to their publishers. The code downloads them again when you run it.
