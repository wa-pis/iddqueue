## Why

Предыдущие A/B показали большой разброс короткого окна claim/ACK, перенос I/O
между фазами и переменную стоимость WAL; точная причина исторических5–11%
не установлена. Нужен свежий A/A одновременно с A/B, чтобы оценить различия,
возникающие без изменения projection, и пределы различимости эффекта UUID.

## What Changes

- Добавить bounded opt-in A/A-контроль на существующих benchmark helpers:
  UUID/UUID, full/full и full/UUID с явным разделением arm label и реального SQL.
- Заранее зафиксировать протокол, чередование сравнений, counterbalanced repeats,
  исключённые warmups, расчёты и критерии вывода; не сравнивать свежий A/A только
  с историческим A/B из другого времени.
- Отделить непрерывные timings от отдельных intrusive I/O diagnostics.
  Сохранить одинаковые реальные claim/ACK, ordered traces и durability.
- Показать фактический A/A-разброс и WAL/relation I/O по фазам; не выдавать
  корреляцию, вычитание WAL time или малую выборку за чистый causal UUID effect.
- Добавить регрессии инструмента, сохранить все raw/outliers и обновить
  performance docs/roadmap/OpenSpec по фактически выполненным проверкам.
- Отдельный feature commit/push main, actual CI и архивирование без релиза.

## Capabilities

### New Capabilities

Нет. Инструмент измерения не добавляет public API или performance SLA.

### Modified Capabilities

Нет. `skip_specs: true`: runtime и прежние contracts хранения, доставки,
LISTEN/NOTIFY, session locks, retry/cancellation/Results не меняются.

## Impact

Только opt-in tooling/tests/docs и OpenSpec. Сохраняются исходные benchmark
scripts/raw, runtime, DDL, зависимости, версия, лицензия и девять сочетаний CI.
Отдельный fresh PostgreSQL19 обязателен. Production tuning, отключение durability,
новая архитектура, release/tag/PyPI upload в scope не входят.
