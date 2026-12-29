## Context

Исходный PR head `29bc0a317a887ac10c9240f8fc624606ef21fca5` предлагает
OpenTelemetry API 1.45.0 → 1.45.2 и старое переформатирование lock/markers.
При исследовании main@6d9f2da уже содержит 1.46.2. После успешного слияния
и main CI PR #4 кандидат сформирован на main@4d120f1 с merge исходного PR.
Конфликт uv.lock разрешён сохранением main; весь lock/manifest/runtime/tests/
workflows совпадает с этим base. Фактический head —
`cdeec34ee50ff1b45bb44573349d55591994a4be`; принят ручным squash
`21496f8225dbbed2472c0f1fcaa3943b4b91ef3e` после успешного PR CI (см. evidence).

В core IDDQueue/Dramatiq нет OpenTelemetry imports/dependency edge. Пакет
приходит через FastAPI 0.168.1 в группе fastapi-example на Python >=3.11.
Этот FastAPI содержит native telemetry: при unconfigured/no-op providers
путь отключён, но настройка global providers или auto-configure может его
включить. Отсутствие отдельно установленного ASGI instrumentation не является
универсальным доказательством отсутствия extraction.

## Goals / Non-Goals

**Goals:** сохранить main lock и исправления 1.46.2; независимо закрыть старый
PR с понятным решением superseded, фактическими результатами и ручным merge.
Сохранить Python 3.10+, PostgreSQL 14+, SQL/API и все девять CI сочетаний.

**Non-Goals:** downgrade до 1.45.2, повышение других версий, изменение bounds,
включение telemetry/SDK/exporters, собственный tracing API, ослабление тестов,
подмена audit review-исключениями, auto-merge или публикация.

## Decisions

- Использовать отдельное рабочее дерево от main, включить исходный PR
  и актуальный main обычным merge; при конфликте устаревшего uv.lock сохранить
  целиком проверенный lock main, затем подтвердить равенство bytes/markers/
  root metadata/dependency edges. Остальные файлы не разрешать автоматически.
- Сохранить 1.46.2: 1.45.1/1.45.2 устраняют два Moderate parsing advisories,
  1.46.0 добавляет Python 3.15 и меняет Logs API, 1.46.1/1.46.2 восстанавливают
  часть совместимости и ограничивают baggage scanning. Отдельно проверить
  текущий FastAPI bridge; чужие SDK/exporter fixes не приписывать API package.
- Повторить проверку всех 54 registry records / ожидаемых 808 artifacts с PyPI
  и fresh resolver без cache/user UV_* overrides. При иных counts разобраться,
  а не зафиксировать прежние числа заранее. Не обновлять версии при проверке.
- Создать новые venv Python 3.15/3.10 для кандидата. Все destructive tests и
  полные gates выполнять последовательно только на собственном disposable PG19
  с marker и IDDQUEUE_TEST_DATABASE=dedicated. Рабочие базы не использовать.
- Выполнить exact locked Ruff/pytest и full release gates, включая docs strict,
  OpenSpec strict, build/LICENSE, чистые wheel profiles и installed quickstart.
  На 3.15 повторить public propagation/context/metrics/logs smoke; на 3.10
  сохранить условное отсутствие HTTP example вместо неподдержанного smoke.
- Audit helper проверяет universal lock 54 и uv/uv_build 2 без ignores и
  подавления warnings. Нулевой OSV result не заменяет advisory applicability.
- Обычный push review commit, PR Tests 9/9 и Documentation. Поскольку lock
  совпадает с main, paths-filter может не создать audit run; запустить manual
  audit именно bot head и проверить его checked SHA, не менять workflow filters.
- Ручной squash merge с expected head SHA только после успешных checks;
  проверить актуальность base/head и равенство candidate/CI merge trees.
  Дождаться main CI; затем архивировать OpenSpec и сохранить фактические ссылки.

## Risks / Trade-offs

- Старый diff — источник downgrade и утраты security fixes. Основная защита —
  побайтовое равенство текущему main, а не выбор отдельных строк пакета.
- 1.46 Logs compatibility не гарантирует любые внешние SDK/custom providers.
  Здесь API транзитивен, SDK/exporters отсутствуют; проверяется используемый
  FastAPI profile и дополнительный API smoke, публичный контракт не расширяется.
- Native FastAPI telemetry может включиться через окружение/глобальные providers.
  В review фиксируется текущая конфигурация и условие повторной оценки.
- Main или Dependabot могут обновить refs во время приёмки. Перед push/merge
  перепроверить фактические SHA и повторить затронутые проверки при изменении.
- Git-only/unreviewed reports могут отсутствовать в OSV. Остаточные риски
  HTTP-группы из ревью PR #7 сохраняются и не объявляются исправленными здесь.

## Migration Plan

DDL, миграции, изменение runtime и опубликованного пакета не требуются.
Проверить актуальный main после PR #4, обновить PR #5 без force, принять
review-документацию после полной приёмки и архивировать change. Откат возможен
обычным последующим commit; историю main и предыдущие releases не переписывать.
