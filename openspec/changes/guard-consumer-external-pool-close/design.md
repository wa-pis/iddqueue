## Context

См. proposal.md / Why. `PostgresConsumer.close()` закрывает и возвращает в
пул `_listen_conn` и `_consume_conn`. Это одновременно освобождает подписки
и session advisory locks. `PostgresBroker.close()` не закрывает внешний пул.
Существующие shutdown/reconnect/Results tests проверяют другие границы.

## Goals / Non-Goals

**Goals:** доказать полный возврат ресурсов и возможность продолжить работу
на том же caller-owned пуле для здорового и потерянного LISTEN.

**Non-Goals:** новый механизм reconnect, exactly-once, requeue при close,
изменение API, производительности, зависимостей или CI-матрицы.

## Decisions

1. Два параметра одного функционального теста, уникальная схема и queue,
   настоящий PostgreSQL из test-database guard. Отдельная control/writer
   сессия; никаких сторонних backend PID. Это меньше и точнее, чем запуск
   целого worker для проверки владения пулом внутри приложения.
2. Внешний пул имеет `max_size=3`: consumer удерживает две сессии, ACK
   использует третью. Три реальные задачи получены через `next()` при
   `prefetch=3`; все три locks удерживаются до close без ACK/requeue.
3. В fault-case завершить только собственный LISTEN PID и убедиться в
   реальном разрыве; не вызывать reconnect перед close. Claim-сессия жива.
   После close проверить закрытые connection objects, сброшенные ссылки,
   открытый пул и освобождение всех locks через bounded SQL barriers.
4. Получить все три слота пула одновременно с конечным timeout, проверить
   IDLE/no subscriptions, вернуть их. Последовательные checkout одного
   слота не доказывают возврата всей ёмкости. Проверить уход старых PID
   bounded серверным ожиданием, без sleep и гонки socket-close/server-exit.
5. Новый consumer на том же пуле получает все оставшиеся `consumed` задачи
   обычным startup scan, ACK переводит строки в `done`, purge освобождает
   locks. `broker.close()` сохраняет внешний пул пригодным для запросов.
   JSON proof record хранит PID, три UUID и проверенные исходы для CI.
6. Отрицательные контроли — только private in-memory plugin: пропуск close
   одной consumer-сессии должен дать смысловое падение нового теста.
   Существующий runtime и тесты не подменять и не ослаблять.

## Risks / Trade-offs

- Асинхронный server exit → bounded advisory-lock и PID barriers;
  `connect_timeout`, statement/pool timeout и pytest timeout.
- Потеря ёмкости может повесить cleanup → конечные таймауты и `finally`,
  возвращающий только реально полученные slots и закрывающий свой pool.
- Утечка схем → unique namespace, cleanup после закрытия собственных sessions.
- Дополнительный CI cost → два небольших случая в прежней матрице;
  отдельного job и нового operational SLA нет.

## Migration Plan

Миграция не нужна. Функциональный тест и краткая документация совместимы с
нынешним runtime. Проверить повторы на Python 3.15/3.10 с fresh dedicated
PG19, штатные проверки, оба release gate, затем фактические девять CI jobs,
Docs и audit. Публикацию не выполнять.
