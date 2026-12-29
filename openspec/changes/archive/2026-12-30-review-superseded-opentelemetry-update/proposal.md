## Why

PR #5 предлагает OpenTelemetry API 1.45.2 поверх старого lock, тогда как main
уже содержит 1.46.2 с последующими исправлениями и поддержкой Python 3.15.
Прямое принятие старого diff может вернуть прежние версии и markers.
Нужны актуализация PR и независимая приёмка без downgrade после завершения PR #4.

## What Changes

- Включить актуальный main в исходную bot branch обычным merge без force;
  оставить весь lock и minimums из main, включая OpenTelemetry API 1.46.2.
- Независимо проверить releases, PyPI metadata/advisories и реальный dependency
  edge от optional FastAPI; записать, что исходное обновление уже поглощено.
- Проверить universal lock через настоящий PyPI, audit всех profiles/tools,
  чистые Python 3.10/3.15, выделенный PG19 и полный release gate.
- Проверить PR CI 9/9, Documentation и manual audit точного head, затем
  вручную слить review-документацию и дождаться main CI.

## Capabilities

### New Capabilities

Нет. `skip_specs: true`: новых delta specs и публичных возможностей нет.

### Modified Capabilities

Нет. Выполняются существующие project-maintenance/project-distribution
требования; API, SQL, lifecycle broker и публичные dependency bounds сохраняются.

## Impact

История bot branch, OpenSpec и документация зависимостей. `uv.lock` должен
остаться побайтово равным актуальному main после PR #4. Runtime, manifest,
tests/workflows, все девять CI сочетаний, лицензия и credits сохраняются.
Не добавляются SDK/exporters/tracing к брокеру. Auto-merge, release/tag/PyPI
не выполняются. Подготовленный change сам по себе не является выполненным
gate или CI данного кандидата.
