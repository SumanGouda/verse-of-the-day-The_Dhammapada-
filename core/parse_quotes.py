import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

CHAPTER_RE = re.compile(r"^Chapter\s+([IVXLC]+)\.\s+(.+?)\s*$")
# Matches "5. text" and also combined verses such as "58, 59. text"
VERSE_RE = re.compile(r"^(\d{1,3})(?:\s*,\s*(\d{1,3}))?\.\s+(.*)$")


def roman_to_int(roman: str) -> int:
    values = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
    total = 0
    for i, ch in enumerate(roman):
        if i + 1 < len(roman) and values[ch] < values[roman[i + 1]]:
            total -= values[ch]
        else:
            total += values[ch]
    return total


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def parse(text: str) -> list[dict]:
    # Ignore the Gutenberg header and license footer if they are present
    start = re.search(r"\*\*\* START OF .*?\*\*\*", text)
    if start:
        text = text[start.end():]
    end = re.search(r"\*\*\* END OF ", text)
    if end:
        text = text[:end.start()]

    chapters: list[dict] = []
    chapter = None
    verse = None          # verse currently being built
    last_number = 0       # last verse number accepted (end of a combined verse)

    def finish_verse():
        nonlocal verse
        if verse and chapter is not None:
            verse["text"] = clean(verse["text"])
            chapter["verses"].append(verse)
        verse = None

    for line in text.splitlines():
        line = line.strip()

        # A blank line ends the current verse
        if not line:
            finish_verse()
            continue

        # New chapter heading
        m = CHAPTER_RE.match(line)
        if m:
            finish_verse()
            chapter = {
                "chapter_number": roman_to_int(m.group(1)),
                "title": m.group(2).rstrip("."),
                "verses": [],
            }
            chapters.append(chapter)
            continue

        # New verse: only accept the next expected number, so a stray
        # "5. " inside a sentence is never mistaken for a verse
        m = VERSE_RE.match(line)
        if m and chapter is not None:
            first = int(m.group(1))
            last = int(m.group(2)) if m.group(2) else first
            if first == last_number + 1 and last in (first, first + 1):
                finish_verse()
                last_number = last
                verse = {
                    "verse_number": first,
                    "verse_label": f"{first}-{last}" if last != first else str(first),
                    "text": m.group(3),
                }
                continue

        # Otherwise it is a continuation of the current verse
        if verse is not None:
            verse["text"] += " " + line

    finish_verse()

    # Drop chapters with no verses (e.g. entries from a table of contents)
    return [c for c in chapters if c["verses"]]


def check_sequence(chapters: list[dict]) -> list[str]:
    """Return a list of problems found in the verse numbering."""
    problems = []
    expected = 1
    for c in chapters:
        for v in c["verses"]:
            if v["verse_number"] != expected:
                problems.append(
                    f"Chapter {c['chapter_number']}: expected verse {expected}, "
                    f"found {v['verse_number']}"
                )
            last = int(v["verse_label"].split("-")[-1])
            expected = last + 1
    return problems


def main(src_file: str | Path, destination: str | Path, translation: str):
    source = Path(src_file)
    dest = Path(destination)

    if not source.is_file():
        raise FileNotFoundError(f"Input file not found: {source}")
    if dest.suffix.lower() != ".json":
        raise ValueError("Destination file must be a .json file.")
    dest.parent.mkdir(parents=True, exist_ok=True)

    chapters = parse(source.read_text(encoding="utf-8"))

    data = {
        "book": "The Dhammapada",
        "translation": translation,
        "chapters": chapters,
    }
    dest.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    # Summary and sanity checks
    # Count verses by the numbers they cover, since "58-59" covers two verses
    total = sum(
        int(v["verse_label"].split("-")[-1]) - v["verse_number"] + 1
        for c in chapters
        for v in c["verses"]
    )
    entries = sum(len(c["verses"]) for c in chapters)
    print(f"Chapters: {len(chapters)}  |  Entries: {entries}  |  Verses covered: {total}")
    for c in chapters:
        first = c["verses"][0]["verse_label"].split("-")[0]
        last = c["verses"][-1]["verse_label"].split("-")[-1]
        print(f"  Chapter {c['chapter_number']:>2}: {c['title']:<28} "
              f"verses {first}-{last} ({len(c['verses'])} entries)")

    problems = check_sequence(chapters)
    for p in problems:
        print(f"Warning: {p}")
    if total != 423:
        print(f"Warning: expected 423 verses but found {total}. Check the output.")
    elif not problems:
        print("All 423 verses found, numbering is continuous.")
    print(f"Saved {dest}")


if __name__ == "__main__":
    main(
        BASE_DIR / "data" / "the_dhammapada.txt",
        BASE_DIR / "data" / "quotes.json",
        translation="F. Max Müller (1881)",
    )
