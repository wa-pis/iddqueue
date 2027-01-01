## Why

После UUID startup scan два A/B показали снижение median следующих499 claim/ACK
на11.16% и5.04%. Предыдущий эксперимент измерял итоговый эффект, но не отделял
seed-induced dirty-buffer/checkpoint/TOAST состояние от стоимости consumer.
Нужно установить причину контролями и исправлять только подтверждённый дефект.

## What Changes

- Добавить bounded opt-in контроль предыдущего A/B с теми же данными, реальным
  consumer/claim/ACK, свежими children и отдельными timestamp/statistics windows.
- Проверить исходное dirty состояние против завершённого CHECKPOINT до sample,
  равного прогрева целевых payload и, при необходимости, resident-buffer контроля.
- Сохранить исходные результаты, paired comparisons, все samples/outliers и
  прямые диагностические свидетельства; не объявлять корреляцию причиной.
- Устранить минимальным совместимым изменением подтверждённую runtime регрессию.
  Если источник — метод замера, исправить инструмент/описание без ненужной правки
  runtime и прямо зафиксировать, что runtime регрессия не подтверждена.
- Пройти проверки, независимое review и фактический CI; отдельный commit/push
  main и OpenSpec closeout без релиза.

## Capabilities

### New Capabilities

Нет. Контроль измерений не вводит performance SLA или публичный API.

### Modified Capabilities

Нет. `skip_specs: true`: contracts authoritative claim, legacy hints,
LISTEN/reconnect, session locks, retry/cancellation/DQ сохраняются.

## Impact

Benchmark tooling/tests/docs и условная минимальная совместимая внутренняя
правка только по causal evidence. Без DDL/dependencies/support/matrix/version
изменений, production tuning, отключения durability или новых крупных features.
Лицензия/credits сохраняются; release/tag/PyPI upload не выполняются.
