# Подготовка IDDQueue 0.14.0 — проверенные результаты

## Кандидат и область изменений

Base main: `222fb23d3d97164dcff1c0f57d7ac303ad1ee436`. Локальные gates
проверили этот checkout с незакоммиченными version/docs/OpenSpec изменениями,
а не чистый parent commit. В diff входят pyproject/root lock, CHANGELOG,
README/SUPPORT, docs/get-started/index/release/new release-0.14.0, mkdocs и
текущий change/config/roadmap. Runtime, SQL, tests, scripts, workflows, LICENSE
и исторические release notes не меняются.

Версия 0.14.0 выбрана из-за уже реализованных переходов Results: UUID string
в message/args[0] и немедленный timeout при blocking timeout <= 0.
Подготовка сама не добавляет runtime/API/DDL изменений. Опубликованные pins
и current release остаются 0.13.0; publisher manual-only со старыми assets.

## Окружение

Новые venv315/venv310: Python 3.15.3/3.10.19, uv/uv_build 0.14.0.
Собственный PostgreSQL 19.0, только 127.0.0.1:55447, role agrudin,
PGDATA `/private/tmp/iddqueue-release-next.f4hsv_aj/pgdata19`.
До checks проверены unique owned-task token/functest.release_guard,
dramatiq.queue/functest.witness, dedicated marker и 0 других client connections.
Production URL overrides очищены; destructive tests выполнялись последовательно.
Ни одна рабочая/общая БД не использовалась.

## Локальная приёмка

| Проверка | Python 3.15 / PG19 | Python 3.10 / PG19 |
| --- | --- | --- |
| uv lock --check; fresh locked sync | success, 49 packages | success, 36 packages |
| editable metadata и CLI version | 0.14.0 | 0.14.0 |
| exact locked Ruff из AGENTS | success | success |
| exact locked pytest tests/unit tests/func | 260 passed, 62.67s | 256 passed, 60.89s |
| scripts/check_release.sh | success; 260 passed, 60.07s | success; 256 passed, 59.23s |
| полный Ruff, pip check, async transaction recipe | success | success |
| docs checker, MkDocs strict, OpenSpec strict | success; 20 items, 0 failed | success; 20 items, 0 failed |
| uv build, wheel/sdist LICENSE/SQL resources | success | success |
| clean base/monitoring/sqlalchemy wheel profiles | 3 success, metadata/CLI 0.14.0 | 3 success, metadata/CLI 0.14.0 |
| installed wheel quickstart | result 5 | result 5 |

Точные Ruff/pytest команды с --locked/extra binary/monitoring/groups
fastapi-example/docs перечислены в tasks.md; full gate дополнительно повторяет
штатный расширенный набор. Test counts учитывают условное отсутствие HTTP
example на 3.10. На обоих Python получены одинаковые artifacts:

- `iddqueue-0.14.0-py3-none-any.whl`: SHA256
  `259b3637000d1a942ea569e1dfe10ba9ffaffffc5b9e39c3c676e5332df7a61c`;
- `iddqueue-0.14.0.tar.gz`: SHA256
  `40e1092c97efbdfacef3e03a5c529421e1be144d52d093b2937c154c8bbc59ce`.

Native `uv audit --locked --output-format json` через штатный helper проверил
54 registry packages universal lock; отдельный script audit проверил 2 tools
uv/uv_build. Оба scope: vulnerabilities=0, adverse_statuses=0. Warnings,
retry logs и ожидаемые worker disconnect logs не подавлялись; ignores нет.
Остаточные upstream reports описаны в dependency review/release notes и
нулевым OSV отчётом не объявляются исправленными.

Логи/commands/report/guard/version diff сохранены в
`/private/tmp/iddqueue-release-next.f4hsv_aj/`; основные counts/hashes здесь
не зависят от последующего сохранения tmp.

## Lock и источники версии

Сравнение до/после gates: uv.lock побайтово равен base с одной заменой версии
local iddqueue 0.13.0 → 0.14.0. Все registry versions/artifacts/markers/edges/
headers сохранены. Lock SHA256:
`ed672200e57ea950c5f79e0abed115a1c13cf0257cb15f37daf27750998c5ce5`.
pyproject также отличается только package version; никакие minimums не менялись.

Online `uv lock` сначала завершился PyPI connect timeout. Пробная offline
resolution выбрала старые cached versions; byte guard отклонил весь результат.
Base records восстановлены, изменён только local version; штатный
`uv lock --check` успешно подтвердил согласованность. После этого fresh sync,
оба полных gate и audit прошли без ослабления checks и изменения lock.

Live read-only проверка 2026-12-30 около 10:08 UTC: [PyPI JSON](https://pypi.org/pypi/iddqueue/json)
сообщает info.version=0.13.0, releases не содержит 0.14.0; exact version API
вернул 404. GitHub latest release — v0.13.0, release v0.14.0 API вернул 404,
matching tag refs v0.14.0 и 0.14.0 пусты. Это наблюдение не резервирует номер.

## Независимое ревью и remote CI

Read-only review подтвердил scope, exact root-only lock diff, Results migration,
границу prepared/published, nine-combination policy, no DDL и сохранение
manual-only publisher/лицензии. Дополнительно уточнён args[0] рядом с message.
После добавления evidence повторно прошли lock check, docs checker (включая
все artifacts/roadmap), MkDocs strict, OpenSpec strict (20/0) и diff check.
Независимая финальная сверка raw logs и пересчёт artifact/lock hashes совпали.

Подготовка отправлена обычным fast-forward push в main отдельным commit
[`0e01b536be9bdee793d47ac8e046361f2a15254a`](https://github.com/wa-pis/iddqueue/commit/0e01b536be9bdee793d47ac8e046361f2a15254a).
Перед commit fetch main подтвердил base 222fb23; после push checkout был чистым.

- [Tests 52732524837](https://github.com/wa-pis/iddqueue/actions/runs/52732524837): success, 9/9 jobs;
- [Documentation 52732524714](https://github.com/wa-pis/iddqueue/actions/runs/52732524714): success, build и deploy;
- [Dependency audit 52732524927](https://github.com/wa-pis/iddqueue/actions/runs/52732524927): success, точный checkout SHA, Verified54 + Verified2, vulnerabilities=0/adverse=0 в обоих scope.

Во всех девяти test logs Checked commit совпал с feature SHA; metadata/CLI
0.14.0 подтверждены для base/monitoring/sqlalchemy profiles, counts 256 на
Python 3.10 и 260 на остальных. Оба SHA256 совпали с локальными artifacts.
Docs deploy подтвердил тот же pages_build_version и Reported success.
Ни queued runs, ни родительский commit за эту приёмку не выдавались.
Tag/GitHub Release/PyPI и publisher dispatch не выполнялись.


## Матрица feature CI

| Job | Tests | Результат |
| --- | --- | --- |
| [test (3.14, 18)](https://github.com/wa-pis/iddqueue/actions/runs/52732524837/job/163205359259) | 260 | success; SHA/version/profiles/hashes verified |
| [test (3.13, 14)](https://github.com/wa-pis/iddqueue/actions/runs/52732524837/job/163205359578) | 260 | success; SHA/version/profiles/hashes verified |
| [test (3.14, 14)](https://github.com/wa-pis/iddqueue/actions/runs/52732524837/job/163205359614) | 260 | success; SHA/version/profiles/hashes verified |
| [test (3.15, 14)](https://github.com/wa-pis/iddqueue/actions/runs/52732524837/job/163205359650) | 260 | success; SHA/version/profiles/hashes verified |
| [test (3.15, 19)](https://github.com/wa-pis/iddqueue/actions/runs/52732524837/job/163205359682) | 260 | success; SHA/version/profiles/hashes verified |
| [test (3.13, 18)](https://github.com/wa-pis/iddqueue/actions/runs/52732524837/job/163205359696) | 260 | success; SHA/version/profiles/hashes verified |
| [test (3.10, 18)](https://github.com/wa-pis/iddqueue/actions/runs/52732524837/job/163205359736) | 256 | success; SHA/version/profiles/hashes verified |
| [test (3.10, 14)](https://github.com/wa-pis/iddqueue/actions/runs/52732524837/job/163205359795) | 256 | success; SHA/version/profiles/hashes verified |
| [test (3.10, 19)](https://github.com/wa-pis/iddqueue/actions/runs/52732524837/job/163205359858) | 256 | success; SHA/version/profiles/hashes verified |

## Очистка и архив

После приёмки feature CI fresh guard подтвердил собственный PGDATA
`/private/tmp/iddqueue-release-next.f4hsv_aj/pgdata19`, 127.0.0.1:55447,
роль agrudin, owned-task token/marker, queue/witness и 0 других clients.
`pg_ctl -m fast -w stop` прошёл успешно; TCP-порт закрыт, только собственные
PGDATA/socket/socket lock удалены. Логи и оба venv сохранены; чужие БД,
source/git не менялись cleanup-операцией. Protocol: taskroot/cleanup.log и
cleanup-report.json; очистка выполнена, а не только запланирована.

Change архивирован по локальной дате 2026-12-30, skip_specs=true.
Delta specs нет; main specs не требуют sync. Эта evidence подтверждает
подготовку 0.14.0 на feature commit; результаты последующих коммитов
документации доступны в Actions и итоговом отчёте. Версия/artifacts/README/runtime
закрывающим commit не меняются. Tag/GitHub Release/PyPI не создавались.

После перемещения прошли uv lock --check, штатный docs checker и отдельная
проверка всех archive Markdown/roadmap, MkDocs strict,
openspec validate --all --strict (19 specs passed, 0 failed), git diff --check.
Последняя archive-задача отмечена только после фактических checks и cleanup.
