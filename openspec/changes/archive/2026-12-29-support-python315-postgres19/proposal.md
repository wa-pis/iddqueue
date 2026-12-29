## Why

Текущий CI проверяет только Python 3.10/3.13/3.14 и PostgreSQL 14/18.
Нужно подтвердить Python 3.15 и PostgreSQL 19 настоящим release gate, сохранив
все прежние сочетания и небольшой объём сопровождения.

## What Changes

- Сохранить шесть существующих обязательных jobs; добавить Python/PostgreSQL
  3.15/14, 3.10/19 и 3.15/19 с тем же полным gate и проверкой реальных версий.
- Проверить новый interpreter с бинарными и optional зависимостями, Results,
  advisory locks, crash/retry/reconnect, async publication и installed wheel.
- Обновить только PyYAML в docs group до исправленного 6.0.5+: поддержка
  Python 3.15 wheels и устранение CPU DoS CVE-2026-142207 в YAML parser.
  Остальные версии lock сохранять, если проверки не выявят необходимость.
- Обновить support policy, README, текущие руководства, CHANGELOG и roadmap
  по фактическим результатам; не приписывать новой матрице полный продукт 4×3.

## Capabilities

### Modified Capabilities

- `project-distribution`: девять обязательных сочетаний CI с сохранением
  прежних шести, проверка runtime версий и полный locked release gate.

## Impact

CI, docs dependency group/lock, документация и OpenSpec. Python >=3.10,<4,
Ruff py310, поддержка старых PostgreSQL и публичный API сохраняются.
Runtime/SQL менять только при подтверждённой несовместимости. Новых функций,
DDL, смены версии пакета, release/tag и публикации нет.
