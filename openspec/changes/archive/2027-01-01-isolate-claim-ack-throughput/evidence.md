# Контроль claim/ACK — 2027-01-01

## Исходное состояние и scope

Чистый checkout `3b5d514b78b70a9e9ad6a12041c9f52911942e8b`, fetch origin/main
подтвердил тот же head. Старые raw JSON и script041765…2039b сохраняются без
изменений. User запросил причинный контроль observed5–11% slowdown, исправление
подтверждённой регрессии, OpenSpec/checks/CI/отдельный main commit без релиза.

Прочитаны AGENTS/config/roadmap/specs, предыдущие proposal/design/tasks/review/
evidence, runtime и benchmark. Из old raw подтверждено одинаковое множество
IDs1..500 и одинаковый Seq Scan; порядок не записан. Главная проверяемая
гипотеза — dirty-buffer/TOAST работа full scan оплачена до subsequent timer,
ID часть оплачивает внутри; old EXPLAIN после samples не доказывает причинность.

## Изоляция

Fresh root `/private/tmp/iddqueue-claimcontrol.w92u6ysa`0700, helpers/env0600;
новый PGDATA19/role/token/claimcontrol_guard на127.0.0.1:55453. До init bind
свободного порта проверен. Guard exact path/host/port/role/token/queue/witness,
CREATEDB/superuser и0посторонних clients passed. Defaults128MB/1GB сохранены;
fsync/full_page_writes/synchronous_commit не отключались. Рабочие БД и старые
PGDATA не использовались.

Fresh Python3.15.3/3.10.19 venvs, uv0.14.0 и matching PG19 client tools.
Initial locked sync offline из существующего cache, не новый resolver.
Benchmark и functional checks используют последовательный DB slot.

## План и фактические результаты

Предварительно записаны четыре factorial условия, paired estimand, два counterbalanced повторения,
causality/runtime-regression criterion и правила сохранения samples в design.md.
Независимый method review до pilot потребовал дополнительный raw-warm контроль
и непрерывный primary path без intermediate ps/stats/flush; diagnostics отдельно.
Подтверждена backend-local семантика statistics flush: controller не может
принудительно flush чужие measurement/checkpointer stats, задержки учитываются.
Apply был ready0/8, strict20/0. Перед full data инструмент прошёл независимое
read-only review без blockers. Stable script SHA256:
`2707f2decad72d559d6ab3e91ab934f1e8bf614e718ab96b49f0510831139a93`.
Старый benchmark041765…2039b и runtime не менялись.

Final primary smoke315/310:по16fresh children, все четыре условия,1000distinct
claims/done, одинаковый полный order digest, child statistics пусты, cleanup
guarded successful. Diagnostic smoke315:8children/raw+warm/reverse, ownbackend
roles/counters и cleanup passed. Postguard0clients/0benchmark schemas.
Metadata фиксирует durability on, checksums on, wal_log_hints off, wal_buffers
512×8kB; default timing off. Статистика реально отражает операции своих backend,
но relation IO и WAL IO должны анализироваться раздельно.

29новых unit cases passed на315(0.30s)/310(0.32s), locked Ruff passed. Проверены
dedicated guards до connect, missing/duplicate/misordered pairs, paired estimand
против ratio-of-medians, отсутствие snapshots/ps в primary и границы499/500,
target warm/idle1s только послеfirstACK, backend-local flush/idle transaction.
## Контрольные серии и вывод

Фактически завершены 200 измерительных процессов: две непрерывные серии по
48 samples, отдельная диагностика16, idle12+12, повтор старого протокола48 и
дополнительный timing profile16. В warmups тоже сохранены исходные данные;
они исключены только из сводок. Дополнительный legacy RSS-unit probe не входит
в200. Независимый анализ проверил все summaries, timestamps, state counts,
order traces и source hashes. Между сериями нет reset statistics. У новых
контролей одинаковы ordered IDs1..1000 и полный scan1..10000; у legacy есть
лишь digest отсортированных500 IDs, прежний порядок задним числом не доказан.

Median paired ID/FULL изменения скорости следующего блока499:

| Условие | Primary | Counterbalanced confirmation |
| --- | ---: | ---: |
| raw | −2.34% | −16.14% |
| raw-warm | −16.13% | −7.63% |
| checkpoint | +16.21% | +9.86% |
| warm | −8.27% | +2.04% |
| idle, отдельные серии | +15.29% | −1.96% |

Все пары и ranges, блок500 и total1000 сохранены в performance docs и raw.
Total paired medians положительны во всех восьми основных сравнениях, но
отдельные пары включают большие отклонения обоих знаков. Статистическая единица
— пара/run, не тысяча независимых наблюдений.

Заранее заданные условия для runtime regression и конкретной причины прежних
5–11% **не выполнены**: raw penalty≥5% и settled penalty≥5% не повторились в
обоих runs. Численные пороги после данных не менялись. Код брокера не меняется;
это не доказательство универсального равенства performance.

### Установленный перенос стоимости между фазами

Отдельный diagnostic raw sample: listener до first ACK выполнил FULL8497
relation write operations (66.38MiB), ID96 (0.75MiB). Следующие499 claim/ACK:
FULL0, ID1629 writes (12.73MiB); следующий блок500:0 против1633. Это прямое
свидетельство разного распределения работы относительно timer, включая setup,
а не изолированный EXPLAIN после замеров. Target warm практически устранил block read misses,
но у ID осталось756/857 writes. CHECKPOINT убрал block relation writes у обоих
arms, одновременно увеличив WAL generation блока499 с9.079 до17.260MiB и FPI
до1052. Один CHECKPOINT поэтому не изолирует единственный фактор.

Фиксированная requested1s пауза без SQL дала +15.29%/−1.96%, что тоже меняет
короткое окно. Реальная пауза1.0006..1.0101s не matched-time preparation/scan:
фактический CHECKPOINT в отдельных samples длился до3.522s. Это ограничивает
причинный вывод, а не доказывает конкретную причину elapsed-time эффектом.

Старый benchmark повторён без изменения041765…2039b и без новых statistics
prerequisites. Largest case: ratio-of-medians−0.84%, median paired−9.39%
(range−54.94..+53.49%). Это разные estimands; прежние −11.16%/−5.04% не
переписаны. Startup benefit сохранился: first213.410→17.337ms,
peak465.750→48.938MiB.

### Дополнительный профиль стоимости I/O

После основных данных, до запуска отдельно объявлен profile16children:
тот же stable script, по1pair/condition, intrusive diagnostics и только
session-local track_io_timing/track_wal_io_timing=on через PGOPTIONS.
Read-only preflight подтвердил superuser context,0otherclients, PG19,
durabilityon и wal_sync_method=open_datasync; ALTER SYSTEM/reset не выполнялись.
Все остальные settings и source hashes совпали с основной серией.

Raw499 FULL: wall789.831ms, relation writes0ms, WAL writes343.258ms;
ID: wall885.939ms, relation writes3.564ms, WAL writes396.708ms.
Relation write time — лишь около0.40% ID wall time; одни counts не объясняют
wall gap96.108ms. В block500 WAL write time321.281/729.720ms при
wall881.449/1241.671ms. У warm499 relation writes0 у обоих, wall638.205/736.846ms.
Это отдельные диагностические observations, не performance acceptance и не
counterfactual speedup. open_datasync включает синхронизацию в write; отдельный
fsync counter0 не означает бесплатный durable commit.

Вывод: **перенос relation I/O между фазами установлен**, короткое исходное
окно недостаточно для общей оценки regression. Точная количественная причина
исторических5–11% не установлена: у old samples нет phase counters, новые данные
показывают большие колебания WAL/write latency, а raw/settled критерии не прошли.
Минимальная совместимая мера — отдельный opt-in контроль с total/499/500 окнами,
paired summaries, phase/order evidence и29 unit regressions; ненужная runtime
правка, production tuning или откат UUID scan не обоснованы.

Исходные JSON сохраняются byte-exact в семи gzip под docs/benchmarks с plain
claim-ack-2027-01-01-summary.json: все samples/outliers, raw/compressed SHA256,
settings и оба estimands доступны для независимого пересчёта. Старые JSON и
script сохранены побайтово; runtime/API/SQL/dependencies/version/matrix/LICENSE
остались прежними. Полные проверки и фактический remote CI фиксируются отдельно.

## Локальные проверки

Последовательно на собственном PostgreSQL19 прошли точные команды AGENTS и
полный scripts/check_release.sh для обоих fresh environments:

| Среда | Точный pytest unit/func | Pytest внутри full gate |
| --- | --- | --- |
| Python3.15.3 / PG19 | 303passed,75.90s | 303passed,73.01s |
| Python3.10.19 / PG19 | 299passed,74.23s | 299passed,71.21s |

Оба uv lock --check и точный Ruff passed; полный gate дополнительно проверил
locked sync/pip check, расширенный Ruff scripts/docs/examples, async actor
recipe, docs links/MkDocs strict, OpenSpec20/0, uv build, LICENSE/7SQL и installed
quickstart. Шесть clean wheel profiles: base/monitoring/sqlalchemy на обоих
Python. SIGTERM/SIGHUP2, consumer consistency32, benchmark regressions29 и
backup/restore1 выполнены без skips. Dump/restore19 соответствуют server19;
backup smoke проверил шесть таблиц.

На обеих средах артефакты одинаковы и совпадают с baseline source wheel/sdist:

- wheel15ef53b60ce3f052b37c991310b1e4b74e8be52bd9934d4a1a76c9f5166c0074;
- sdist39ea73c407506f18413f8a7a6e6347d8c5f4d96595251106099bbdfe15f55eee.

Native uv audit --locked:54packages,0vulnerabilities/0adverse statuses;
отдельный tools audit2packages,0/0. Experimental warnings оставлены, ignores
не добавлены. Девять planned local commands действительно exit0; это не
подмена remote CI. После финальных wording-only уточнений повторные docs links,
MkDocs strict и OpenSpec20/0 passed. Дополнительное независимое final review
сверило30табличных cells,144ranges и все семь byte-exact gzip; P1/P2/blockers нет.
Все три P3 уточнения формулировок применены. Исходные10565bytes performance.md
совпали с git baseline; не расширены исторические claims. CHANGELOG/README не
менялись: runtime/release/API изменений в этой задаче нет.

## Фактический feature CI

Отдельный signed feature commit
[3f7d594177768127ebd61f69acd5ac2ba490f65a](https://github.com/wa-pis/iddqueue/commit/3f7d594177768127ebd61f69acd5ac2ba490f65a)
отправлен обычным push в main после fetch, без force. HEAD/origin/main совпали,
working tree clean; подпись проверена.

- [Tests53167994273](https://github.com/wa-pis/iddqueue/actions/runs/53167994273): actual9/9completed/success.
- [Documentation53167994225](https://github.com/wa-pis/iddqueue/actions/runs/53167994225): build/deploysuccess.
- [Dependency audit53168041958](https://github.com/wa-pis/iddqueue/actions/runs/53168041958): manualmain,54+2packages,0vulnerabilities/0adverse statuses.

Независимо проверены полные девять logs: exact feature SHA/main/clean checkout,
Python/PG runtime,299tests на3.10 и303на остальных, benchmark29/consumer32/
native lifecycle2 без skips. Backup/restore1 в каждом job реально выполнен с
matching container pg_dump/pg_restore14/18/19 и шестью таблицами.
27clean wheel profiles, metadata/CLI0.14.0 и source wheel/sdist hashes совпали
с локальными. Ни один запланированный или подготовленный workflow не принят
за execution evidence. Отчёт feature-ci-ci-report.json сохранён локально.

## Cleanup и публикация

После feature CI fresh guard подтвердил0otherclients,0backup databases,
0startup/claimcontrol schemas. Проверены exact owner/marker/роль/порт/PGDATA
и command/PID собственного сервера; выполнен pg_ctl fast stop и удалён только
этот PGDATA19. Исходный cleanup helper в последнем assert ошибочно ожидал
сохранения transient Unix socket/lock. Остановка, проверка PID/port и удаление
уже прошли до этого assert; повторно разрушительные действия не выполнялись.

Private helper исправлен: ожидаемо исчезающие socket/lock исключены из
preserved paths. Отдельная read-only reconciliation exit0 сопоставила исходный
fresh guard/marker и stop log, проверила отсутствие PGDATA/socket/lock/PID,
отказ подключения и возможность bind55453,0own orphans по ps commands без
чтения process environments. Все expected logs/env/venvs и девять gate reports
сохранены; семь private raw побайтово соответствуют public gzip/manifest,
artifacts315/310 совпали с verified CI hashes. cleanup-report.json явно
отличает pre-delete guard от проверки уже удалённого экземпляра; новых DB
queries/нового PG/re-delete при reconciliation не было. Рабочие БД не трогались.

Read-only GitHub/PyPI/tag check подтвердил неизменность published0.14.0:
signed candidate/tag peeled ab5ed155d861f258390f5d63b4cda07cdbac25dd,
wheel e65822b654d4c51843c2182bb83a98a48845abce1581b776beece50b205279e0,
sdist4a1965086df995d641ffb90414a1723031bd09aa8aadc298848c7bfa53d1eceb.
GitHub assets digests и PyPI JSON совпали; файлы не yanked, latest0.14.0.
Новый release/tag/upload не создавались.

Все восемь tasks фактически выполнены. Change архивирован2027-01-01 без delta
specs; активных changes0. Повторные docs links, MkDocs strict и OpenSpec19/0
после archive passed. Closeout сохраняет source/tests/docs/benchmark bytes
feature commit. Приведённый выше remote CI относится к точному feature SHA;
каждый следующий main SHA требует отдельного actual CI, а не переноса результата.
