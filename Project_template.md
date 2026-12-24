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
