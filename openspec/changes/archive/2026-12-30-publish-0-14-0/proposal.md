## Why

Пользователь явно авторизовал публикацию подготовленного IDDQueue 0.14.0.
Нужны новая приёмка финального main, immutable tag/assets, штатный OIDC upload
и проверка установки именно опубликованных файлов из настоящего PyPI.

## What Changes

- Актуализировать текущие installation guides, CHANGELOG и notes для 0.14.0,
  сохранив историю 0.13.0 и явные Results migration steps.
- Повторить locked release gate на собственном PostgreSQL, подтвердить
  candidate SHA, фактический CI 9/9 и hashes wheel/sdist.
- Создать подписанный tag v0.14.0 и stable GitHub Release с exact artifacts;
  закрепить штатный manual-only publisher на candidate/version/hashes.
- Выполнить Trusted Publishing, проверить readback GitHub/PyPI и clean
  installation, metadata/CLI/SQL/license, quickstart и async actor recipe.

## Capabilities

### New Capabilities

Нет.

### Modified Capabilities

Нет: skip_specs=true. Исполняются существующие project-maintenance и
project-distribution. Runtime, публичный API и DDL не меняются.

## Impact

Текущая документация, OpenSpec и фиксированные значения publish.yml. Версия
0.14.0 и dependency lock уже подготовлены; новые upgrades не входят в выпуск.
Сохраняются Python >=3.10, все девять CI combinations, PostgreSQL LICENSE,
авторство и благодарность upstream. Публикация PyPI необратима для версии;
повторный upload допустим только после проверки фактического registry state.
