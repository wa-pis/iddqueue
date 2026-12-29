# Проверка общего deadline Results

## Scope

База — main 58042f15e2f677265899af97b1c7148906bfb571. Изменены только Results,
две новые группы тестов, API/CHANGELOG/roadmap и OpenSpec этого change.
Сигнатуры, типы ошибок, SQL/DDL и зависимости сохранены. Blocking timeout <= 0
теперь всегда ResultTimeout; snapshot block=false сохраняет прежний контракт.

## Regression evidence

Исходный results.py из git выполнен в отдельном Python-процессе в памяти,
без подмены файлов рабочего дерева. Настоящий пул max_size=1 занят другим
пользователем. При Results timeout=100ms исходная реализация не закончилась
за 3s; regression test остановлен pytest-timeout (1 failed in 3.06s).
После исправления тест насыщенного пула завершается примерно за 100ms,
а следующий вызов использует тот же пул без утечки.

13 новых unit-проверок используют управляемые часы: остаток после acquisition,
обрезанный backoff, два разрыва без нового бюджета, проверка deadline после
медленного before_sleep hook, возврат поздно выданного соединения, преобразование
PoolTimeout, положительный default 300s, десять попыток, отмена и результат
после истёкшего бюджета. Шесть функциональных проверок используют настоящий
пул: насыщение, выдача соединения после части бюджета, повторные failed checks,
обрыв конкретной LISTEN-сессии и успешная переподписка, очистка autocommit/LISTEN,
последующий вызов и нулевой/отрицательный timeout при сохранённом результате.

## Local verification

Python 3.13.14, PostgreSQL 14.20, uv/uv_build 0.14.0, OpenSpec 1.12.0.
Создан новый одноразовый кластер /private/tmp/iddqueue-deadline.YIaiO2/pgdata,
PGHOST=127.0.0.1, PGPORT=55441, PGDATABASE=postgres, PGUSER=agrudin.
Рабочие и ранее существовавшие базы не использовались.

- uv lock --check: успех, lock и зависимости не изменены.
- uv run --locked --extra binary --extra monitoring --group fastapi-example --group docs ruff check iddqueue tests/unit tests/func: успех.
- Та же locked команда pytest tests/unit tests/func: 238 passed in 59.36s.
- Все unit tests отдельно: 55 passed; новые DB regressions отдельно: 6 passed in 1.22s.
- scripts/check_docs.py (32 документа), mkdocs build --strict, git diff --check: успех.
- openspec validate --all --strict: 20 passed, 0 failed до архивации; main spec синхронизирован.
- Полный scripts/check_release.sh с теми же extras/groups на одноразовой БД: exit 0. Включает повторный полный pytest (238 passed in 58.58s), расширенный Ruff, pip check, quickstart и async transactional example, docs/OpenSpec, uv build, LICENSE и три чистые установки wheel вне checkout (base/monitoring/sqlalchemy).

Первый локальный gate выполнен на рабочем дереве с этим change поверх 58042f1;
он не сертифицирует исходный 58042f1. CI ниже проверил точный feature-коммит
1ebdca95de766caf8d559f87f73b1e202304e0dc с чистым рабочим деревом.
Локальные wheel/sdist не опубликованы:

- wheel SHA256: 8de76a6dd16e433f0804156a34f87f8fffbe83ddab1ac0155171c54d3b7bdc84
- sdist SHA256: 226b287c6fc03c39b57b951b40789c9ceed837649ae0eea4331a869d122a30f6

## Limits

Deadline охватывает управляемые ожидания пула, retry/backoff и NOTIFY.
Синхронный SQL, пользовательский pool check и cleanup имеют накладное время;
принудительной отмены произвольного callback или сетевого зависания нет.
Новых фоновых потоков, async API и session timeout settings не введено.

## GitHub CI

[Feature-коммит 1ebdca9](https://github.com/wa-pis/iddqueue/commit/1ebdca95de766caf8d559f87f73b1e202304e0dc)
отправлен в main обычным push. [Tests 52465980119](https://github.com/wa-pis/iddqueue/actions/runs/52465980119)
и [Documentation 52465980065](https://github.com/wa-pis/iddqueue/actions/runs/52465980065)
завершились success с первой попытки на этом SHA.

| Python | PostgreSQL | pytest | Release gate |
| --- | --- | --- | --- |
| 3.10 | 14 | 234 passed in 71.35s | success |
| 3.10 | 18 | 234 passed in 64.58s | success |
| 3.13 | 14 | 238 passed in 81.39s | success |
| 3.13 | 18 | 238 passed in 68.24s | success |
| 3.14 | 14 | 238 passed in 81.31s | success |
| 3.14 | 18 | 238 passed in 70.23s | success |

На Python 3.10 четыре теста FastAPI example не собираются: эта dependency group
явно ограничена Python >=3.11. Все 19 новых deadline-регрессий проходят во всех
шести сочетаниях. Каждый job выполнил штатный check_release.sh, включая сборку,
LICENSE и чистые установки base/monitoring/sqlalchemy. Wheel/sdist SHA256 во всех
шести jobs совпали с локальными значениями выше; рабочее дерево было чистым.

Независимое повторное ревью кода и контракта после успешного CI не обнаружило
существенных дефектов. Main spec синхронизирован с единственным MODIFIED
requirement, включая все прежние и новые сценарии. Change архивирован после
проверок; финальный commit закрытия меняет только evidence/tasks/roadmap и путь
архива. Его Tests/Documentation проверяются отдельно после push; приведённая
таблица относится именно к feature-коммиту, а не к будущему SHA закрытия.
Публикация, версия пакета, release и tag в scope не входят.
