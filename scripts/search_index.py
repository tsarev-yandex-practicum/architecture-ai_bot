"""Поиск по индексу. Запуск: python scripts/search_index.py "вопрос" """
import json
import sys
from pathlib import Path

import faiss
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parent.parent
INDEX_DIR = ROOT / "index"
INDEX_FILE = INDEX_DIR / "faiss.index"
CHUNKS_FILE = INDEX_DIR / "chunks.json"
MODEL = "BAAI/bge-m3"


def load_model() -> SentenceTransformer:
    return SentenceTransformer(MODEL)


class Searcher:
    def __init__(self) -> None:
        self.model = load_model()
        self.index = faiss.read_index(str(INDEX_FILE))
        self.chunks = json.loads(CHUNKS_FILE.read_text(encoding="utf-8"))

    def search(self, query: str, k: int = 4) -> list[dict]:
        vector = self.model.encode([query], normalize_embeddings=True)
        scores, ids = self.index.search(vector, k)
        return [{**self.chunks[i], "score": float(s)} for s, i in zip(scores[0], ids[0]) if i >= 0]


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit('Нужен вопрос: python scripts/search_index.py "вопрос"')
    searcher = Searcher()
    for query in sys.argv[1:]:
        print(f"Запрос: {query}\n")
        for chunk in searcher.search(query):
            place = f"{chunk['source']}, символы {chunk['start']}-{chunk['end']}"
            print(f"[{chunk['score']:.3f}] {chunk['id']} ({place})")
            print(f"{' '.join(chunk['text'].split())[:300]}...\n")


if __name__ == "__main__":
    main()
