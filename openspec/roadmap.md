# План развития PostgreSQL-проекта

## Текущая очередь после 0.14.0

0.14.0 опубликован; после него выполнены небольшие работы по надёжности
существующего PostgreSQL-брокера. Сохраняются Python >=3.10, все девять сочетаний CI,
синхронный Psycopg 3 и at-least-once. Для текущей работы новые API, зависимости
и DDL не нужны; новая публикация требует отдельного запроса.

### Завершённый шаг — закрытие consumer с внешним пулом

**P2, небольшой guard существующего lifecycle выполнен:**
[guard-consumer-external-pool-close](changes/archive/2027-01-02-guard-consumer-external-pool-close/proposal.md).
Два bounded real-PG случая проверили прямой close с живым и потерянным LISTEN,
три удерживаемых message locks, одновременный возврат всех трёх слотов внешнего
пула и последующий reclaim/ACK новым consumer. Существующий close-test
покрывает один lock после requeue без LISTEN; native shutdown и Results
проверяют другие границы владения ресурсами. Нового runtime-дефекта не найдено.
Стоимость сопровождения низкая: один функциональный модуль и краткое
пояснение; API/DDL/deps/матрица прежние, новый operational SLA не вводится.
Локально по три targeted repeats на Python 3.15/3.10 прошли; пропуск close
любой из двух сессий дал по два смысловых падения, восстановленный прогон
зелёный. Штатные проверки и оба полных gates прошли: 386/382 tests,
шесть чистых wheel profiles и audit 54+2 без findings. 166 baseline-файлов
неизменны. Подписанный feature 0462826 отправлен в main:
[Tests 53310762035](https://github.com/wa-pis/iddqueue/actions/runs/53310762035)
— 9/9 success, [Docs 53310762027](https://github.com/wa-pis/iddqueue/actions/runs/53310762027)
build/deploy и [audit 53310780043](https://github.com/wa-pis/iddqueue/actions/runs/53310780043)
54+2 success. Все полные логи, 18 close/18 scan/27 terminal proofs,
прежние nonskip groups, matching backup tools и 27 wheel profiles проверены.
Собственный PostgreSQL удалён с fresh guard: ноль клиентов, временных БД/схем
и orphan processes; артефакты сохранены. Published 0.14.0/tag/assets/PyPI
неизменны, нового релиза нет. Main-spec deltas отсутствуют.

### Завершённый шаг — idle scan оставленной задачи

**P2, защита существующей доставки от регрессий выполнена:**
[guard-abandoned-consumer-scan](changes/archive/2027-01-02-guard-abandoned-consumer-scan/proposal.md).
Работающий reader сначала пропускает настоящий hint при живом lock владельца.
После потери только claim-сессии владельца повторный claim должен пройти
через существующий периодический scan без нового NOTIFY и перезапуска reader.
Два случая normal/DQ проверили сохранённые payload/UUID, прежние reader sessions,
ACK и освобождение lock. Новый runtime-дефект не подтверждён; test-only выбор
случайной ветки не обещает срок восстановления или exactly-once.
Стоимость сопровождения низкая: один ограниченный по времени тестовый модуль,
без нового API/DDL/deps/матрицы. По три целевых повтора на Python 3.15/3.10
прошли; пропущенный fallback snapshot даёт два ожидаемых смысловых падения,
восстановленный прогон зелёный. Штатные проверки и оба полных release gate
прошли: Python 3.15 — 384 теста, Python 3.10 — 380, шесть чистых wheel profiles
и audit 54+2 без findings. 165 baseline-файлов неизменны. Подписанный feature
416ffbe отправлен в main:
[Tests 53298951856](https://github.com/wa-pis/iddqueue/actions/runs/53298951856)
— 9/9 success, [Docs 53298951846](https://github.com/wa-pis/iddqueue/actions/runs/53298951846)
build/deploy и [audit 53298960267](https://github.com/wa-pis/iddqueue/actions/runs/53298960267)
54+2 success. Все полные логи, 18 новых и 27 прежних terminal proof records,
прежние группы без skips, matching backup tools и 27 wheel profiles проверены.
Собственный PostgreSQL удалён с fresh guard: ноль клиентов, временных БД/схем
и orphan processes; артефакты сохранены. Published 0.14.0/tag/assets/PyPI
неизменны, нового релиза нет. Main-spec deltas отсутствуют.

### Завершённый шаг — конечные результаты после потери LISTEN

**P2, защита от регрессий выполнена:**
[guard-results-terminal-reconnect](changes/archive/2027-01-02-guard-results-terminal-reconnect/proposal.md).
Сохранённое значение, отмена и сохранённая ошибка фиксируются во время разрыва,
до повторной подписки. Читатель получает сохранённое состояние без нового
уведомления. Проверяются внешний пул с одним соединением, UNLISTEN,
восстановление autocommit, состояние IDLE и повторное использование сессии.
Существующие reconnect tests сохраняют результат после новой подписки;
новый дефект runtime не подтверждён. Стоимость сопровождения низкая: один
ограниченный по времени функциональный тест с тремя параметрами. API, DDL,
зависимости и матрица не меняются; новая функция не добавляется.
По три повтора на Python 3.15/3.10 прошли. Два контроля с искусственными
ошибками дали ожидаемые смысловые падения; обычный прогон снова зелёный.
Локальные штатные проверки и оба release gate прошли: Python 3.15 — 382 теста,
Python 3.10 — 378; шесть чистых установок wheel и аудит 54+2 без findings.
137 защищённых baseline-файлов неизменны. Подписанный feature cdd9ce0 отправлен
в main: [Tests 53294170713](https://github.com/wa-pis/iddqueue/actions/runs/53294170713)
— 9/9 success, [Docs 53294170771](https://github.com/wa-pis/iddqueue/actions/runs/53294170771)
build/deploy и [audit 53294194638](https://github.com/wa-pis/iddqueue/actions/runs/53294194638)
54+2 success. Все полные логи, 27 новых proof records, прежние группы без skips,
matching backup tools и 27 wheel profiles проверены. Собственный PostgreSQL
удалён с fresh guard: ноль клиентов, временных БД/схем и осиротевших процессов;
артефакты сохранены. Published 0.14.0/tag/assets/PyPI неизменны. Новый релиз
не публиковался; main-spec deltas отсутствуют.

### Завершённый шаг — A/A-калибровка claim/ACK

**P2, ограниченная проверка завершена:**
[calibrate-claim-ack-aa](changes/archive/2027-01-01-calibrate-claim-ack-aa/proposal.md).
Выполнены144 primary и72 diagnostic children на fresh dedicated PG19,
168measured/48excluded warmups. Независимые пересчёты совпали; все traces,
settings/state/source hashes проверены. A/B499:raw−2.09%/+5.97%,
warm−3.76%/−23.59%. Только warm confirmation отдельно выходит за свой A/A
envelope; критерий обоих повторов не выполнен. A/A показывает широкий
разброс одинаковой projection и variable WAL latency при одинаковом WAL work,
но количественная причина исторических5–11% остаётся неустановленной.
Все raw/ranges/secondary windows — в [performance docs](../docs/performance.md#claim-and-ack-aa-controls).
Runtime/deps/DDL/API не меняются;76unit regressions passed315/310.
Стоимость сопровождения средняя для opt-in tooling и детерминированных tests;
performance CI gate и production tuning не вводятся. Новые серии нужны только
для нового узкого вопроса, не для поиска удобного результата.
Local315/PG19 exact/full379tests,310/PG19 exact/full375tests, оба полных gates,
6wheel profiles и audit54+2 passed. Signed feature5cf7b46 отправлен main;
actualTests53188100997 —9/9success, Docs53188101002 build/deploy и
manualaudit53188130383 success. Все9полных logs/exactSHA/clean/runtime,
76AA+29старыхbenchmark+32consumer+native2 без skips, matching backup tools
и27wheel profiles проверены. Own PG удалён с fresh guard0clients/backupDB/
schemas/orphans; logs/raw/artifacts сохранены. Published0.14.0/tag/assets/PyPI
неизменны, нового релиза нет. Main-spec deltas отсутствуют.

### Завершённый шаг — контроль снижения claim/ACK

**P2, ограниченный контроль выполнен:**
[isolate-claim-ack-throughput](changes/archive/2027-01-01-isolate-claim-ack-throughput/proposal.md).
Отдельный opt-in контроль сохраняет исходные A/B: четыре factorial условия
разделяют dirty seed, завершённый CHECKPOINT и равный прогрев целевых payload.
Непрерывная acceptance серия отделена от phase diagnostics. Измеряются реальные
claim/ACK, первое окно499 и следующий блок500, порядок UUID, phase timestamps
и I/O/WAL/checkpoint counters. Выполнены200измерительных процессов с excluded
warmups, двумя counterbalanced основными/idle сериями, старым протоколом и
отдельным timing profile. Полные raw и выводы — в [performance docs](../docs/performance.md#claim-and-ack-controls).

Критерий подтверждения runtime regression: >=5% median paired slowdown в двух
независимых повторениях после выравнивания checkpoint/target cache и конкретная
разница выполняемого пути. Критерий не выполнен: settled paired499 −8.27%/+2.04%.
Подтверждён перенос relation I/O между фазами. В отдельном профиле relation-write
time мало; это не устанавливает количественную причину исторических5–11%.
Сохранены оба estimands и все outliers; runtime/deps/DDL/API не менялись.
29unit regressions закрепляют guards, paired расчёт и границы фаз.
Local315/310 exact/full gates303/299tests,6wheel profiles и audit54+2 passed.
Feature3f7d594 подписан и отправлен в main; actualTests53167994273 —9/9success,
Docs53167994225 build/deploy и manualaudit53168041958 —success. Полные9logs,
29новых cases/32consumer/2native без skips, matching backup tools и27wheel
profiles/sourcehashes проверены. Own PG удалён с guard/read-only reconciliation,
published0.14.0/tag/assets/PyPI неизменны. Стоимость сопровождения средняя для разового
diagnostic script/детерминированных unit tests; performance CI gate и production
tuning не вводятся. Дальнейшие исследования latency требуют нового узкого
измерительного вопроса; отрицательный результат не основание расширять архитектуру.

### Завершённый шаг — измерение startup scan большой очереди

**P2:** [measure-large-queue-startup](changes/archive/2027-01-01-measure-large-queue-startup/proposal.md).
Добавлен отдельный opt-in A/B benchmark полной выборки сообщений и JSON hints
только с UUID, с теми же consumer, authoritative claim и ACK. Это измерение
существующего внутреннего пути, а не подтверждённый дефект или новый performance
контракт; `skip_specs: true`. [Метод](../docs/performance.md) отделяет первый
consumer claim от старта actor и throughput всего worker. Два полных прогона
четырёх case завершены: для10000×16384 median peak RSS466→49MiB, первый claim
234→20ms и229→18ms. Последующие499 claim/ACK медленнее на11.16% и5.04%; выбросы
сохранены, причина не установлена. Обе серии проходят заранее заданные пороги.
Принята замена одной SQL projection на UUID hints. Локально Python3.15/PG19:
274tests, Python3.10/PG19:270tests, оба полных gates/шесть wheel profiles и
audit54+2 passed; targeted oldSQL2failed/3passed, newSQL5passed и32consumer cases
на обоих Python. Feature
[aac305e9](https://github.com/wa-pis/iddqueue/commit/aac305e9d94b288eb50b48fff4804d2149257c4e):
[Tests53125469843](https://github.com/wa-pis/iddqueue/actions/runs/53125469843)9/9,
[Docs53125469937](https://github.com/wa-pis/iddqueue/actions/runs/53125469937)build/deploy
и [audit53125482492](https://github.com/wa-pis/iddqueue/actions/runs/53125482492)54+2 success.
Полные CI logs/SHA/clean/runtime/counts/source hashes проверены; собственный PG
удалён с fresh guard0clients/0backupDB/0startup schemas/0orphans.

Критерий пользы задан до измерения: для 10000 строк × 16384-byte body — снижение
median peak RSS после первого claim не менее 50% и median first-claim latency
не менее 20%. Остальные case 1000/10000 × 256/16384 проверяют отсутствие устойчивой
регрессии first claim одновременно более 15% и 5ms либо throughput последующих
claim/ACK более 15%. Нужны raw JSON, RSS units/probe, пять AB/BA пар в свежих children,
warm-cache условия, median/range и отдельная SQL диагностика. Минимальную замену
projection принимать только при выполнении критериев; допустим результат без
изменения runtime. Crash/retry/DQ/notification/locks regressions сохраняются.

Стоимость сопровождения средняя для разового воспроизводимого измерения и
низкая для изменения одного SQL expression; новый CI performance gate
не вводится. Публичный API, DDL, зависимости и матрица остаются прежними.
Оптимизация относится к Unreleased; published0.14.0 сохраняет прежний
полный scan. Новая публикация не выполняется.

### Завершённый шаг — backup/restore текущей схемы

**P2:** [verify-current-schema-backup-restore](changes/archive/2027-01-01-verify-current-schema-backup-restore/proposal.md).
Добавлен небольшой full-database logical rehearsal и
[runbook](../docs/backup-restore.md) на существующих PostgreSQL tools.
Это проверка прежних контрактов хранения и доставки, а не новый backup API
или подтверждённый runtime-дефект; `skip_specs: true`. Feature `6a0d27f`:
Tests [53119410502](https://github.com/wa-pis/iddqueue/actions/runs/53119410502)
9/9, Documentation53119410449 и audit53119410462 — success.

Критерий пользы: две новые UUID БД из template0 на dedicated instance,
настоящие custom dump/restore без `--create`/`--clean`, точное восстановление
шести таблиц с непустым prefix и посторонним namespace до target mutations.
Затем — чтение Results/cancellation, проверка optional storage и реальная
обработка/ACK queued и оставленной consumed задачи. TTL не продлеваются,
retention не меняется; scheduler автоматически не запускается. Smoke с
`--no-owner --no-privileges` не доказывает восстановление production roles/ACL,
tablespaces/extensions, external side effects или большой БД.

Стоимость сопровождения низкая–средняя: один guarded smoke с matching client
tools и CREATEDB, короткий runbook; CI использует tools уже существующего
PostgreSQL service. Локально Python3.15/PG19:269 tests, Python3.10/PG19:265 tests,
оба full gates/6 wheel profiles и audit54+2 passed. Полные логи всех девяти jobs
подтвердили smoke без skips и matching container tools14/18/19. Собственный PG
удалён с fresh guard; runtime, публичный API, DDL, зависимости, версия и лицензия
сохранены. Main specs не менялись, change архивирован; новой публикации нет.

### Завершённый шаг — native worker lifecycle

**P2:** [guard-native-worker-lifecycle](changes/archive/2027-01-01-guard-native-worker-lifecycle/proposal.md).
Добавлены два небольших subprocess tests для уже принятого поведения
SIGTERM/SIGHUP. Это закрепление прежнего native lifecycle, а не исправление
подтверждённого runtime-дефекта; `skip_specs: true`, новые main-spec требования
не нужны. Реализация и локальная приёмка завершены: шесть повторных targeted
runs, содержательный negative control, exact/full gates Python3.15/PG19
268 tests и3.10/PG19 264 tests, шесть clean wheel profiles и audit54+2 без
findings. Signed feature
[b4c07e5](https://github.com/wa-pis/iddqueue/commit/b4c07e5a21ac89730bb5fc005c30b4c9f6269d23)
отправлен в main: [Tests53113963310](https://github.com/wa-pis/iddqueue/actions/runs/53113963310)
9/9, [Docs53113963320](https://github.com/wa-pis/iddqueue/actions/runs/53113963320)
build/deploy и [audit53113998317](https://github.com/wa-pis/iddqueue/actions/runs/53113998317)
54+2 success. Оба lifecycle tests без skips выполнены во всех девяти jobs;
полные logs/SHA/runtime/counts/metadataCLI/source hashes проверены. Own PG
удалён с fresh guard, orphan workers нет. Change архивирован2027-01-01; новый релиз не опубликован.

Критерий пользы: committed started marker доказывает начало активной задачи;
после сигнала advisory gate открывается только при shutdown marker старого
worker. TERM сохраняет результат и `done`, supervisor выходит с кодом 0.
HUP сохраняет активную задачу и backlog, новая задача выполняется новым worker
PID; последующий TERM также завершается с кодом 0. После остановки нет своих
database sessions и locks. Используются выделенная тестовая БД, уникальные
schema/queue/application_name и временные пути; SIGKILL допустим только для
уборки при провале проверки. Короткий polling delay не заменяет проверку
наблюдаемого состояния.

Стоимость сопровождения низкая–средняя: два коротких tests и минимальные
opt-in параметры существующего WorkerManager с прежними defaults. Runtime,
публичный API, SQL, manifest/lock, версия и девять CI сочетаний сохраняются.

### Предыдущий завершённый шаг

**P1 в очереди сопровождения, severity P2:**
[rescan-queue-after-listener-reconnect](changes/archive/2026-12-31-rescan-queue-after-listener-reconnect/proposal.md).
До исправления после разрыва только LISTEN-сессии consumer восстанавливал подписку,
но мог пропустить queued задачи, опубликованные во время разрыва,
до следующего уведомления или случайного scan. Дефект подтверждён разбором
кода и PostgreSQL regression. Исправление и локальная приёмка завершены:
266/262 tests на Python3.15/3.10 с собственным PG19, два полных gates,
шесть чистых wheel profiles и audit54+2 без findings. Feature
[a20f765](https://github.com/wa-pis/iddqueue/commit/a20f765f6575a8dda1f1ef66ca4643d6233675cd)
отправлен в main: [Tests52911763451](https://github.com/wa-pis/iddqueue/actions/runs/52911763451)
9/9, [Docs52911763500](https://github.com/wa-pis/iddqueue/actions/runs/52911763500)
build/deploy и [audit52911817845](https://github.com/wa-pis/iddqueue/actions/runs/52911817845)
54+2 success. Полные CI logs/SHA/metadata/CLI/hashes проверены; собственный PG
удалён с fresh guard. Change архивирован; исправление остаётся Unreleased,
новый релиз не опубликован.

Польза проверяется конкретным сценарием: после восстановления LISTEN задача
из gap доступна обычному claim без следующего NOTIFY и с отключённым случайным
scan. Живая consume-сессия и её active lock сохраняются; normal/DQ и отдельная
область хранения изолированы, пустая очередь возвращается к обычному ожиданию.
Стоимость сопровождения низкая: один существующий путь consumer и небольшие
регрессии, без нового механизма переподключения или расширения матрицы.

### Следующие небольшие работы

Другие небольшие работы пока не выбраны. Следующий change выбирать по
конкретному operational case и новым измерениям; отсутствие выбранной задачи не означает наличие
нового дефекта или необходимость расширять API.

Кандидат **P2** — сохранение `cancel_requested` после потери стартовавшего
worker и ручного `recover`: request→retry и recovery покрыты отдельно, их
стык пока нет. Два bounded случая с запросом/без запроса должны проверить
запрет/разрешение нового старта, terminal result и ACK/lock cleanup. Стоимость
низкая: один функциональный модуль без нового API/DDL/deps. Дефект не
подтверждён, выполнение потребует отдельного change и фактической приёмки.

### Границы и отложенные решения

- Синхронный Psycopg 3 и четыре обязательные зависимости; SQLAlchemy,
  Prometheus и HTTP-стек остаются опциональными. Новую зависимость принимать
  только при конкретной экономии кода или доказанной необходимости.
- Сохранить стандартные Dramatiq middleware, CLI и PostgreSQL в качестве
  механизмов исполнения и эксплуатации. Собственный orchestration engine,
  ORM, web-admin, cron/calendar scheduler и глобальный scheduler приоритетов
  отложены; exactly-once не обещается.
- Существующие Domain, transactional enqueue и interval scheduler сохраняются.
  Новые API и async broker rewrite отложены до конкретной потребности;
  достаточно исправлений, проверок и понятных ограничений.
- Снятие Python 3.10/PostgreSQL 14 — отдельное отложенное решение по политике
  поддержки с migration guidance. Сейчас сохраняются Python >=3.10 и все
  девять CI сочетаний; матрица не расширяется на промежуточные версии.
  Зависимости обновлять пакетами по риску, release gate оставить одним
  штатным entrypoint.

## Исторический журнал

Ниже сохранены решения, планы и фактические проверки на указанные даты.
Старые формулировки «следующая очередь», private, число CI jobs и статус
публикации относятся к своему этапу; актуальная очередь приведена выше.
Архивы и evidence сохраняют исходную историю и не служат новыми задачами.

## Публикация 0.14.0 — 2026-12-30

[publish-0-14-0](changes/archive/2026-12-30-publish-0-14-0/tasks.md):
версия 0.14.0 опубликована на
[GitHub](https://github.com/wa-pis/iddqueue/releases/tag/v0.14.0) и
[PyPI](https://pypi.org/project/iddqueue/0.14.0/).
Подписанный кандидат ab5ed15 и tag v0.14.0 указывают на один commit;
publisher dfa1500 загружает его проверенные wheel/sdist без пересборки.
Матрицы кандидата, тега и publisher прошли по 9/9 jobs; документация и аудит
54 зависимостей + 2 инструментов успешны.
[OIDC workflow](https://github.com/wa-pis/iddqueue/actions/runs/52794692183)
завершился успешно, файлы и SHA256 совпали локально, на GitHub и в PyPI.

Новые полные локальные проверки на Python 3.15/3.10 и собственном PostgreSQL 19
прошли 260/256 тестов, шесть установок wheel и примеры обработки задач.
Отдельно проверены шесть чистых установок опубликованной версии из настоящего
индекса: CLI, metadata, SQL, лицензия, quickstart и async-рецепт.
Собственный PostgreSQL удалён после проверки принадлежности и клиентов.
Публикация не добавляет изменений runtime, API, DDL или зависимостей.
Переход Results описан в [release notes](../docs/release-0.14.0.md),
а [evidence](changes/archive/2026-12-30-publish-0-14-0/evidence.md) сохраняет SHA, хеши, числа
тестов, ссылки на все CI jobs и успешный повтор внешне прерванного gate.
Следующая публикация требует нового запроса.

## Подготовка 0.14.0 — 2026-12-30

[prepare-next-release](changes/archive/2026-12-30-prepare-next-release/tasks.md):
подготовлена source version 0.14.0, [CHANGELOG/release notes](../docs/release-0.14.0.md)
с Results migration (message/args[0] — UUID, blocking timeout <= 0 — ResultTimeout).
На этапе подготовки опубликованной оставалась 0.13.0; нового runtime/DDL/dependency upgrade нет.
Feature [0e01b53](https://github.com/wa-pis/iddqueue/commit/0e01b536be9bdee793d47ac8e046361f2a15254a):
[Tests 9/9](https://github.com/wa-pis/iddqueue/actions/runs/52732524837),
[Documentation build/deploy](https://github.com/wa-pis/iddqueue/actions/runs/52732524714),
[audit54+2](https://github.com/wa-pis/iddqueue/actions/runs/52732524927) success.
Новые local gates 3.15/PG19 (260 tests), 3.10/PG19 (256 tests), 6 clean wheel
profiles и quickstart прошли; hashes идентичны всем 9 CI jobs.
Change архивирован с [evidence](changes/archive/2026-12-30-prepare-next-release/evidence.md);
собственный PostgreSQL удалён с fresh guard. Tag/GitHub Release/PyPI не выполнялись.

## Ревью устаревшего OpenTelemetry PR #5 — 2026-12-29

[review-superseded-opentelemetry-update](changes/archive/2026-12-30-review-superseded-opentelemetry-update/tasks.md):
сохранить 1.46.2 и весь lock main@4d120f1 после PR #4. Исходное предложение
1.45.2 поглощено новой версией; отдельный review проверяет parsing advisories,
Logs API и native FastAPI telemetry. Локальные gates 3.15/3.10 на PG19,
PyPI808/fresh resolver/audit54+2 и OTel smoke прошли.
PR #5 вручную слит как [21496f8](https://github.com/wa-pis/iddqueue/commit/21496f8225dbbed2472c0f1fcaa3943b4b91ef3e);
main [Tests 9/9](https://github.com/wa-pis/iddqueue/actions/runs/52616970420),
[Documentation](https://github.com/wa-pis/iddqueue/actions/runs/52616970268) и
[manual audit](https://github.com/wa-pis/iddqueue/actions/runs/52617040440) success.
Change архивирован; [evidence](changes/archive/2026-12-30-review-superseded-opentelemetry-update/evidence.md)
содержит точные head/base, counts/hashes и обе CI-приёмки. Нового runtime/API/SQL
и публикации нет.

## Ревью устаревшего Certifi PR #4 — 2026-12-29

[review-superseded-certifi-update](changes/archive/2026-12-30-review-superseded-certifi-update/tasks.md):
сохранить Certifi 2026.11.20 и весь актуальный lock. Старое предложение
2026.10.18 поглощено main; новый dependency bump не нужен. Независимый разбор
CA/security/minimums записан в review. Локальные full gates 3.15/PG19 (260 tests)
и 3.10/PG19 (256 tests), PyPI808/audit54+2/SSLContext прошли.
PR #4 вручную слит как 4d120f1; main [Tests 9/9](https://github.com/wa-pis/iddqueue/actions/runs/52614063320),
[Documentation](https://github.com/wa-pis/iddqueue/actions/runs/52614063252) и
[manual audit](https://github.com/wa-pis/iddqueue/actions/runs/52614149185) success.
Change архивирован с [evidence](changes/archive/2026-12-30-review-superseded-certifi-update/evidence.md);
нового runtime/API/SQL и публикации нет.

## Ревью Dependabot PR #7 — 2026-12-29

[review-dependabot-python-updates](changes/archive/2026-12-29-review-dependabot-python-updates/tasks.md):
main влит без конфликтов; проверены все 19 обновлений, 808 PyPI artifacts,
fresh resolver и audit 54 lock + 2 tools. Локальные полные gates на Python
3.15/PG19 (260 tests) и 3.10/PG19 (256 tests) прошли. Сохраняются minimums,
markers, API и девять CI сочетаний. [Review](changes/archive/2026-12-29-review-dependabot-python-updates/review.md)
фиксирует остаточные AnyIO/HTTPX/Platformdirs reports и неприменимость текущих
путей. PR [Tests 9/9](https://github.com/wa-pis/iddqueue/actions/runs/52587480678),
Docs/audit прошли; ручной squash merge d0d578e проверен в main:
[Tests 9/9](https://github.com/wa-pis/iddqueue/actions/runs/52588198425),
[Documentation](https://github.com/wa-pis/iddqueue/actions/runs/52588198336),
[audit](https://github.com/wa-pis/iddqueue/actions/runs/52588198305) success.
Change архивирован с [evidence](changes/archive/2026-12-29-review-dependabot-python-updates/evidence.md),
main specs не меняются. Публикации нет.

## События Tests без повторов Dependabot — 2026-12-29

[deduplicate-dependabot-tests](changes/archive/2026-12-29-deduplicate-dependabot-tests/tasks.md):
узкий filter только для push веток dependabot/, со всеми tag pushes, PR и
manual dispatch. Матрица из девяти сочетаний и весь gate сохраняются.
Локально 260 tests и полный gate прошли. Feature 8e7bea4:
[Tests 9/9](https://github.com/wa-pis/iddqueue/actions/runs/52573282127),
[Documentation](https://github.com/wa-pis/iddqueue/actions/runs/52573282192) и
[audit](https://github.com/wa-pis/iddqueue/actions/runs/52573282145) success.
Main spec синхронизирован, change архивирован с
[evidence](changes/archive/2026-12-29-deduplicate-dependabot-tests/evidence.md).
Старые ветки получают правило после обновления workflow из main. Публикации нет.

## Автоматизация зависимостей — 2026-12-29

[automate-dependency-maintenance](changes/archive/2026-12-29-automate-dependency-maintenance/tasks.md):
один weekly audit universal lock и uv/build tools, monthly grouped updates uv
и Actions и отдельные security groups. Без auto-merge, изменения runtime/API
или снятия девяти CI сочетаний. Локально прошли 260 tests и полный release
gate; audit проверил 54 lock records и два build tools без findings. Feature
a3d4522: [Tests 9/9](https://github.com/wa-pis/iddqueue/actions/runs/52476809509),
[Documentation](https://github.com/wa-pis/iddqueue/actions/runs/52476809579),
[push audit](https://github.com/wa-pis/iddqueue/actions/runs/52476809456) и
[manual audit](https://github.com/wa-pis/iddqueue/actions/runs/52477205755)
успешны; managed uv/Actions runs также success. [Grouped PR #7](https://github.com/wa-pis/iddqueue/pull/7)
был оставлен для отдельного ревью; позднее слит в review-dependabot-python-updates, без auto-merge. Main spec синхронизирован,
change архивирован с [evidence](changes/archive/2026-12-29-automate-dependency-maintenance/evidence.md).
Будущие cron/security PR не выдаются за уже выполненные. Публикации нет.

## Python 3.15 и PostgreSQL 19 — 2026-12-29

[support-python315-postgres19](changes/archive/2026-12-29-support-python315-postgres19/tasks.md):
прежние шесть сочетаний сохранены, границы 3.15/14, 3.10/19 и 3.15/19
проверены тем же полным gate. Обновлён только PyYAML 6.0.3 → 6.0.5
для docs/Python 3.15 и исправления YAML parser. Локальные полные gates прошли:
238 tests на 3.15/19 и 234 tests на 3.10/19; аудит и чистые wheel installs
прошли. Feature-коммит 28b2548: [Tests 9/9 success](https://github.com/wa-pis/iddqueue/actions/runs/52469347700),
[Documentation success](https://github.com/wa-pis/iddqueue/actions/runs/52469347559),
Dependency Graph success. Main spec синхронизирован; change архивирован с
[evidence](changes/archive/2026-12-29-support-python315-postgres19/evidence.md).
Совместимость Python 3.10/PostgreSQL 14 сохраняется; публикации нет.

## Общий deadline Results — 2026-12-29

[fix-results-overall-deadline](changes/archive/2026-12-29-fix-results-overall-deadline/tasks.md):
единый бюджет получения соединения, переподключений и уведомлений реализован.
238 tests и полный release gate прошли локально. Feature-коммит 1ebdca9
проверен в [Tests: 6/6 success](https://github.com/wa-pis/iddqueue/actions/runs/52465980119)
и [Documentation: success](https://github.com/wa-pis/iddqueue/actions/runs/52465980065).
Main spec синхронизирован, change архивирован с [evidence](changes/archive/2026-12-29-fix-results-overall-deadline/evidence.md).
Без DDL и зависимостей. Нулевой blocking timeout сразу даёт ResultTimeout;
для snapshot сохраняется block=false. Крупные новые возможности не входят
в изменение, публикация не авторизована.

## Сопровождение личного форка — 2026-12-28

Приоритет — сохранить небольшой PostgreSQL-брокер с понятным восстановлением
и воспроизводимой установкой. [Ревью и результаты проверок](changes/archive/2026-12-28-refresh-reviewed-dependencies/review.md)
относятся к коммиту b51ff22, отправленному в main: 219 local tests,
полный clean release gate, 54 пакета без OSV findings, все шесть CI jobs и
Documentation success. Все четыре изменения синхронизированы и архивированы;
ниже сохранены критерии их приёмки. Новых активных features нет.

| Порядок | Изменение | Критерий готовности |
| --- | --- | --- |
| 1 | [Защита тестовой БД](changes/archive/2026-12-28-guard-disposable-test-database/tasks.md) | Без подтверждения очистка невозможна, при переподключении живы посторонние сеансы |
| 2 | [Восстановление и ручной повтор](changes/archive/2026-12-28-protect-active-queue-recovery/tasks.md) | ACK активного обработчика сохраняется, оставленные задачи возвращаются в очередь |
| 3 | [Результаты и диагностика](changes/archive/2026-12-28-normalize-result-identifiers/tasks.md) | Разные записи одного UUID используют общий канал, ошибки ожидания не содержат аргументы |
| 4 | [Обновление зависимостей](changes/archive/2026-12-28-refresh-reviewed-dependencies/tasks.md) | Чистая установка из lock, аудит, сборка и подтверждённая матрица CI |

### Предложения следующего шага на дату ревью

Измерение startup memory и проверка retention/backup/restore перенесены
в актуальную очередь в начале документа. Пересмотр срока поддержки
Python 3.10/PostgreSQL 14 отложен отдельным решением; прежние проверки
сохраняются. Источники прежнего предложения о сроках upstream-поддержки:
[Python](https://devguide.python.org/versions/) и
[PostgreSQL](https://www.postgresql.org/support/versioning/).
Эти предложения не были начаты в рамках ревью 2026-12-28.

## 0.13.0 — стабильный выпуск

[publish-0-13-0](changes/archive/2026-10-07-publish-0-13-0/proposal.md): стабильный 0.13.0 опубликован в GitHub/PyPI. Local200tests55.87s; candidateCI37675872261sixsuccess, publisherCI37676365249sixsuccess, OIDC37676419804success. Signedcandidate09a8393/tagv0.13.0; exact GitHub/PyPI hashes, cleanindexsync/asyncactorrecipespassed. Release notes/docs/changelog обновлены. Runtime/SQL побайтово идентичны RC5; DDL не требуется. Change архивирован.

## RC5 — выпуск 2026-10-07

[publish-rc5](changes/archive/2026-10-07-publish-rc5/proposal.md): RC5 опубликован в GitHub и PyPI с async transactional enqueue. Release gate: 200 tests passed; candidate и publisher CI 6/6, Documentation success. OIDC run 37588338940 success; SHA256 GitHub/PyPI совпали, clean index installation и async actor recipe прошли. Документация и About обновлены, security diff: 20 paths, 0 findings. Change архивирован.

## Async transactional enqueue — завершено 2026-10-07

[add-async-transactional-enqueue](changes/archive/2026-10-07-add-async-transactional-enqueue/proposal.md): реализованы awaitable single/batch методы для caller Psycopg AsyncConnection, delay/dedup/savepoint, cancellation и атомарные business/task/NOTIFY проверки. 200 local tests passed in 55.90s; runnable actor recipe/cleanup, Ruff/lock/docs/OpenSpec passed. Signed dc6539b, GitHub signature verified; Tests 37581161072 first-attempt 6/6, Documentation 37581161030 success, matrix build/LICENSE/installed-wheel gates passed. Main specs синхронизированы, change архивирован. Без DDL/новых dependencies; sync broker и SQLAlchemy adapter сохранены. API опубликован в RC5; опубликованный RC4 неизменен.

## Tooling — 2026-10-04

[migrate-to-uv](changes/archive/2026-10-04-migrate-to-uv/proposal.md): выполнен переход Poetry → uv, lock/dev groups/build/CI/release gate/docs. Версии зависимостей сохранены; 143 tests passed, installed wheel/quickstart/LICENSE passed, CI 37228008729 6/6 success. Main spec synced; change архивирован. Runtime и публикация вне scope.

## Security remediation — 2026-10-04

[fix-notification-payload-disclosure](changes/archive/2026-10-04-fix-notification-payload-disclosure/proposal.md): medium CWE-200 исправлен: ID-only ENQUEUE/ACK/NACK, restricted-role regression, migration guidance. 143 tests passed, CI 37225306000 6/6 success, main spec synced; change архивирован. Публикация вне scope.

## Документация перехода — 2026-10-04

[document-upstream-comparison](changes/archive/2026-10-04-document-upstream-comparison/proposal.md): выполнено: ссылка upstream, таблица различий и инструкция migration/rollback. Upstream fixtures upgrade/backup restore проверены; 131 tests passed; CI 37224331994 6/6 success. Change архивирован; runtime и публикация вне scope.

Транзакционная отправка реализована и архивирована 2026-10-02 (38 тестов прошли). Координация PostgreSQL реализована и архивирована 2026-10-02 (45 тестов прошли). Совместимость middleware и композиции Dramatiq проверена и архивирована 2026-10-02 (51 тест прошёл). Диагностика ошибок и выборочный retry реализованы и архивированы 2026-10-02 (56 тестов прошли). Метрики очереди реализованы и архивированы 2026-10-02 (58 тестов прошли). Изоляция namespace реализована и архивирована 2026-10-02 (63 теста прошли). Все шесть запланированных локальных фич завершены; GitHub setup завершён: wa-pis/iddqueue, private, main; все шесть jobs run 37057164073 прошли. Выполненная миграция и оставшиеся шаги GitHub отражены отдельно в `modernize-postgres-broker`.

| Порядок | Change | Результат | Зависимость |
| --- | --- | --- | --- |
| 0 | [modernize-postgres-broker](changes/archive/2026-10-02-modernize-postgres-broker/tasks.md) | Psycopg 3, Dramatiq 2.2.1, новый GitHub-проект и CI | Базовая работа |
| 1 | [transactional-enqueue](changes/archive/2026-10-02-transactional-enqueue/proposal.md) | Выполнено: бизнес-данные и задача в одной транзакции | Runtime миграции |
| 2 | [postgres-coordination](changes/archive/2026-10-02-postgres-coordination/proposal.md) | Выполнено: лимиты, барьеры и group completion callbacks без Redis | Runtime миграции |
| 3 | [dramatiq-feature-compatibility](changes/archive/2026-10-02-dramatiq-feature-compatibility/proposal.md) | Выполнено: pipelines, groups, async actors, retry exhaustion callback, timedelta | Runtime; group callbacks после coordination |
| 4 | [failed-task-management](changes/archive/2026-10-02-failed-task-management/proposal.md) | Выполнено: ошибки, диагностика и выборочный retry | Runtime миграции |
| 5 | [postgres-queue-metrics](changes/archive/2026-10-02-postgres-queue-metrics/proposal.md) | Выполнено: backlog и возраст задач, опциональный Prometheus | Runtime; согласовать metadata с failed-task-management |
| 6 | [result-namespace-isolation](changes/archive/2026-10-02-result-namespace-isolation/proposal.md) | Выполнено: изоляция схем/префиксов, уведомлений, locks и результатов | Runtime; область хранения переиспользуется coordination/metrics |

Порядок рекомендованный: первый этап — транзакционная отправка и backend координации. Изоляцию namespace желательно включить до многопользовательского использования и согласовать до стабилизации схемы coordination. Возможности middleware проверяются через стандартные реализации Dramatiq, без собственного orchestration engine. Actor priority документируется как локальный порядок prefetched-сообщений worker; глобальный планировщик приоритетов не включён.

Пользователь выбрал IDDQueue: репозиторий, distribution/import/CLI — iddqueue. GitHub: wa-pis/iddqueue, private; удалённая матрица прошла. Публикация в PyPI не входит в этот план без отдельного запроса.

CLI init/stats/purge/recover/flush на нестандартных schema/prefix проверены 2026-10-02: 64 теста прошли. Все независимые локальные задачи baseline завершены; задачи 5.1–5.5 завершены; baseline синхронизирован и архивирован.

## Сохранение лицензии форка

[preserve-fork-license](changes/archive/2026-10-02-preserve-fork-license/proposal.md) — выполнено: сохранение полного LICENSE/copyright DALIBO в исходниках и wheel/sdist, README attribution и проверка упаковки в CI. LICENSE и метаданные в wheel/sdist проверены; отрицательные проверки успешны. Публикация не выполнена. Этот этап независим от решения об имени GitHub-проекта.

CI-регрессии retry wakeup и изоляции recover test исправлены; локально 65 tests passed.
Предыдущие changes завершены и архивированы. Публикация пакета требует отдельного запроса.


## Следующая очередь работ — 2026-10-03

[extend-postgres-capabilities](changes/archive/2026-10-03-extend-postgres-capabilities/proposal.md) —
этап 1 завершён (80 tests passed, все шесть CI jobs run 37063065568 success); этап 2 завершён (87 tests passed, шесть CI jobs run 37065548460 success); этап 3 завершён (97 tests passed, шесть CI jobs run 37069326903 success); этап 4 завершён (102 tests passed, шесть CI jobs run 37070389403 success); этап 5 завершён (105 tests passed, шесть CI jobs run 37071887095 success); этап 6 завершён (113 tests passed, шесть CI jobs run 37072742814 success); этап 7 завершён (120 tests passed, шесть CI jobs run 37073608454 success). Proposal, design, семь delta specs и
[tasks](changes/archive/2026-10-03-extend-postgres-capabilities/tasks.md) описывают этапы.
Каждая фича выполняется последовательно и фиксируется отдельным commit.

| Этап | Возможность | Зависимость |
| --- | --- | --- |
| 1 | Дедупликация отправки: ключ, TTL, конкурентные producers | Transactional enqueue |
| 2 | Pause/resume очереди, включая DQ и prefetched tasks | Control table/migration |
| 3 | Отмена до старта и cooperative cancellation | Pause/start gate |
| 4 | AgeLimit, TimeLimit, ShutdownNotifications, Callbacks, CurrentMessage | Стандартный middleware Dramatiq |
| 5 | Opt-in история попыток, CLI, retention | Lifecycle hooks |
| 6 | Атомарная пакетная отправка | Enqueue/dedup API |
| 7 | PostgreSQL interval scheduler, несколько процессов | Dedup + transactional enqueue |

Новые возможности являются расширениями IDDQueue. Этап 4 проверяет встроенные
middleware Dramatiq. Fixed interval scheduler не включает cron/calendar.
Дедупликация подавляет публикацию и не обещает exactly-once execution.
Heartbeat после подготовки плана авторизовал apply, sync и archive; все семь
этапов выполнены последовательно и отправлены в main отдельными commits.
Main specs синхронизированы, change архивирован 2026-10-03. Активных этапов этого
roadmap не осталось; новая функциональность требует отдельного OpenSpec change.
Публикация пакета не выполнялась и требует отдельного запроса.

## Ревью и сопровождение — 2026-10-04

Следующая работа авторизована пользователем через автоматизацию; порядок строго
последовательный, без реализации поверх активного запуска.

| Приоритет | Change | Состояние | Проверка |
| --- | --- | --- | --- |
| 1 | [fix-consumer-notification-consistency](changes/archive/2026-10-04-fix-consumer-notification-consistency/proposal.md) | R1–R4 исправлены; 130 tests passed; CI 37192114318 6/6 | [review/repro](changes/archive/2026-10-04-fix-consumer-notification-consistency/review.md), затем regressions/full suite/CI |
| 2 | [adopt-project-maintenance-practices](changes/archive/2026-10-04-adopt-project-maintenance-practices/proposal.md) | Оба этапа завершены: 131 tests, CI 37196894638 6/6; main spec синхронизирован, архив 2026-10-04 | CI/package/docs checks, policies и installed quickstart подтверждены |

Consumer исправлен и архивирован 2026-10-04. adopt-project-maintenance-practices завершён и архивирован 2026-10-04: CI, docs, policies и installed quickstart проверены. Доступных задач roadmap не осталось.
Docs/CI долги не дублируются в runtime change. Использовать Ponytail и Caveman,
не сокращая контракты/проверки. После каждого change — separate commit/push,
actual evidence, sync/archive. При отсутствии доступной работы автоматизация
приостанавливает себя; tag/PyPI publication по-прежнему требуют отдельного запроса.

## FastAPI — 2026-10-04

[document-fastapi-integration](changes/archive/2026-10-04-document-fastapi-integration/proposal.md):
выполнено: 147 tests passed, implementation CI 37229478184 и archive CI 37229692085: 6/6; архив 2026-10-04. Проверяемый пример lifespan + async endpoint
с отправкой через thread, отдельный worker, acceptance на PostgreSQL и документация
ограничения async-транзакций. Зависит от существующего broker; runtime API и схема
не меняются. [Задачи](changes/archive/2026-10-04-document-fastapi-integration/tasks.md).

## Release candidate — 2026-10-04

[prepare-rc-release](changes/archive/2026-10-05-prepare-rc-release/proposal.md): 0.13.0rc1 подготовлен, 147 tests passed, candidate CI 37230705441 и archive CI 37230962005: 6/6; архив 2026-10-05. Точные artifacts, release notes,
миграция, dev Pygments advisory, полный gate и actual CI перед передачей RC.
Tag/release/package upload — отдельный шаг. [Задачи](changes/archive/2026-10-05-prepare-rc-release/tasks.md).

## Публикация RC

[publish-rc-release](changes/archive/2026-10-05-publish-rc-release/proposal.md): GitHub prerelease
v0.13.0rc1 опубликован, remote hashes проверены. PyPI 0.13.0rc1 опубликован через OIDC, hashes и чистая index installation проверены;
обе операции завершены. Change архивирован 2026-10-05.

## Очистка репозитория

[clean-legacy-repository](changes/archive/2026-10-05-clean-legacy-repository/proposal.md): obsolete
Poetry runner/config/assets удалены, docs/dev setup обновлены; 147 tests passed.
Signed commit ef611d2, actual CI 37233116835 6/6; архив 2026-10-05.

## Актуализация документации

[reconcile-current-documentation](changes/archive/2026-10-05-reconcile-current-documentation/proposal.md):
current RC/install/status, API/migration limits и historical/performance context
исправлены; local docs/Ruff/lock/OpenSpec passed; signed d793ea8, CI 37233573387 6/6, архив 2026-10-05.

## Корневой README

[refresh-root-readme](changes/archive/2026-10-05-refresh-root-readme/proposal.md): короткий обзор и
проверенный quickstart, recipes отдельно; local docs/example/build/LICENSE passed.
Signed ade489b, actual CI 37234026977 6/6; архив 2026-10-05.

## Сайт документации

[publish-documentation-site](changes/archive/2026-10-05-publish-documentation-site/proposal.md): MkDocs/readthedocs,
пошаговые UI/CLI guides, strict CI и GitHub Pages опубликованы. Signed 46cf6bb; Tests
37237297166 6/6, Documentation 37237297097 success; public site/search проверены. Архив 2026-10-05.

## GitHub About

[update-github-project-page](changes/archive/2026-10-05-update-github-project-page/proposal.md): description, документация homepage и семь topics обновлены; GitHub readback подтверждён 2026-10-05.

## Разделение tooling и проекта

[clean-project-tooling-layout](changes/archive/2026-10-05-clean-project-tooling-layout/proposal.md): test actors и
Compose перенесены из корня, скиллы исключены из Git; 147 local tests passed. Signed
220c52f, Tests 37353269772 6/6, Documentation 37353269808 success; архив 2026-10-05.

## Ponytail simplification

[simplify-development-tooling](changes/archive/2026-10-05-simplify-development-tooling/proposal.md): удалён dev watch extra, redundant argparse defaults и docs Makefile; 147 local tests passed, CI 37359430071 6/6, Documentation 37359434787 success. Signed 0562f65; архив 2026-10-05. Watchdog остаётся зависимостью MkDocs.

## RC2 — 2026-10-06

[publish-rc2](changes/archive/2026-10-06-publish-rc2/proposal.md): 0.13.0rc2 опубликован на GitHub/PyPI. Candidate 784bd30; 147 tests, CI 37516016275 6/6; OIDC 37516414169 success. Remote hashes и clean index installation подтверждены, архив 2026-10-06.

## Исследование actor initialization — 2026-10-06

[investigate-actor-initialization](changes/archive/2026-10-07-investigate-actor-initialization/proposal.md): подтверждена ранняя привязка Dramatiq actor и отсутствие automatic rebind; план native/deferred alternatives, позднего DSN, доменных actors, одного bootstrap, штатных multi-process workers и Docker deployment; FastAPI optional. Выбран и реализован Domain API в add-domain-actors. Task 2.6 проверен 2026-10-07 на Colima containerd: Dockerfile/default CMD, две billing replicas по два процесса, queue isolation, connection samples и graceful shutdown. Signed c33b461, actual Tests 37533505783 6/6, Documentation 37533505839 success. Все 11 tasks завершены; архив 2026-10-07.

## Domain actors — 2026-10-07

[add-domain-actors](changes/archive/2026-10-07-add-domain-actors/proposal.md): реализация Domain queue/qualified names
и late startup registration, native Actors, framework-independent multi-domain worker/Docker example.
Завершено и архивировано 2026-10-07: 158 local tests, полный gate, signed a38e127; Tests 37531822792 6/6, Documentation 37531822886 success. Main spec синхронизирована. API не входит в опубликованный RC2.

## RC3 — 2026-10-07

[publish-rc3](changes/archive/2026-10-07-publish-rc3/proposal.md): 0.13.0rc3 опубликован на GitHub/PyPI с Domain API. Candidate 911ca1a; 158 local tests, CI 37536626612 6/6; OIDC 37537043153 success. Remote hashes/clean index installation/quickstart проверены; архив 2026-10-07. RC1/RC2 неизменны.

## Внешнее управление схемой — 2026-10-07

[document-external-schema-management](changes/archive/2026-10-07-document-external-schema-management/proposal.md): план документации/проверок существующего explicit DDL и external migration runner. Auto-migration flag не требуется; RC2 -> RC3 без DDL. Завершено: 160 tests, CI 37539694974 6/6; внешняя схема/runtime без CREATE проверены, main spec synced, архив 2026-10-07.

## Доменные метрики и SQLAlchemy — 2026-10-07

После external schema documentation: [add-domain-observability](changes/archive/2026-10-07-add-domain-observability/proposal.md), затем [add-sqlalchemy-transaction-adapter](changes/archive/2026-10-07-add-sqlalchemy-transaction-adapter/proposal.md). Оба changes завершены и архивированы: snapshot/Prometheus domain aggregation и optional sync SQLAlchemy caller transaction. Async SQLAlchemy не поддерживается этим adapter; published RC3 неизменен.

Domain observability завершён 2026-10-07: 165 tests, actual CI 37540304330 6/6, signed 6e65d5e; main spec synced и архив. SQLAlchemy adapter завершён: 173 tests, CI 37541082307 6/6 после rerun старого timing test; signed 1feb1df, main spec synced, архив 2026-10-07.

## Debugging metrics kit — 2026-10-07

[add-debugging-metrics-kit](changes/archive/2026-10-07-add-debugging-metrics-kit/proposal.md): guide, optional external exporter и Grafana dashboard на существующих метриках. Local 175 tests, 12 PromQL queries promtool validated; signed fd1a012, CI 37542481082 6/6 и Documentation 37542481148 success. Main spec synced, архив 2026-10-07. Published RC3 unchanged.

## Custom recipes — 2026-10-07

[document-custom-recipes](changes/archive/2026-10-07-document-custom-recipes/proposal.md): guide со своим domain/bootstrap/producer, запуском и checklist. Docs strict и exact Python example result 5 passed; signed 0d13b7c, CI 37543145122 final 6/6 после rerun старых timing tests, Documentation 37543145134 success. Архивирован; runtime/RC3 unchanged.

## Engineering readiness — 2026-10-07

[verify-engineering-readiness](changes/archive/2026-10-07-verify-engineering-readiness/proposal.md): installed wheel atomicity/domain/results, 2340tasks/120.66s multi-worker SIGKILL/restart, shutdown connections0, actual Grafana13.2.3 render. Найдены dotted-domain PromQL error, non-specific ACK/random tests и hard-restart native inprogress stale5. [fix-readiness-observation-gaps](changes/archive/2026-10-07-fix-readiness-observation-gaps/proposal.md) — исправления завершены и архивированы; signed227df9f, actualTests37555126713 6/6, Documentation37555126707success. Publication не выполнялась; readiness следующего RC не объявляется.

[document-graceful-worker-lifecycle](changes/archive/2026-10-07-document-graceful-worker-lifecycle/proposal.md): native SIGHUP8results/newPIDs и active-task SIGTERM/exit0/connections0 подтверждены; deployment guide signals/timeouts/container grace обновлён. 175 local tests passed, actual CI37547185094 6/6 и Documentation37547185152success; архив2026-10-07.

Readiness verification завершена и архивирована:175tests57.96s, CI37547185094 6/6. Три findings исправлены последующим fix-readiness-observation-gaps; исходная проверка сохраняет исторические результаты.

## RC4 security remediation — 2026-10-07

Standard Codex Security review commit28044df: medium malformedNOTIFY/lowlocalComposebinding; runtime/scriptsCI/executabletests/examples reviewed, prose/dependencyfeeds partial. [fix-malformed-notification-handling](changes/archive/2026-10-07-fix-malformed-notification-handling/proposal.md) signed190932d Tests37553480914actual6/6/Documentation37553480856success; [restrict-local-postgres-example](changes/archive/2026-10-07-restrict-local-postgres-example/proposal.md) signedde9f077 Tests37554835896actual6/6/Documentation37554835914success. Full188tests61.47s, restricted-role malformed regression and alternate UUID ACKlocks confirmed. Spec synced/security changes archived. [publish-rc4](changes/archive/2026-10-07-publish-rc4/proposal.md) выпущен; RC3 assets immutable.

## RC4 release gate fixes — 2026-10-07

[fix-single-claim-lock-acquisition](changes/archive/2026-10-07-fix-single-claim-lock-acquisition/proposal.md): SeqScan reentrant advisory-lock leak reproduced onPG14/18; one-time scalar InitPlanfix and ACK/NACKregression. Signed6eb5aac. [fix-crash-test-message-correlation](changes/archive/2026-10-07-fix-crash-test-message-correlation/proposal.md): controlledstarted/readygate and task-specificresult/filteredACK, signedca68594. Final191tests57.97s, actualTests37557035497firstattempt6/6, Documentation37557035482success; earliercandidateCI failurespreservedinevidence. Bothchangesarchived. RC4tag/GitHub/PyPI publication completed.

## RC4 — 2026-10-07

[publish-rc4](changes/archive/2026-10-07-publish-rc4/proposal.md): 0.13.0rc4 опубликован на[GitHub](https://github.com/wa-pis/iddqueue/releases/tag/v0.13.0rc4)/[PyPI](https://pypi.org/project/iddqueue/0.13.0rc4/). Signedcandidate/tagca68594;191localtests57.97s, actualcandidateTests37557035497firstattempt6/6/Documentation37557035482success. Publisherd273248 Tests37557474420sixsuccess, tagTests37557356139sixsuccess, OIDC37557486173success. RemoteGitHub/PyPIhashes1fd710c4wheel/25a03c41sdistmatch, cleanindexcombinedextras/imports/quickstartresult5verified. Staticsecurityreviewtwofindingsfixed; furtherSeqScanlockleakandcrashoraclefixescomplete; earlierfailedcandidatesrecordedinevidence. NoDDLfromRC3, no priorRCassetschanged. Releasechangearchivedafteracceptance; newpublicationrequiresnewrequest.
