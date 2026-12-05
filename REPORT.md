# Лабораторная работа № 2. Базовый и агентский RAG

## Запуск

```bash
pip install -r requirements.txt
export API_TOKEN=...

python pipeline.py        # корпус (часть 1)
python verify_corpus.py   # проверка SQL и планов в Markdown
python run_base.py        # базовый RAG (часть 2)
python run_agent.py       # агентский RAG (часть 3)
python compare.py         # таблица сравнения
```

## 1. Модели и параметры

- **Энкодер:** `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`
- **Модель генерации:** `qwen3.8-27b`
- **k (top-k векторного поиска):** 5, одинаковый в базовом и агентском режимах
- **Бюджет контекста итогового ответа:** 6000 символов, одинаковый в обоих режимах
- **Лимит шагов агента:** 8 вызовов инструментов на вопрос
- **Лимит grep_corpus:** 20 совпадений
- **Лимит read_file:** 100 строк по умолчанию
- **Температура LLM:** 0

## 2. Разбиение и индексы

Корпус - 13 страниц документации PostgreSQL 17 (разделы 11.1–11.12 и 14.1), сохранён в `corpus_md/` в Markdown, исходный HTML - в `raw_html/`

Построены два разбиения одних и тех же файлов:

| Разбиение | Чанков | Принцип |
|---|---|---|
| структурное | 74 | по заголовкам `#{1,4}`, блок sql не разрывается |
| фиксированное | 114 | окно 1200 символов с перекрытием 200 |

Векторные индексы построены для обоих (FAISS `IndexFlatIP`). Полнотекстовый индекс BM25 построен на структурном разбиении, чтобы номера чанков совпадали с FAISS.

## 3. Результаты обоих режимов на 12 вопросах

| id | тип | базовый | агентский | инструменты агента                                            |
|---|---|---|---|---------------------------------------------------------------|
| q01 | прямой | insufficient_context | answered | search_docs x 1                                               |
| q02 | прямой | insufficient_context | insufficient_context | search_docs x 1, search_fulltext x 1                          |
| q03 | прямой | answered | partial | search_docs x 1, search_fulltext x 1                          |
| q04 | перефраз | answered | answered | search_docs x 1, search_fulltext x 1                          |
| q05 | перефраз | answered | partial | search_docs x 1, search_fulltext x 1, grep x 1, read_file x 1 |
| q06 | перефраз | answered | answered | search_docs x 1, search_fulltext x 1                          |
| q07 | много источников | partial | partial | search_docs x 2, grep x 1, read_file x 1                      |
| q08 | много источников | partial | answered | search_docs x 2, search_fulltext x 1, grep x 1                |
| q09 | много источников | insufficient_context | insufficient_context | search_docs x 2, search_fulltext x 1                          |
| q10 | нет ответа | insufficient_context | insufficient_context | search_docs x 2, search_fulltext x 1                          |
| q11 | нет ответа | insufficient_context | insufficient_context (limit_reached) | search_docs x 2, search_fulltext x 2, grep x 1, list_dir x 2  |
| q12 | нет ответа | insufficient_context | partial | search_docs x 2, grep x 1, list_dir x 1                       |

**Итоги:**

| Режим | answered | partial | insufficient_context | медиана времени, с |
|---|---|---|---|---|
| базовый | 4 | 2 | 6 | 7.33 |
| агентский | 4 | 4 | 4 | 26.97 |

**Использование инструментов агентом (суммарно по 12 вопросам + демо):**

| Инструмент | Вызовов |
|---|---|
| search_docs | 20 |
| search_fulltext | 12 |
| grep_corpus | 16 |
| read_file | 5 |
| list_dir | 10 |

Все пять способов задействованы. Маршрут `list_dir -- read_file` появлялся на q11 и в демонстрационном запросе.

## 4. Один и тот же вопрос в обоих режимах (q01)

**Вопрос:** Какой тип индекса PostgreSQL создаёт по умолчанию?

**Базовый режим:**

- top-5 векторного поиска по исходной формулировке: `f7b95a0e07e5`, `06941dcfbb98`, `3f0322213be5`, `566feda3f056`, `10263af24fce` - ни один не из `11.2-types.md`.
- В контекст попали фрагменты про partial indexes, unique indexes, partial unique constraints.
- Ответ модели: *«Недостаточно контекста: в предоставленных фрагментах не сказано, какой тип индекса PostgreSQL создаёт по умолчанию»*.
- status = `insufficient_context`, validation_ok = true.

**Агентский режим:**

- Модель переформулировала запрос на английский: `search_docs("default index type created by CREATE INDEX")`.
- Возвращён фрагмент `a70020f5bf77` (`docs/indexes/11.2-types.md`, строки 23–52), в котором написано: *«By default, the CREATE INDEX command creates B-tree indexes»*.
- Ответ модели: **«B-tree»**, `source_ids = [a70020f5bf77]`.
- status = `answered`, validation_ok = true.

Фрагмент журнала агента:

```json
{
  "step": 0,
  "tool": "tool_search_docs",
  "args": {"query": "default index type created by CREATE INDEX", "k": 5},
  "ids": ["2a15ee1d71c0", "9bc1c6940fa1", "f806a574dc9b", "1331e8104b9b", "a70020f5bf77"]
}
```


## Артефакты

| Файл | Содержимое                                                                |
|---|---------------------------------------------------------------------------|
| `corpus_md/` | 13 Markdown-файлов документации PostgreSQL 17                             |
| `raw_html/` | 13 исходных HTML                                                          |
| `indexes/chunks_structural.json` | 74 фрагмента: `chunk_id`, `text`, `path`, `start_line`, `end_line`, `url` |
| `indexes/chunks_fixed.json` | 114 фрагментов (для сравнения разбиений)                                  |
| `indexes/chunk_source_map.json` | `(path, start, end) → chunk_id`                                           |
| `indexes/faiss_structural.index` | FAISS, 74 вектора                                                         |
| `indexes/faiss_fixed.index` | FAISS, 114 векторов                                                       |
| `indexes/bm25_corpus.json` | токены и тексты для BM25                                                  |
| `logs/basic.json` | 12 ответов базового режима                                                |
| `logs/agent.json` | 12 ответов агентского режима + журнал шагов                               |
| `logs/agent_demo.json` | демонстрационный маршрут `list_dir -> read_file`                          |