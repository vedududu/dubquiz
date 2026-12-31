"""Our small "daily newspaper": the set of full articles used for one day's puzzle.

The creator writes clues only from these stories, and the players read only these stories.
So a player never misses a clue just because we did not give them the article.
"""
import re

TOPICS = ("sports", "entertainment", "current_affairs")
WORDS_PER_TOPIC = 3300     # what one player can read in one request on the free plan
LONGEST_ARTICLE = 700
OTHER_STORIES = 3

LOOKING_BACK = re.compile(r"year[- ]?end|in review|review 2026|2026 review|looking back|"
                          r"\b(?:of|in) 2026\b|2026:|top \d+|\bof 2027\b|in 2027", re.I)
# A fun quiz should not be built on someone's tragedy.
TOO_SAD = re.compile(r"\b(?:dead|deaths?|dies|died|killed|kills?|murder\w*|suicide|rape\w*|assault\w*|"
                     r"stabbed|funeral|massacre|abus\w+|molest\w*)\b", re.I)


def make_edition(stories, must_have=()):
    """Pick the day's stories: fresh news first, year-end look-backs last.

    must_have is a set of story addresses that have to be included.
    """
    chosen = []
    for topic in TOPICS + ("other",):
        group = [s for s in stories if s["topic"] == topic and not TOO_SAD.search(s["title"])]
        group = [s for s in group if s["words"] <= LONGEST_ARTICLE or s["url"] in must_have]
        group.sort(key=lambda s: (s["url"] not in must_have, bool(LOOKING_BACK.search(s["title"]))))
        words, picked = 0, []
        for story in group:
            if topic == "other" and len(picked) >= max(OTHER_STORIES, sum(s["url"] in must_have for s in group)):
                break
            if words + story["words"] <= WORDS_PER_TOPIC:
                picked.append(story)
                words += story["words"]
        chosen += picked
    return chosen
