"""Collects one day's news, cleans it, labels it by topic and saves it on this computer.

Run it:   python news_fetcher.py 2026-12-30
Result:   cache/news/2026-12-30.json   (the clean stories the crossword will use)

The untouched search results are also kept, in cache/raw/. Asking for the same day
again reads the saved files and costs nothing. Add --refresh to download again.
"""
import json
import os
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlparse

import requests
from dotenv import load_dotenv

HERE = Path(__file__).parent
load_dotenv(HERE / ".env")
INDIA_TIME = timezone(timedelta(hours=5, minutes=30))
MIN_WORDS = 120          # shorter pages are usually photo captions or score cards
SHORTEST_HEADLINE = 4    # words
RESULTS_PER_SEARCH = 20
WORDS_PER_STORY = 700     # how much of each article the AI writer and reviewer read

# What we search for. Each line is one search (1 Tavily credit).
SEARCHES = {
    "sports": [
        "India cricket news",
        "football news Premier League ISL",
        "Indian sports news tennis badminton hockey chess",
    ],
    "entertainment": [
        "Bollywood film news",
        "Indian music singer song concert news",
        "celebrity OTT web series news India",
    ],
    "current_affairs": [
        "India politics government news",
        "India business economy companies news",
        "technology AI startup news India",
        "world leaders war election talks news",
    ],
    "other": [
        "India science health weather environment news",
    ],
}

# Words in a web address that tell us the topic more reliably than our search does.
TOPIC_IN_ADDRESS = [
    ("sports", r"sports?|cricket|football|tennis|badminton|hockey|chess|ipl"),
    ("entertainment", r"entertainment|bollywood|movies?|music|celebrit(?:y|ies)|television|web-series|ott|etimes|lifestyle-and-entertainment"),
    ("current_affairs", r"politics|business|economy|markets?|technology|tech|world|elections?|companies"),
]
NOT_A_STORY = re.compile(
    r"live (updates?|score|blog|streaming)|live:|horoscope|lottery|photo gallery|in pics|wordle|"
    r"rashifal|sudoku|quordle|best deals|news today|world news|news summary|top headlines|"
    r"on (?:instagram|facebook)\b", re.I)
JUNK_LINE = re.compile(
    r"stay updated with|also read|read more|click here|subscribe|newsletter|follow us|"
    r"download the app|whatsapp channel|all rights reserved|copyright|advertisement|sign up|"
    r"stay informed on|comments section|compare india|for more updates|more from ndtv|except for the headline|"
    r"follow the latest|latest news on|bookmark the image|cookies?\b|privacy policy|disclaimer|catch all the|years of experience|first published|"
    r"\d+ (?:min|minute|hour|day)s? ago", re.I)


class SourceFailed(Exception):
    """The news service refused or could not answer (bad key, no credits, no internet)."""


# ---------- 1. SEARCH ----------

def ask(url, headers, body):
    try:
        reply = requests.post(url, headers=headers, json=body, timeout=45)
    except requests.RequestException as problem:
        raise SourceFailed(type(problem).__name__)
    if reply.status_code != 200:
        raise SourceFailed(f"error code {reply.status_code}")
    return reply.json()


def search_tavily(query, day):
    key = os.getenv("TAVILY_API_KEY")
    if not key:
        raise SourceFailed("no key in .env")
    # We still check each story's Indian date ourselves afterwards.
    data = ask("https://api.tavily.com/search", {"Authorization": f"Bearer {key}"}, {
        "query": query, "topic": "news", "max_results": RESULTS_PER_SEARCH,
        "start_date": str(day), "end_date": str(day),
        "include_raw_content": "markdown"})
    return [{"title": r.get("title"), "url": r.get("url"), "published": r.get("published_date"),
             "text": r.get("raw_content"), "found_by": "tavily"} for r in data["results"]]


def search_you(query, day):
    key = os.getenv("YOU_API_KEY")
    if not key:
        raise SourceFailed("no key in .env")
    data = ask("https://ydc-index.io/v1/search", {"X-API-Key": key}, {
        "query": query, "count": RESULTS_PER_SEARCH, "country": "IN",
        "freshness": f"{day - timedelta(days=1)}to{day}",
        "extraction": {"extraction_mode": "full_page"}, "crawl_timeout": 20})
    return [{"title": r.get("title"), "url": r.get("url"), "published": r.get("page_age"),
             "text": (r.get("contents") or {}).get("markdown"), "found_by": "you.com"}
            for r in data["results"].get("web", [])]


def search(job):
    """Try Tavily first; if it fails, use You.com."""
    topic, query, day = job
    try:
        found = search_tavily(query, day)
    except SourceFailed as problem:
        print(f"  Tavily failed ({problem}) for '{query}', trying You.com")
        try:
            found = search_you(query, day)
        except SourceFailed as problem2:
            raise SystemExit(f"Both news services failed. You.com: {problem2}. Nothing was saved.")
    return [{**story, "searched_topic": topic} for story in found]


# ---------- 2. FILTER ----------

def indian_date(published):
    """Turn the service's GMT time into the date in India."""
    if not published:
        return None
    try:
        when = datetime.fromisoformat(published)
    except ValueError:
        try:
            when = parsedate_to_datetime(published)
        except ValueError:
            return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return when.astimezone(INDIA_TIME).date()


def is_story_address(url):
    """Real stories have long addresses; homepages and section pages have short ones."""
    last_part = urlparse(url).path.rstrip("/").split("/")[-1]
    path = urlparse(url).path
    return path.count("-") >= 3 or bool(re.search(r"\d{6,}", last_part))


PAGE_DATE = [re.compile(p, re.I) for p in (
    r'"datePublished"\s*:\s*"([^"]+)"',
    r'<meta[^>]+(?:article:published_time|datePublished|publish-date|publish_date)["\'][^>]*content=["\']([^"\']+)',
    r'<meta[^>]+content=["\']([^"\']+)["\'][^>]*(?:article:published_time|datePublished)["\']',
)]


def publisher_date(url):
    """Open the story's own page and read the date its publisher put on it.

    News services sometimes label an old story as new, so we double-check. Returns the
    Indian date as text, or None if the page would not open or shows no date.
    """
    try:
        with requests.get(url, headers={"User-Agent": "Mozilla/5.0 (compatible; date-check)"},
                          timeout=(5, 8), stream=True) as page:
            if page.status_code != 200:
                return None
            html = b""
            for piece in page.iter_content(65536):
                html += piece
                if len(html) > 1_500_000:
                    break
    except requests.RequestException:
        return None
    html = html.decode("utf-8", errors="replace")
    for pattern in PAGE_DATE:
        for text in pattern.findall(html):
            text = text.strip()
            if re.fullmatch(r"\d{4}-\d\d-\d\d", text):
                return text                                   # a plain date, no time to convert
            when = indian_date(text)
            if when:
                return str(when)
    return None


# ---------- 3. CLEAN ----------

def clean_title(title):
    title = re.sub(r"\s+", " ", title or "").strip()
    # "Headline | Site name" keeps the first part. If that is only a label, such as "Watch | Dal Lake
    # freezes", the real headline comes next, so we keep both: "Watch: Dal Lake freezes".
    first, *rest = re.split(r"\s+\|\s+", title)
    title = f"{first}: {rest[0]}" if rest and len(first.split()) < SHORTEST_HEADLINE else first
    return re.sub(r"\s+[-–]\s+(?:The |Times |India |NDTV|News18|Hindustan)[\w .]*$", "", title).strip()


def clean_text(text):
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text or "")       # pictures
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)          # links: keep only the words
    text = re.sub(r"https?://\S+", " ", text)
    kept, seen = [], set()
    for line in text.split("\n"):
        is_list_item = bool(re.match(r"\s*(?:[-*+]|\d+\\?\.)\s", line))
        line = re.sub(r"[*_#>`\\|]+", " ", line)
        line = re.sub(r"\s+", " ", line).strip(" -+")
        words = len(line.split())
        ends_like_sentence = bool(re.search(r"[.!?][\"'”’)]*$", line))
        # Story paragraphs are full sentences; menus and sidebar headlines are not.
        if words < 8 or not ends_like_sentence or (is_list_item and words < 15):
            continue
        if (JUNK_LINE.search(line) and words < 45) or line in seen:
            continue
        seen.add(line)
        kept.append(line)
    return "\n".join(kept)


# ---------- 4. LABEL ----------

def topic_of(url, searched_topic):
    path = urlparse(url).path.lower()
    sections = path.strip("/").split("/")[:-1] + urlparse(url).netloc.lower().split(".")[:-2]
    for section in sections:
        for topic, words in TOPIC_IN_ADDRESS:
            if re.fullmatch(words, section):
                return topic
    return searched_topic


# ---------- PUT IT TOGETHER ----------

def tidy(raw, day):
    stories, dropped, addresses, titles, seen_lines = [], Counter(), set(), set(), set()
    for item in raw:
        url = (item["url"] or "").split("?")[0].rstrip("/")
        title = clean_title(item["title"])
        title_key = re.sub(r"\W+", "", title.lower())
        if url in addresses or title_key in titles:
            dropped["duplicate"] += 1
            continue
        if indian_date(item["published"]) != day:
            dropped["different day in India"] += 1
            continue
        if NOT_A_STORY.search(title) or not is_story_address(url):
            dropped["not a real story page"] += 1
            continue
        if item.get("page_date") != str(day):
            dropped["publisher's page shows another date" if item.get("page_date")
                    else "could not confirm the date"] += 1
            continue
        if len(title.split()) < 2:                       # only the site's name, such as "Medium"
            dropped["no real headline"] += 1
            continue
        if re.search(r"[\u0900-\u0DFF]", title):
            dropped["not in English"] += 1
            continue
        text = clean_text(item["text"])
        if len(text.split()) < MIN_WORDS:
            dropped["too little text"] += 1
            continue
        lines = {line for line in text.split("\n") if len(line.split()) >= 15}
        if len(lines & seen_lines) >= 3:                 # same agency report on another site
            dropped["duplicate"] += 1
            continue
        seen_lines |= lines
        addresses.add(url)
        titles.add(title_key)
        stories.append({
            "id": f"s{len(stories) + 1}", "topic": topic_of(url, item["searched_topic"]),
            "title": title, "url": url, "published_date": str(day),
            "words": len(text.split()), "found_by": item["found_by"], "text": text})
    return stories, dropped


def opening(story):
    """The first part of an article. Everyone who works on clues sees the same part."""
    return " ".join(story["text"].split()[:WORDS_PER_STORY])


def get_news(day, refresh=False):
    """Return one day's clean stories, downloading only if we have not saved that day already."""
    raw_file = HERE / "cache" / "raw" / f"{day}.json"
    news_file = HERE / "cache" / "news" / f"{day}.json"
    if raw_file.exists() and not refresh:
        print(f"Using saved news for {day} (no credits used)")
        raw = json.loads(raw_file.read_text(encoding="utf-8"))
    else:
        jobs = [(topic, query, day) for topic, queries in SEARCHES.items() for query in queries]
        print(f"Downloading news for {day} ({len(jobs)} searches)")
        with ThreadPoolExecutor(max_workers=4) as pool:
            raw = [story for found in pool.map(search, jobs) for story in found]
        print("Checking each story's date on its own page")
        links = list({s["url"] for s in raw if s["url"] and indian_date(s["published"]) == day})
        with ThreadPoolExecutor(max_workers=16) as pool:
            page_dates = dict(zip(links, pool.map(publisher_date, links)))
        for story in raw:
            story["page_date"] = page_dates.get(story["url"])
        raw_file.parent.mkdir(parents=True, exist_ok=True)
        raw_file.write_text(json.dumps(raw, ensure_ascii=False, indent=1), encoding="utf-8")
    stories, dropped = tidy(raw, day)
    news_file.parent.mkdir(parents=True, exist_ok=True)
    news_file.write_text(json.dumps(stories, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Found {len(raw)} results, kept {len(stories)} stories")
    for reason, count in dropped.most_common():
        print(f"  removed {count}: {reason}")
    return stories


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    dates = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(dates) != 1:
        sys.exit("Give one date, like this: python news_fetcher.py 2026-12-30")
    stories = get_news(date.fromisoformat(dates[0]), refresh="--refresh" in sys.argv)
    for topic in SEARCHES:
        group = [s for s in stories if s["topic"] == topic]
        print(f"\n{topic.upper()}: {len(group)} stories")
        for s in group:
            print(f"  - {s['title'][:95]}  ({s['words']} words, {urlparse(s['url']).netloc})")
