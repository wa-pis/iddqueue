## Context

PR head 271adb9 и main 36e72d1. Старое ревью HTTPX/AnyIO содержит advisory
с неполными ranges; актуальность и применимость проверяются заново.

## Goals / Non-Goals

Слить проверенный batch, сохранив Python minimum, SQL/API и CI матрицу.
Не расширять API, не обновлять посторонние зависимости и не подавлять findings.

## Decisions

- Изолированное рабочее дерево, merge main без rebase/force и один follow-up
  commit с ревью и OpenSpec в исходную bot branch после локальных проверок.
- Для каждой из 19 версий: официальный changelog, PyPI metadata/advisories,
  применимость по коду и решение. Непроверенная версия сохраняется прежней
  с объяснением; обновлению не приписывается отсутствующий security fix.
- Universal lock через настоящий PyPI, неизменные markers и точные хеши,
  штатный audit helper без исключения групп; чистые venv Python 3.15 и 3.10,
  новый disposable PG19, полный gate, затем PR CI 9/9, Docs/audit.
- Ручное squash merge только проверенного head; финальный main проверяется
  отдельно. Архив/evidence после фактических результатов.

## Risks / Trade-offs

- Minor 0.x может менять API: проверить release notes и реальные профили.
- OSV может пропустить Git-only/unreviewed advisory: отдельный разбор кода.
- Main/бот могут обновиться: проверить точный head перед push/merge и
  повторить затронутые проверки при новых изменениях.

## Migration Plan

Обновить PR из main, проверить, отправить без force, дождаться CI и слить
конкретный head. Без DDL, release/tag/PyPI и auto-merge. Откат lock обычным
последующим коммитом, без переписывания истории main.
