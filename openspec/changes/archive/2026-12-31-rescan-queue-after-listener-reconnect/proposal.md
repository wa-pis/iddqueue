## Why

После listener-only disconnect consumer восстанавливает LISTEN, но пропускает
durable scan сообщений, опубликованных во время разрыва. Без следующего
уведомления queued задачи ждут случайного recovery scan. После 0.14.0 это
небольшое исправление доставки полезнее расширения API или матрицы поддержки.

## What Changes

- После смены LISTEN-сессии проверить очередь до ожидания новых уведомлений;
  при непустом результате сразу продолжить обычный authoritative claim.
- Проверить gap без следующего NOTIFY и без случайного scan, сохранение
  активной consume-сессии/locks и обычный idle wait при пустой очереди.
- Актуализировать roadmap: текущая малая задача, несколько следующих
  проверяемых приоритетов и явное отделение исторических планов.
- Сохранить публичный API, at-least-once, схему, зависимости, Python3.10+
  и все девять сочетаний CI; новый выпуск не публикуется.

## Capabilities

### New Capabilities

Нет.

### Modified Capabilities

- `postgres-consumer-consistency`: после восстановления listener consumer
  сверяет durable queue до ожидания новых hints, сохраняя processing locks.

## Impact

Один путь PostgresConsumer в broker.py, unit/functional regressions,
небольшие пояснения эксплуатации, CHANGELOG Unreleased и OpenSpec.
DDL, новые обязательные зависимости, версия пакета, publisher и release assets
не меняются. Лицензия и credits upstream сохраняются.
