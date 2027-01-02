# Results после потери LISTEN: фактическая проверка

## Исходное состояние и выбор

Baseline: `2f6f1e7990174925ca0c053dc228d0c0e5557db9`. Начальный checkout
чистый; свежий fetch подтвердил HEAD=origin/main. Пользователь продолжил
работу без новой публикации. После необязательного вопроса о направлении
выбрана небольшая защита существующего Results-контракта от регрессий.

Прочитаны AGENTS.md, config, roadmap, соответствующие specs, архивы и тесты
Results/deadline/cancellation. Старые reconnect tests сохраняют успешный
результат после второй подписки; cancellation test использует живую LISTEN.
Новый дефект runtime не подтверждён. Независимые reviewers одобрили область
работы: тесты и пояснение существующего поведения, без изменения реализации.

Proposal/design/tasks записаны до реализации: три исхода, Event до второго
checkout, commit до его освобождения, запрет второго ожидания уведомления,
внешний пул с одним соединением, проверка cleanup/reuse. Первоначальный
apply: ready, 0/8; strict validation: 20/0. Specs skipped: контракт прежний.

## Изоляция

Частный каталог `/private/tmp/iddqueue-result-terminal.7w4jwla_` имеет права
0700; helpers, environment и credentials — 0600. Созданы новые PGDATA 19,
роль, token и `terminal_guard`; адрес — 127.0.0.1:55455. До init проверен
свободный порт. Guard перед каждым прогоном сверяет точные path/task/base,
owner/token/queue/witness и ноль других клиентов, superuser/CREATEDB.
Старые PGDATA не использованы. Аутентификация SCRAM с частным passfile.

Python 3.15.3 и 3.10.19 используют отдельные свежие venv; uv 0.14.0 и matching
PG19 client tools. Первоначальный locked sync всех extras/groups выполнен
из собственного cache. fsync/full_page_writes/synchronous_commit включены;
shared_buffers=128MB, wal_buffers=4MB, max_wal_size=1GB; timing выключен.

## Целевые регрессии

Frozen test SHA256:
`ad56ae9bf20f419653b14e02864885ba6112fe4131d288e3ec3ebc7a3862a8a0`.
По три отдельных прогона на Python 3.15 и 3.10: каждый 3 passed, всего 18
положительных случаев. Все JSON proof records подтверждают три исхода:
success, ResultCancelled и stored ResultFailure; новый PID отличается от
убитого, reuse PID совпадает с новым, notification wait ровно один.
После правильного исхода проверены UNLISTEN, исходный autocommit=False,
IDLE, новое успешное чтение и открытый внешний пул после backend.close().

Два частных pytest-плагина не меняли исходники проекта:

- Cached GET только читающего backend заменён SQL, возвращающим пустой
  snapshot (`AND FALSE`). Все три случая: exit 1, 3 failed на запрете
  повторного notification wait, без ошибок setup/import.
- UNLISTEN временно заменён no-op. Все три случая: exit 1, 3 failed на
  реально оставшейся LISTEN-подписке после правильного конечного исхода.

После отключения плагинов обычный прогон: 3 passed. Полные частные логи:
`terminal{315,310}-repeat{1,2,3}.log`, `neg_omit_result_get.log`,
`neg_skip_unlisten.log`, `terminal315-restored.log`; отчёт —
`negative-controls-report.json` в указанном частном каталоге.
Независимый reviewer перечитал оба плагина и все логи: смысловые падения
подтверждены, ошибок setup/teardown нет, блокеров не найдено.

## Проверки документации и совместимости

137 защищённых baseline-файлов побайтно совпали, включая runtime, прежние
тесты, scripts, исходные benchmark artifacts, весь performance.md, manifest,
lock, specs, workflows и LICENSE. README/upstream credits сохранены.
OpenSpec strict: 20 passed, 0 failed; git diff --check прошёл.
Docs validator прошёл в locked Python 3.15 environment. Первый ручной вызов
системным python3 не нашёл docutils; повтор в проектном docs-окружении прошёл.
Это ошибка выбора интерпретатора при проверке, не дефект проекта.

## Полные локальные проверки

Все девять команд в `plan-progress.json` завершились с exit 0:

| Проверка | Python 3.15.3 / PG19 | Python 3.10.19 / PG19 |
| --- | --- | --- |
| uv lock --check | PASS | PASS |
| locked Ruff iddqueue/tests/unit/tests/func | PASS | PASS |
| locked pytest tests/unit tests/func | 382 passed, 76.02s | 378 passed, 72.44s |
| Полный scripts/check_release.sh | PASS; 382 passed, 73.07s | PASS; 378 passed, 69.38s |

Каждый release gate дополнительно проверил locked sync/pip check, расширенный
Ruff, async transaction recipe, ссылки документации, MkDocs strict, OpenSpec
strict, build, LICENSE и три чистые установки wheel: base/monitoring/sqlalchemy
с quickstart. Итого шесть установок. Backup/restore: server=pg_dump=pg_restore=19,
local mode, шесть таблиц; native lifecycle и прежние регрессии не пропущены.
Повторная проверка окончательного текста docs в Python 3.15 прошла.

Native `uv audit --locked --output-format json`: 54 пакета, ноль vulnerabilities
и adverse statuses. Отдельный аудит uv/uv_build: два пакета, ноль findings.
Экспериментальные предупреждения uv оставлены видимыми, exclusions не добавлены.

Обе сборки побайтно совпали с baseline:

- wheel: `15ef53b60ce3f052b37c991310b1e4b74e8be52bd9934d4a1a76c9f5166c0074`;
- sdist: `39ea73c407506f18413f8a7a6e6347d8c5f4d96595251106099bbdfe15f55eee`.

Независимый локальный verifier перечитал все девять отчётов и полные логи:
PASS. Проверены 33 terminal proof records (повторы, восстановленный прогон
и четыре полные suite), все прежние группы 76/29/32/2 без skips, backup smoke,
137 baseline-файлов и весь performance.md (35 251 байт). Частный отчёт:
`local-verification.json`, SHA256
`728239df59e0490a08b62b6ca6ffbf873d68bfbdcc9047d83b4f209ed4b85024`.

Публичное поведение не меняется: CHANGELOG и версия сохранены. Изменение
покрытия и внутренний журнал проверок записаны здесь, а не в пользовательском
журнале изменений. Signed feature commit, actual CI и удаление собственной
тестовой среды ещё предстоят; подготовленный workflow не считается исполнением.
Read-only проверка published 0.14.0 подтвердила исходные tag/assets/PyPI hashes.
Нового release/tag/PyPI upload нет.
