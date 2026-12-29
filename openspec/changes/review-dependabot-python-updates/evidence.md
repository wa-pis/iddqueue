# Проверки PR #7 — 2026-12-29

## Кандидат и изоляция

PR head `271adb947f0131b3dfe288800ba9ff783aaad24a`, main
`36e72d1e4cc6f6a5cdb0d5dba5d3296093c4173d`; merge без конфликтов.
Локальные gates проверили этот head с незакоммиченным merge main и OpenSpec,
а не чистый исходный commit. Дальнейшие изменения — review/evidence/docs.
Runtime, tests, workflow и manifest после merge идентичны main.

Новые venv Python 3.15.3/3.10.19 и новый PostgreSQL 19.0:
только 127.0.0.1:55445, отдельный PGDATA `/private/tmp/iddqueue-pr7.2djSke/pgdata19`.
`IDDQUEUE_TEST_DATABASE=dedicated`; подготовлены dramatiq.queue и functest.witness.
Рабочие базы не использовались. После gate других client connections: 0.
uv 0.14.0, dependencies получены с настоящего PyPI.

## Локальные результаты

| Проверка | Фактический результат |
| --- | --- |
| uv lock --check | success |
| uv run --locked --extra binary --extra monitoring --group fastapi-example --group docs ruff check iddqueue tests/unit tests/func | success, Python 3.15.3 |
| Та же locked команда pytest tests/unit tests/func | 260 passed, 63.59s |
| scripts/check_release.sh, Python 3.15.3 / PG19 | success; 260 passed, 61.34s |
| scripts/check_release.sh, Python 3.10.19 / PG19 | success; 256 passed, 62.18s |
| uv pip check | success, 49 packages / 36 packages |
| Полный Ruff, async transaction recipe, check_docs.py, MkDocs --strict | success на обоих Python |
| openspec validate --all --strict | 20 passed, 0 failed на обоих Python |
| uv build, check_license.py для wheel/sdist | success на обоих Python |
| clean wheel base/monitoring/sqlalchemy | все 6 установок success; installed quickstart result=5 на обоих Python |
| scripts/audit_dependencies.py | success: universal lock 54, uv/uv_build 2; vulnerabilities=0, adverse_statuses=0 |

SQLAlchemy 2.1.10 на 3.15 и 2.0.59 на 3.10. HTTPX/FastAPI отсутствуют на 3.10
по сохранённому marker. Четыре ASGI tests не collect на 3.10, что объясняет counts.
Все destructive tests запускались последовательно на собственной БД.
Предупреждения о закрытых соединениях в crash/cleanup сценариях сохранены.

Первый audit: lock 54 success, tool audit упал из-за reset OSV connection.
Полный повтор проверил оба scope успешно; ошибки/предупреждения не подавлены.
OSV может не содержать Git-only/unreviewed advisories — применимость в [review](review.md).

Локальные логи: `/private/tmp/iddqueue-pr7.2djSke/{required315,release315,release310,audit,audit-retry}.log`.
Они временные; команды, результаты, counts и хеши сохранены здесь для истории.
Оба gate дали одинаковые build hashes:

- wheel: `49bcdb51717eae337e4a5b5e6e9be987d3a4d8b6278b9da442a53cf903550e9e`;
- sdist: `d4f5dbc2bdb6819268cd710b3a918b857199405f6dec05e80dabebec8663c8ad`.

После добавления review/evidence/CHANGELOG/docs повторно прошли check_docs.py
(включая все новые OpenSpec Markdown и roadmap), MkDocs strict, OpenSpec strict,
uv build, обе license checks и git diff --check. Build hashes остались прежними.

## Независимая проверка lock через PyPI

Все 54 registry records (52 distinct names; 55-я запись — local project)
используют `https://pypi.org/simple`. Стандартный HTTPS verifier сверил
`https://pypi.org/pypi/{name}/{version}/json` с каждым locked filename, URL,
SHA256 и размером: **808 артефактов, 755 wheels + 53 sdists; 0 mismatches,
0 missing, 0 yanked**. Четыре parallel requests, до трёх retries;
3 из 54 запросов потребовали retry. Ничего не исключалось из проверки.

`pyproject.toml`, headers/resolution markers/root metadata и dependency edges
совпадают с origin/main. Lock SHA256:
`42dcdf1612de042cfd97aff08e3c7f3d40e54c4f3fdecb6eb22f48345f1f8671`.

В отдельной копии, без inherited UV_*/VIRTUAL_ENV и кеша:

```sh
uv lock --check --refresh --no-cache --no-config \
  --default-index https://pypi.org/simple --no-python-downloads \
  --python /path/to/python3.15
```

uv 0.14.0 / Python 3.15.3: exit 0, Resolved 55 packages in 4.54s.
Lock до/после побайтово неизменен, версии не повышались.
Retry warnings сохранены. Одноразовые scripts/JSON report лежат под
`/private/tmp/iddqueue-pr7.2djSke/`; они не добавляют tooling/dependencies проекту.

## Remote CI и слияние

Отправка проверенного follow-up, PR CI и ручное слияние ещё не выполнены.
Здесь будут записаны фактические SHA, run IDs, девять jobs и итог main.
Release/tag/PyPI не выполнялись и не авторизованы.
