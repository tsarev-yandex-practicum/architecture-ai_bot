"""Скачивает статьи с The Infosphere в data/raw/."""
import re
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

API = "https://theinfosphere.org/api.php"
RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
MAX_WORDS = 1200
STOP_SECTIONS = {
    "additional info", "additional information", "production", "reception", "references",
    "notes", "notes and references", "see also", "image gallery", "episode credits",
    "external links", "appearances", "known filmography",
}

PAGES = [
    "Philip J. Fry", "Turanga Leela", "Bender Bending Rodriguez", "Hubert J. Farnsworth",
    "Zoidberg", "Amy Wong", "Hermes Conrad", "Zapp Brannigan", "Kif Kroker", "Nibbler", "Mom",
    "Lrrr", "Scruffy", "Calculon", "Roberto", "Robot Devil", "Ogden Wernstrom", "Flexo",
    "Cubert Farnsworth", "Dwight Conrad", "Yancy Fry, Jr.", "Seymour",
    "New New York", "Omicron Persei 8", "Decapod 10", "Amphibios 9",
    "Planet Express", "Central Bureaucracy", "Applied Cryogenics",
    "Planet Express ship", "Dark matter", "Head in a jar", "Holophonor",
    "Nibblonian", "Decapodian", "Amphibiosan", "Robot", "Mutant",
]

# у эпизодов берём только сюжет
EVENTS = [
    "The Why of Fry", "Roswell That Ends Well", "Jurassic Bark", "Godfellas",
    "Parasites Lost", "The Luck of the Fryrish",
]
STORY_SECTION = "the story"

# выкидываем всё про сам мультсериал
META = re.compile(
    r"\bFuturama\b|\bGroening\b|\bCohen\b|\bepisodes?\b|\bseasons?\b|\bvoiced\b|\bSimpsons\b"
    r"|\bthe series\b|\bthe show\b|\bcommentary\b|\bvideo game\b|\bcomics?\b|\bviewers?\b"
    r"|Obi-Wan|\bDVD\b|\bin the game\b|\bto the right\b|\bprimary character\b|\bmain characters?\b|\bprotagonist\b|\bthe writers\b|\bdeleted scene|\bopening (?:credits|sequence)\b|\bWorlds of Tomorrow\b",
    re.IGNORECASE,
)
EPISODE_CODE = r"(?:\d[A-Z]{2,3}V\d{2}|SABF16|US#\d+|T\d-\d+|M\d+|BBS|BG|T?[Bb]waBB|TBWABB|ItWGY)"
TITLE_REF = re.compile(
    r"\b(?:[Ii]n|[Ff]rom|[Bb]y|[Oo]f|of appearances?|sex|events of|and in|and) \"[A-Z][^\"]+\""
    r"|Bender's Big Score|Bender's Game|The Sting\b|See more asses|\bThe Luck of\b|That Darn Katz"
    r"|\b(?:is|as) a (?:reference|parody|pun|nod)\b|\breferences? to\b|\ba gag\b|\bnamed after\b"
    r"|Near Death-Wish|Anthology of Interest"
)


def fetch_html(title: str) -> tuple[str, str]:
    response = requests.get(
        API,
        params={
            "action": "parse",
            "format": "json",
            "page": title,
            "prop": "text",
            "redirects": 1,
        },
        headers={"User-Agent": "rag-study-project/1.0"},
        timeout=60,
    )
    response.raise_for_status()
    data = response.json()
    if "parse" not in data:
        raise RuntimeError(f"{title}: {data.get('error')}")
    return data["parse"]["title"], data["parse"]["text"]["*"]


def clean_paragraph(text: str) -> str:
    text = re.sub(r'^First Appearance: "[^"]*"(?: \([^)]*\))?\s*', "", text)
    text = re.sub(r"^Name Reference:?.*?Description:?\s*|^[.\s]*Description:?\s*", "", text)
    text = re.sub(rf"\s*\([^()]*\b{EPISODE_CODE}[^()]*\)", "", text)
    text = re.sub(rf"\s*\[[^\[\]]*\b{EPISODE_CODE}[^\[\]]*\]", "", text)
    text = re.sub(r"\s*\[(?:\d+|citation needed|edit)\]", "", text)
    text = text.replace(' in "The Late Philip J. Fry"', "")
    sentences = re.split(r"(?<=[.!?])(?<!\b[A-Z]\.)(?<!\b[DMJS]r\.)(?<!\bMrs\.)\s+(?=[A-Z\"])", text)
    sentences = [re.sub(r'^(?:As \w+ )?[Ii]n "[^"]+"(?: \([^)]*\))?,? ', "", s) for s in sentences]
    sentences = [re.sub(r"^In (?:the|this) (?:first|second)? ?episode, ", "", s) for s in sentences]
    sentences = [re.sub(r',? as \w+ in "[^"]+",?', "", s) for s in sentences]
    sentences = [s[:1].upper() + s[1:] for s in sentences]
    kept = [s for s in sentences if not META.search(s) and not TITLE_REF.search(s)
            and not re.search(rf"\b{EPISODE_CODE}\b", s)]
    return re.sub(r"\s+([,.;])", r"\1", " ".join(kept)).strip()


def html_to_text(html: str, story_only: bool = False) -> str:
    root = BeautifulSoup(html, "html.parser").select_one(".mw-parser-output")
    for tag in root.select("sup, style, script, .mw-editsection"):
        tag.decompose()

    parts: list[str] = []
    words = 0
    in_story = False
    for node in root.find_all(["p", "h2", "h3"], recursive=False):
        text = re.sub(r"\s+", " ", node.get_text()).strip()
        if node.name in ("h2", "h3"):
            text = re.sub(r"^(Act [IV]+):.*", r"\1", text)
            if node.name == "h2":
                if text.lower() in STOP_SECTIONS:
                    break
                in_story = text.lower() == STORY_SECTION
            if story_only and (not in_story or node.name == "h2"):
                continue
            while parts and parts[-1].startswith("#" * int(node.name[1]) + " "):
                parts.pop()
            parts.append(f"{'#' * int(node.name[1])} {text}")
            continue
        if story_only and not in_story:
            continue
        text = clean_paragraph(text)
        if not text:
            continue
        if words and words + len(text.split()) > MAX_WORDS:
            break
        parts.append(text)
        words += len(text.split())

    while parts and parts[-1].startswith("#"):
        parts.pop()
    return "\n\n".join(parts)


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for old in RAW_DIR.glob("*.md"):
        old.unlink()
    for title in PAGES + EVENTS:
        real_title, html = fetch_html(title)
        text = html_to_text(html, story_only=title in EVENTS)
        if not text:
            raise RuntimeError(f"{title}: пустой текст")
        name = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")
        (RAW_DIR / f"{name}.md").write_text(f"# {real_title}\n\n{text}\n", encoding="utf-8")
        print(f"{name}: {len(text.split())} слов ({real_title})")
        time.sleep(0.5)


if __name__ == "__main__":
    main()
