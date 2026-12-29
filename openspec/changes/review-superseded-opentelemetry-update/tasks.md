## 1. Актуализация и независимое ревью

- [x] 1.1 После завершения PR #4 включить фактический main в исходный PR #5 обычным merge; записать base/head и сравнить весь lock/manifest/runtime/tests/workflows без downgrade и force.
- [x] 1.2 Записать официальный release/metadata/advisory review 1.45.0 → 1.45.2 → 1.46.2, реальный FastAPI dependency edge, native telemetry conditions и решение superseded.
- [x] 1.3 Проверить настоящий PyPI: все 54 registry records / ожидаемые 808 artifacts, filename/URL/SHA256/size/yanked, неизменные markers/root metadata/edges; выполнить fresh resolver без cache и overrides, подтвердить неизменный lock.
- [x] 1.4 Повторить public OTel smoke на новом Python 3.15 с фактической 1.46.2: W3C extract/inject, oversized rejection, attach/detach и asyncio isolation, metrics/logs/legacy shim; warnings не скрывать.
- [x] 1.5 Выполнить audit helper universal lock и uv/uv_build (ожидается 54+2), без исключений/ignores; расследовать сбои и подтвердить оба scope успешным запуском.

## 2. Локальная приёмка

- [x] 2.1 Подготовить новые venv Python 3.15/3.10 и собственный disposable PG19 с witness/marker; подтвердить фактические runtime versions и отсутствие рабочих БД.
- [x] 2.2 На обоих Python выполнить uv lock --check и exact locked Ruff/pytest с extra binary/monitoring, groups fastapi-example/docs; destructive tests выполнять последовательно на собственном PG19.
- [x] 2.3 На обоих Python выполнить полный scripts/check_release.sh: расширенный Ruff, unit/func, async transaction, pip check, docs/MkDocs strict, OpenSpec strict, build/LICENSE, clean base/monitoring/sqlalchemy wheel profiles и installed quickstart. Записать фактические counts/hashes/logs.
- [x] 2.4 Проверить финальную документацию/review/evidence и неизменность public bounds/markers/API/CI; отразить только фактические результаты, не ослаблять тесты или warnings.

Для 2.2 на каждом подготовленном venv, с его UV_PROJECT_ENVIRONMENT и
параметрами собственной выделенной БД, выполнить именно:

```sh
uv lock --check
uv run --locked --extra binary --extra monitoring \
  --group fastapi-example --group docs \
  ruff check iddqueue tests/unit tests/func
uv run --locked --extra binary --extra monitoring \
  --group fastapi-example --group docs \
  pytest tests/unit tests/func
```

Для 2.3 выполнить `sh scripts/check_release.sh` с UV/PYTHON, указывающими на
тот же подготовленный venv/toolchain; gate самостоятельно повторяет полные
проверки и сохраняет собственные фактические результаты.

## 3. PR, main и завершение

- [ ] 3.1 Отправить отдельный review commit в исходную bot branch обычным push; обновить описание PR и проверить актуальный head/base без auto-merge.
- [ ] 3.2 Дождаться PR Tests 9/9 и Documentation; запустить manual audit bot head, проверить точный checked SHA и оба audit scope, сохранить run IDs. Проверить candidate/CI merge tree и отсутствие дублирующего push Tests.
- [ ] 3.3 Вручную слить только проверенный head с expected SHA; дождаться main Tests 9/9/Docs и audit точного main SHA (manual, если paths-filter не создал run), записать фактические результаты.
- [ ] 3.4 После приёмки архивировать OpenSpec, проверить archive links/docs/strict validation, корректно остановить и убрать только собственный PGDATA. Release/tag/PyPI не создавать.
