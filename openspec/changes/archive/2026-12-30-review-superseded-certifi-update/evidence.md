# Проверки PR #4

## Кандидат

Исходный PR e61070b1, base main 6d9f2da; отдельный worktree.
Во время локальной приёмки merge и OpenSpec ещё не были закоммичены;
итоговый проверенный head — decaa7c8 (remote evidence ниже).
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

Обычный push e61070b1..decaa7c8 включил main, без force. Описание PR явно
показывает superseded update. После добавления evidence/docs повторно прошли
docs links (включая OpenSpec/roadmap), MkDocs strict, OpenSpec strict и diff check.

PR head `decaa7c8d7e98e07996ab37c043d81e6a5beda1b`, synthetic merge
`4d5568c99ce7e67d58f48ecd4ad036331e3512b2`, parents main@6d9f2da и head@decaa7c8.
Candidate/CI tree равны `c139ff1aa25d6d469785840a4a06b592c4f75f8f`.
В логах всех девяти jobs Checked commit и build hashes совпали.

- [PR Tests 52613415743](https://github.com/wa-pis/iddqueue/actions/runs/52613415743): 9/9 success, 256 tests на 3.10 и 260 на 3.13/3.14/3.15;
- [PR Documentation 52613415293](https://github.com/wa-pis/iddqueue/actions/runs/52613415293): success;
- [manual audit 52613573406](https://github.com/wa-pis/iddqueue/actions/runs/52613573406): success, checkout SHA decaa7c8, 54+2 scope, 0 findings.

Manual audit нужен из-за docs-only diff и прежнего audit paths filter;
filters/workflows не изменялись. Перед merge проверены живой main ref 6d9f2da,
точный PR head, main base ref, mergeable=true и auto_merge=null.
Ручной squash merge с expected head SHA создал
[`4d120f18ef1dab17adc621ed9fccf5bf00a1154c`](https://github.com/wa-pis/iddqueue/commit/4d120f18ef1dab17adc621ed9fccf5bf00a1154c),
его tree совпадает с кандидатом. На точном main@4d120f1 прошли:

- [Tests 52614063320](https://github.com/wa-pis/iddqueue/actions/runs/52614063320): 9/9 success;
- [Documentation 52614063252](https://github.com/wa-pis/iddqueue/actions/runs/52614063252): success;
- [manual audit 52614149185](https://github.com/wa-pis/iddqueue/actions/runs/52614149185): success.

PG использовался далее только для последовательной приёмки PR #5.
Release/tag/PyPI не выполнялись. Итоговая очистка и архив фиксируются ниже.

## Завершение и очистка

После успешной main-приёмки обоих PR повторно подтверждены собственный
PGDATA `/private/tmp/iddqueue-pr45.WrFmh3/pgdata19`, PG_VERSION=19,
127.0.0.1:55446, роль agrudin, dedicated marker, functest.witness/dramatiq.queue
и 0 других client connections. Сервер остановлен `pg_ctl -m fast -w stop`;
TCP-порт закрыт, собственные PGDATA/socket/socket lock удалены. Логи и venv
сохранены; чужие БД и рабочие деревья не менялись.

Change перемещён в архив 2026-12-30 по локальной дате (CI timestamps — UTC
2026-12-29). Delta specs нет: skip_specs=true, публичные контракты не менялись.
Закрывающий commit содержит только архив, фактический evidence, links/config/
roadmap; runtime, manifest, lock, tests и workflows неизменны.
CI самого архивного commit будет проверен после push; его фактические SHA/run
ссылки записываются в итоговых описаниях PR #4/#5 после завершения запуска.

После перемещения прошли `uv lock --check`, штатный docs checker и отдельная
проверка всех Markdown archive artifacts/roadmap, `mkdocs build --strict`,
`openspec validate --all --strict` (19 specs passed, 0 failed) и
`git diff --check`. Последняя archive-задача отмечена только после этих checks
и фактической очистки PostgreSQL. Полные gates повторно выполняются CI для
архивного commit; их результат не предполагается заранее.
