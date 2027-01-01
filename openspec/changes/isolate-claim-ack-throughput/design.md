## Context

См. proposal.md и архив measure-large-queue-startup. Runtime различается только
projection scan; subsequent claim/ACK код одинаков. Старые hashes подтверждают
множество1..500, но не порядок. Окно499 операций около0.4–0.5s, без фазовых
timestamps/I/O. Отдельный EXPLAIN full прочёл около13500 и записал около8600
shared blocks, ID47reads/0writes. Это гипотеза переноса оплаты dirty eviction
за границу таймера, а не causal evidence. Seed уже detoasts все payloads при
расчёте размеров, поэтому простое объяснение cold-vs-warm недостаточно.

## Goals / Non-Goals

**Goals:** различить runtime regression, фазовый seed/checkpoint эффект и шум;
исправить подтверждённую причину с сохранением прежних contracts.

**Non-Goals:** production tuning/SLA, отключение durability, новая очередь/
buffering architecture, обновление зависимостей, расширение support matrix.

## Decisions

1. Новый отдельный opt-in scripts/benchmark_claim_ack.py переиспользует guard,
   seed и scan expressions старого benchmark. Старый script/raw не переписывать.
   Новый fresh PGDATA19/role/token/port55453,0посторонних clients, только marked
   synthetic schema. fsync/full_page_writes/synchronous_commit не отключать.
2. Главный case прежний10000×16384, fresh child и reset/TRUNCATE/ANALYZE каждый
   sample; autovacuum только own queue/TOAST отключён. Одинаковые real claim/ACK
   и validation, prefetch1;1000distinct IDs/done. Первый claim отдельно, затем
   блок499 и блок500 операций; исходное окно499 остаётся видимым.
3. До результатов заданы четыре условия: raw (тот же dirty seed), raw-warm
   (dirty seed плюс target warmup), checkpoint (завершённый CHECKPOINT после
   seed), warm (checkpoint плюс target warmup). Это projection×checkpoint×warm
   factorial. Target warmup читает только следующие999 payloads после scan/
   first ACK, до таймера. Прогрев не передаёт
   body в Python и не изменяет rows; он нужен только как диагностическое
   вмешательство. CHECKPOINT — только на dedicated instance, не рекомендация
   для production и не часть runtime. Настройки сервера между arms одинаковы.
4. В каждом условии excluded warmup full/id и5AB/BA pairs. Primary run использует
   порядок raw/raw-warm/checkpoint/warm; confirmation разворачивает порядок
   условий и polarity AB/BA для баланса10пар. Все samples сохранять,
   primary effect — median paired ID/FULL rates, рядом прежний ratio-of-medians
   и min/max, first-claim/RSS и sequence digest. Primary acceptance непрерывный:
   между first next и1000th ACK нет ps/snapshot/flush queries, кроме явно
   заданного target warmup. Только clocks блоков499/500, validation и total
   first-next→last-ACK; prep duration отдельно. Parent snapshots до/после child
   снаружи этого окна. Resource HWM не требует subprocess или SQL.
   Отдельный --diagnostics run фиксирует wall/monotonic phase timestamps,
   pg_stat_checkpointer/bgwriter/io/WAL и собственные backend counters после
   seed/scan/preparation/blocks; это диагностические rates, не acceptance.
   Force flush вызывается у каждой своей measurement connection вне timers,
   observer clear snapshot; background stats могут запаздывать и завершённые
   counters не являются точным измерителем busy time внутри окна0.4s.
   Статистическая единица — пара/run, не499 или1000 независимых задач.
   Paired min/max и два counterbalanced repeats показывают неопределённость;
   пять пар не доказывают универсальную эквивалентность или узкий confidence interval.
   Ordered UUID trace внутри каждой пары MUST совпасть; иначе comparison
   недействительно, raw сохранить, устранить причину до вывода о performance.
5. Контроли CPU/parser, одинаковых ID hints после разных DB prep, resident
   shared_buffers и A/A включать при неразрешённом механизме; описывать изменение
   протокола до нового run, не выбирать только удачный результат. Отдельная
   профилировка не подменяет uninstrumented acceptance. Промежуточный ps должен
   быть одинаковым для обоих arms; при подозрении сравнить отсутствие ps.
   Если checkpoint/warm убирают penalty, отдельно выполнить time-only condition
   idle: dirty seed и ровно1s ожидания после first ACK до blocks, без prep SQL,
   по5pairs и counterbalanced repeat. Запрошенная задержка выбрана до data и не
   подгоняется под результат; реальный sleep может длиться дольше. Это coarse
   time-only intervention, не matched-time контроль preparation или scan offset:
   любой несовпадающий duration ограничивает причинный вывод, даже при prep<1s.
   CHECKPOINT также начинает новую full-page-image epoch и меняет WAL/flush cost;
   его эффект сам по себе не доказывает dirty eviction. Разделять relation IO,
   backend WAL/FPI и flush activity при проверке ожидаемого mediator.
   Ожидаемые signatures: dirty-eviction transfer — full платит writes в scan,
   ID больше writes в block499; checkpoint и target warm независимо уменьшают
   разницу, block500 её сужает. Чистый TOAST-cache эффект — target warm меняет
   misses, один checkpoint может не менять gap. Idle проверяет влияние одного
   elapsed time; сочетание counters и interventions должно различать эти случаи.
   Если новый raw не воспроизводит исходный penalty, отдельно повторить старый
   неизменённый benchmark с его ps/499 protocol: новые prerequisites/observer
   добавляют время до scan. Отсутствие повторения historical gap ограничивает
   вывод и не разрешает объявить точную причину старых samples без counters.
   После основных серий разрешён отдельный diagnostic run по1pair/condition с
   session-local track_io_timing/track_wal_io_timing=on, если счётчики подтверждают
   перенос операций, но не их стоимость. Протокол этого дополнительного профиля
   записать до его запуска; это post-data follow-up, не новый acceptance estimand.
   Сохранить исходные durability/shared_buffers/WAL settings. PGOPTIONS задавать
   только процессам собственного диагностического запуска, не ALTER SYSTEM.
   Все16children/полные timings сохранить; I/O timing overhead, instrumentation
   и исходные background/statlag ограничения исключают замену primary rates.
6. Критерий runtime regression до измерений: >=5% median paired slowdown в двух
   независимых повторениях после выравнивания checkpoint/target cache и
   конкретная воспроизводимая разница выполняемого пути. Отсутствие такого
   результата — «не подтверждено», не доказательство универсального равенства.
   Причину связывать с фактором только при повторяемом эффекте вмешательства
   и согласованных прямых counters/phase evidence; корреляции недостаточно.
   Для конкретного causal вывода нужны воспроизведённый raw penalty >=5%,
   одинаково направленное изменение paired effect хотя бы на5percentage points
   при соответствующем вмешательстве в обоих repeats и ожидаемая фазовая
   смена mediator counters. Если есть лишь отсутствие penalty после подготовки,
   итог ограничить «не подтверждено в settled условиях», не конкретной причиной.
7. Если runtime defect подтверждён — минимальная совместимая правка, содержательный
   RED/GREEN regression и повтор контролей с исчезновением дефекта без потери
   startup benefit. Если регрессия в методе — исправить measurement/reporting и
   детерминированными unit tests закрепить фазы/расчёт/guards; runtime сохранить.
   Ни отрицательный результат, ни новый causal вывод не заменяют старые raw.

## Risks / Trade-offs

- Snapshot/ps/profile overhead меняет фазы → только вне основных timers, durations
  всех подготовительных фаз записать; считать причинность ограниченно.
- WAL/checkpoint statistics накопительные и могут запаздывать → explicit flush,
  clear snapshot, стеновые отметки и серверные logs; не выдавать накопленное
  write_time за busy time внутри короткого окна.
- Synthetic dirty dataset больше shared_buffers → это изучаемый фактор,
  дополнительно settled/target-warm контроли; не менять production defaults.
- Разовый benchmark добавляет code → reuse existing helpers, bounded modes/
  sizes/timeouts, no dependencies/performance CI timing assertions.

## Migration Plan

До runtime edits выполнить контролируемые серии и независимое review причинности.
Затем exact AGENTS checks и full release gates315/310 на своём PG19, audit54+2,
OpenSpec strict/build/LICENSE/docs/wheel installs. Отдельный feature commit/push
main, actual9CI/Docs/audit. Зафиксировать actual evidence, guard-cleanup своего
PG, неизменность published0.14.0; archive и docs closeout с финальным CI.
Новый release/tag/upload не выполнять. Если runtime правка не потребуется,
откат ограничивается удалением нового opt-in инструмента/документации.
