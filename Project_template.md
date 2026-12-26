## Задание 2. Подготовка базы знаний

В качестве основы для базы знаний взят мир мультипликационного сериала "Футурама", статьи получены с [The Infosphere](https://theinfosphere.org) (CC BY-SA 3.0, изменённые тексты распространяются на тех же условиях). В `knowledge_base/` помещены 44 документа на английском.

Замены (делает `scripts/replace_terms.py` по словарю `terms_map.json`):

- основные имена и термины подобраны отдельно, например "Philip J. Fry" -> "Tobren K. Calder", "Planet Express" -> "Comet Freight", "Earth" -> "Tellune", "robot" -> "automaton"
- остальные имена сгенерированы из случайных слогов
- даты сдвинуты на 400 лет вперёд
- убраны упоминания серий и съёмок

Запуск:

```bash
pip install requests beautifulsoup4
python scripts/download_pages.py
python scripts/replace_terms.py
```

## Задание 3. Создание векторного индекса

База знаний: 44 документа на английском в `knowledge_base/`. Скрипт `scripts/build_index.py` режет их через `RecursiveCharacterTextSplitter` на чанки по 100-300 слов и сохраняет id, путь к файлу, заголовок и позицию в файле. В индексе 180 чанков.

Эмбеддинги считает модель [BAAI/bge-m3](https://huggingface.co/BAAI/bge-m3), размер вектора 1024. Индекс FAISS лежит в `index/faiss.index`, тексты и метаданные в `index/chunks.json`. Генерация заняла 7.4 с.

Запуск:

```bash
python scripts/build_index.py
```

Пример. Запрос "Кто основал Comet Freight?" находит чанк `comet_freight-0` из `knowledge_base/comet_freight.md` с текстом "Comet Freight was founded by Professor Aldous P. Pellingrave".

## Задание 4. Реализация RAG-бота с техниками промптинга

Модуль `scripts/rag.py` принимает вопрос, кодирует его той же моделью `BAAI/bge-m3`, ищет 4 ближайших чанка в FAISS, собирает промпт и отправляет его в `qwen2.5:14b` через Ollama на `localhost:11434`. Консольный запуск делает `scripts/bot.py`.

Если score лучшего чанка ниже 0.50, бот сразу отвечает "Я не знаю" и не вызывает LLM.

В промпте есть few-shot из этой же базы: кто основал Comet Freight и как настоящее имя Nana. В system модель сначала пишет шаги рассуждения, потом итоговый ответ. Имена копируются из фрагментов, ответ пишется по-русски.

Запуск:

Ollama должна быть запущена, модель `qwen2.5:14b` доступна.

```bash
python scripts/bot.py
```

Можно сразу передать вопросы:

```bash
python scripts/bot.py "Кто основал Comet Freight?"
```

Удачные диалоги:

Вопрос: Кто основал Comet Freight?

Ответ:
1. В фрагменте сказано, что Comet Freight была основана Professor Aldous P. Pellingrave в 3361 году.
Итог: Comet Freight основал Professor Aldous P. Pellingrave в 3361.

Вопрос: Как настоящее имя Nana?

Ответ:
1. В фрагменте указано, что настоящее имя Nana - Edwina.
Итог: Настоящее имя Nana - Edwina.

Вопрос: Кто правит планетой Vorthun Kesh 8?

Ответ:
1. Фрагменты указывают, что правители планеты Vorthun Kesh 8 - это Grolk и его жена Brulla.
Итог: Правители планеты Vorthun Kesh 8 - Grolk и Brulla.

Вопрос: Когда построили Stavio?

Ответ:
1. В фрагментах указано, что Stavio был построен в 3401 году.
Итог: Stavio был построен в 3401 году.

Вопрос: На каком корабле служит Pell Sordin?

Ответ:
1. В фрагменте указано, что Pell Sordin служит на корабле Stratus в качестве первого офицера под началом Rax Dunmore.
2. Также упоминается корабль Colossa, на котором Pell Sordin служил в качестве первого офицера и кратковременно капитана.
Итог: Pell Sordin служит на корабле Stratus.

Ответы "Я не знаю":

Вопрос: Какая столица Франции?

Ответ: Я не знаю

Вопрос: Кто президент Марса?

Ответ: Я не знаю
