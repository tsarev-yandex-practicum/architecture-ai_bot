"""Режет knowledge_base/ на чанки и строит индекс FAISS."""
import json
import re
import time

import faiss
from langchain_text_splitters import RecursiveCharacterTextSplitter

from search_index import CHUNKS_FILE, INDEX_DIR, INDEX_FILE, MODEL, ROOT, load_model

KB_DIR = ROOT / "knowledge_base"
# в символах, это примерно 200 и 30 слов
CHUNK_SIZE = 1200
CHUNK_OVERLAP = 200
MIN_WORDS = 100


def split_document(path, splitter) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    title = re.match(r"# (.+)", text)[1]
    headers = [(m.start(), m[1]) for m in re.finditer(r"^##+ (.+)$", text, re.MULTILINE)]
    spans = [(d.metadata["start_index"], d.metadata["start_index"] + len(d.page_content))
             for d in splitter.create_documents([text])]
    # короткий хвост приклеивается к предыдущему чанку
    if len(spans) > 1 and len(text[slice(*spans[-1])].split()) < MIN_WORDS:
        _, end = spans.pop()
        spans[-1] = (spans[-1][0], end)

    chunks = []
    for number, (start, end) in enumerate(spans):
        section = [name for position, name in headers if position <= start]
        chunks.append({
            "id": f"{path.stem}-{number}",
            "source": str(path.relative_to(ROOT)),
            "title": title,
            "section": section[-1] if section else "",
            "start": start,
            "end": end,
            "text": text[start:end],
        })
    return chunks


def main() -> None:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=[r"(?<=[.!?])\s+", r"\s+"],
        is_separator_regex=True,
        add_start_index=True,
    )
    files = sorted(KB_DIR.glob("*.md"))
    chunks = [chunk for path in files for chunk in split_document(path, splitter)]

    model = load_model()
    started = time.perf_counter()
    vectors = model.encode(
        [f"{c['title']}. {c['section']}\n{c['text']}" for c in chunks],
        normalize_embeddings=True,
    )
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    seconds = time.perf_counter() - started

    INDEX_DIR.mkdir(exist_ok=True)
    faiss.write_index(index, str(INDEX_FILE))
    CHUNKS_FILE.write_text(json.dumps(chunks, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    words = [len(c["text"].split()) for c in chunks]
    print(f"Модель: {MODEL}, размер вектора: {index.d}, устройство: {model.device}")
    print(f"Документов: {len(files)}, чанков: {index.ntotal}")
    print(f"Слов в чанке: от {min(words)} до {max(words)}, в среднем {sum(words) / len(words):.0f}")
    print(f"Время генерации: {seconds:.1f} с")


if __name__ == "__main__":
    main()
