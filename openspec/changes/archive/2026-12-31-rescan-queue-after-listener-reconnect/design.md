## Context

Base main 735c8cd чистый, 0.14.0 опубликован; активных changes нет.
См. proposal.md. Проверка кода и независимое воспроизведение без БД подтвердили:
get_listen_conn заменяет мёртвую сессию, а poll_for_notify затем ждёт только
новые hints. __next__ выполняет initial scan лишь при исходном None.

PostgreSQL рекомендует сначала committed LISTEN, затем проверку состояния
в новой транзакции: [официальный LISTEN](https://www.postgresql.org/docs/19/sql-listen.html).
get_listen_conn уже использует autocommit, fetch_pending_notifies читает durable
очередь; повторное использование этих путей сохраняет существующие гарантии.

## Goals / Non-Goals

**Goals:** закрыть gap после listener-only reconnect небольшим изменением;
доказать red/green регрессией отсутствие зависимости от следующего NOTIFY.

**Non-Goals:** reconnect всей инфраструктуры, новый API/retry policy, DDL,
зависимости, сокращение матрицы, оптимизация больших очередей или новый релиз.

## Decisions

- Сравнивать прежнюю и полученную LISTEN-сессию внутри poll_for_notify.
  При смене выполнить существующий durable scan после LISTEN. При найденных
  hints вернуться к обычному claim без idle wait, при пустом результате ждать
  на актуальной listener-сессии. Не добавлять state machine, таймер или health
  check на каждую дополнительную итерацию; SQL scan нужен только при смене.
- Не трогать consume-сессию, in_processing, prefetch, advisory locks и SQL
  claim. Повторные hints безопасно проходят существующий authoritative claim.
- Unit tests закрепляют steady/replaced/empty пути и актуальный listener при
  повторном восстановлении во время scan. PostgreSQL regression завершает
  только listener PID, подтверждает OperationalError старой сессии, отправляет
  gap message и отключает random scan. Проверить normal/DQ, активный lock и
  отдельный namespace; никакие sleeps не служат условием готовности.
- Новый собственный PostgreSQL 19 и fresh Python3.15/3.10; exact locked checks,
  full release gates и аудит. После feature push проверить все 9 CI jobs/Docs.
  Один feature commit включает runtime/tests/docs/roadmap/OpenSpec; последующий
  архивный docs commit фиксирует фактический remote CI отдельно.

## Risks / Trade-offs

- Новое уведомление пересекается со scan → LISTEN до SELECT, дубликаты hints
  допустимы; durable claim остаётся authoritative.
- Пока восстанавливается listener снова теряется соединение → использовать
  актуальную сессию после scan; ошибки идут прежним путём Dramatiq, без новых
  гарантий фиксированного времени при продолжающейся недоступности БД.
- Большая очередь материализуется полностью → существующая нагрузка scan;
  измерение памяти отдельно в roadmap, не смешивать оптимизацию с исправлением.
- Destructive tests → новый отдельный PGDATA с guard/witness, не рабочая БД.

## Migration Plan

Публичные сигнатуры, storage и minimums сохраняются; DDL и migration не нужны.
Исправление остаётся Unreleased; package version/tag/GitHub Release/PyPI не меняются.
