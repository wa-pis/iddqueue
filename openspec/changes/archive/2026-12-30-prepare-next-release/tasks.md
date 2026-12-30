## 1. Версия и документация

- [x] 1.1 Установить package/root lock version 0.14.0; uv lock --check и сравнение с base должны подтвердить неизменность остальных records/artifacts/markers/dependency metadata и runtime/SQL.
- [x] 1.2 Подготовить CHANGELOG 0.14.0 и release notes с явными Results migration steps; проверить published pins 0.13.0, source-build filenames 0.14.0 и все новые ссылки docs checker/MkDocs strict.
- [x] 1.3 Независимым ревью подтвердить сохранение minimums/API signatures/лицензии/credits, всего CI и manual-only исторического publisher; подтвердить отсутствие новой tag/release/PyPI версии read-only проверкой источников.

## 2. Локальная приёмка кандидата

- [x] 2.1 Подготовить новые venv Python 3.15/3.10 и собственный PG19:55447; проверить фактические versions, PGDATA/role/marker/witness и отсутствие рабочей БД.
- [x] 2.2 На обоих Python выполнить точные locked Ruff/pytest команды AGENTS и uv lock --check; destructive tests запускать последовательно на собственном PostgreSQL.
- [x] 2.3 На обоих Python выполнить scripts/check_release.sh: полный Ruff/unit/func/async recipe/pip check/docs/MkDocs/OpenSpec/build/LICENSE/clean base-monitoring-sqlalchemy wheel profiles/installed quickstart; записать реальные counts/hashes.
- [x] 2.4 Выполнить audit universal lock и фактических uv/uv_build без ignores; оба scope должны завершиться успешно, warnings не подавлять.
- [x] 2.5 Записать base и точный dirty diff локальных gates, commands/versions/results/artifact hashes в evidence; проверить финальный docs/OpenSpec/diff и независимый review до commit.

## 3. Main и завершение

- [x] 3.1 Отправить подготовку 0.14.0 отдельным feature commit в актуальный main обычным push; сохранить фактический SHA без tag/release/publish операций.
- [x] 3.2 Дождаться Tests 9/9, Documentation build/deploy и audit именно feature SHA; проверить checked SHA и build hashes во всех jobs, записать фактические run IDs/status.
- [x] 3.3 После успешной приёмки сохранить remote evidence и архивировать OpenSpec; проверить archive links/docs/MkDocs/strict validation, не меняя main specs без delta.
- [x] 3.4 Повторно проверить собственный PGDATA/port/role/marker/0 других clients, остановить и удалить только свой PostgreSQL; записать фактическую очистку.

Для 2.2 на каждом подготовленном venv с его UV_PROJECT_ENVIRONMENT и PG*
выполняются команды:

```sh
uv lock --check
uv run --locked --extra binary --extra monitoring \
  --group fastapi-example --group docs \
  ruff check iddqueue tests/unit tests/func
uv run --locked --extra binary --extra monitoring \
  --group fastapi-example --group docs \
  pytest tests/unit tests/func
```

Полный gate повторяет необходимые проверки штатным entrypoint. Результат
будущего closing-archive CI не предполагается заранее; после push он
проверяется отдельно и его фактические ссылки включаются в итоговый отчёт.
