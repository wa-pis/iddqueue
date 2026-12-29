## Why

Grouped Dependabot PR #7 создал две полные матрицы Tests: на push bot branch
и pull_request. Повтор не добавляет проверки PR и расходует runners.

## What Changes

- Исключить только push веток dependabot/** из Tests, явно сохранить все tags.
- Сохранить PR, обычные branch pushes и manual dispatch, девять сочетаний,
  release gate, permissions, SHA и concurrency.
- Описать правило и границу старых веток, содержащих прежний workflow.

## Capabilities

### Modified Capabilities

- `project-maintenance`: источники запуска Tests без дублирования bot pushes.

## Impact

Только Tests trigger, руководство зависимостей и OpenSpec. Runtime, API,
SQL, зависимости, lock и версия пакета не меняются. Теги и release/PyPI
публикация не создаются; чужие PR/ветки не изменяются.
