"""RAG: поиск чанков, промпт и ответ LLM."""
import requests

from search_index import Searcher

LLM_URL = "http://localhost:11434/api/chat"
LLM_MODEL = "qwen2.5:14b"
TOP_K = 4
# на тестах вопросы из базы дали score от 0.531, вне базы до 0.436
MIN_SCORE = 0.50
UNKNOWN = "Я не знаю"

SYSTEM = """Ты помощник по базе знаний вымышленного мира.
Отвечай только по найденным фрагментам. Не используй знания вне контекста.
Если во фрагментах нет ответа, напиши: Я не знаю.
Если вопрос просит перечислить людей, должности или правителей, назови всех, кого фрагменты прямо указывают.
Сначала коротко запиши шаги рассуждения, потом дай итоговый ответ.
Ответ пиши по-русски.
Имена людей, планет, компаний, кораблей и другие собственные названия копируй из фрагментов без изменений.
Пиши Grolk, Brulla, Tellune, Comet Freight. Не переводи их на русский и не пиши кириллицей.
Не смешивай алфавиты внутри одного имени. Если во фрагменте имя Grolk, пиши только Grolk."""

FEW_SHOT = """Примеры:

Вопрос: Кто основал Comet Freight?
Фрагменты:
[1] Comet Freight was founded by Professor Aldous P. Pellingrave as a method of funding his research in 3361.
Ответ:
1. В фрагменте сказано, что компанию основал Professor Aldous P. Pellingrave.
2. Год основания - 3361.
Итог: Comet Freight основал Professor Aldous P. Pellingrave в 3361.

Вопрос: Как настоящее имя Nana?
Фрагменты:
[1] Nana, real name Edwina, is an elderly woman and the owner and CEO of NanaCorp.
Ответ:
1. В фрагменте сказано: Nana, real name Edwina.
Итог: Настоящее имя Nana - Edwina."""


def format_chunks(chunks: list[dict]) -> str:
    parts = []
    for number, chunk in enumerate(chunks, start=1):
        parts.append(f"[{number}] {chunk['id']} ({chunk['source']})\n{chunk['text']}")
    return "\n\n".join(parts)


def build_messages(query: str, chunks: list[dict]) -> list[dict]:
    user = (
        f"{FEW_SHOT}\n\n"
        f"Вопрос: {query}\n"
        f"Фрагменты:\n{format_chunks(chunks)}\n"
        f"Имена оставь как во фрагментах.\n"
        f"Ответ:"
    )
    return [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": user},
    ]


def ask_llm(messages: list[dict]) -> str:
    try:
        response = requests.post(
            LLM_URL,
            json={
                "model": LLM_MODEL,
                "messages": messages,
                "stream": False,
                "options": {"temperature": 0},
            },
            timeout=120,
        )
        response.raise_for_status()
        return response.json()["message"]["content"].strip()
    except requests.ConnectionError as err:
        raise RuntimeError(
            "Ollama не отвечает на localhost:11434. Запустите Ollama и повторите вопрос"
        ) from err
    except requests.Timeout as err:
        raise RuntimeError("Ollama не ответила за 120 с") from err
    except requests.HTTPError as err:
        raise RuntimeError(f"Ollama вернула ошибку: {err}") from err
    except (KeyError, ValueError) as err:
        raise RuntimeError("Ollama вернула неожиданный ответ") from err


class RagBot:
    def __init__(self) -> None:
        self.searcher = Searcher()

    def retrieve(self, query: str) -> list[dict]:
        return self.searcher.search(query, k=TOP_K)

    def answer(self, query: str) -> str:
        chunks = self.retrieve(query)
        if not chunks or chunks[0]["score"] < MIN_SCORE:
            return UNKNOWN
        return ask_llm(build_messages(query, chunks))
