# Backup/restore — проверка 2027-01-01

## Исходное состояние и границы

Чистый main `744731fd4397f29f37f7b91a1f25dd6a2825ff65`; fetch подтвердил тот же
origin/main. Пользователь запросил небольшой smoke текущей схемы и runbook,
проверки/CI и отдельный commit/push main без нового релиза.

Прочитаны AGENTS/config/roadmap, broker/namespace/Results/maintenance specs,
генератор SQL, optional storage и старый миграционный rehearsal. Семь SQL
resources создают шесть таблиц и enum; Results/cancellation находятся в queue.
Старый acceptance upstream fixtures не является проверкой текущей схемы.
Независимые discovery review подтвердили пробел покрытия. Runtime/DDL/API
не меняются: `skip_specs: true`, main-spec deltas отсутствуют.

## Изоляция

Новый private taskroot `/private/tmp/iddqueue-backup.u4ru3yr1`, fresh PostgreSQL
19.0 на `127.0.0.1:55451`, новый PGDATA и уникальная роль с CREATEDB. До initdb
порт проверен bind; fresh guard сверяет точные path/host/port/role, own marker,
queue/witness и ноль других клиентов. Старые/рабочие БД не используются.

Fresh venv Python3.15.3/3.10.19 и uv0.14.0; initial locked sync из кеша, не
новое разрешение зависимостей. Matching pg_dump/pg_restore19 находятся в
контролируемом PATH. Env очищен от внешних PG/UV/PIP/IDDQUEUE/PYTEST/application
overrides. Все DB проверки выполняются последовательно.

## Реализация и независимое review

Один test_backup_restore создаёт две UUID БД из template0, markers/owner guard,
непустой prefix и decoy namespace. Реальный full-database custom dump и
single-transaction restore сравниваются до target mutations: строки/columns
всех шести таблиц и enum. Далее проверяются live/expired Results, cancellation,
coordination/dedup, pause, completed/incomplete history, enabled/disabled
schedules; реальный Worker обрабатывает queued и abandoned consumed до done/ACK.
Decoy данные остаются прежними. TTL не продлеваются, scheduler не запускается.

Первый targeted run обнаружил DataError при чтении допустимого `-infinity`
из coordination. Snapshot исправлен через server-side to_jsonb и UTC: значения
и полное сравнение сохранены. Повторный smoke прошёл. Шесть дальнейших repeats
(три на315, три на310) дали по одному passed. Private negative plugin после
настоящего restore проверил UUID/owner/marker и удалил одну cancelled queue row
только из собственной target БД: ожидаемый exit1 на точном snapshot equality,
guarded cleanup успешен. Это negative control, не runtime-дефект.

Независимые read-only reviews теста, runbook и CI не нашли blockers. Замечание
о race между закрытием сокета pool и исчезновением server session учтено:
cleanup ограниченно ждёт 2s только своих UUID БД, затем отказывает при оставшихся
clients. FORCE/terminate нет; проверяются owner/marker и ноль клиентов.
Final targeted315/310 после исправления дали по одному passed, final Ruff exit0.
Fresh postguard: ноль других clients и ноль оставшихся backup source/target БД.
Final test SHA256: `c3bbd0dbd26cdfb5d5088ce1241b1a5e8970d3217649f33c52d41f91e2d852ca`.

Runbook связан с migration/deployment/CONTRIBUTING и nav. Docs links и MkDocs
strict прошли. Четыре unset/empty DSN проверки буквального shell-примера
остановились до внешних команд; PostgreSQL commands были nonconnecting stubs.
Production роли/ACL, PITR, extensions и external side effects smoke не покрывает.

## Полная приёмка

| Проверка | Python3.15.3 / PG19 | Python3.10.19 / PG19 |
| --- | --- | --- |
| uv lock --check и exact locked Ruff | exit0 | exit0 |
| Exact locked pytest AGENTS | 269 passed, 75.82s | 265 passed, 74.26s |
| Полный release gate | 269 passed, 74.28s; gate88.09s | 265 passed, 70.07s; gate83.75s |
| Чистые wheel profiles | base/monitoring/sqlalchemy | base/monitoring/sqlalchemy |

Последовательно выполнены точные AGENTS команды с `--locked --extra binary
--extra monitoring --group fastapi-example --group docs` и
`uv run --no-sync sh scripts/check_release.sh` на каждом fresh venv. Gates
включали locked sync/pip check, расширенный Ruff, async transaction/actor
recipe, docs links/MkDocs strict, OpenSpec20/0, uv build, LICENSE, семь SQL
resources, metadata/CLI0.14.0 и installed quickstart result5.

`python scripts/audit_dependencies.py` выполнил настоящий native
`uv audit --locked --output-format json` для54 registry records и отдельный
audit uv/uv_build для2 tools. Vulnerabilities/adverse statuses 0/0 в обоих
scopes; native experimental warnings сохранены, ignores нет.

Все девять main command reports имеют exit0 и одинаковые initial/final tracked
snapshots; smoke hash совпал с проверенным final code. Runtime/SQL/manifest/lock,
main specs, version, LICENSE/credits, support policy и publisher побайтово
сохранены от base. CI diff — только matching-tool env последнего gate step;
triggers, permissions и девять сочетаний сохранены. Fresh post-all guard:
0 других clients, 0 оставшихся UUID backup БД.

Оба local builds совпали с прежними Unreleased source artifacts main:

| Source artifact | SHA256 |
| --- | --- |
| iddqueue-0.14.0-py3-none-any.whl | `9d96dcb767c693133f6b925a27fbaf62cab579f04f325b5395a493a266e44161` |
| iddqueue-0.14.0.tar.gz | `09c8c8cdaa54e3bed9e4cdf772698eef2c6bbcc81b523a8cb695df8b1d636977` |

Это не published0.14.0 artifacts. Read-only GitHub/PyPI JSON и remote peeled
tag подтвердили прежний published0.14.0 на ab5ed15 и hashes e65822b6…/4a196508…,
yanked=false. Новый release/tag/upload или publisher dispatch не выполнялись.
Pure tests/docs bookkeeping не добавляется в пользовательский CHANGELOG.

## Remote CI

Feature commit/push и фактический remote CI ещё предстоят. Matching container
execution не выдаётся за проверенное на основании локального native smoke.
