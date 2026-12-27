"""Заменяет термины из terms_map.json в data/raw/ и пишет knowledge_base/."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
KB_DIR = ROOT / "knowledge_base"
MAP_FILE = ROOT / "terms_map.json"

YEAR_SHIFT = 400

# абзацы и слова про создание сериала, они выдают источник
BEHIND_THE_SCENES = re.compile(r"(?m)^(?:Farnsworth's name comes from|Specifically, jokes were made) .*\n+| off-stage")


def shift_years(text: str) -> str:
    def century(match: re.Match) -> str:
        number = int(match[1]) + YEAR_SHIFT // 100
        last = "th" if 10 < number % 100 < 14 else {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
        return f"{number}{last}"

    text = re.sub(r"(?<![\w.,#])(?<![A-Za-z]-)(1[89]\d\d|2\d{3}|30\d\d)(?=s?\b)(?![,.]\d)",
                  lambda m: str(int(m[1]) + YEAR_SHIFT), text)
    text = re.sub(r"\b(\d\d)(?:st|nd|rd|th)(?=[ -](?:(?:and|or) \d\d(?:st|nd|rd|th) )?[Cc]entur)", century, text)
    return re.sub(r"\b[Tt]wentieth([ -][Cc]entury)", r"twenty-fourth\1", text)


def build_pattern(terms: dict[str, str]) -> re.Pattern:
    # длинные термины первыми, чтобы "New New York" не заменился по частям
    keys = sorted(terms, key=len, reverse=True)
    body = "|".join(re.escape(k) for k in keys)
    return re.compile(rf"(?:\b(?P<art>[Aa]n?) )?(?<!\w)(?P<term>{body})(?P<pl>s?)(?!\w)")


def apply(text: str, terms: dict[str, str], pattern: re.Pattern) -> str:
    def sub(match: re.Match) -> str:
        new = terms[match["term"]] + match["pl"]
        if not match["art"]:
            return new
        article = match["art"][0] + ("n" if new[0].lower() in "aeiou" else "")
        return f"{article} {new}"

    return pattern.sub(sub, text)


def main() -> None:
    terms = json.loads(MAP_FILE.read_text(encoding="utf-8"))
    pattern = build_pattern(terms)
    sources = sorted(RAW_DIR.glob("*.md"))
    if not sources:
        raise SystemExit("data/raw пуст, сначала запустите download_pages.py")

    KB_DIR.mkdir(exist_ok=True)
    for old in KB_DIR.glob("*.md"):
        old.unlink()
    for source in sources:
        text = BEHIND_THE_SCENES.sub("", source.read_text(encoding="utf-8"))
        text = apply(shift_years(text), terms, pattern)
        title = text.splitlines()[0].lstrip("# ")
        name = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")
        target = KB_DIR / f"{name}.md"
        if target.exists():
            raise RuntimeError(f"Два документа с одним именем: {name}")
        target.write_text(text, encoding="utf-8")

    print(f"Документов: {len(sources)}, терминов в словаре: {len(terms)}")


if __name__ == "__main__":
    main()
