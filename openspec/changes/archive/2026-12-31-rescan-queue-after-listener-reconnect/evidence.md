# Проверка восстановления LISTEN после 0.14.0 — 2026-12-31

## Исходное состояние и выбор

Base main `735c8cde6e6dd27a17a3d070339c049945764a74`, чистое дерево до начала
работы; повторный fetch подтвердил тот же origin/main. Выпуск 0.14.0 уже
опубликован. Пользователь авторизовал небольшую задачу надёжности, отдельный
commit/push/CI, без нового релиза.

Независимый разбор consumer выявил listener-only gap: get_listen_conn менял
мёртвую сессию, poll_for_notify затем ждал новые hints, а initial scan в
__next__ выполнялся только при исходном None. Сообщение сохранялось в БД,
но обнаруживалось лишь при следующем подходящем scan. Severity P2; P1 в
очереди небольших исправлений. В roadmap выделена актуальная очередь,
исторические решения сохранены; следующие lifecycle/restore/memory работы
не объявлены начатыми или подтверждёнными дефектами.

## Изолированная среда

Новый taskroot `/private/tmp/iddqueue-rescan.qftglfhb`, PostgreSQL 19.0,
loopback `127.0.0.1:55449`, новый PGDATA и уникальная роль. Перед каждым
DB-запуском проверяются точные path/host/port/role, собственный marker,
queue/witness и отсутствие других клиентов. Ни существующие базы, ни PGDATA
предыдущих задач не использовались. Fresh venv: Python 3.15.3 и 3.10.19,
uv 0.14.0; исходный locked sync из кеша, не fresh dependency resolution.
Private env очищен от внешних application/database/index overrides.

## Регрессия: red → green

На прежнем runtime targeted run Python3.15/PG19 завершился ожидаемо:
**5 failed, 1 passed, 27 deselected**. Три unit cases подтвердили отсутствие
fetch_pending_notifies при смене listener. Два PostgreSQL cases, normal и DQ
в уникальной схеме, получили None вместо gap message. Steady listener case
прошёл. Лог `targeted-red.log` сохранён; причиной не была инфраструктура.

После исправления все **6 selected cases** прошли на обоих Python.
Functional test завершает только listener PID, подтверждает OperationalError
старой сессии, затем публикует gap message; следующего NOTIFY нет, случайный
recovery отключён. Проверяет новую LISTEN-сессию, прежний consume object/PID,
in_processing и удержание advisory lock активной задачи отдельным observer.
Четыре unit cases проверяют steady listener без scan, найденную задачу без
ожидания, пустой scan и повторную замену listener во время scan.

## Review и совместимость

Независимые read-only reviews runtime/tests и docs/roadmap/OpenSpec:
P0–P2 findings нет. LISTEN committed до SELECT; дубликаты hints проходят
прежний authoritative claim. Steady path не получает дополнительного scan.
Consume session, in_processing, prefetch и SQL не меняются.

Main spec дополнен одним требованием и четырьмя сценариями, прежние пять
требований и их сценарии сохранены. `openspec validate --all --strict`:
20 passed, 0 failed до архива. `git diff --check` прошёл.

Публичные сигнатуры, версия 0.14.0, manifest/lock, семь SQL resources,
LICENSE и все workflows побайтово совпадают с base. Lock SHA256:
`ed672200e57ea950c5f79e0abed115a1c13cf0257cb15f37daf27750998c5ce5`.
Python >=3.10 и все девять CI сочетаний сохранены. CHANGELOG/операционный
guide явно относят исправление к Unreleased main, а не published 0.14.0.

Остаточные ограничения: scan материализует большой backlog как прежде;
при продолжающихся разрывах БД нет фиксированного recovery deadline.
Эти ограничения не обходятся новым retry policy или ослаблением тестов.

## Полная локальная приёмка

| Проверка | Python 3.15.3 / PG19 | Python 3.10.19 / PG19 |
| --- | --- | --- |
| uv lock --check | exit 0 | exit 0 |
| Exact locked Ruff AGENTS | exit 0 | exit 0 |
| Exact locked pytest AGENTS | 266 passed, 63.06s | 262 passed, 56.67s |
| Полный release gate | 266 passed, 60.62s; gate 73.211s | 262 passed, 55.58s; gate 68.965s |
| Чистые wheel profiles | base/monitoring/sqlalchemy | base/monitoring/sqlalchemy |

Команды выполнялись последовательно на каждом fresh venv с собственным PG:

```sh
uv lock --check
uv run --locked --extra binary --extra monitoring --group fastapi-example --group docs ruff check iddqueue tests/unit tests/func
uv run --locked --extra binary --extra monitoring --group fastapi-example --group docs pytest tests/unit tests/func
uv run --no-sync sh scripts/check_release.sh
```

Оба gates включали locked sync, pip check, расширенный Ruff, async transaction/
actor recipe, docs links/MkDocs strict, OpenSpec 20/0, uv build, LICENSE,
семь SQL resources, metadata/CLI0.14.0 и installed quickstart result5.
Всего шесть fresh wheel installations. `python scripts/audit_dependencies.py`
на Python3.15 выполнил настоящий `uv audit --locked --output-format json`:
54 registry records и отдельный audit uv/uv_build — 2; vulnerabilities и
adverse statuses 0/0 в обоих scopes. Warnings не подавлялись, ignores нет.

`verification-summary.json`, individual command reports/logs и две копии
artifacts сохранены в taskroot. Initial/final snapshots полных запусков
подтверждают неизменность tracked runtime/tests и lock во время приёмки.
Это проверка изменённого дерева на base735c8cd; чистый feature SHA отдельно
проверяется remote CI. Итоговый guard после всех DB-проверок прошёл: чужих
клиентов 0. После отдельного fresh guard собственный PostgreSQL остановлен;
PID/TCP/Unix socket/lock отсутствуют, удалён только task-owned PGDATA.
Logs, venvs и artifacts сохранены; `cleanup-report.json` фиксирует проверки.

Оба Python собрали побайтово одинаковые **Unreleased source artifacts**:

| Файл | SHA256 |
| --- | --- |
| iddqueue-0.14.0-py3-none-any.whl | `9d96dcb767c693133f6b925a27fbaf62cab579f04f325b5395a493a266e44161` |
| iddqueue-0.14.0.tar.gz | `09c8c8cdaa54e3bed9e4cdf772698eef2c6bbcc81b523a8cb695df8b1d636977` |

Metadata остаётся 0.14.0, но эти файлы содержат новое исправление и **не являются
опубликованными файлами 0.14.0**. Read-only GitHub/PyPI JSON и remote peeled
tag проверены отдельно: stable v0.14.0 по-прежнему указывает на ab5ed15,
published wheel/sdist hashes e65822b6…/4a196508… сохранены, yanked=false.

## Remote CI и завершение

Signed feature [`a20f765`](https://github.com/wa-pis/iddqueue/commit/a20f765f6575a8dda1f1ef66ca4643d6233675cd)
отправлен обычным push в main. Фактические completed/success runs:

- [Tests52911763451](https://github.com/wa-pis/iddqueue/actions/runs/52911763451): все 9 jobs.
- [Documentation52911763500](https://github.com/wa-pis/iddqueue/actions/runs/52911763500): build и deploy.
- [Audit52911817845](https://github.com/wa-pis/iddqueue/actions/runs/52911817845): один manual dispatch, 54+2, vulnerabilities/adverse statuses 0/0.

Независимо скачаны и разобраны полные логи всех jobs: exact feature SHA,
main/clean tree, actual runtime versions, counts ниже, три installed wheel
profiles metadata/CLI0.14.0 и оба новых source hashes совпадают с local.
Docs pages deploy соответствует тому же SHA. `feature-ci-report.json`
сохраняет полные machine-readable проверки в taskroot.

| Python | PostgreSQL | Tests | Job |
| --- | --- | --- | --- |
| 3.10 | 14 | 262 passed | [success](https://github.com/wa-pis/iddqueue/actions/runs/52911763451/job/163810654542) |
| 3.10 | 18 | 262 passed | [success](https://github.com/wa-pis/iddqueue/actions/runs/52911763451/job/163810654090) |
| 3.10 | 19 | 262 passed | [success](https://github.com/wa-pis/iddqueue/actions/runs/52911763451/job/163810654289) |
| 3.13 | 14 | 266 passed | [success](https://github.com/wa-pis/iddqueue/actions/runs/52911763451/job/163810654450) |
| 3.13 | 18 | 266 passed | [success](https://github.com/wa-pis/iddqueue/actions/runs/52911763451/job/163810654346) |
| 3.14 | 14 | 266 passed | [success](https://github.com/wa-pis/iddqueue/actions/runs/52911763451/job/163810654426) |
| 3.14 | 18 | 266 passed | [success](https://github.com/wa-pis/iddqueue/actions/runs/52911763451/job/163810654331) |
| 3.15 | 14 | 266 passed | [success](https://github.com/wa-pis/iddqueue/actions/runs/52911763451/job/163810654365) |
| 3.15 | 19 | 266 passed | [success](https://github.com/wa-pis/iddqueue/actions/runs/52911763451/job/163810654256) |

API, SQL, dependency bounds/lock, версия, лицензия и matrix сохранены;
второй read-only review не нашёл blockers. Никаких новых tag, GitHub Release,
PyPI upload или запуска publisher не было. Собственный PGDATA удалён после
fresh guard; остальные базы не затронуты. Delta полностью синхронизирована
до архива: одно новое требование, четыре сценария; старые требования целы.

Архивный docs closeout сохраняет actual результаты feature CI. Его собственный
CI проверяется после push и сообщается в итоговом ответе; в этом документе
будущий run не объявляется успешным.
