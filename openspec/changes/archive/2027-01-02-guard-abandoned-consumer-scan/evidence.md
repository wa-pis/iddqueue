# Idle scan оставленной задачи: фактическая проверка

## Исходное состояние и выбор

Baseline `8dec2806c78ee34ab7126679a71974f1294e715e`, начальное дерево чистое.
Fresh fetch подтвердил HEAD=origin/main. Прочитаны AGENTS.md, config, текущий
roadmap, postgres-broker/consumer-consistency specs и соответствующие архивы.
Roadmap выбирает следующую небольшую работу по конкретному operational case;
расширение API и новый релиз не нужны.

Независимые reviewers подтвердили пробел покрытия: старые scan tests отпускают
owner до reader scan; listener-reconnect test намеренно выключает случайный
scan; crash test запускает новый worker. Уже живой reader, пропустивший hint
при активном owner, отдельно не проверен. Нового runtime-дефекта не найдено.

Proposal/design/tasks подготовлены до кода; apply ready 0/8, strict 20/0,
specs skipped. В design включено независимое замечание: сначала явно получить
настоящий исходный NOTIFY, затем исчерпать его при живом lock, иначе поздний
hint может дать ложный результат после смерти owner.

## Выделенная среда

Новый каталог `/private/tmp/iddqueue-abandoned-scan.vzx8kq3v` — 0700;
helpers/env/credentials — 0600. Новые PGDATA 19, роль, token и abandoned_guard;
127.0.0.1:55456, свободный порт проверен до init. SCRAM с частным passfile.
Guard проверяет exact task/base/path/host/port/role/application/token,
dramatiq.queue/functest.witness, CREATEDB/superuser и ноль других клиентов.
Предыдущий PGDATA удалён, не переиспользован.

Python 3.15.3 и 3.10.19 в новых venv, uv 0.14.0, matching PG19 tools. Locked
offline sync всех групп/binary/monitoring выполнен с собственным cache.
Durability включена; shared_buffers=128MB, wal_buffers=4MB, max_wal_size=1GB,
I/O timing выключен. Setup evidence: ready-summary.json,
setup-permissions-report.json и prepare.log в указанном частном каталоге.

## Реализация и целевые проверки

Frozen source SHA256 нового модуля:
`04bc77acae83126629ce42c55a6a22f61839f467610ec65ca4ec4d1bd7c8c367`.
130 строк, два параметра normal/DQ. Независимое review кода, planning artifacts
и docs: PASS, блокеров нет. Проверены настоящий NOTIFY до terminate,
четыре разных PID, bounded SQL lock/unlock после асинхронного завершения
точной owner-сессии, живой owner listener и прежние reader sessions.

По три отдельных прогона на Python 3.15 и 3.10: каждый 2 passed, всего 12
успешных случаев. После исчерпания исходного hint при занятом lock контроль
с выключенным scan не получает задачу. Выбор существующей случайной ветки
запускает ровно один настоящий SQL scan: возвращаются прежний UUID и
payload/options, ACK переводит строку в done, lock освобождён. Для DQ сохранён
ETA; запуск actor до ETA не проверяется и не обещается.

Частный `neg_omit_abandoned_scan.py` подменяет class fetch только в памяти
pytest-процесса после fixture LISTEN setup и до захвата наблюдающего spy.
Оба случая: exit 1, 2 failed на точном assertion
`Idle fallback scan missed the abandoned consumed message`, без setup/import
errors. Исходник до/после имеет тот же SHA256. Плагин не коммитится.
Обычный восстановленный прогон: 2 passed. Логи и JSON отчёт сохранены в
частном каталоге: `scan{315,310}-repeat{1,2,3}.log`,
`neg_omit_abandoned_scan.log`, `negative-controls-report.json`,
`scan315-restored.log`.
Независимый reviewer перечитал все логи и частный плагин: 14 положительных
proof records и оба смысловых падения подтверждены, setup/teardown ошибок нет.

## Совместимость и документация

Все 165 baseline tracked files вне OpenSpec и разрешённого deployment guide
побайтно совпали, включая runtime, прежние тесты/Results terminal guard,
scripts, API, полный performance.md, manifest/lock/workflows/LICENSE/README.
Документация сохраняет probabilistic/no-SLA и at-least-once. Чистый docs helper
без DB env выполнил links, MkDocs strict и OpenSpec strict (20/0); diff check
также прошёл. Версия и CHANGELOG сохранены: публичное поведение не меняется.

## Полные локальные проверки

Все девять команд в plan-progress.json завершились с exit 0:

| Проверка | Python 3.15.3 / PG19 | Python 3.10.19 / PG19 |
| --- | --- | --- |
| uv lock --check | PASS | PASS |
| locked Ruff iddqueue/tests/unit/tests/func | PASS | PASS |
| locked pytest tests/unit tests/func | 384 passed, 79.09s | 380 passed, 73.01s |
| scripts/check_release.sh | PASS; 384 passed, 76.24s | PASS; 380 passed, 70.73s |

Каждый release gate дополнительно проверил locked sync/pip check, расширенный
Ruff, async transaction recipe, ссылки документации, MkDocs strict, OpenSpec
strict (20/0), uv build, LICENSE и три чистые установки wheel с quickstart:
base/monitoring/sqlalchemy. Всего шесть установок. Backup/restore: matching
server/pg_dump/pg_restore=19, local mode, шесть таблиц.

Native uv audit --locked --output-format json проверил 54 пакета; отдельный
аудит uv/uv_build — два инструмента. Vulnerabilities/adverse statuses: ноль.
Experimental warnings сохранены, ignores/exclusions не добавлялись.

Обе сборки побайтно совпали с baseline:

- wheel: `15ef53b60ce3f052b37c991310b1e4b74e8be52bd9934d4a1a76c9f5166c0074`;
- sdist: `39ea73c407506f18413f8a7a6e6347d8c5f4d96595251106099bbdfe15f55eee`.

Независимый локальный verifier перечитал все девять отчётов и полные логи:
PASS. Проверены 22 новых scan proof records, 12 прежних terminal records,
все прежние группы 76/29/32/2 без skips, matching backup smoke, 165 baseline
файлов и весь performance.md (35 251 байт). Частный отчёт:
`local-verification.json`, SHA256
`1a0290c2c6d7c42ad10dcb1d18f350d85178b8745784f4c11f5a1448215be82e`.

Read-only проверка published 0.14.0: GitHub assets/PyPI digests и peeled tag
неизменны; tag указывает на `ab5ed155d861f258390f5d63b4cda07cdbac25dd`.
Нового release/tag/PyPI upload нет.

## Feature commit и фактический CI

Подписанный [416ffbe](https://github.com/wa-pis/iddqueue/commit/416ffbe73cc824315055e4fd121ca82ade3e7ce6)
отправлен обычным push в main, без force. Фактически завершены:

- [Tests 53298951856](https://github.com/wa-pis/iddqueue/actions/runs/53298951856):
  все девять сочетаний success;
- [Documentation 53298951846](https://github.com/wa-pis/iddqueue/actions/runs/53298951846):
  build и deploy success;
- [Dependency audit 53298960267](https://github.com/wa-pis/iddqueue/actions/runs/53298960267):
  ручной запуск установленного audit workflow, 54+2, ноль findings.

Независимый verifier скачал все девять полных логов: exact SHA/main/clean,
реальные Python/PostgreSQL, 380 тестов во всех Python 3.10 jobs и 384 в
остальных. Новые два случая выполнились без skips в каждом job: 18 полных
15-key proof records. Проверены 27 прежних terminal proof records, группы
AA76/benchmark29/consumer32/native2 без skips и 27 чистых установок wheel.
Backup/restore использует matching server/pg_dump/pg_restore 14/18/19 и шесть
таблиц. Совпадают оба artifact hashes с локальными сборками; metadata/CLI
проверены, точные SHA256 нового и прежнего terminal исходников сверены через
GitHub contents API. Поправок частного parser не потребовалось.

Частный отчёт `feature-ci-ci-report.json`, SHA256
`08149840196c31b5db6d0cb3a8deee6d40e2d7e1c1930cfe28f1d3a430888c5f`.

## Удаление тестовой среды

После CI собственный PostgreSQL остановлен и его PGDATA удалён. Перед этим
заново проверены exact path/role/task/token/application/queue/witness и ноль
других клиентов, backup-БД, startup/AA/result-terminal/abandoned-scan схем и
осиротевших процессов. Postmaster и дочерние PID отсутствуют, TCP-порт свободен
и bindable, Unix socket/lock отсутствуют. Все логи, отчёты, venv/cache и build
artifacts сохранены. Другие базы не затронуты. Cleanup-report.json: PASS.

## Закрытие

Feature CI относится к указанному exact SHA. Штатное архивирование выполняется
после done/skipped, пустых spec deltas и strict/docs/diff checks. Закрывающий
коммит содержит только OpenSpec; его собственный фактический CI проверяется
перед итоговым ответом без рекурсивных коммитов ради записи своего SHA.

Фактический preflight: docs links, MkDocs strict, OpenSpec strict (20/0) и
diff check прошли. Прочитаны актуальные archive context/instructions;
operationGuidance отсутствует. Proposal/design/tasks — done, specs — skipped,
existing spec output paths пусты. Все восемь задач подтверждены, archive
target до переноса отсутствует; синхронизация main specs не нужна.
Штатная `openspec archive guard-abandoned-consumer-scan --yes` после
apply=all_done (8/8) успешно перенесла change в
`archive/2027-01-02-guard-abandoned-consumer-scan/` без validation bypass.
После переноса docs links, MkDocs strict, OpenSpec strict (19/0) и diff check
также прошли. Active changes пуст; 165 защищённых файлов совпали повторно.
