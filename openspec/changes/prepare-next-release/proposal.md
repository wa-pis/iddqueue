## Why

После 0.13.0 в main накоплены проверенные исправления recover/Results,
security updates и расширение совместимости. Нужен подготовленный выпуск
0.14.0 с понятным переходом и новой приёмкой, без публикации.

## What Changes

- Поднять package/root-lock version до 0.14.0, сохранив dependency versions,
  markers, minimums, runtime/SQL, лицензию и credits.
- Перенести согласованные Unreleased entries в явно неопубликованную секцию
  0.14.0; добавить release notes и guidance для source build/upgrade.
- Явно описать уже реализованные **BREAKING** изменения Results: UUID string
  в exception.message и немедленный ResultTimeout для blocking timeout <= 0.
  Номер minor выбран из-за этого перехода; новых runtime изменений здесь нет.
- Выполнить новые locked/full release gates на Python 3.15/3.10 и отдельном
  PostgreSQL 19, аудит, clean wheel acceptance и фактический CI 9/9.
- Отправить подготовку отдельным commit в main; сохранить фактические
  counts/hashes/SHA и результаты CI в evidence.

## Capabilities

### New Capabilities

Нет.

### Modified Capabilities

Нет. skip_specs=true: исполняются существующие project-maintenance и
project-distribution; новые контракты не добавляются. Изменения Results
уже синхронизированы отдельными архивированными changes.

## Impact

pyproject.toml, root package в uv.lock, CHANGELOG, текущая release/source
документация и OpenSpec. Опубликованные install pins 0.13.0 и исторические
release notes сохраняются. Старый manual-only publisher остаётся закреплён
на проверенных assets 0.13.0. Tag/GitHub Release/PyPI и dispatch publisher
не входят в эту подготовку.
