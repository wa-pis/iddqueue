# Проверка закрытия consumer с внешним пулом

## Исходное состояние и независимое ревью

- Baseline: `21df2ace09cb25f6074e90287a3df94040a60aa5`, чистое дерево,
  совпадает с `origin/main` после fetch.
- P2 coverage gap: `test_requeue_and_close_release_locks` держит один lock,
  предварительно делает requeue и не открывает LISTEN. Helper-test внешнего
  пула проверяет `transaction(listen=...)`, а не пару consumer-сессий.
  Native TERM/HUP, idle scan и Results reconnect покрывают другие границы.
- По независимому чтению runtime новый дефект не подтверждён:
  `PostgresConsumer.close()` закрывает обе сессии, `PostgresBroker.close()`
  сохраняет внешний pool. Минимальный следующий шаг — две регрессии этого
  существующего контракта, а не новый механизм исполнения.
- Пул из трёх слотов выбран осознанно: две сессии остаются у consumer,
  ещё одна нужна ACK. Тест с двумя слотами и ACK проверял бы нехватку
  ёмкости в конфигурации, а не дефект cleanup.

## Фактическое выполнение

Подготовлены proposal/design/tasks; `openspec validate --all --strict`:
20 passed, 0 failed. Specs пропущены явно (`skip_specs: true`), так как
контракт не меняется.

Новый модуль `tests/func/test_consumer_external_pool_close.py` — 183 строки,
SHA256 `e586d9c601c74a9d58c32943b2853fd08f718092e9059305e2715915b1a4c7b0`.
Независимое review и AST/Ruff прошли. Два случая (`alive`, `disconnected`)
получают три настоящие задачи через `next()`, удерживают три различных locks,
затем закрывают consumer без ACK/requeue/reconnect. В fault-case реальный
разрыв проверяется на исходном raw LISTEN connection, claim PID остаётся
живым. SQL barriers учитывают асинхронный server exit; capacity check держит
три checkout одновременно. После close строки ещё `consumed`; новый
consumer получает прежние UUID/payload/options, ACK переводит все три в
`done`, purge освобождает locks. После `broker.close()` внешний pool открыт
и выполняет запрос. `finally` закрывает сохранённые raw connections даже
при ошибке или private fault injection.

Fresh dedicated PG19.0: новый PGDATA, отдельные роль/token/application и порт
55457; ownership guard подтверждает точные task/base/path/role/host/port,
ноль сторонних клиентов, подготовленные queue/witness и matching tools.
Durability включена; shared_buffers=128MB, wal_buffers=4MB, max_wal_size=1GB,
I/O timing выключен. Старый PGDATA не использовался. Оба venv разрешены из
существующего lock; index override указывает только на официальный PyPI.

На Python 3.15.3 прошли три повтора по два случая: 0.20/0.10/0.11s;
на Python 3.10.19 — 0.16/0.11/0.11s. Все 12 JSON records
`CONSUMER_EXTERNAL_POOL_CLOSE` содержат фактические PID, три UUID,
reclaimed IDs и проверенные исходы. Docs links/MkDocs strict/OpenSpec strict
прошли. Все 166 защищённых baseline-файлов (всё tracked, кроме OpenSpec и
deployment guide) совпадают с baseline, включая прежние tests/artifacts.

## Локальная приёмка

Два private in-memory omission plugins пропускают закрытие только LISTEN
или только claim-сессии этого внешнего пула. Каждый дал ровно два ожидаемых
AssertionError на невозвращённой сессии, без setup/teardown errors и без
успешных proof records. Метод класса восстанавливается до fixture teardown;
после каждого прогона fresh guard подтвердил ноль клиентов. Runtime и тест
остались byte-identical. Восстановленный обычный прогон: 2 passed / 0.11s.
Диагностика Psycopg о discarded closed connections сохранена в полных логах;
она ожидаема при намеренном закрытии сессий, warnings не подавлялись.

Штатные команды с `--locked --extra binary --extra monitoring
--group fastapi-example --group docs` выполнены на обеих версиях:

| Проверка | Python 3.15.3 / PG19 | Python 3.10.19 / PG19 |
| --- | --- | --- |
| `uv lock --check` | passed | passed |
| `ruff check iddqueue tests/unit tests/func` | passed | passed |
| `pytest tests/unit tests/func` | 386 passed / 75.83s | 382 passed / 71.22s |
| `scripts/check_release.sh`, полный gate | 386 passed / 72.31s | 382 passed / 71.35s |
| Wheel base / monitoring / sqlalchemy, clean install + quickstart | 3 passed | 3 passed |

Gate также выполнил locked sync/pip check, расширенный Ruff, async actor
recipe, docs links/MkDocs strict, OpenSpec strict, `uv build` и LICENSE/семь
SQL assets. Разница четырёх тестов на Python 3.10 — прежнее исключение FastAPI-тестов;
матрица/минимальные версии не менялись. Настоящий `uv audit --locked` через
`scripts/audit_dependencies.py` проверил 54 lock packages и два инструмента:
0 vulnerabilities / 0 adverse statuses, без ignores.

Независимая сверка всех девяти command reports и полных логов подтвердила
22 новых close proofs, восемь прежних scan и 12 terminal proofs;
AA76/старые benchmark29/consumer32/native2 и backup smoke без skips.
Matching PG19 dump/restore проверили шесть таблиц. Все 166 baseline-файлов
неизменны, включая полные 35251 bytes performance docs и прежние artifacts.
SHA256 локального отчёта:
`7a9b6e784555bdfc5aa9168af3ad90bf34569d8a1c6414f284c29ebc9f407786`.

Обе сборки дали прежние SHA256:

- wheel: `15ef53b60ce3f052b37c991310b1e4b74e8be52bd9934d4a1a76c9f5166c0074`;
- sdist: `39ea73c407506f18413f8a7a6e6347d8c5f4d96595251106099bbdfe15f55eee`.

## Удалённая приёмка и закрытие

Подписанный feature
[`0462826dfed6d21a926deb11daa95973d91ac2bc`](https://github.com/wa-pis/iddqueue/commit/0462826dfed6d21a926deb11daa95973d91ac2bc)
отправлен обычным push в main. Фактические runs:

- [Tests 53310762035](https://github.com/wa-pis/iddqueue/actions/runs/53310762035):
  9/9 success, прежняя матрица Python 3.10/3.13/3.14 × PG14/18 и
  3.15/14, 3.10/19, 3.15/19, 386 tests (382 на Python 3.10).
- [Documentation 53310762027](https://github.com/wa-pis/iddqueue/actions/runs/53310762027):
  build/deploy success.
- [Dependency audit 53310780043](https://github.com/wa-pis/iddqueue/actions/runs/53310780043):
  manual workflow для exact main SHA, 54+2, 0 findings.

Проверены все девять полных job logs: exact SHA/main/clean, реальные
Python/PG версии, 18 новых close proofs, 18 scan и 27 terminal proofs;
прежние AA76/benchmark29/consumer32/native2 и matching PG14/18/19 backup
smoke без skips. Все 27 wheel profiles и artifact hashes совпадают с local.
SHA256 отчёта remote verification:
`0862b8cb5e0779ae0d5923338ec85637ecc93861bdf21d97ad4ef536ab7b4563`.

Собственный PostgreSQL остановлен и PGDATA удалён после fresh guard:
0 сторонних клиентов, backup БД, startup/AA/terminal/scan/pool-close schemas
и orphan processes. PID descendants, TCP/Unix sockets и lock отсутствуют,
порт снова доступен; логи, venv/cache и artifacts сохранены. Чужие БД не
затрагивались. Чтение GitHub/PyPI/tag подтвердило прежние 0.14.0 candidate
`ab5ed155d861f258390f5d63b4cda07cdbac25dd` и опубликованные SHA256:
wheel `e65822b654d4c51843c2182bb83a98a48845abce1581b776beece50b205279e0`,
sdist `4a1965086df995d641ffb90414a1723031bd09aa8aadc298848c7bfa53d1eceb`.
Новый release/tag/upload не выполнялся. Main-spec deltas отсутствуют.

После штатного архивирования закрывающий OpenSpec-only коммит также требует
собственных фактических девяти Tests jobs, Documentation и audit перед
итоговым ответом; предыдущие CI не заменяют его проверку.

## Границы

Закрытие consumer не ACK и не requeue; оставшиеся `consumed` строки может
подобрать новый consumer. At-least-once и требование идемпотентности прежние.
Runtime/API/SQL/DDL/deps/версия/матрица/лицензия не должны измениться.
Новый release/tag/PyPI upload не выполнять.
