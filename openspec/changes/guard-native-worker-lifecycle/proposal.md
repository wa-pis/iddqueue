## Why

Native SIGTERM/SIGHUP уже описаны и проверялись одноразовым acceptance probe,
но штатная suite не закрепляет завершение обычной активной задачи и полный
цикл reload с проверкой worker PIDs и соединений. Небольшие регрессии сохранят
это поведение при обновлениях Dramatiq, Python и PostgreSQL.

## What Changes

- Добавить управляемую активную задачу и SIGTERM/SIGHUP subprocess regressions
  на отдельной области выделенной тестовой БД, без фиксированных путей.
- Проверять committed started marker до сигнала, подтверждённое начало
  остановки до release gate, сохранённый результат, exit 0 и cleanup.
- При SIGHUP проверить смену worker PID, обработку backlog и новой задачи;
  завершение проверить SIGTERM с отсутствием worker connections/locks.
- Переиспользовать WorkerManager, сохранив прежние defaults для существующих
  tests; SIGKILL допустим только как cleanup при провале проверки.
- Уточнить эксплуатационную документацию и текущий roadmap; runtime,
  публичный API, SQL, зависимости, версия и девять сочетаний CI сохраняются.

## Capabilities

### New Capabilities

Нет.

### Modified Capabilities

Нет. `skip_specs: true`: tests закрепляют принятый native lifecycle,
Connection lifecycle/Requeue on shutdown в postgres-broker и существующие
maintenance checks. Новый публичный контракт не вводится.

## Impact

Functional tests, изолированный actor module и минимальные test helper
параметры, deployment guide/roadmap/OpenSpec. Старый acceptance остаётся
историей. Runtime, license/credits, manifest/lock, publisher и матрица CI
не меняются; новый tag/GitHub Release/PyPI upload не выполняются.
