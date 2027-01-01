# Review — startup scan

## Scope

Проверены tracked diff и untracked benchmark/docs/raw/OpenSpec artifacts.
Независимое read-only review runtime/метода и отдельный пересчёт обоих JSON
не нашли blocking defects. Новые tests дополнительно проверены основным
reviewer; их авторская самопроверка не считается независимым review.

## Findings и решение

- Runtime diff — ровно одна FETCH_PENDING projection. Предикаты queued/consumed
  и queue_name, namespace formatting и отсутствие ordering guarantee прежние.
  Scan не берёт advisory locks; LISTEN-before-scan и отдельная consume session
  сохранены. Claim по-прежнему возвращает durable полный payload. Legacy full
  hints, cancellation/terminal checks, ACK/NACK, retry и reconnect не менялись.
- Внутренние scan hints теперь содержат только canonical UUID; public consumer
  возвращает прежний полный MessageProxy, включая исходное spelling ID payload.
  DDL, dependencies, public signatures, version, license/credits и CI не менялись.
- Benchmark сравнивает только projection, seed/ANALYZE вне child/timer, свежие
  exec процессы исключают унаследованный peak родителя. RSS units отдельно
  проверены; first claim и subsequent499 claim/ACK разделены. Owner/marker guard,
  dedicated prerequisite и отсутствие FORCE/terminate ограничивают destructive
  операции собственной synthetic schema.
- Обе серии проходят исходные median thresholds без исключения samples.
  Startup выигрыш устойчив, однако subsequent throughput largest case ниже
  на11.16% и5.04%; confirmation содержит578.18/s и сильные paired outliers.
  Это принятый и явно описанный trade-off, не throughput improvement. Причина
  хвостов не установлена; наблюдение checkpoint не доказывает причинность.

## Оставшиеся ограничения

Warm-cache single-host Darwin/Python315/PG19 result не устанавливает SLA,
actor startup, cold IO или скорость полного drain. Scan остаётся O(N),
list.pop(0) сохраняется. Pagination/deque, новые индексы и performance CI gate
не добавлены. Улучшение относится только к Unreleased; published0.14.0 прежний.

Actual targeted RED/GREEN, полные local gates и remote CI записываются в
evidence.md по мере выполнения; prepared workflow не считается execution.
