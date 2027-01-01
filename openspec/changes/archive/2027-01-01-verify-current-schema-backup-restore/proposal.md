## Why

После 0.14.0 roadmap предусматривает небольшой backup/restore rehearsal. Старый
миграционный acceptance проверял upstream fixtures, но в репозитории нет
повторяемого теста восстановления всех нынешних таблиц и обработки оставленной задачи.

## What Changes

- Добавить функциональный smoke с настоящими `pg_dump`/`pg_restore`: две новые
  одноразовые БД, полная текущая схема, непустой prefix и посторонний namespace.
- Проверить точное восстановление данных шести таблиц, Results и повторную
  доставку queued/оставленной consumed задачи через существующий worker.
- Использовать matching tools из уже существующего PostgreSQL service container
  в каждом из девяти CI jobs; локально требовать matching client tools и CREATEDB.
- Написать короткий runbook с безопасным восстановлением в новую БД, retention,
  TTL, ролями/ACL и ограничениями at-least-once; связать с deployment/migration.

## Capabilities

### New Capabilities

Нет. Новый backup API, автоматический purge и механизм репликации не добавляются.

### Modified Capabilities

Нет. `skip_specs: true`: тесты и документация подтверждают существующие контракты
durable delivery, namespace isolation, Results и optional storage. Main specs
и поведение библиотеки остаются прежними.

## Impact

Только функциональные тесты, минимальное подключение matching CI tools,
документация и OpenSpec. Сохраняются Python >=3.10, PostgreSQL >=14, все девять
сочетаний CI, permissions, зависимости, API, DDL, версия, лицензия и upstream credits.
Публикация нового релиза, тег и PyPI upload не входят в задачу.
