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
Полные gates повторяются целиком; tests/timeouts/checks не изменены.

## Статус публикации

На момент создания этого evidence tag/GitHub Release/PyPI upload ещё не
выполнены. Ни подготовленный workflow, ни queued run не считаются success.
Фактические результаты следующих этапов будут добавлены после выполнения.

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
review не нашло blockers. Clean committed candidate проверяется отдельно CI.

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
hashes; `tag-ci-report.json` сохраняет proof/job URLs. PyPI workflow ещё не запускался.

Publisher изменяет только фиксированные version/concurrency/candidate/hash
значения; manual-only/main-only, pypi environment, read-only contents,
job-only OIDC и exact download/upload без rebuild сохранены.

Независимый review publisher diff подтвердил точные ab5/e658/4a196 pins и
неизменность процесса/permissions; docs честно показывают PyPI pending.
