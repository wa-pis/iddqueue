## Why

Roadmap после 0.14.0 предусматривает измерение памяти и времени до первого
задания на большой очереди. Сейчас FETCH_PENDING материализует полные сообщения,
хотя authoritative claim затем повторно читает payload. Стоимость не измерена;
старый perf.py смешивает producers/workers и не отвечает на этот вопрос.

## What Changes

- Добавить отдельный opt-in benchmark на dedicated PostgreSQL: сравнить full
  message и ID-only projection при одинаковом consumer/claim/ACK и данных.
- Записать воспроизводимые размеры, raw samples, RSS, first-claim latency,
  claim/ACK throughput, median/range и границы измерений.
- Только при заранее определённой измеримой пользе заменить одну проекцию
  FETCH_PENDING на JSON с message_id; сохранить filters, claim, locks и notify.
- Закрепить startup scan регрессиями, обновить performance docs/roadmap и
  actual OpenSpec evidence, пройти локальные gates и девять CI сочетаний.

## Capabilities

### New Capabilities

Нет. Новый scheduler, backend API или performance SLA не вводится.

### Modified Capabilities

Нет. `skip_specs: true`: внутренние scan hints не меняют существующие
authoritative claim, legacy hints, namespace/DQ isolation и reconnect contracts.

## Impact

Opt-in benchmark, небольшие regression tests/docs и условная замена одного
SQL expression в broker.py. Без pagination/deque/index/DDL, новых зависимостей,
изменений public API, Python/PostgreSQL support, версии или CI matrix.
Лицензия/credits сохраняются; новый release/tag/PyPI upload не выполняется.
