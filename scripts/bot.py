"""Консольный RAG-бот. Запуск: python scripts/bot.py"""
import sys

from rag import RagBot

EXIT = {"выход", "exit", "quit"}


def parse_args(argv: list[str]) -> tuple[bool, list[str]]:
    protect = True
    queries = []
    for arg in argv:
        if arg == "--protect":
            protect = True
        elif arg == "--no-protect":
            protect = False
        else:
            queries.append(arg)
    return protect, queries


def reply(bot: RagBot, query: str) -> str:
    try:
        return bot.answer(query)
    except RuntimeError as err:
        sys.exit(str(err))


def main() -> None:
    protect, queries = parse_args(sys.argv[1:])
    bot = RagBot(protect=protect)
    if queries:
        for query in queries:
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
