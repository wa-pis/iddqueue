# A/A-контроль claim/ACK

## Исходное состояние и prospective protocol

Baseline main `258854de137a228d01bf39bf8550a341dc73f416`, исходный checkout clean,
fetch origin/main выполнен. Proposal/design/tasks созданы до кода и данных;
apply ready0/8, strict20/0. Независимый method review подтвердил конечный
объём216 children, primary block499, отдельные timing diagnostics и границы
observed envelope. Порог не будет выбираться после данных.

Новый private root `/private/tmp/iddqueue-aa.pypdpdak`0700, helpers/env0600,
fresh PGDATA19/role/token/aa_guard на127.0.0.1:55454. До init проверен свободный
порт; ready guard проверил exact path/role/task/token/queue/witness,
CREATEDB/superuser и0посторонних clients. Старые PGDATA не использованы.
SCRAM/passfile доступны только private owner; secrets в public evidence нет.

Python3.15.3/3.10.19, PostgreSQL19.0 и matching19 client tools, uv0.14.0.
Locked initial sync из offline cache, без нового resolver. shared_buffers128MB,
max_wal_size1GB, wal_buffers4MB; fsync/full_page_writes/synchronous_commit on.
Timing defaults off. Только synthetic queue/TOAST autovacuum off; DBslot
последовательный.

## Границы интерпретации

A/A сохраняет фактическую projection, меняет только arm label; A/B сохраняет
ориентацию UUID/full при обратном порядке выполнения. A/A измеряет совокупный
разброс одинакового пути, включая WAL/I/O и scheduler, а не только WAL.
Собираются все outliers/warmups; primary и intrusive diagnostics не смешиваются.
Finite maximum — наблюдавшаяся граница, не confidence interval. WAL time не
вычитается для получения «CPU» или causal UUID correction.

Официальные основания для трактовки statistics lag/session timing:
[PG19 cumulative statistics](https://www.postgresql.org/docs/19/monitoring-stats.html);
для синхронизации через open_datasync:
[PG19 WAL settings](https://www.postgresql.org/docs/19/runtime-config-wal.html#GUC-WAL-SYNC-METHOD).

## Выполнение

Frozen wrapper b81f72c…b2dba2a и unit e8d44ec…113c6 подтверждены root.
76unit прошли на315(0.20s) и310(0.26s); Ruff обоих новых файлов passed.
Независимый read-only review frozen source без blockers (review.md).

Bounded primary smoke315/310:по24children,24warmups суммарно, completed.
Missing dedicated/missing host/существующий output/собственный лишний клиент
дали четыре ожидаемых отказа. Sentinel file неизменён, schemas before/after0.
Отдельный diagnostic smoke315:24children/6measured pairs, flags on через
session-only PGOPTIONS, новый разбор PG19 counters completed, guards passed.
Итого72коротких preflight children; они не входят в216 full-size protocol.

Основные216процессов запущены только после этих проверок на frozen source:
primary72, confirmation72, diagnostics36, diagnostics-confirmation36, все exit0.
168measured и48excluded warmups. Duration484.23/528.77/323.69/293.64s;
последний завершился2027-01-01 18:58:35UTC. Source/порог не менялись.

Независимый stdlib анализатор без импорта schedule/summaries инструмента
проверил216actual events, mappings, hashes, session flags, phases/rate units,
PID/reset/counter identities, одинаковый scan1..10000 и claim1..1000,
done1000/queued9000. Второй независимый пересчёт primary совпал.
Публичный offline `--calibrate` actual full reports тоже exit0.

Primary499 median paired A/B:raw−2.0906%/+5.9655%, warm−3.7560%/−23.5879%.
Nlog обоих A/A:raw0.479094/0.529525, warm0.371361/0.182403.
Только warm confirmation проходит свой envelope+5%; raw меняет знак,
warm primary не проходит. Both-runs criterion FALSE для обоих условий.
Это не отрицание одиночного warm−23.59% и не proof of equivalence.
Следующий500:raw−1.55/+2.85%, warm+0.52/+1.33%; total1000:
raw+25.48/+33.25%, warm+21.08/−0.81%. Окна не подменяют primary endpoint.

Diagnostic confirmation warm/full-full/block0/499:wall566.745/356.517ms,
consume+ACK WALwrite233.872/32.183ms при одинаковых18,098,624wal_bytes,
1052FPI и0relationwrites. Raw/full-full/block1/500:wall657.886/998.926ms,
WALwrite230.264/472.536ms при одинаковых9,539,564bytes/0FPI/0writes.
Другие A/A имеют разный WAL work; все32measured AA pair/windows сохранены.
Это наблюдаемая WAL latency вариативность без смены projection, не causal
вычитание и не количественное объяснение старых5–11%.

Lossless4gzip:32,211,757raw bytes →1,945,127bytes, mtime0; plain summary
1,321,673bytes, SHA256
`954c6a35ed87f5f181c11f67507dffabfd9e44f3b6d463a0291b8b1e0bdc4972`.
Manifest raw/compressed hashes и все pairs/ranges в docs/benchmarks/
claim-ack-aa-2027-01-01-summary.json. Старые45protected files и полный
26220B historical performance prefix проверены неизменными.

## Локальные gates

Все9команд run_plan exit0. Python315 exact pytest379/75.44s,
fullgate379/73.23s; Python310 exact375/82.92s, fullgate375/68.74s.
На обеих версиях uv lock --check и штатный locked Ruff passed. Оба полных
scripts/check_release.sh прошли wider Ruff, unit/func, async actor recipe,
local doc links/MkDocs strict, OpenSpec20/0, build/LICENSE/7SQL resources и
base/monitoring/sqlalchemy installation вне checkout с import/CLI/quickstart.
Native audit uv audit --locked --output-format json:54packages,0vulnerabilities,
0adverse statuses; отдельные2tools тоже0. Experimental warnings не подавлялись,
ignores не добавлялись.

Wheel `15ef53b60ce3f052b37c991310b1e4b74e8be52bd9934d4a1a76c9f5166c0074`,
sdist `39ea73c407506f18413f8a7a6e6347d8c5f4d96595251106099bbdfe15f55eee`
совпали315/310 и с baseline: runtime/package content не менялись.
Публичные4gzip root отдельно распаковал, сверил hashes/counts и исходные байты;
summary954c…4972. Final numeric docs review совпал со всеми public cells,
secondary windows и обоими WAL examples, без blockers.

Дополнительное наблюдение среды: runner external elapsed pytest3101471.115s
при reported pytest82.92s; причина расхождения wall/perf не установлена.
Это после завершения acceptance. Дополнительная сверка сохранённых часов
benchmark дала максимум0.317ms на first-next→1000ACK и11.288ms на весь484srun;
многоминутного расхождения в full measurement reports нет. Первичная ad-hoc
проверка с произвольным10ms whole-run bound не прошла на11.288ms; это не
заранее заданный performance criterion, данные не исключались и порог вывода
не менялся. Private aa-clock-continuity.json сохраняет фактические разности.

Fresh fetch подтвердил HEAD=origin/main258854de перед feature commit.
## Feature commit, cleanup и публикация

[Signed feature5cf7b46](https://github.com/wa-pis/iddqueue/commit/5cf7b4667d02896b510dbdb28ce96afb0c1d8a2a)
normal push main, без force. Actual
[Tests53188100997](https://github.com/wa-pis/iddqueue/actions/runs/53188100997)
completed success9/9;
[Docs53188101002](https://github.com/wa-pis/iddqueue/actions/runs/53188101002)
build/deploy и
[manualaudit53188130383](https://github.com/wa-pis/iddqueue/actions/runs/53188130383)
success exact SHA/main.

Скачаны и проверены все9полных job logs: exact SHA/clean/runtime375на310,
379наостальных,76AA/29oldbenchmark/32consumer/native2 без skips,
backup smoke1/matching container tools14/18/19/six tables,27clean wheel
profiles/importCLI/metadata и15ef…0074/39ea…5eee hashes. Docs build/deploy
и native audit54+2/0vulns/0adverse statuses подтверждены логами.
Private feature-ci-ci-report.json overall success, SHA256
`9123e941cba748480246a4c8597cf2c260027d6e23c43a0b9c0fd035822c5832`.

После всех локальных проверок guarded cleanup прошёл без исправлений helper:
fresh path/task/owner/token/PG19/port55454,0otherclients,0backupDB,
0startup/aa schemas,0owned orphans. Проверены exact postmaster argv/descendants;
fast stop, PIDs/socket/lock отсутствуют, TCP порт доступен для bind.
Удалён только собственный PGDATA19; logs/raw/venvs/artifacts сохранены.

Read-only GitHub/PyPI/tag verification passed: latest stable0.14.0,
peeled tag `ab5ed155d861f258390f5d63b4cda07cdbac25dd`, GitHub asset digests и
PyPI hashes совпали с опубликованными. Новый release/tag/upload не создавался.
Actual feature CI выполнен до архивного закрытия; каждый последующий main SHA
также требует собственный Tests/Docs/audit перед итоговым ответом.

## Архивный closeout

После actual feature CI и cleanup все8tasks complete, artifacts done/skipped,
specs existingOutputPaths=[]; sync main specs не требовался.
`openspec archive calibrate-claim-ack-aa --yes` штатно создал этот архив.
После переноса strict19/0, diff check, scripts/check_docs.py и MkDocs strict
passed; archive links и context/roadmap актуализированы. Closeout ограничен
OpenSpec. Финальная проверка его exact SHA/actual9CI/Docs/audit и clean
HEAD=origin/main выполняется перед итоговым ответом без новой публикации.
