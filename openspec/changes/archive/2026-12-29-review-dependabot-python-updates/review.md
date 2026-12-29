# Независимое ревью PR #7 — 2026-12-29

Исходный head `271adb9`, main `36e72d1`; merge main прошёл без конфликтов.
В зависимостях меняется только `uv.lock`: 19 обновлений. `pyproject.toml`,
minimums, markers, API, SQL, код и тесты сохраняются. Dramatiq/Psycopg,
обе ветки SQLAlchemy и FastAPI/Starlette/Pydantic не обновляются.
Решения основаны на официальных release notes, точных PyPI metadata,
advisories и использовании в коде. Приёмка: [evidence](evidence.md).

## Решения по версиям

Все версии допускают Python 3.10; FastAPI example по-прежнему требует 3.11+.

| Пакет | Было → стало | Requires-Python | Причина/применимость; решение |
| --- | --- | --- | --- |
| annotated-doc | 0.0.5 → 0.0.6 | >=3.10 | Удалён Python 3.9, добавлен 3.15; нет новых dependencies. Принять для optional FastAPI. [Notes](https://github.com/fastapi/annotated-doc/releases/tag/0.0.6). |
| anyio | 4.15.1 → 4.16.0 | >=3.10 | Cancellation/socket fixes, включая внешнюю отмену одновременно с deadline. Новые process/UDP API не используются; typing-extensions minimum выполнен. Принять; advisory ниже остаётся. [Notes](https://github.com/agronholm/anyio/releases/tag/4.16.0). |
| click | 8.5.0 → 8.5.1 | >=3.10 | Help/аргументы/KeyboardInterrupt/копирование CLI objects. Транзитивный tooling; CLI IDDQueue на argparse. Принять. [Changelog](https://click.palletsprojects.com/en/stable/changes/#version-8-5-1). |
| exceptiongroup | 1.3.1 → 1.3.2 | >=3.7 | Traceback/repr fixes; catch() сохраняет группу, поднятую обработчиком. Прямого catch() нет. Принять с minimum gate. [Changelog](https://github.com/agronholm/exceptiongroup/blob/main/CHANGES.rst). |
| httpx | 0.28.1 → 0.29.0 | >=3.10 | Удалены старые Python, публичный FunctionAuth. Используемые AsyncClient/ASGITransport сохранены. Принять после ASGI tests; decompression reports не исправлены. [Notes](https://github.com/encode/httpx/releases/tag/0.29.0). |
| idna | 3.20 → 3.22 | >=3.10 | Учтена 3.21: minimum, длинный ввод/ASCII; 3.22 строже проверяет Bidi/labels. Фиксированный ASCII host совместим. Принять. [Changelog](https://raw.githubusercontent.com/kjd/idna/v3.22/HISTORY.md). |
| iniconfig | 2.1.0 → 2.3.1 | >=3.10 | Public parser API, BOM, линейные continuation lines; private API не используется. Принять. [2.3.0](https://github.com/pytest-dev/iniconfig/releases/tag/v2.3.0), [2.3.1](https://github.com/pytest-dev/iniconfig/releases/tag/v2.3.1). |
| platformdirs | 4.12.3 → 4.12.4 | >=3.10 | Site permissions/runtime fallback. MkDocs использует user_cache_dir с константой. Принять с остаточным риском ниже. [Changelog](https://platformdirs.readthedocs.io/en/latest/changelog.html). |
| pluggy | 1.6.0 → 1.7.0 | >=3.10 | Forward annotations на Python 3.14+, discovery/defaults hooks. Своих hooks нет; timeout plugin проверен без suppression. Принять. [Changelog](https://pluggy.readthedocs.io/en/stable/changelog.html). |
| prometheus-client | 0.26.0 → 0.27.0 | >=3.10 | Строже labels/buckets, exposition fixes/registry performance. Labels уникальны; buckets Dramatiq возрастают. Принять после metrics/worker tests. [Notes](https://github.com/prometheus/client_python/releases/tag/v0.27.0). |
| pygments | 2.21.0 → 2.21.1 | >=3.9 | Regex/infinite loop fixes, включая Python/Markdown/RST. Принять для docs/pytest formatting. [Changelog](https://pygments.org/docs/changelog/#version-2-21-1). |
| pytest | 9.1.1 → 9.2.0 | >=3.10 | Diagnostics/runner; keyword-only indirect/ids/scope и строгий -c совместимы. Принять после матрицы. [Changelog](https://docs.pytest.org/en/stable/changelog.html#pytest-9-2-0-2026-10-27). |
| pytest-mock | 3.16.0 → 3.17.0 | >=3.10 | Учтена 3.16.1: stop/reset mocks и assertions. Принять с suite. [Changelog](https://pytest-mock.readthedocs.io/en/latest/changelog.html). |
| pytest-timeout | 2.2.0 → 2.4.0 | >=3.7 | Session timeout/debugger detection; с 2.3 TerminalReporter/stdout вместо stderr, поток не разбирается проектом. Принять. [Changelog](https://github.com/pytest-dev/pytest-timeout/blob/2.4.0/README.rst#changelog). |
| ruff | 0.16.10 → 0.17.8 | >=3.7 | Python 3.15/parser/performance fixes. Явные py310/E4/E7/E9/F/I, preview off сохраняются. Принять после Ruff. [0.17.0](https://github.com/astral-sh/ruff/releases/tag/0.17.0), [0.17.8](https://github.com/astral-sh/ruff/releases/tag/0.17.8). |
| tenacity | 9.1.2 → 9.2.1 | >=3.10 | Retry composition/statistics/exponential/нулевое ожидание/cause cycles; используемые retry/copy/wait/sleep/stop/before_sleep сохранены. Принять после deadline/reconnect tests. 9.2.0 не вышла на PyPI, проверены обе notes. [9.2.0](https://github.com/jd/tenacity/releases/tag/9.2.0), [9.2.1](https://github.com/jd/tenacity/releases/tag/9.2.1). |
| tomli | 2.4.1 → 2.5.0 | >=3.8 | Ограничение глубины inline arrays/tables против mypyc crash, wheels 3.15. Здесь pure Python на <3.11. Принять после minimum gate. [Changelog](https://github.com/hukkin/tomli/blob/master/CHANGELOG.md). |
| typing-inspection | 0.4.4 → 0.4.5 | >=3.10 | Literal values/цепочки aliases; typing-extensions minimum выполнен. Принять с FastAPI tests. [Notes](https://github.com/pydantic/typing-inspection/releases/tag/v0.4.5). |
| tzdata | 2026.4 → 2026.6 | >=2 | TZDB 2026d → 2026f, Manitoba/Cuba/history. Windows-only Psycopg dependency; своего local calendar scheduler нет. Принять как данные. [NEWS](https://github.com/python/tzdata/blob/master/NEWS.md). |

## Совместимость и покрытие

AST-проверка tests не нашла parametrize с >2 positional arguments. Неверного
-c/ожиданий старого plugin import exit code нет. Pluggy меняет defaults на
explicit → hookspec → hookimpl, discovery не исполняет descriptors; своих hooks
нет. Отдельный pytest/pluggy/pytest-timeout smoke зарегистрировал TimeoutHooks
с DeprecationWarning как ошибкой, без подавления предупреждений.

Существующие тесты проверяют Results deadline/retry, pool/reconnect, worker
crash, LISTEN/NOTIFY, cancellation, advisory locks, транзакции, custom/Dramatiq
metrics и локальный FastAPI ASGI. Tests не ослаблялись; не добавлялись проверки
неиспользуемых upstream API. Gate проверяет docs и чистые wheel profiles.
Сохраняются все девять CI сочетаний, Python 3.10+ и PostgreSQL 14+.

## Security findings и применимость

**AnyIO: upstream High, путь эксплуатации в проекте не обнаружен.**
[GHSA-g36m-r6gw-cj73](https://github.com/agronholm/anyio/security/advisories/GHSA-g36m-r6gw-cj73)
охватывает >=4.5.0, <=4.16.0, исправленной версии нет. Условие — единственный
os.PathLike аргумент run_process/open_process с недоверенной частью пути.
Вызовов нет; worker test использует subprocess.Popen со списком argv.
Обновление не исправляет advisory. Пересмотреть при process API/untrusted paths.

**HTTPX: Unreviewed сообщения, остаточная неопределённость.**
[CVE-2026-142228 / GHSA-f8mw-528c-5fc8](https://github.com/advisories/GHSA-f8mw-528c-5fc8)
и [CVE-2026-142229 / GHSA-43xr-r7wq-4q5v](https://github.com/advisories/GHSA-43xr-r7wq-4q5v)
не имеют mapped package, affected/patched Unknown; описания упоминают до 0.29.0.
HTTPX используется только в tests/unit/test_fastapi_example.py и
tests/func/test_fastapi_example.py: локальный ASGITransport/известный JSON,
без remote compressed responses/untrusted headers. Не считать security fix;
перед HTTP-клиентом к внешней сети нужен повторный разбор.

**Platformdirs: Low, неустранённый dependency risk.** Шесть upstream advisories
с fix 4.14.0 охватывают 4.12.3/4.12.4: runtime directory, site cache,
multipath с недоверенными именами. Примеры:
[multipath](https://github.com/tox-dev/platformdirs/security/advisories/GHSA-5pjc-393q-rwmf),
[Unix runtime race](https://github.com/tox-dev/platformdirs/security/advisories/GHSA-2gh9-8m4r-2xwh),
[macOS site cache](https://github.com/tox-dev/platformdirs/security/advisories/GHSA-rjcv-6975-fwqp).
mkdocs-get-deps 0.2.2 вызывает только user_cache_dir("mkdocs"), без ensure_exists,
multipath/untrusted appname; ядро platformdirs не импортирует. Десять других
advisories указывают только проверенную 4.14.7/fix 4.14.8:
[пример ограничения проверки](https://github.com/tox-dev/platformdirs/security/advisories/GHSA-ggmg-qh8f-3rmp).
Их нельзя автоматически распространить на прежние версии.
[4.14.8 требует Python >=3.11](https://pypi.org/pypi/platformdirs/4.14.8/json);
глобальный bump нарушит minimum. Сохраняем 4.12.4 по проверенной неприменимости
путей; пересмотреть при изменении docs tooling.

**Ранее исправленные CVE не являются причиной batch.** IDNA
[CVE-2024-3651](https://github.com/kjd/idna/security/advisories/GHSA-jjg7-2v4v-x38h)
и [обход](https://github.com/kjd/idna/security/advisories/GHSA-65pc-fj4g-8rjx)
исправлены в 3.7/3.15; pytest
[CVE-2025-71176](https://github.com/advisories/GHSA-6w46-j5rx-g56g) — в 9.0.3;
Pygments [CVE-2026-4539](https://github.com/advisories/GHSA-5239-wwwm-4pmq) — в 2.20.0.
Исходные версии уже исправлены. Новым parser/regex fixes не приписываются эти CVE.

Для остальных обновлений на проверенных официальных upstream security pages
опубликованных advisories не найдено; это ограниченный результат источников,
не доказательство отсутствия уязвимостей. OSV может не содержать Git-only или
unreviewed findings. Зелёный audit не заменяет этот разбор. Группы не исключены,
ignores не добавлены, предупреждения не скрыты.
