## Why

PR #4 предлагает Certifi 2026.10.18 поверх старого lock, тогда как main уже
содержит 2026.11.20. Старый diff может откатить проверенные версии и markers.
Нужны актуализация PR и независимая приёмка без downgrade.

## What Changes

- Обновить PR из main обычным merge; сохранить текущий lock и minimums.
- Проверить исходную и текущую Certifi по notes/metadata/advisories;
  записать, что обновление уже поглощено более новой версией main.
- Проверить PyPI lock, audit, чистые Python 3.10/3.15, выделенный PostgreSQL,
  полный gate и девять CI сочетаний перед ручным слиянием review-документации.

## Capabilities

Новых или изменённых контрактов нет. skip_specs=true: существующие требования
project-maintenance/project-distribution выполняются без нового API/SQL.

## Impact

Git history bot branch, OpenSpec и документация зависимостей. `uv.lock` должен
остаться равным main; manifest, runtime/tests/workflows, лицензия и credits
сохраняются. Auto-merge, release/tag/PyPI не выполняются.
