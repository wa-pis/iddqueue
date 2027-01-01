## Context

Предыдущие измерения не установили причину исторических5–11%: relation writes
переносятся между фазами, checkpoint одновременно меняет WAL/FPI, а WAL latency
варьируется. Нужен contemporaneous A/A, а не сопоставление разных дней.
Baseline main258854de; прежние scripts/raw остаются побайтово неизменными.

## Goals / Non-Goals

Цель — ограниченно оценить различимость projection effect относительно
наблюдавшейся вариативности одинакового пути. Primary endpoint — block499
после первого ACK; block500 и total показываются отдельно без выбора удачного
окна. Не вводятся performance SLA, runtime optimization или новые зависимости.
Непрохождение критерия не доказывает эквивалентность.

## Decisions

### Протокол до данных

Новый opt-in wrapper переиспользует существующие child/seed/guards. Каждому
sample предшествует fresh child и новая seed10000×16384B; выполняются1000
настоящих claim/ACK, проверяются полный ordered10000 trace, первые1000 и state.
Dedicated fresh PG19, durability on, без других клиентов и autovacuum только
синтетической очереди/TOAST. Условия: raw после seed и warm после completed
CHECKPOINT с существующим прогревом следующих999 payload. OS cache тёплый;
это не cold boot. Settings и SHA всех scripts/runtime входят в evidence.

Метки arm не являются SQL: ab A=full/B=id; aa-id A=id/B=id;
aa-full A=full/B=full. `mode` остаётся фактической projection. Пара задаётся
condition/comparison/block; reverse execution сохраняет ориентацию B/A.

Primary: два отдельных counterbalanced run, по5 measured blocks на condition,
в каждом все три comparison-пары adjacent arms. Порядок condition в первом
raw,warm, во втором warm,raw. Циклические сдвиги (ab,aa-id,aa-full) по blocks:
первый0,1,2,0,1; второй2,0,1,2,0. Первый arm чередуется по block; второй run
инвертирует polarity. За10blocks каждая comparison занимает позиции3/3/4 раза,
каждый arm первый5/10. Перед measured blocks — одна excluded warmup-пара на
comparison/condition. Итого144 children:120 measured,24 warmups.

Отдельная timing diagnostics: по2 measured blocks, два run с теми же правилами,
плюс warmups;72 children:48 measured,24 warmups. Всего216,168 measured и48
excluded warmups. Это не216 независимых наблюдений; единица анализа — пара/run.
Primary timing flags off, без новых snapshots/ps между первым next и1000ACK;
diagnostic flags track_io_timing/track_wal_io_timing on только своим sessions.
Intrusive snapshots не включаются в primary performance acceptance.

### Заранее заданный критерий

Для каждого run/condition/phase сохраняются все парные B/A rates, median log
ratio, median paired percent, ratio of medians, min/max. A/A-id и A/A-full
показываются отдельно. N — максимум abs(log(B/A)) обоих A/A данного окна/run.
Projection difference считается больше наблюдавшегося A/A разброса только
если abs(median(log AB))>N, magnitude>=5% и одинаковый знак в обоих primary
run; для runtime correction потребовался бы ещё конкретный дефект пути.
Это descriptive finite observed envelope, не confidence interval или
statistical significance. При непрохождении вывод — эффект не разрешён на
наблюдавшемся уровне вариативности. Дополнительные серии по результату не нужны.

### WAL/I/O и границы причинного вывода

Diagnostic summary сохраняет для каждой пары/фазы wall, WAL write_time,
wal_bytes/FPI и relation read/write/extend отдельно. При близком WAL work и
разной latency можно показать вариативность WAL без смены projection. A/A
содержит также scheduler/seed/checkpoint/order/background noise. WAL может
быть mediator; вычитание его времени не является pure UUID effect, остаток
не называется CPU. open_datasync включает sync cost в write_time; captured
settings фиксируют метод. Cumulative flush windows шире wall и включают
observer overhead; counters и wall не строго additive.

### Хранение и проверки

Новый wrapper, независимые regressions pairing/schedule/mapping/guards и
bounded smoke. Все samples/outliers/warmups/partial failures сохраняются;
raw gzip lossless с manifest SHA, plain summary и reproduction command.
Старые scripts/raw/docs history не переписываются. Проверяются315/310 на
отдельномPG19, штатные full gates, audit,9 actual CI jobs, Docs. Нового релиза нет.

## Risks / Trade-offs

Один host и конечная выборка не дают популяционных границ; высокий A/A noise
может оставить вопрос открытым. Checkpoint меняет WAL volume, warm SQL меняет
placement затрат. Подготовка216 children стоит времени, зато объём фиксирован
до данных. Не добавлять сложные модели или production tuning ради результата.

## Migration Plan

Только opt-in tooling/docs/tests: API, DDL, зависимости, версия, compatibility,
locks/LISTEN/retry/Results, лицензия и matrix сохраняются. Feature commit после
локальных проверок; actual CI и архивный closeout. Без tag/release/upload.
