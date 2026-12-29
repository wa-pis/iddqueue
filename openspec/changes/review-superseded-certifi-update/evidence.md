# Проверки PR #4

## Кандидат

Исходный PR e61070b1, main 6d9f2da; отдельный worktree, merge в процессе.
Конфликт uv.lock разрешён сохранением main. Lock, manifest, runtime, tests и
workflows совпадают с main. Проверялся HEAD main с незакоммиченным merge и
OpenSpec, а не чистый исходный e61070b1. Diff к main — только review/docs.

## Локальная приёмка

Новые venv 3.15.3/3.10.19, uv 0.14.0, настоящий PyPI. Новый PostgreSQL19.0,
только 127.0.0.1:55446, PGDATA `/private/tmp/iddqueue-pr45.WrFmh3/pgdata19`;
роль agrudin, IDDQUEUE_TEST_DATABASE=dedicated, dramatiq.queue/functest.witness.
Production URL overrides очищены; tests запускались последовательно.
Рабочие базы не использовались, после checks других client connections: 0.

| Проверка | Результат |
| --- | --- |
| uv lock --check | success |
| uv run --locked --extra binary --extra monitoring --group fastapi-example --group docs ruff check iddqueue tests/unit tests/func | success |
| Та же locked команда pytest tests/unit tests/func, Python 3.15 | 260 passed, 62.00s |
| scripts/check_release.sh, Python 3.15 / PG19 | success; 260 passed, 62.26s |
| scripts/check_release.sh, Python 3.10 / PG19 | success; 256 passed, 58.95s |
| Полный Ruff, uv pip check, async transaction, docs links/MkDocs strict | success на обоих Python; 49/36 packages |
| OpenSpec strict | 20 passed, 0 failed на обоих Python |
| uv build, wheel/sdist LICENSE, clean base/monitoring/sqlalchemy wheel profiles | все 6 installs success, оба installed quickstart result=5 |
| audit helper | 54 lock + 2 uv/uv_build, zero vulnerabilities/adverse statuses |
| Certifi SSLContext, Python 3.15/3.10 | 2026.11.20, 113 CA; CERT_REQUIRED/check_hostname=True, без внешнего соединения |

На 3.10 Certifi проверен isolated uv run --no-project --with certifi==2026.11.20,
так как HTTPX/FastAPI отсутствуют в штатном profile. SQLAlchemy 2.1.10/2.0.59.
Runtime/tests неизменны, assertions не ослаблены. Audit preview/retry warnings
и ожидаемые disconnect logs сохранены; ignores нет. OSV может не содержать
Git-only/unreviewed advisories; отдельная применимость записана в review.

Build hashes одинаковы на обоих Python:

- wheel `49bcdb51717eae337e4a5b5e6e9be987d3a4d8b6278b9da442a53cf903550e9e`;
- sdist `d4f5dbc2bdb6819268cd710b3a918b857199405f6dec05e80dabebec8663c8ad`.

## PyPI и resolver

54 registry records (55 с local project), только pypi.org/simple; все 808
artifacts (755 wheels + 53 sdists) сверены по filename/URL/SHA256/size с
официальным release JSON. Zero mismatches/missing/yanked. Headers, markers,
metadata, dependency graph и pyproject совпадают с main. Fresh copy без
inherited UV_*/VIRTUAL_ENV: uv lock --check --refresh --no-cache --no-config
--default-index https://pypi.org/simple --no-python-downloads --python
/path/to/python3.15: exit 0, 55 packages in 2.21s, lock не изменён.
Lock SHA256 `42dcdf1612de042cfd97aff08e3c7f3d40e54c4f3fdecb6eb22f48345f1f8671`.
Scripts/JSON/logs с префиксом pr4 сохранены в `/private/tmp/iddqueue-pr45.WrFmh3/`;
команды/counts/hashes зафиксированы здесь для истории.

## Remote CI

Push, PR Tests/Docs/manual audit, ручное слияние и main CI ещё предстоят.
PG сохранён только для последовательной приёмки PR #5, затем будет удалён.
Release/tag/PyPI не выполнялись.
