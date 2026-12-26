"""Консольный RAG-бот. Запуск: python scripts/bot.py"""
import sys

from rag import RagBot

EXIT = {"выход", "exit", "quit"}


def reply(bot: RagBot, query: str) -> str:
    try:
        return bot.answer(query)
    except RuntimeError as err:
        sys.exit(str(err))


def main() -> None:
    bot = RagBot()
    if len(sys.argv) > 1:
        for query in sys.argv[1:]:
            print(f"Вопрос: {query}")
            print(reply(bot, query))
            print()
        return

    print('Задайте вопрос. Пустая строка или "выход" - конец.')
    while True:
        try:
            query = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not query or query.lower() in EXIT:
            break
        print(reply(bot, query))
        print()


if __name__ == "__main__":
    main()
