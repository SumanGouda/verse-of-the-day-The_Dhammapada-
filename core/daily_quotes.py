import json
import random
from datetime import date
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
QUOTES_FILE = BASE_DIR / "data" / "quotes.json"


def load_verses(path: Path = QUOTES_FILE) -> list[dict]:
    """Flatten the chapters into one list of verses."""
    if not path.is_file():
        raise FileNotFoundError(f"Quotes file not found: {path}")

    data = json.loads(path.read_text(encoding="utf-8"))
    verses = []
    for chapter in data["chapters"]:
        for verse in chapter["verses"]:
            verses.append({
                **verse,
                "chapter_number": chapter["chapter_number"],
                "chapter_title": chapter["title"],
            })
    return verses


def get_daily_verse(day: date | None = None) -> dict:
    """Return the verse for a given day (default: today).

    The same day always gives the same verse, however many times this runs.
    The verses are put in a fixed shuffled order and walked through one per
    day, so nothing repeats until every verse has been shown once.
    """
    day = day or date.today()
    verses = load_verses()
    order = list(range(len(verses)))
    random.Random(42).shuffle(order)   # fixed seed = same order every run
    return verses[order[day.toordinal() % len(verses)]]


if __name__ == "__main__":
    v = get_daily_verse()
    print(f"\n{v['text']}\n")
    print(f"- Dhammapada {v['verse_label']}, {v['chapter_title']}\n")
