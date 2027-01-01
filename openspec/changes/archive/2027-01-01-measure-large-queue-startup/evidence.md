# Large queue startup — проверка 2027-01-01

## Исходное состояние

Чистый main `f371c9767388e3bb29b5e9a25d859a27e7617c20`; fetch подтвердил тот же
origin/main. Пользователь запросил измерение памяти/времени до первого задания,
сравнение full messages и UUID, совместимость/проверки/CI и отдельный commit/push
main без нового релиза.

Прочитаны AGENTS/config/roadmap, consumer-consistency/broker specs, архив
fix-consumer-notification-consistency, текущий consumer/FETCH_PENDING, старые
perf.py и benchmark_batch.py. Независимые discovery reviews подтвердили:
FETCH_PENDING загружает весь JSONB payload в list[Notify], затем authoritative
claim снова читает полное сообщение. Старые performance scripts не измеряли
нынешние RSS/first-claim. В исходном checkout runtime SQL не был изменён;
решение зависело от A/B.

`skip_specs: true`: внутренние scan hints не меняют existing contracts,
performance SLA не добавляется. Порог принятия и границы метрик записаны в
design.md до выполнения измерений.

## Изоляция

Новый private taskroot `/private/tmp/iddqueue-startup.ph2cyyf3`, fresh PostgreSQL
19.0 на `127.0.0.1:55452`, новый PGDATA и unique role/token. До initdb порт
проверен bind. Fresh guard сверяет точные path/host/port/role, собственный marker,
dramatiq.queue/functest.witness, CREATEDB и ноль других clients. Рабочие БД и
старые PGDATA не использовались.

Fresh venv Python3.15.3/3.10.19, uv0.14.0; initial locked sync из кеша, не fresh
dependency resolution. Matching PG19 tools подготовлены также для backup smoke.
Env очищен от внешних PG/UV/PIP/IDDQUEUE/PYTEST/application overrides. Benchmark
и все DB tests выполняются последовательно. Только собственная marked UUID
schema используется для seed/reset; default test queue не очищается benchmark.

## Метод и targeted приёмка

Benchmark реализован отдельным opt-in script без зависимостей. Данные и UUID
детерминированы; каждый trial заново seed/TRUNCATE/ANALYZE только собственной
marked schema. Autovacuum отключён только у benchmark queue/TOAST, одинаково для
обоих вариантов. Fresh exec child получает только bounded case; seed objects
не входят в его память. Сравнение меняет только projection реального scan,
consumer/claim/ACK остаются прежними. Независимое read-only review blockers не нашло.

Targeted final smoke315 и310: в каждом четыре fresh samples (по одному excluded
warmup и measured run каждого варианта), по500 разных IDs/body lengths/ACK/done,
guarded cleanup успешен. RSS probe выполняется в отдельном child и не влияет
на HWM samples: macOS raw bytes проверены выделением64MiB и ps currentKiB.
Linux/macOS units сверены по официальным Linux/Apple getrusage sources.

Shared prerequisite guard проверяется до любого connect, включая hidden child.
Private negative checks315/310: missing dedicated flag/PGHOST/PGDATABASE —
0 вызовов mock connect; actual hidden CLI без env завершился prerequisite error
до network. Owner/marker guard и bounded2s ожидание нуля других clients
сохраняют отказ без FORCE/terminate. Default queue benchmark не очищает.

Stable script SHA256: `041765389d42e53ebc0919bee06f789bd3463e66a6bde6cebcefe88e3f02039b`.
Hardware: macOS/arm64, RAM38654705664 bytes (36GiB); до A/B свободно39GiB disk.
Короткие smokes подтверждают correctness/portability, а не выполнение thresholds.

## Полное A/B и решение

На неизменном runtime выполнены два полных идентичных A/B Python3.15/PG19:
каждый содержит четыре case1000/10000×256/16384 bytes, восемь excluded warmups
и40 measured samples в пяти AB/BA парах на case. Все48 children каждого run
имеют разные PID; в каждом проверены500 разных IDs/body lengths/ACK/done,
затем owner/marker/zero-other-clients guard удалил только свою schema.
Финальные guards:0clients,0benchmark schemas. Script SHA не менялся.

Первичный run112.657s: biggest median peak RSS465.906→49.047MiB (-89.47%),
первый полный claim234.037→19.808ms (-91.54%). Последующие499 claim/ACK:
1106.784→983.262/s (-11.16%). Confirmation110.840s:465.906→48.984MiB
(-89.49%),229.453→17.759ms (-92.26%),1246.827→1183.952/s (-5.04%).
Root и независимый reviewer пересчитали medians/ranges/порядок пар и критерии
из raw. Обе серии проходят заранее заданные пороги; ни в одном case median
throughput не падает более15%. Пороги не менялись после получения результатов.

Принято минимальное изменение только FETCH_PENDING projection:
`jsonb_build_object('message_id', message_id)::text`. Формат list[Notify],
канал, filters, LISTEN-before-scan, authoritative claim и locks сохраняются.
Runtime изменение и RED/GREEN regressions проверяются отдельно ниже.

Throughput gain не заявляется. В largest case обе серии показывают снижение
median; raw содержит сильные выбросы, в том числе confirmation ID578.18/s.
Частые WAL checkpoints наблюдались в обоих runs, однако причинная связь не
установлена; статистика checkpoint может включать начало до окна измерения.
Это warm-cache single-host benchmark, не SLA, actor startup или drain всей
очереди. Материализация O(N) и list.pop(0) остаются.

Оба полных raw JSON с SQL diagnostics/units/median/min/max сохраняются в
`docs/benchmarks/startup-2027-01-01-{primary,confirmation}.json`; фактические
таблицы и воспроизведение — в `docs/performance.md`. Фактически завершённые
local проверки и remote CI записаны в следующих разделах.

## Runtime и targeted regressions

Изменён ровно один expression FETCH_PENDING; filters/claim/ACK/notify/reconnect
код не менялся. Пять новых cases используют реальный scan, а не mocked hints:
normal/DQ, queued/abandoned, prefix/queue isolation, canonical UUID hints при
сохранении исходного spelling payload, полные текущие args/kwargs/options,
cancelled/deleted rows после scan и отсутствие obsolete advisory lock.

Negative control на прежнем SQL:2failed/3passed/27deselected, оба failures
именно на проверке единственного поля message_id. После замены SQL Python315:
5new passed0.21s и32consumer cases passed1.19s; Python310:5new passed0.42s
и32consumer cases passed1.66s. Locked Ruff broker/testfile exit0; fresh postguard
0clients. SHA256 broker `c3b2ba50ff903fdfcdb46fb51226e4af8638c560662017d05a06a8d889d21a73`,
test `8c0ece46574acfbd8f9d1d777d9c014ff469bff5a9f86576ce0d1490a83a97e5`.
Полный suite existing crash/retry/reconnect/locks/lifecycle/backup проверен
в exact/full gates ниже, а не считается выполненным по targeted run.

## Локальная полная приёмка

Оба последовательных набора checks на собственном fresh PostgreSQL19 exit0:

| Check | Python3.15.3 | Python3.10.19 |
| --- | --- | --- |
| `uv lock --check` | passed | passed |
| Точный locked Ruff iddqueue/tests/unit/tests/func | passed | passed |
| Точный locked pytest tests/unit/tests/func |274passed77.15s|270passed70.29s|
| `uv run --no-sync sh scripts/check_release.sh` |274passed73.01s|270passed67.28s|

Full gates также проверили locked sync/pip check, расширенный Ruff включая
новый benchmark, async business transaction/actor recipe, docs links/MkDocs
strict, OpenSpec20/0, `uv build`, LICENSE/credits в wheel/sdist, семь SQL
resources и metadata/CLI0.14.0. Шесть чистых wheel installs: base/monitoring/
sqlalchemy на каждом Python; installed quickstart с actor result5 на обоих.
Backup/restore smoke действительно выполнялся с matching pg_dump/restore19
и шестью таблицами, native TERM/HUP и32consumer cases не пропущены.

Штатный `python scripts/audit_dependencies.py` выполнил настоящий
`uv audit --locked` и audit инструментов:54locked packages +2tools,
0vulnerabilities/0adverse statuses в обоих отчётах. Ignores и подавления
предупреждений не добавлены. Девять runner reports exit0 проверены отдельно;
lock SHA256 `ed672200e57ea950c5f79e0abed115a1c13cf0257cb15f37daf27750998c5ce5` прежний.

Идентичные source artifacts на315/310 (это Unreleased bytes с прежней metadata
version0.14.0, не опубликованные файлы0.14.0):

- wheel `15ef53b60ce3f052b37c991310b1e4b74e8be52bd9934d4a1a76c9f5166c0074`;
- sdist `39ea73c407506f18413f8a7a6e6347d8c5f4d96595251106099bbdfe15f55eee`.

Original raw SHA256: primary
`e466c3af5945794043742bec1e5cea271cd2a87fa7f96db44f3b06d59b85f75e`,
confirmation `14e09cfea43e6343965310e5feea177da855d484e6ceb081803c5e29aefc013c`.
Публичные копии побайтово совпадают с private originals.

## Feature commit и remote CI

Подписанный feature
[`aac305e9d94b288eb50b48fff4804d2149257c4e`](https://github.com/wa-pis/iddqueue/commit/aac305e9d94b288eb50b48fff4804d2149257c4e)
отправлен обычным push в main после local checks; force push не использован.

| Actual run exact aac305e9/main | Результат |
| --- | --- |
| [Tests53125469843](https://github.com/wa-pis/iddqueue/actions/runs/53125469843) |completed/success9/9|
| [Documentation53125469937](https://github.com/wa-pis/iddqueue/actions/runs/53125469937) |build/deploy success|
| [Manual audit53125482492](https://github.com/wa-pis/iddqueue/actions/runs/53125482492) |54locked+2tools,0/0 findings|

Независимый verifier прочёл все полные logs девяти jobs: точный SHA/main,
чистый checkout, реальные Python/PostgreSQL versions,270tests для трёх jobs
Python3.10 и274для остальных шести,32consumer cases и native TERM/HUP без
skips. Matching container pg_dump/restore14/18/19 и шеститабличный backup smoke
также подтверждены в каждом job. Все27 clean wheel profiles проверили
metadata/CLI0.14.0; wheel/sdist hashes во всех девяти совпали с local выше.
Docs build/deploy относятся к тому же SHA; audit действительно выполнил54+2
с0vulnerabilities/0adverse statuses. Перезапуски CI не потребовались.

## Cleanup и опубликованная версия

После CI fresh guard подтвердил точные собственные marker/role/PGDATA/port,
0clients,0backup databases и0startup schemas. Остановлен только собственный
PGDATA19 (fast shutdown); проверены исчезновение postmaster/descendant PID,
отсутствие своих orphan commands, TCP bindability55452, Unix socket/lock/PID
files. Удалён только свой PGDATA; private logs/venvs/benchmark originals и
source artifacts сохранены. Рабочие БД не подключались и не затрагивались.

Read-only GitHub/PyPI check подтвердил latest0.14.0, прежний peeled tag/candidate
`ab5ed155d861f258390f5d63b4cda07cdbac25dd` и published hashes:
wheel `e65822b654d4c51843c2182bb83a98a48845abce1581b776beece50b205279e0`,
sdist `4a1965086df995d641ffb90414a1723031bd09aa8aadc298848c7bfa53d1eceb`.
Новый release/tag/upload не создавался; publisher workflow не запускался.

Все восемь tasks выполнены фактически. `skip_specs: true`, delta specs нет,
main specs/runtime кроме одной projection, DDL, manifest/lock, версия,
публичный API, матрица CI, LICENSE/credits и publisher сохранены.
Archive/docs closeout не меняет source/tests/scripts/performance docs.

`openspec archive measure-large-queue-startup --yes` выполнен штатно:
Task status Complete, archive2027-01-01, delta specs отсутствуют. После переноса
strict validation19/0, docs links/MkDocs strict и diff check exit0. Closeout
содержит только openspec/ artifacts, actual evidence/config/roadmap.

## CI документационного closeout

Подписанный closeout
[`5b70f9c0700cdfc88134a4ac71def8ffc199eb36`](https://github.com/wa-pis/iddqueue/commit/5b70f9c0700cdfc88134a4ac71def8ffc199eb36)
отправлен обычным push main. Независимая проверка после его завершения:

| Actual run exact 5b70f9c0/main | Результат |
| --- | --- |
| [Tests53126175735](https://github.com/wa-pis/iddqueue/actions/runs/53126175735) |completed/success9/9|
| [Documentation53126175785](https://github.com/wa-pis/iddqueue/actions/runs/53126175785) |build/deploy success|
| [Manual audit53126188741](https://github.com/wa-pis/iddqueue/actions/runs/53126188741) |54locked+2tools,0/0 findings|

Все девять полных logs подтвердили прежние270/274tests,32consumer cases,
TERM/HUP без skips, matching backup tools14/18/19 и6tables, clean exactSHA,
27wheel profiles и source hashes, идентичные feature commit. Отдельный final
repo check подтвердил GitHub signatures и чистый main/origin/main; собственный
PGDATA отсутствует. Финальный read-only docs review нашёл только неоднозначную
раннюю строку CI pending: она исправлена в этом уточнении, других findings нет.
Его собственный CI проверяется после push, без предварительной отметки success.
