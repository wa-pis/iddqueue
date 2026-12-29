# Проверка Python 3.15 и PostgreSQL 19

## Scope

База — main e26dfd989a9dc42adcd969293d00990f9ed2a90c. Расширены CI и текущая
документация, изменены docs group/PyYAML lock и OpenSpec. Код брокера, SQL,
тесты, requires-python >=3.10,<4 и Ruff py310 сохранены. Публикация не входит
в scope; версия пакета, release и tag не меняются.

## Official sources

Проверены 2026-12-29; источники относятся к выбранным stable версиям:

| Предмет | Источник и вывод |
| --- | --- |
| Python 3.15.3 | [Официальный выпуск](https://www.python.org/downloads/release/python-3153/), stable от 2026-12-08; [manifest setup-python](https://github.com/actions/python-versions/blob/main/versions-manifest.json) содержит Linux x64 build. |
| PostgreSQL 19.0 | [Release notes](https://www.postgresql.org/docs/19/release-19.html), stable от 2026-11-19; [Official Images manifest](https://github.com/docker-library/official-images/blob/master/library/postgres) содержит 19/19.0 amd64. |
| Psycopg 3.3.11 | [Документация точного тега](https://github.com/psycopg/psycopg/blob/3.3.11/docs/basic/install.rst) подтверждает Python 3.10–3.15 и PG10–19; [upstream CI](https://github.com/psycopg/psycopg/blob/3.3.11/.github/workflows/tests.yml) проверяет 3.15/19 и 3.10/19. Новая dev ветка с другим Python minimum не использована. |
| Native dependencies | Настоящий PyPI предоставляет cp315 wheels текущих psycopg-binary 3.3.11, SQLAlchemy 2.1.10, greenlet 3.5.6, pydantic-core 2.50.5 и MarkupSafe 3.0.4. Локальный locked sync подтвердил установку. |
| PyYAML 6.0.5 | [Upstream releases](https://github.com/yaml/pyyaml/releases): Python 3.15 wheels, исправление regression 6.0.4 и CPU DoS CVE-2026-142207; [OSV](https://osv.dev/vulnerability/CVE-2026-142207) описывает недоверенный YAML и версии до 6.0.4. |

PyYAML используется MkDocs/docs, runtime брокера его не импортирует. Advisory
не доказывает удалённую уязвимость брокера; YAML документации обычно доверенный.
Его OSV запись имеет Git-range, поэтому нулевой uv audit не заменяет проверку
upstream. Docs floor >=6.0.5,<7 сохраняет Python 3.10. Команда
`uv lock --upgrade-package pyyaml --index-url https://pypi.org/simple`
обновила только PyYAML 6.0.3 → 6.0.5; сравнение всех package versions подтвердило
отсутствие других обновлений. HTTP/FastAPI и runtime зависимости сохранены.

## Matrix and review

YAML parsing подтвердил девять уникальных обязательных сочетаний:
3.10/3.13/3.14 × 14/18, дополнительно 3.15/14, 3.10/19 и 3.15/19.
Все прежние шесть сохранены. Fail-fast=false, timeout 15min, Actions SHA,
contents:read, полный gate и отсутствие continue-on-error проверены независимо.
Проверка фактических версий выполняется до инициализации схемы; её inline
Python скомпилирован и выполнен локально на новых граничных сочетаниях.
Main spec совпадает с delta и всеми четырьмя сценариями. Read-only ревью
не нашло существенных дефектов. Полное покрытие 4×3 не заявлено.

## Local verification

Новый кластер /private/tmp/iddqueue-compat.N17cIM/pgdata19, порт 55442,
PGHOST=127.0.0.1, PGDATABASE=postgres, PGUSER=agrudin,
IDDQUEUE_TEST_DATABASE=dedicated. Существующие экземпляры и рабочие БД не
использованы. PostgreSQL 19.0 собран из официального tar.bz2 без ICU, locale C;
SHA256 архива a89fd70efbad6a08c7dbed8d4872e3af30170d9e5ca9dc7906523be95b4e692d
сверен с официальным checksum. Отдельные venv315/venv310 не меняют исходную
.venv. uv/uv_build 0.14.0, OpenSpec 1.12.0.

В обоих окружениях использован один entrypoint, UV_PROJECT_ENVIRONMENT
указывает на соответствующий venv в указанном temp root, PG* заданы выше:

```sh
uv run --locked --extra binary --extra monitoring --group fastapi-example --group docs sh scripts/check_release.sh
```

Python 3.15.3/PostgreSQL 19.0: полный locked check_release.sh exit 0,
238 passed in 68.27s. Выполнены lock, полный Ruff, pip check, async example,
docs, strict MkDocs, strict OpenSpec (20 items), build/LICENSE и три чистые
установки wheel вне checkout (base/monitoring/sqlalchemy) с quickstart.
После gate не осталось других client connections. Это проверка рабочего
дерева с feature поверх e26dfd9; она не сертифицирует исходный e26dfd9.

Отдельно на Python 3.15/PG19 выполнены точные команды AGENTS.md с теми же
locked extras/groups: `ruff check iddqueue tests/unit tests/func` — успех,
`pytest tests/unit tests/func` — 238 passed in 62.47s.

- wheel SHA256: ad2df8a22c17f3bb927dd443cd6f9de0eceadfe78fc3f83511ceca8ff6603520
- sdist SHA256: 73bfdbf84b2da5fb69c38b6c441a179c6fca2f2de4e8f90300af0067fcaa8c20

Python 3.10.19/PostgreSQL 19.0: полный locked check_release.sh exit 0,
234 passed in 63.56s. Все остальные этапы gate и три чистые установки wheel
также прошли; SHA256 совпали с Python 3.15 выше. Четыре FastAPI tests не
собираются на 3.10 согласно прежнему Python >=3.11 marker; проверка не ослаблена.
Утёкших клиентских соединений после завершения нет.

uv audit --locked: exit 0, 54 пакета без известных vulnerabilities/adverse
statuses; предупреждение об experimental audit не подавлялось. Локальные
ссылки артефактов и roadmap проверены отдельно, git diff --check прошёл.
Проверки на остальных сочетаниях и точном feature SHA будут подтверждены CI.

## GitHub CI

[Feature 28b2548](https://github.com/wa-pis/iddqueue/commit/28b2548f3b12970336b1b89b118f791be70de5d0)
отправлен в main обычным push. [Tests 52469347700](https://github.com/wa-pis/iddqueue/actions/runs/52469347700),
[Documentation 52469347559](https://github.com/wa-pis/iddqueue/actions/runs/52469347559)
и автоматический [Dependency Graph 52469350804](https://github.com/wa-pis/iddqueue/actions/runs/52469350804)
завершились success с первой попытки на точном SHA
28b2548f3b12970336b1b89b118f791be70de5d0.

Фактические версии из Verify selected runtime versions, результаты pytest и
полного release gate на Linux x64:

| Python | PostgreSQL | pytest | Release gate |
| --- | --- | --- | --- |
| 3.10.22 | 14.25 | 234 passed in 64.44s | [success](https://github.com/wa-pis/iddqueue/actions/runs/52469347700/job/162316978934) |
| 3.10.22 | 18.7 | 234 passed in 64.27s | [success](https://github.com/wa-pis/iddqueue/actions/runs/52469347700/job/162316979041) |
| 3.10.22 | 19.0 | 234 passed in 75.85s | [success](https://github.com/wa-pis/iddqueue/actions/runs/52469347700/job/162316978988) |
| 3.13.18 | 14.25 | 238 passed in 80.43s | [success](https://github.com/wa-pis/iddqueue/actions/runs/52469347700/job/162316978899) |
| 3.13.18 | 18.7 | 238 passed in 79.85s | [success](https://github.com/wa-pis/iddqueue/actions/runs/52469347700/job/162316979038) |
| 3.14.11 | 14.25 | 238 passed in 78.01s | [success](https://github.com/wa-pis/iddqueue/actions/runs/52469347700/job/162316979007) |
| 3.14.11 | 18.7 | 238 passed in 72.14s | [success](https://github.com/wa-pis/iddqueue/actions/runs/52469347700/job/162316978634) |
| 3.15.3 | 14.25 | 238 passed in 70.25s | [success](https://github.com/wa-pis/iddqueue/actions/runs/52469347700/job/162316979035) |
| 3.15.3 | 19.0 | 238 passed in 72.05s | [success](https://github.com/wa-pis/iddqueue/actions/runs/52469347700/job/162316978886) |

Каждый job проверил фактические версии, полный gate, LICENSE и три чистые
установки wheel. Во всех девяти логах Checked commit совпал с feature SHA,
рабочее дерево чистое, SHA256 wheel/sdist совпали с локальными выше.
Обходных путей, исключений тестов и повторного запуска CI не понадобилось.

Main spec синхронизирован со всеми сценариями delta; change архивирован после
успешных проверок. Последующий commit закрытия меняет только OpenSpec evidence,
tasks, roadmap/config и путь архива. Его Tests/Documentation проверяются
отдельно после push; таблица выше не приписывает ему результаты feature SHA.
Публикация, версия пакета, release и tag не менялись.
