## Context

См. proposal.md. FETCH_PENDING читает `message::text` для всех queued/consumed
строк очереди; fetch_pending_notifies материализует list[Notify]. __next__ уже
принимает ID-only hints, а consume_one возвращает authoritative полный payload.
Существующие specs закрепляют legacy hints, crash/retry/DQ/reconnect и locks.

## Goals / Non-Goals

**Goals:** измерить стоимость startup scan и принять минимальное SQL изменение
только на основании воспроизводимого A/B, сохранив существующие контракты.

**Non-Goals:** benchmark всего Dramatiq CLI/actor throughput, performance SLA,
новый fetch API, pagination/deque, индексы/DDL, cold-disk/cross-host claims.

## Decisions

1. Отдельный opt-in scripts/benchmark_startup.py без новых dependencies.
   Dedicated opt-in, явные PGHOST/PGDATABASE и witness обязательны. Только
   собственная UUID schema с owner/marker guard; cleanup не трогает default
   queue. Новый PGDATA19/роль/порт55452 изолирует эксперимент от рабочих БД.
2. Четыре case: 1000/10000 строк × 256/16384 bytes deterministic ASCII body.
   Данные готовятся вне child и таймера, одинаковые UUID/message/predicate,
   плохо сжимаемый body и фактический JSON UTF-8 размер фиксируются. Перед
   sample восстановить исходные queued данные в своей области и ANALYZE;
   не накапливать UPDATE bloat между trials. Нет конкурирующих producers.
3. Два варианта отличаются только FETCH_PENDING projection: full message и
   jsonb_build_object(message_id)::text. Consumer, prefetch=1, claim/ACK, filters
   и payload одинаковы. Один excluded warmup каждого варианта, затем пять пар
   AB/BA; каждый sample — свежий exec child. Raw samples/median/min/max сохраняются.
4. Consumer-first-claim latency: monotonic от первого next до полного claimed
   MessageProxy; imports, seed и CLI spawn исключены. Это не время старта actor.
   После первого claim фиксируются peak RSS и current RSS, затем первый ACK.
   Throughput следующих 499 claim+ACK (500 всего) измеряется отдельно от scan
   и RSS sampling; реальные IDs/state/done count проверяются.
5. RSS — RUSAGE_SELF high-water до/после first claim и drain; raw units и MiB
   раздельно, не называть разность allocated bytes. Linux KiB/Darwin bytes
   дополнительно проверяются bounded allocation probe и current RSS через ps.
   Measurement child не содержит объектов seed; parent RSS не используется.
6. EXPLAIN (ANALYZE, BUFFERS, TIMING OFF, FORMAT JSON) — отдельная диагностика,
   не замена клиентским latency/RSS. Warm-cache условия и hardware/runtime
   версии записываются; никаких cold IO или универсальных throughput обещаний.
7. Порог до измерения: case10000×16384 должен дать >=50% снижения median peak
   RSS после первого claim и >=20% снижения median first-claim latency. В остальных cases не принимать
   устойчивую регрессию first-claim >15% одновременно с >5ms или steady claim/ACK
   throughput >15%. При непрохождении изучить причину, а не ослаблять порог;
   допустимый итог — оставить runtime прежним и записать отрицательный результат.
8. Если польза подтверждена — заменить только FETCH_PENDING projection, сохранить
   list[Notify]/канал/JSON object с UUID, state/queue filters, LISTEN-before-scan,
   locks, authoritative claim и legacy reception. Регрессии: actual minimal scan
   для queued/abandoned, normal/DQ/namespace isolation, stale/missing/terminal
   после scan и полные актуальные args/options на claim. Existing tests сохраняются.

## Risks / Trade-offs

- RSS/latency зависят от ОС/cache/background → свежие children, чередование,
  raw ranges, единицы и ограниченные выводы; perf thresholds не входят в CI.
- Большой body создаёт I/O/память → bounded cases максимум около156MiB body,
  собственный instance, timeout children, guarded cleanup и последовательные runs.
- UUID scan всё ещё O(N), pop(0) остаётся → явно назвать ограничение, не расширять
  задачу новой buffering архитектурой без измерений и отдельного change.
- Internal scan hints изменятся → сохранить формат Notify и публичный MessageProxy;
  DQ, retry, crash, reconnect, cancellation и legacy hints проверяются полным suite.

## Migration Plan

После A/B и решения выполнить точные AGENTS checks, оба full gates315/310,
locked audit и OpenSpec strict. Отдельный signed feature commit/push main,
фактический CI9/9/Docs/audit, затем actual evidence/own PG cleanup/archive/docs
closeout и финальный CI. Без нового release/tag/upload. Откат SQL — возврат
одной projection, данные и schema migration не требуются.
