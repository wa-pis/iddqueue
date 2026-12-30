# Публикация IDDQueue 0.14.0

## Исходное состояние — 2026-12-30

Пользователь отдельно авторизовал tag, GitHub Release, штатный OIDC upload
и проверку установки опубликованной 0.14.0. До начала работы дерево было
чистым, HEAD и origin/main — `8d3f63e88dee2c35efd0318085053a8319a54769`.
`git fetch origin main` подтвердил отсутствие новых upstream commits.

Фактический CI этого исходного main:

- [Tests 52733700864](https://github.com/wa-pis/iddqueue/actions/runs/52733700864): completed/success, 9/9.
- [Documentation 52733700975](https://github.com/wa-pis/iddqueue/actions/runs/52733700975): completed/success.
- [Audit 52733739835](https://github.com/wa-pis/iddqueue/actions/runs/52733739835): completed/success.

Независимое read-only review и live GitHub/PyPI checks подтвердили:
latest release v0.13.0, target `09a8393377f5335b3cf0eb85c08845cbb9751f3c`;
matching tags v0.14.0 пусты, GitHub release/PyPI version 0.14.0 отсутствуют.
LICENSE совпадает с историческим выпуском; metadata/source version 0.14.0,
Python >=3.10,<4, семь SQL resources и прежние runtime/optional dependencies.
Publisher manual-only/main-only, contents:read, job-only id-token:write,
environment pypi, SHA-pinned setup-uv и upload exact files без rebuild.

## Локальная среда

Новый собственный taskroot `/private/tmp/iddqueue-publish014.b0y6yu5k`.
PostgreSQL 19.0 слушает только loopback `127.0.0.1:55448`; PGDATA внутри этого
taskroot, role agrudin/database postgres. Fresh marker, functest.witness,
queue и отсутствие других clients проверены до запуска destructive suite.
Fresh venv315/310 и очищенные private env-файлы mode600 используют этот PG;
application/index overrides не наследуются. Чужие базы не использовались.

## Повторная локальная приёмка

Exact locked Ruff/pytest AGENTS прошли на обоих Python: 3.15 — 260 tests
за 62.54s, 3.10 — 256 tests за 57.81s. `uv lock --check`, fresh locked sync,
editable metadata/CLI 0.14.0 успешны. Native `uv audit --locked` проверил
54 registry records, отдельный audit uv/uv_build — 2; vulnerabilities/adverse
status: 0/0 в обоих scopes. Experimental warnings сохранены, ignores нет.
`required-report.json`, `required315.log`, `required310.log`, `audit.log`
содержат команды и реальные exit codes. Source/lock/dependencies не менялись.

Первый full gate был прерван окружением без verdict: PostgreSQL log фиксирует
внешний shutdown по signal от PID407/UID0 в 20:20:58+04, shutdown complete
20:20:59; runner/pytest исчезли. Это не успешный gate и не обнаруженный
code/test failure. Сохранены `interrupted-release315.log` и
`interruption-report.json`. Проверенная orphan Dramatiq process group только
из собственного venv315 остановлена; тот же собственный PGDATA перезапущен
после fresh path/port/role/token/queue/witness/0-other-clients guard.
Полные gates повторены целиком успешно; tests/timeouts/checks не изменены.

## Статус публикации

Публикация 0.14.0 завершена: signed tag и stable GitHub Release опубликованы,
штатный OIDC run success, actual PyPI files и шесть fresh registry installations
проверены. Собственный PostgreSQL остановлен и удалён после fresh guard.
Ни prepared workflow, ни queued run не считались завершённой приёмкой;
ниже записаны только фактически выполненные этапы.

## Проверенные release artifacts

Оба повторных полных gates успешно завершены на Python 3.15/3.10 и
собственном PG19. `local-report.json` содержит три команды exit0: два
`uv run --no-sync sh scripts/check_release.sh` и повторный audit helper.
Gate315: 260 tests за 62.28s; gate310: 256 tests за 56.17s. На каждом:
полный Ruff, async transaction/actor recipe, pip check, docs/MkDocs strict,
OpenSpec 20/0, uv build, LICENSE/SQL resources, три fresh wheel profiles
(base/monitoring/sqlalchemy), metadata/CLI0.14.0 и installed quickstart result5.
Всего 6 fresh wheel installations. Audit54+2 снова без findings/ignores.

Локальный gate относится к dirty candidate на base8d3f63e, а не сертифицирует
чистый parent: изменены README/CHANGELOG/SUPPORT, текущие documentation pins,
release notes, mkdocs nav и добавлен только этот OpenSpec change. Полный diff
и SHA256 записаны в command snapshots. Runtime, tests, scripts, manifest,
lock, workflows, LICENSE и исторические notes побайтово сохранены; независимое
review не нашло blockers. Clean committed candidate отдельно подтверждён CI ниже.

| Файл | SHA256 |
| --- | --- |
| iddqueue-0.14.0-py3-none-any.whl | `e65822b654d4c51843c2182bb83a98a48845abce1581b776beece50b205279e0` |
| iddqueue-0.14.0.tar.gz | `4a1965086df995d641ffb90414a1723031bd09aa8aadc298848c7bfa53d1eceb` |

Оба Python собрали одинаковые files. Новые hashes отличаются от подготовки
0e01b53 из-за release-facing README в metadata. Root lock SHA256 остался
`ed672200e57ea950c5f79e0abed115a1c13cf0257cb15f37daf27750998c5ce5`.

## Candidate CI и GitHub Release

Signed candidate `ab5ed155d861f258390f5d63b4cda07cdbac25dd` отправлен normal
push в main. [Tests52791869836](https://github.com/wa-pis/iddqueue/actions/runs/52791869836)
completed/success 9/9 и [Docs52791869777](https://github.com/wa-pis/iddqueue/actions/runs/52791869777)
build/deploy success. Независимо скачаны полные логи всех девяти jobs:
exact Checked commit, clean tree, selected actual Python/PostgreSQL, 256 tests
на310/260 на остальных, 3 metadata/CLI0.14.0 profiles, оба hashes равны local.
Docs deploy pages SHA совпадает. `candidate-ci-report.json` сохраняет job URLs
и все подтверждения; source candidate CI не относится к старому 8d3f63e.

После fresh PyPI404/отсутствия remote tag создан и локально проверен signed
tag v0.14.0, normal push. Remote peeled tag SHA подтверждён git ls-remote:
`ab5ed155d861f258390f5d63b4cda07cdbac25dd`.
GitHub Release сначала создан draft с тремя assets, затем authenticated download
в новый github-readback подтвердил bytes/hashes wheel/sdist и SHA256SUMS,
exact targetCommitish и отсутствие prerelease. После этого stable
[GitHub Release](https://github.com/wa-pis/iddqueue/releases/tag/v0.14.0)
опубликован **2026-12-30T16:33:57Z**. [Tag Tests52792703860](https://github.com/wa-pis/iddqueue/actions/runs/52792703860)
completed/success 9/9. Независимая сверка всех девяти полных логов подтвердила
branch v0.14.0, exact candidate SHA, clean tree, runtime/counts/profiles и оба
hashes; `tag-ci-report.json` сохраняет proof/job URLs. На этом этапе PyPI workflow ещё не запускался; выполненный upload описан ниже.

Publisher изменяет только фиксированные version/concurrency/candidate/hash
значения; manual-only/main-only, pypi environment, read-only contents,
job-only OIDC и exact download/upload без rebuild сохранены.

Независимый review publisher diff подтвердил точные ab5/e658/4a196 pins и
неизменность процесса/permissions; docs честно показывают PyPI pending.

## Publisher CI и PyPI upload

Signed publisher `dfa1500ef4cd38ec5fa1420d5bad560f616fbc72` normal push в main.
[Tests52794043183](https://github.com/wa-pis/iddqueue/actions/runs/52794043183)
9/9 success, [Docs52794043333](https://github.com/wa-pis/iddqueue/actions/runs/52794043333)
build/deploy success, [audit52794043253](https://github.com/wa-pis/iddqueue/actions/runs/52794043253)
54+2 records/0 findings success. Полные logs независимо проверены, exact
publisher SHA и clean tree, runtime/counts/3profiles/hashes подтверждены.
Docs deploy pages SHA точен; `publisher-ci-report.json` сохраняет proof.
Перед dispatch remote publisher bytes совпали с local reviewed workflow,
GitHub pypi environment существовал без дополнительных pending approvals,
PyPI0.14.0 снова возвращал404. Publisher не меняет artifacts после candidate.

Единственный dispatch принят **2026-12-30T16:44:28Z**, записан в
`pypi-dispatch-state.json`; повторных dispatch/upload не было.
[Publish52794692183](https://github.com/wa-pis/iddqueue/actions/runs/52794692183)
completed/success, exact head dfa1500/main/workflow_dispatch. Job163416686476:
asset download/hash verification и Publish exact candidate with OIDC — success.
Независимый разбор log подтвердил candidateab5 guard, обе SHA256checksOK,
`uv publish --trusted-publishing always` отправил ровно эти wheel/sdist на
https://upload.pypi.org/legacy/ без rebuild. `oidc-report.json` сохраняет proof.
Registry readback и installed acceptance отдельно выполнены, результаты ниже.

## Фактическая матрица CI

Во всех трёх runs ниже 9/9 success; metadata/CLI0.14.0, runtime versions,
clean exact Checked commit и оба release hashes сверены в каждом полном логе.

| Python | PostgreSQL | Tests | Candidate | Tag | Publisher |
| --- | --- | --- | --- | --- | --- |
| 3.10 | 14 | 256 | [success](https://github.com/wa-pis/iddqueue/actions/runs/52791869836/job/163406925879) | [success](https://github.com/wa-pis/iddqueue/actions/runs/52792703860/job/163409807125) | [success](https://github.com/wa-pis/iddqueue/actions/runs/52794043183/job/163414433051) |
| 3.10 | 18 | 256 | [success](https://github.com/wa-pis/iddqueue/actions/runs/52791869836/job/163406925689) | [success](https://github.com/wa-pis/iddqueue/actions/runs/52792703860/job/163409807358) | [success](https://github.com/wa-pis/iddqueue/actions/runs/52794043183/job/163414433085) |
| 3.10 | 19 | 256 | [success](https://github.com/wa-pis/iddqueue/actions/runs/52791869836/job/163406925726) | [success](https://github.com/wa-pis/iddqueue/actions/runs/52792703860/job/163409807164) | [success](https://github.com/wa-pis/iddqueue/actions/runs/52794043183/job/163414432551) |
| 3.13 | 14 | 260 | [success](https://github.com/wa-pis/iddqueue/actions/runs/52791869836/job/163406925246) | [success](https://github.com/wa-pis/iddqueue/actions/runs/52792703860/job/163409806864) | [success](https://github.com/wa-pis/iddqueue/actions/runs/52794043183/job/163414433111) |
| 3.13 | 18 | 260 | [success](https://github.com/wa-pis/iddqueue/actions/runs/52791869836/job/163406925667) | [success](https://github.com/wa-pis/iddqueue/actions/runs/52792703860/job/163409807109) | [success](https://github.com/wa-pis/iddqueue/actions/runs/52794043183/job/163414433083) |
| 3.14 | 14 | 260 | [success](https://github.com/wa-pis/iddqueue/actions/runs/52791869836/job/163406925682) | [success](https://github.com/wa-pis/iddqueue/actions/runs/52792703860/job/163409807245) | [success](https://github.com/wa-pis/iddqueue/actions/runs/52794043183/job/163414433087) |
| 3.14 | 18 | 260 | [success](https://github.com/wa-pis/iddqueue/actions/runs/52791869836/job/163406925821) | [success](https://github.com/wa-pis/iddqueue/actions/runs/52792703860/job/163409807143) | [success](https://github.com/wa-pis/iddqueue/actions/runs/52794043183/job/163414433292) |
| 3.15 | 14 | 260 | [success](https://github.com/wa-pis/iddqueue/actions/runs/52791869836/job/163406925865) | [success](https://github.com/wa-pis/iddqueue/actions/runs/52792703860/job/163409807166) | [success](https://github.com/wa-pis/iddqueue/actions/runs/52794043183/job/163414433091) |
| 3.15 | 19 | 260 | [success](https://github.com/wa-pis/iddqueue/actions/runs/52791869836/job/163406926323) | [success](https://github.com/wa-pis/iddqueue/actions/runs/52792703860/job/163409807173) | [success](https://github.com/wa-pis/iddqueue/actions/runs/52794043183/job/163414432905) |

## Registry readback и installed acceptance

Actual [PyPI JSON](https://pypi.org/pypi/iddqueue/0.14.0/json) подтвердил
version0.14.0, Python>=3.10,<4, ровно два ожидаемых non-yanked files с верными
metadata digests. Wheel uploaded **2026-12-30T16:44:44.504717Z**,
sdist **2026-12-30T16:44:45.835358Z**. Каждый файл скачан по HTTPS с
files.pythonhosted.org; bytes/SHA256 равны local candidate и GitHub readback.
Оригинальная проверка TLS работала, fallback/подавления не понадобились.

Скрипт `check_published.py` создал шесть fresh venv вне checkout:
Python315/310 × base(binary), monitoring(binary,monitoring),
SQLAlchemy(binary,sqlalchemy). Каждый install использовал
`uv --no-cache pip install --python <fresh-env> --index-url https://pypi.org/simple`
с exact `iddqueue[extras]==0.14.0`, без local-wheel/editable fallback.
На каждом прошли pip check, isolated `python -I` imports, metadata/CLI0.14.0,
PostgreSQL license expression, все 7SQL resources, Domain и соответствующие
optional API. Отсутствие direct_url.json подтверждает registry installation.
На315 и310 base дополнительно прошли installed quickstart result5 и async
business transaction/actor recipe на собственном PostgreSQL. Итого 28/28
subchecks exit0; `published-report.json`, `published-summary.json`,
`pypi-metadata.json`, `published-install.log` сохраняют actual commands/results.

## Очистка и завершение

После всех installed recipes fresh guard проверил exact собственные
PGDATA/loopback:55448/role/token/queue/witness и 0 других clients.
`pg_ctl -D <own-PGDATA> -m fast -w stop` завершился0;
TCP55448 закрыт, socket/lock/postmaster.pid отсутствуют. Удалён только
собственный PGDATA; logs, environments, source/git и downloaded artifacts
сохранены. Cleanup completed **2026-12-30T16:47:54Z**;
`cleanup.log`/`cleanup-report.json` содержат proof. Чужие БД не использовались.

Final closeout меняет только docs и OpenSpec, без нового runtime/dependency/DDL,
без ретега, повторного upload или изменения опубликованных files. Актуальный
publication status и дальнейшая процедура записаны в notes/publishing/config/
roadmap. Change не имеет delta specs: skip_specs=true, существующие contracts
не меняются. Последующий documentation-archive commit получает собственный
CI после push; его будущий успех этим архивом не предполагается.

Независимый final review подтвердил отсутствие blockers, повторно rehash
локальных/GitHub/PyPI copies и отдельно проверил в шести registry venv
metadata/CLI0.14.0, installed import, no direct_url, 7SQL и LICENSE bytes,
равные исходному LICENSE. Финальные local lock/docs/MkDocs/OpenSpec20/0 и
diff/artifact checks прошли до архива. Все10tasks выполнены, delta specs нет.
Change архивирован2026-12-30; post-archive проверки выполнены отдельно.
