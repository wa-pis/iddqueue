## Context

Main 6d9f2da, PR #4 e61070b1. Старый bot diff меняет Certifi и формат/markers
старого lock. В main уже более новая Certifi и исправленные остальные пакеты.

## Goals / Non-Goals

Проверить actual merge tree и сохранить всю совместимость. Не возвращать
устаревшую Certifi, не менять публичные bounds, API, SQL, CI или тесты.

## Decisions

- Рабочее дерево от актуального main; merge исходного PR без rebase/force.
  При конфликте uv.lock сохранять main целиком, затем независимо проверить
  metadata/edges/markers, PyPI hashes и fresh resolver. Выбор old bot lock
  откатил бы security fixes; новая глобальная resolution не нужна.
- Устаревшее обновление фиксируется как superseded: dependency diff к main
  отсутствует. PR после обновления содержит review/docs, что явно отражено
  в заголовке и evidence. Это не новое обновление runtime.
- Официальные notes/advisories и реальные пути TLS проверяются отдельно от
  OSV. Все lock profiles и actual uv/build tools остаются в audit.
- Новые venv 3.15/3.10, новый disposable PG19; полные gates последовательно.
  Перед ручным squash merge обязательны PR Tests 9/9, Docs и audit; для
  документационного PR без auto audit trigger — manual audit точного bot ref.
- Main после merge проверяется отдельно; закрытие OpenSpec и его CI
  записываются по фактическим результатам. PR #5 ведётся отдельным change.

## Risks / Trade-offs

Trust store removal может менять доверие удалённым endpoints → зафиксировать
upstream причины и не обещать поддержку удалённых/private CA проектом.
Merge может сохранить неправильный marker → сравнить весь lock с main.
Main/head может измениться → сверить точные SHA перед push/merge.

## Migration Plan

Обычный push в исходную bot branch, ручной merge точного проверенного head,
без auto-merge/release/tag/PyPI. Откат review обычным commit без force.
