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
