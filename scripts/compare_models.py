"""Сравнивает модели эмбеддингов на вопросах с известным ответом."""
import json
import time

import faiss
from sentence_transformers import SentenceTransformer

from search_index import CHUNKS_FILE, ROOT

LOG_FILE = ROOT / "logs" / "compare_models.md"
TOP_K = (1, 4, 6)

# модель, префикс документа, префикс запроса
MODELS = [
    ("sentence-transformers/all-MiniLM-L6-v2", "", ""),
    ("BAAI/bge-base-en-v1.5", "", "Represent this sentence for searching relevant passages: "),
    ("intfloat/multilingual-e5-base", "passage: ", "query: "),
    ("BAAI/bge-m3", "", ""),
]

# вопрос на английском, вопрос на русском, фраза из чанка с ответом
QUESTIONS = [
    ("Who founded Comet Freight?", "Кто основал Comet Freight?",
     "Comet Freight was founded by"),
    ("Who rules the planet Vorthun Kesh 8?", "Кто правит планетой Vorthun Kesh 8?",
     "The rulers of the planet are Grolk"),
    ("What was umbral ore used for?", "Для чего использовали umbral ore?",
     "widely used as starship fuel"),
    ("What is Nana's real name?", "Как на самом деле зовут Nana?",
     "real name Edwina"),
    ("How does Torqo look different from Krusk?", "Чем Torqo внешне отличается от Krusk?",
     "metal goatee"),
    ("When was Stavio built?", "Когда построили Stavio?",
     "He was built in 3401"),
    ("When did Calder adopt his dog?", "Когда Calder взял собаку?",
     "adopted him in August 2397"),
    ("What does the flag of Chelix 10 look like?", "Как выглядит флаг Chelix 10?",
     "The flag of Chelix 10 is red"),
    ("When was the Grand Registry established?", "Когда основали Grand Registry?",
     "first established in 2559"),
    ("What year was Osric Arkwell born?", "В каком году родился Osric Arkwell?",
     "Osric was born in 3389"),
    ("On which ship does Pell Sordin serve?", "На каком корабле служит Pell Sordin?",
     "serving aboard the Stratus"),
    ("What kind of instrument is the Lumiphone?", "Что за инструмент Lumiphone?",
     "combination between an oboe"),
    ("What is Nyra's position on the ship?", "Какая должность у Nyra на корабле?",
     "position of the ship's captain"),
    ("What is Lissa Vong a doctor of?", "В какой области докторская степень у Lissa Vong?",
     "Doctor of Applied Physics"),
]


def main() -> None:
    chunks = json.loads(CHUNKS_FILE.read_text(encoding="utf-8"))
    for *_, phrase in QUESTIONS:
        if not any(phrase in c["text"] for c in chunks):
            raise ValueError(f"Нет чанка с фразой: {phrase}")

    log = ["# Сравнение моделей эмбеддингов", "",
           f"Чанков: {len(chunks)}, вопросов: {len(QUESTIONS)} на каждом языке. "
           "В ячейках - сколько раз чанк с ответом попал в первые k результатов", "",
           "| Модель | Размер | Индексация, с | "
           + " | ".join(f"{lang}, k={k}" for lang in ("англ.", "рус.") for k in TOP_K) + " |",
           "|---" * (3 + 2 * len(TOP_K)) + "|"]
    misses = []
    for name, passage, query in MODELS:
        model = SentenceTransformer(name)
        model.encode(["warm up"])
        started = time.perf_counter()
        vectors = model.encode(
            [f"{passage}{c['title']}. {c['section']}\n{c['text']}" for c in chunks],
            normalize_embeddings=True)
        seconds = time.perf_counter() - started
        index = faiss.IndexFlatIP(vectors.shape[1])
        index.add(vectors)

        cells = []
        for lang in (0, 1):
            asked = model.encode([query + q[lang] for q in QUESTIONS], normalize_embeddings=True)
            _, ids = index.search(asked, max(TOP_K))
            for k in TOP_K:
                hits = [any(q[2] in chunks[i]["text"] for i in row[:k])
                        for q, row in zip(QUESTIONS, ids)]
                cells.append(f"{sum(hits)}/{len(hits)}")
            misses += [f"- {name}: {q[lang]}" for q, hit in zip(QUESTIONS, hits) if not hit]
        log.append(f"| {name} | {index.d} | {seconds:.1f} | " + " | ".join(cells) + " |")
        print(log[-1])

    log += ["", f"## Не нашли в первых {max(TOP_K)}", ""] + (misses or ["Таких нет"])
    LOG_FILE.parent.mkdir(exist_ok=True)
    LOG_FILE.write_text("\n".join(log) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
