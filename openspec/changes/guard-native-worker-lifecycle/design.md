## Context

Base main 7a4d840 чистый; повторный fetch подтверждён. См. proposal.md.
Старый acceptance document-graceful-worker-lifecycle использует sleep3 и
фиксированные /tmp paths. WorkerManager уже запускает native CLI с spawn,
4 processes/2 threads, но stop допускает SIGKILL fallback. ShutdownNotifications
test проверяет отдельный notify_shutdown actor; его семантику не меняем.

## Goals / Non-Goals

**Goals:** два воспроизводимых native signal tests на обычной активной задаче,
с результатами, сменой worker после HUP и проверкой освобождения ресурсов.

**Non-Goals:** новый supervisor/restart API, runtime fixes без обнаруженного
дефекта, изменения сигналов Dramatiq, exactly-once и новые CI jobs.

## Decisions

- Отдельный test actor module создаёт owned broker/pool после spawn, использует
  только PG* выделенной БД и уникальные application_name/schema/queue из test
  env. Parent создаёт Message и собственный backend; не импортирует module и
  не меняет global Dramatiq broker остальных tests.
- Controller держит двух-int session advisory gate, actor сначала commits
  started marker/PID, затем ждёт тот же transaction lock с bounded statement
  timeout. После сигнала тест ждёт shutdown log именно старого actor process,
  затем открывает gate. Это доказывает in-flight работу при обработанном signal;
  альтернативный sleep actor не даёт такого доказательства. Gate keyspace
  отделён от bigint message locks.
- WorkerManager получает минимальные opt-in параметры process/thread/log path;
  прежние 4/2 и поведение существующих fixtures сохраняются. Новые tests берут
  1/1 для детерминированной активной задачи и prefetched backlog.
- TERM: started marker, processed signal, release, result и done, supervisor
  exit 0, отсутствие своих sessions/locks. HUP: активная задача и небольшой
  backlog, release после shutdown marker, результаты конкретных message IDs;
  новый task исполняется новым worker PID. После reload старые sessions ушли,
  окончательный TERM также exit 0 и cleanup.
  Prefetched backlog может завершиться старым либо новым worker: обработка
  supervisor signal и фактическая остановка threads не атомарны. Для backlog
  проверяется сохранность результата, смена PID доказывается отдельной задачей
  после нового ready; более сильной гарантии порядок сигналов не даёт.
- Graceful path сам ждёт процесс и проверяет exit code. SIGKILL — только
  аварийная уборка при assertion/timeout, никогда признак successful shutdown.
  В finally сначала открыть gate, затем остановить own process group и удалить
  own schema. Использовать tmp_path, никакие старые fixed ports/paths.
- Наблюдаемые predicates и monotonic deadlines; короткий polling delay лишь
  снижает нагрузку. Проверить реальные TERM/HUP на обоих Python и повторяемость;
  отрицательный контроль с потерей graceful результата должен падать.

## Risks / Trade-offs

- Native HUP доступен на Unix → существующая CI matrix Ubuntu; если signal
  отсутствует, явно platform skip с причиной, прежняя поддержка не снимается.
- Зависимость от native shutdown log → уже существующий WorkerManager зависит
  от ready log; не парсить произвольные сообщения вместо SQL actor marker.
- Destructive tests → новый own PG19, exact path/port/role/token/queue/witness
  guard перед каждой suite; не использовать существующие PostgreSQL instances.
- Дополнительный subprocess startup → два коротких tests, без новых зависимостей
  и sleep workloads. Если выявлена проблема, исправлять причину, а не timeout
  или assertion ради зелёного CI.

## Migration Plan

Runtime/API/SQL/manifest/lock/LICENSE/version/publisher и девять CI сочетаний
сохраняются. Полные gates на Python3.15/3.10, actual feature CI, затем
архивный docs closeout и проверка его actual CI. Новый релиз не публикуется.
