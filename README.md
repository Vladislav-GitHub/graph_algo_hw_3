# Домашнее задание 3 — Push-Relabel

## Состав проекта

- `push_relabel.py` — реализация Push-Relabel с переключаемыми эвристиками.
- `benchmark.py` — замеры на графах из `tests/`, проверка ответов из `answers.json`, запись CSV.
- `generate_custom.py` — генератор собственного семейства графов.
- `benchmark_custom.py` — замеры на собственных графах.
- `plot_results.py` — построение графиков из CSV.
- `combine_results.py` — объединение публичных и собственных замеров.
- `make_report.py` — сборка PDF-отчёта из графиков.
- `tests/` — исходные открытые тесты и `answers.json`.
- `results.csv`, `custom_results.csv` — результаты замеров.
- `report.pdf`, `plots/` — отчёт и графики.

## Запуск

Нужен Python 3.10+. Для графиков и PDF:

```bash
pip install -r requirements.txt
```

Полный набор запусков на публичных тестах:

```bash
python benchmark.py --tests tests --out results.csv --timeout 60
```

`--timeout` задаёт максимальное время одного запуска в секундах. Если вариант не укладывается в лимит, он останавливается, а в CSV записывается статус timeout. Для запуска только отдельных конфигураций или семейств:

```bash
python benchmark.py --tests tests --configs FIFO FIFO+GR HL+GR+Gap
python benchmark.py --tests tests --families ac vision_grid --configs FIFO FIFO+GR HL+GR+Gap
```

Недостающие конфигурации измерялись отдельным запуском (`--out` каждый раз перезаписывается, поэтому нужен другой файл):

python benchmark.py --tests tests --out results_rest.csv --timeout 60 --configs FIFO+Gap HL HL+GR

Построение графиков и отчёта:

```bash
python combine_results.py
python plot_results.py results_all.csv --out plots
python make_report.py
```

Собственные графы:

```bash
python generate_custom.py -n 2048 --seed 7 --out custom_graph.txt
python benchmark_custom.py --sizes 256 512 1024 2048 4096 --out custom_results.csv
```

## Реализации

| Имя | Конфигурация |
|---|---|
| `FIFO` | Базовый FIFO Push-Relabel |
| `FIFO+GR` | FIFO + Global relabeling |
| `FIFO+Gap` | FIFO + Gap relabeling |
| `HL` | Highest-label |
| `HL+GR` | Highest-label + Global relabeling |
| `HL+GR+Gap` | Highest-label + Global relabeling + Gap relabeling |

Global relabeling запускается после примерно `2E + V` единиц работы по рёбрам. `Global relabeling` выполняет BFS от стока по обратным рёбрам остаточной сети. `Gap relabeling` использует количество вершин на каждом уровне и множества вершин по высотам, чтобы не сканировать весь граф при каждом gap-событии. При всех активных вершинах с высотой не меньше `V` алгоритм завершает работу и возвращает `excess[t]`.

Время `time_ms` включает построение остаточной сети и сам алгоритм, но не чтение и разбор файла. Счётчик `pushes` включает начальное насыщение рёбер из истока. `relabels` не включает Global и Gap relabeling.

## Состояние замеров

Всего 144 запуска на публичных тестах (24 графа × 6 конфигураций): 132 завершились за 60 секунд, 12 остановлены по таймауту. Во всех завершённых случаях ответ совпал с `answers.json`. Завершено по конфигурациям: FIFO - 18 из 24, FIFO+GR - 23, FIFO+Gap - 24, HL - 21, HL+GR - 24, HL+GR+Gap - 22. Запуски, не уложившиеся в минуту, не включены в графики:

- FIFO: `ac/n1024`, `genrmf_long/n8192`, `genrmf_long/n16384`, `rlg_wide/n4096`, `rlg_wide/n8192`, `rlg_wide/n16384`;
- HL: `genrmf_long/n8192`, `genrmf_long/n16384`, `rlg_wide/n16384`;
- FIFO+GR: `ak/n16384`;
- HL+GR+Gap: `ak/n8192`, `ak/n16384`.

Их можно повторить с большим `--timeout`. Каждый замер выполнен один раз, поэтому небольшие различия во времени (десятки процентов) могут быть шумом.

Собственный граф (`generate_custom.py`) - узкий путь от `s` к `t` и большая «мёртвая» компонента: сильно связный клубок (двунаправленное кольцо плюс случайные рёбра), достижимый из `s`, но без пути к `t`. Без эвристик избыток потока циркулирует внутри клубка, пока высоты не дорастут до |V|, поэтому число Relabel у FIFO растёт примерно квадратично. Global relabeling обнаруживает недостижимость клубка одним обратным BFS от стока, и обычных Relabel не остаётся совсем.