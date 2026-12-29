# Проверки PR #5

## Кандидат

Base main `4d120f18ef1dab17adc621ed9fccf5bf00a1154c` после успешного PR #4
и его main CI; исходный PR `29bc0a317a887ac10c9240f8fc624606ef21fca5`.
Конфликт старого uv.lock разрешён сохранением всего main lock. Manifest,
runtime, tests и workflows также побайтово сохранены. Diff — только review/docs.
Локальные checks проверили main с незакоммиченным merge и OpenSpec, а не
исходный bot commit; будущему head проверки заранее не приписываются.

## Локальные проверки

Новые venv315-pr5/venv310-pr5, Python 3.15.3/3.10.19, uv 0.14.0, настоящий PyPI.
Собственный PG19.0 — только 127.0.0.1:55446, тот же выделенный экземпляр
задачи PR #4/#5 с PGDATA `/private/tmp/iddqueue-pr45.WrFmh3/pgdata19`.
Роль agrudin, dedicated marker, dramatiq.queue/functest.witness проверены;
production URL overrides очищены, destructive tests строго последовательно.
Рабочие базы не использовались. После проверок других client connections: 0.

| Команда / проверка | Фактический результат |
| --- | --- |
| uv lock --check, оба Python | success |
| uv run --locked --extra binary --extra monitoring --group fastapi-example --group docs ruff check iddqueue tests/unit tests/func | success на обоих Python |
| Та же locked команда pytest tests/unit tests/func, Python 3.15 | 260 passed, 65.92s |
| Та же locked команда pytest tests/unit tests/func, Python 3.10 | 256 passed, 58.85s |
| scripts/check_release.sh, Python 3.15 / PG19 | success; 260 passed, 64.56s |
| scripts/check_release.sh, Python 3.10 / PG19 | success; 256 passed, 58.16s |
| Полный Ruff, pip check, async transaction, docs/MkDocs strict | success на обоих Python; 49/36 packages |
| OpenSpec strict | 21 passed, 0 failed на обоих Python |
| uv build/LICENSE и clean base/monitoring/sqlalchemy wheel profiles | все 6 installs success, оба installed quickstart result=5 |
| audit helper | 54 lock + 2 uv/uv_build, zero vulnerabilities/adverse statuses |
| OTel smoke, новый Python 3.15 / API 1.46.2 | propagation/context/async isolation/metrics/logs/legacy shim success |

Smoke выполнен с PYTHONWARNINGS=default: deprecated _logs и oversized
traceparent warnings видимы, ничего не подавлено. На 3.10 FastAPI/HTTPX/OTel
отсутствуют по сохранённому profile. SQLAlchemy 2.1.10/2.0.59. Tests/assertions
и CI матрица не менялись. OSV может не содержать Git-only/unreviewed reports;
игноров/исключений групп нет, применимость рассмотрена отдельно в review.

Одинаковые build hashes обоих gate:

- wheel `49bcdb51717eae337e4a5b5e6e9be987d3a4d8b6278b9da442a53cf903550e9e`;
- sdist `d4f5dbc2bdb6819268cd710b3a918b857199405f6dec05e80dabebec8663c8ad`.

## PyPI и resolver

54 registry records (55 с local project), pypi.org/simple; 808 artifacts
(755 wheels + 53 sdists) совпали с официальным release JSON по
filename/URL/SHA256/size; 0 mismatches/missing/yanked. Headers, markers, root
metadata, dependency edges и pyproject равны main. В свежей копии без cache
и UV_*/VIRTUAL_ENV overrides: uv lock --check --refresh --no-cache --no-config
--default-index https://pypi.org/simple --no-python-downloads --python
/path/to/python3.15: exit 0, 55 packages in 2.69s; lock не изменён.
SHA256 `42dcdf1612de042cfd97aff08e3c7f3d40e54c4f3fdecb6eb22f48345f1f8671`.

Scripts/JSON/logs с префиксом pr5 сохранены под `/private/tmp/iddqueue-pr45.WrFmh3/`;
команды/counts/hashes здесь сохраняют основные результаты после очистки tmp.

## Remote CI

Push, PR Tests/Docs/manual audit, ручное слияние, main CI и архив ещё предстоят.
Release/tag/PyPI не выполнялись; собственный PG будет удалён после приёмки.
