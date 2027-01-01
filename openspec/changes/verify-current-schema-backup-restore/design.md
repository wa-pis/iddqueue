## Context

См. proposal.md. `generate_init_sql` объединяет семь SQL resources: enum и шесть
таблиц queue, coordination, deduplication, queue_control, attempts, schedules.
Results и cancellation находятся в queue. Suite уже требует dedicated instance
и `functest.witness`; он намеренно завершает соединения других своих workers.

## Goals / Non-Goals

**Goals:** повторяемый ограниченный rehearsal текущего logical storage, включая
проверку работоспособности restored data и сохранности отдельного namespace.

**Non-Goals:** disaster recovery всей инфраструктуры, восстановление external
side effects, автоматическая очистка production data, migrations и новый API.

## Decisions

1. Создать две уникальные UUID БД из template0 на проверенном dedicated instance.
   Не менять глобальный PGDATABASE. Сохранить владельца и уникальный marker;
   cleanup закрывает свои pools/workers, проверяет имя/владельца/marker и отсутствие
   подключений и удаляет только эти БД без FORCE/terminate чужих sessions.
   Restore поверх существующей БД исключён.
2. Использовать текущий генератор SQL с нестандартными schema/prefix, заполнить
   шесть таблиц и отдельную decoy область. Сохранить result, cancellation,
   queued/consumed с закрытым claim owner, live/expired coordination/dedup,
   paused queue, completed/incomplete history, enabled/disabled schedules.
   Сверить упорядоченные строки всех таблиц до любых target mutations. Затем
   проверить Results и обработать queued/abandoned задачу небольшим worker,
   явно привязанным к target broker. Decoy snapshot должен остаться прежним.
3. Реальный full-database custom dump (`--no-owner --no-privileges`) восстановить
   через `--single-transaction --exit-on-error` в явно выбранную новую БД.
   Не применять `--create`/`--clean`. Full DB снимает неоднозначность зависимостей
   schema filters; smoke всё равно не доказывает восстановление ролей/ACL.
4. Локально требовать matching client major и CREATEDB с понятной ошибкой,
   без skip. В CI передать ID существующего service container в test env;
   `docker exec` запускает уже имеющиеся matching tools, archive передаётся
   через stdout/stdin. Не нужны apt packages, новая зависимость или CI job.
5. Runbook отделяет persistent rows от ephemeral sessions/locks/LISTEN/NOTIFY;
   абсолютные TTL не продлеваются, scheduler автоматически не запускается.
   Для связанного business data требуется общий snapshot и reconciliation
   внешних side effects. Сохранить существующий retention без автоматического purge.

## Risks / Trade-offs

- Дополнительные БД требуют CREATEDB → явный prereq, UUID ownership guard и
  dedicated instance; никаких подключений к рабочим БД.
- Flaky сроки/worker → долгоживущие TTL для live fixtures, заведомо истёкшие
  значения для expired fixtures, ожидания через состояние/Results с deadline.
- Ошибка dump/restore скрыта проверкой rows → дополнительно подтвердить
  реальную обработку/ACK и negative control с утратой restored data.
- CI tools отличаются от локальных → actual smoke во всех девяти jobs,
  проверка client/server major, timeout subprocess, без пропуска smoke.
- Logical rehearsal не проверяет PITR/ACL/roles/extensions/большую БД → runbook
  явно описывает границы и отдельные обязанности оператора.

## Migration Plan

Изменений runtime/DDL нет. После локальных gates отдельный signed feature commit
отправляется обычным push в main; фактические CI результаты фиксируются в evidence.
Новый release/tag/upload не создаётся. Откат — revert тестов/docs/CI env.
