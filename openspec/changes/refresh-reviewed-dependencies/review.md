# Ревью IDDQueue от 28 декабря 2026 года

База сравнения — [bf8ad35](https://github.com/wa-pis/iddqueue/commit/bf8ad355249dc5404da248aef00f8f4166cb9a9e).
Изменения независимо проверены и подготовлены к отправке. Опубликованная версия
0.13.0 остаётся прежней; версия пакета не повышалась, tag/release/upload не выполнялись.

## Приоритеты

| Риск | Что обнаружено | Исправление и проверка |
| --- | --- | --- |
| Потеря данных разработчика | Прямой запуск pytest или perf очищал очередь без подтверждения. Тест обрывал сеансы всего экземпляра. | [Защита тестовой базы](../guard-disposable-test-database/tasks.md). Проверены отказы до подключения и до TRUNCATE. Реальное переподключение, сохранность постороннего сеанса и получение ACK проверены на одноразовом PostgreSQL. |
| Повторный запуск долгой задачи | Команда recover меняла consumed на queued при живой блокировке. Последующий ACK пропускал строку. Ручной retry оставлял started от предыдущей попытки. | [Восстановление](../protect-active-queue-recovery/design.md). Команда пропускает занятые задачи. Для проверки добавлены сценарии с двумя очередями и несколькими пакетами. |
| Аргументы задач и параметры подключения в журнале | Строковое представление ошибок ожидания включало аргументы, а пример FastAPI записывал исключение целиком. | [Результаты](../normalize-result-identifiers/design.md) показывают UUID, пример пишет тип ошибки. Проверены str, repr, HTTP 503 и журнал. Текст ошибок самих обработчиков остаётся ответственностью приложения. |
| Ложное подтверждение релиза | При пустом выводе gh проверка через awk могла завершиться успешно. Хеши файлов проверялись отдельно. | Проверка требует точное совпадение SHA. Локально проверены правильный, пустой, чужой ответы и сбой gh без обращения к публикации. |

## Зависимости и границы применимости

| Область | Изменение в lock | Основание |
| --- | --- | --- |
| Драйвер | Psycopg и binary 3.3.6 → 3.3.11, пул 3.3.3 → 3.3.4 | [Psycopg 3.3.11](https://www.psycopg.org/psycopg3/docs/news.html#psycopg-3-3-11) исправляет чтение некорректных данных сервера в C-реализации и конкурентную адаптацию UUID. [Пул 3.3.4](https://www.psycopg.org/psycopg3/docs/news_pool.html#psycopg-pool-3-3-4) исправляет учёт ожидающих клиентов после таймаута/отмены и потерю соединений при отмене check(). |
| Адаптер | SQLAlchemy 2.0.54 → 2.0.59 и 2.1.3 → 2.1.10 | [GHSA-r8f3-r58r-x62g](https://github.com/sqlalchemy/sqlalchemy/security/advisories/GHSA-r8f3-r58r-x62g). Адаптер не формирует идентификаторы из данных задач. Установлен минимум для обеих веток. |
| Пример HTTP | FastAPI 0.142.2 → 0.168.1, Starlette 1.7.0 → 1.11.2, Pydantic 2.13.5 → 2.14.4, pydantic-core 2.46.5 → 2.50.5, Uvicorn 0.54.0 → 0.58.0 | [FastAPI](https://github.com/fastapi/fastapi/security/advisories/GHSA-f56c-v883-vx8r), [маршрутизация](https://github.com/Kludex/starlette/security/advisories/GHSA-r9ph-x68w-rx5r), [составные пути](https://github.com/Kludex/starlette/security/advisories/GHSA-c375-xmjr-3hg8), [валидация](https://github.com/pydantic/pydantic/security/advisories/GHSA-qpmf-fgh3-ff25). FastAPI обрабатывает внешние параметры; обновление прямо относится к HTTP-примеру. Pydantic extra-key validation и составные пути пример не использует. Uvicorn обновлён вместе с совместимым HTTP-стеком, отдельная CVE для него не заявляется. |
| Зависимости примера | certifi 2026.7.22 → 2026.11.20 и opentelemetry-api 1.45.0 → 1.46.2 | [Сертификаты](https://github.com/certifi/python-certifi/security/advisories/GHSA-6q48-6c7w-9gw2), [обработка traceparent](https://github.com/open-telemetry/opentelemetry-python/security/advisories/GHSA-mf5v-w3w3-f6cg) и [tracestate](https://github.com/open-telemetry/opentelemetry-python/security/advisories/GHSA-xcq7-p3pf-p88h). Пример не устанавливает ASGI tracing instrumentation, HTTPX не использует TLS в локальных ASGI-тестах. |
| Проверки и сборка | Docutils 0.23 → 0.23.2, uv для CI и uv_build 0.11.23 → 0.14.0; минимум pytest поднят до 9.0.3, lock сохраняет 9.1.1 | [Безопасная обработка RST](https://docutils.sourceforge.io/docs/howto/security.html), [временные каталоги pytest](https://github.com/advisories/GHSA-6w46-j5rx-g56g), [корневые сертификаты uv](https://github.com/astral-sh/uv/security/advisories/GHSA-hq85-5cpj-mr62), [обработка ZIP](https://github.com/astral-sh/uv/security/advisories/GHSA-vjvj-3m3f-fgmm). Версия pytest в lock уже исправлена; новый минимум защищает последующие разрешения. uv_build меняется вместе с инструментом uv, CVE CLI uv не приписывается автоматически backend сборки. |

28 декабря выполнена независимая сверка официального JSON API PyPI для прямых
зависимостей и HTTP-стека. Текущие выпуски: Psycopg 3.3.11, psycopg-pool 3.3.4,
Dramatiq 2.2.1, Tenacity 9.2.1, SQLAlchemy 2.1.10 (2.0.59 для Python 3.10),
FastAPI 0.170.1, Starlette 1.11.2, Pydantic 2.14.4, Uvicorn 0.58.0,
HTTPX 0.29.0, HTTPcore 1.0.9, h11 0.16.0, AnyIO 4.16.0, certifi 2026.11.20,
idna 3.22, OpenTelemetry API 1.46.2, pytest 9.2.0, Docutils 0.23.2 и uv/uv_build
0.14.0. Более новые Tenacity, HTTPX, FastAPI, AnyIO, idna и pytest не являются
самостоятельным основанием менять проверяемый lock. Пустое поле vulnerabilities
PyPI не заменяет OSV-аудит.

HTTPX используется только в двух тестовых модулях с локальным ASGITransport.
Уведомления [CVE-2026-142228](https://github.com/advisories/GHSA-f8mw-528c-5fc8)
и [CVE-2026-142229](https://github.com/advisories/GHSA-43xr-r7wq-4q5v)
помечены как непроверенные, исправленная версия не указана. Эти тесты
не читают ответы сторонних серверов. Не переносить клиент в код приложения
без повторной проверки.
[HTTPX 0.29.0](https://github.com/encode/httpx/releases/tag/0.29.0) меняет нижнюю
границу Python на 3.10 и экспортирует FunctionAuth; исправления декомпрессии
в release notes нет, а обе CVE включают 0.29.0. Обновление с 0.28.1 поэтому
не рассматривается как исправление этих уведомлений.

Отдельно проверены транзитивные HTTP-зависимости. h11 0.16.0 уже содержит
исправление [GHSA-vqfr-h8mv-ghfj](https://github.com/python-hyper/h11/security/advisories/GHSA-vqfr-h8mv-ghfj).
AnyIO 4.15.1 содержит исправления TLS IDNA, ожидания stderr process-pool и
extra_groups из 4.14.2. Новое [GHSA-g36m-r6gw-cj73](https://github.com/agronholm/anyio/security/advisories/GHSA-g36m-r6gw-cj73)
затрагивает одиночный PathLike в run_process/open_process; исправленный выпуск
не указан, в том числе для 4.16.0. Проект не вызывает эти API и не передаёт
AnyIO пути от пользователя: обработчик использует asyncio.to_thread, тесты —
ASGITransport. Это оценка неприменимости по коду, а не утверждение об отсутствии
уязвимости пакета. Для HTTPcore опубликованных maintainer advisories не найдено;
certifi исправлен, idna 3.20 новее [исправления CVE-2024-3651 в 3.7](https://github.com/kjd/idna/security/advisories/GHSA-jjg7-2v4v-x38h).
Предупреждения и записи аудита не подавляются. Нулевой результат OSV-аудита
не отменяет отдельную проверку advisories: записи без package/range либо
ещё не попавшие в используемую базу могут отсутствовать в машинном отчёте.

## GitHub Actions

Полные SHA сверены переходом от официальной страницы каждого выпуска к его
коммиту. Во всех шести случаях SHA в workflow совпадает с коммитом выпуска:

| Action | Выпуск | Проверенный commit |
| --- | --- | --- |
| actions/checkout | v7.0.1 | [3d3c42e5aac5ba805825da76410c181273ba90b1](https://github.com/actions/checkout/commit/3d3c42e5aac5ba805825da76410c181273ba90b1) |
| actions/setup-python | v7.1.0 | [6d4fd22b20465ccc0f7354476588e8df7c9ca0e0](https://github.com/actions/setup-python/commit/6d4fd22b20465ccc0f7354476588e8df7c9ca0e0) |
| actions/setup-node | v7.2.0 | [8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce](https://github.com/actions/setup-node/commit/8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce) |
| astral-sh/setup-uv | v10.4.2 | [36300bab3f61b84e19f32b6bd26b7897f3c7e951](https://github.com/astral-sh/setup-uv/commit/36300bab3f61b84e19f32b6bd26b7897f3c7e951) |
| actions/upload-pages-artifact | v5.0.1 | [184611a949513b20f61dfa428290541c8711cfdf](https://github.com/actions/upload-pages-artifact/commit/184611a949513b20f61dfa428290541c8711cfdf) |
| actions/deploy-pages | v5.0.1 | [368f82528645a54fb793d4d04e342629a3f51346](https://github.com/actions/deploy-pages/commit/368f82528645a54fb793d4d04e342629a3f51346) |

Тесты и сборка документации получают только contents: read, checkout не сохраняет
учётные данные. pages: write и id-token: write выделены только deploy job;
PyPI OIDC доступен отдельному ручному workflow на main с environment pypi.
Триггеров pull_request_target и подстановки PR-данных в shell нет. Исторический
workflow публикации продолжает проверять только неизменяемые файлы 0.13.0 и
сам по себе при push не запускается. Выпуск, тег и публикация в рамках этой
проверки не создаются.

## Независимое ревью и серьёзность

- **Высокая, локальные данные разработчика:** незащищённая очистка очереди и
  слишком широкий pg_terminate_backend в тестах. Исправлено защитной проверкой
  и уникальным application_name worker; проверено на отдельном экземпляре.
- **Высокая, корректность доставки:** recover мог менять активную consumed
  задачу и мешать её ACK, вызывая повторную обработку. Блокировки и уведомления
  исправлены; детерминированные проверки активных пакетов и DQ прошли.
- **Средняя, отмена:** manual retry оставлял started; сброс атомарен с переходом
  в queued, cancel_requested сохранён. Проверена отмена новой попытки.
- **Средняя, конфиденциальность:** диагностика Results и журнал HTTP-примера
  раскрывали аргументы/параметры соединения. Исправлено без смены типов ошибок;
  изменение message/args описано в API и CHANGELOG.
- **Низкая, release gate:** пустой ответ gh мог проходить проверку ref.
  Проверка точного SHA подтверждена отдельно с valid/empty/wrong/failure
  ответами подменённого gh, без запуска публикации.
- При повторном ревью подготовленных runtime-исправлений дополнительных
  дефектов не подтверждено. Добавлены проверки активного первого batch,
  SKIP LOCKED, альтернативных UUID и переподключения Results.

## Фактически выполненные локальные проверки

Окружение: Python 3.13.14, PostgreSQL 14.20, uv/uv_build 0.14.0,
OpenSpec 1.12.0. Новый одноразовый кластер создан через initdb в
/private/tmp/iddqueue-review.b2HL5l/pgdata, PGHOST=127.0.0.1, PGPORT=55439,
PGDATABASE=postgres. Существующие экземпляры и базы не использовались.

| Проверка | Результат |
| --- | --- |
| Повторное разрешение PyPI | Успех: без старого lock и кэша, с временным ограничением на выбранные версии; после удаления ограничений повторное штатное разрешение. Все 55 packages сохранили версии, lock получил настоящие metadata/files. В репозитории нет временных constraints/index overrides. |
| uv sync --locked --extra binary --extra monitoring --group fastapi-example --group docs | Успех, пакеты действительно скачаны с PyPI; Psycopg 3.3.11, pool 3.3.4, SQLAlchemy 2.1.10 и исправленный HTTP-стек установлены. |
| uv lock --check | Успех. |
| uv run --locked --extra binary --extra monitoring --group fastapi-example --group docs ruff check iddqueue tests/unit tests/func | Успех. Release gate дополнительно проверил весь tests, scripts, examples и исполняемые docs. |
| uv run --locked --extra binary --extra monitoring --group fastapi-example --group docs pytest tests/unit tests/func | 219 passed за 60.72s, без warnings/skips. |
| uv audit --locked | Exit 0: 54 packages, 0 known vulnerabilities, 0 adverse statuses; также сохранён JSON-результат. Ни ignore, ни фильтры предупреждений не применялись. Экспериментальный статус команды uv виден в выводе. |
| uv build | Успех, wheel и sdist через настоящий uv_build 0.14.0. |
| openspec validate --all --strict | 23 passed, 0 failed до архивации. |
| scripts/check_docs.py и mkdocs build --strict | 32 документа и строгая сборка прошли. RST include/raw запрещены, регрессии прошли. |
| scripts/check_license.py | Неизменённый upstream LICENSE и PostgreSQL metadata в wheel/sdist подтверждены. |
| scripts/check_release.sh | Exit 0: повторно 219 passed за 62.19s; pip check, расширенный Ruff, async transactional example, docs/OpenSpec/build/license и installed-wheel acceptance прошли. |
| Чистые установки wheel | Три новые venv вне checkout: base, monitoring, sqlalchemy. Импорт, CLI, все семь SQL resources и отсутствие ненужных extras проверены. Installed quickstart получил result=5; async example подтвердил commit/rollback и actor result. |

Первый release gate выполнялся на рабочем дереве поверх bf8ad35 с четырьмя
именованными changes; он не сертифицирует исходный bf8ad35. После коммитов
финальный gate и CI должны ссылаться на точный новый SHA.

Первый проверенный wheel SHA256:
293d5e35808cafd5263d3848ddd97d421639c5509cf4f281a72f875bc4094245.
Первый sdist SHA256:
aa0074b80d9f9a14448619a663fc69aa51d9fb431aa7bc95dbb7ae92488723a7.
Это неопубликованные локальные сборки, не файлы опубликованной 0.13.0.

## Оставшиеся ограничения

- at-least-once допускает повтор после неоднозначного commit/разрыва сессии;
  обработчики обязаны быть идемпотентными. Проверки не обещают exactly-once.
- Таймаут Results не ограничивает получение соединения/backoff, reconnect
  перезапускает ожидание. Ограничение старое, теперь описано в API/roadmap.
- Python 3.10/PostgreSQL 14 уже EOL, оставлены для совместимости до отдельного
  проверенного перехода. Python 3.15/PostgreSQL 19 пока не входят в матрицу.
- HTTPX/AnyIO advisories оценены выше по применимости. Чистый OSV-аудит не
  означает отсутствия unreviewed advisories или будущих CVE.
- Зависимости examples/docs не входят в обязательные runtime dependencies.
  Нет новой архитектуры, сервисов, ORM или автоматического удаления данных.

## GitHub CI

Отправка и результаты CI будут записаны после фактического завершения всех
шести комбинаций. Публикация пакета и создание release/tag не выполняются.
