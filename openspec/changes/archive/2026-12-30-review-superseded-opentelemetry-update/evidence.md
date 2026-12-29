# Проверки PR #5

## Кандидат

Base main `4d120f18ef1dab17adc621ed9fccf5bf00a1154c` после успешного PR #4
и его main CI; исходный PR `29bc0a317a887ac10c9240f8fc624606ef21fca5`.
Конфликт старого uv.lock разрешён сохранением всего main lock. Manifest,
runtime, tests и workflows также побайтово сохранены. Diff — только review/docs.
Локальные checks проверили main с незакоммиченным merge и OpenSpec, а не
исходный bot commit. Финальный head cdeec34 дополнительно прошёл remote CI
на точном synthetic merge, а затем на принятом main SHA (ниже).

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

Обычный push 29bc0a3..cdeec34 включил актуальный main без force. Описание
PR явно показывает superseded update. После добавления review/evidence/docs
ещё раз прошли docs links (включая OpenSpec/roadmap), MkDocs strict,
OpenSpec strict и diff check; задача документации отмечена после checks.

Head `cdeec34ee50ff1b45bb44573349d55591994a4be`; CI synthetic merge
`5c1de6a55e7afd6f769046ee6aab7bd01053a68e`, parents main@4d120f1 и head@cdeec34.
Candidate/CI tree равны `545567769db646c0c7edf2b08c6f40a6aa67c45d`.
Во всех 9 logs Checked commit и оба build hashes совпали.

- [PR Tests 52616260420](https://github.com/wa-pis/iddqueue/actions/runs/52616260420): 9/9 success, 256 tests на 3.10 и 260 на остальных Python;
- [PR Documentation 52616260494](https://github.com/wa-pis/iddqueue/actions/runs/52616260494): success;
- [manual audit 52616327006](https://github.com/wa-pis/iddqueue/actions/runs/52616327006): success, checkout SHA cdeec34, 54+2 scope, 0 findings.

Audit запущен вручную из-за docs-only diff и сохранённого paths filter;
workflows не менялись. Перед merge проверены живой main ref 4d120f1, точный
head, main base ref, mergeable=true и auto_merge=null. Ручной squash merge с
expected SHA создал [`21496f8225dbbed2472c0f1fcaa3943b4b91ef3e`](https://github.com/wa-pis/iddqueue/commit/21496f8225dbbed2472c0f1fcaa3943b4b91ef3e).
Main tree равен кандидату. На точном main@21496f8 прошли:

- [Tests 52616970420](https://github.com/wa-pis/iddqueue/actions/runs/52616970420): 9/9 success, 256 tests на Python 3.10 и 260 на остальных;
- [Documentation 52616970268](https://github.com/wa-pis/iddqueue/actions/runs/52616970268): success;
- [manual audit 52617040440](https://github.com/wa-pis/iddqueue/actions/runs/52617040440): success, checkout SHA 21496f8, 54+2 scope, 0 findings.

Во всех девяти main job logs проверены Checked commit 21496f8 и совпадение
обоих build hashes с локальными gates. На bot push отдельного Tests нет;
PR matrix сохранена, workflows не менялись.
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
