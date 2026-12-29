## Context

См. proposal.md. Разные push/PR refs дают разные concurrency keys; изменение
concurrency может отменить нужный PR gate. Семантика tag filters требует
явного решения даже при изменении только branch filter.

## Goals / Non-Goals

Сократить повтор для namespace dependabot/, сохранив прежний gate и события
остальных веток. Не добавлять actor/job conditions, API-запросы, зависимости,
пробные теги или обновления существующих bot PR.

## Decisions

- Native on.push.branches-ignore: ['dependabot/**']; on.push.tags: ['**'].
  Без tags GitHub отключил бы tag pushes; '*' не покрывает slash в имени.
- pull_request/workflow_dispatch, jobs, matrix, permissions и concurrency
  остаются прежними. Обычные ветки с PR сохраняют прежние оба события.
- Проверить YAML, таблицу событий и структурную идентичность всего вне push,
  затем штатные locked проверки и реальный CI. Постоянный тест копии трёх
  строк конфигурации не добавляется.

## Risks / Trade-offs

- Префикс резервируется за bot branches: человеческая ветка dependabot/foo
  также не запускает push Tests, но PR/manual остаются доступны.
- Push читает workflow из pushed commit/ref: старые ветки получат фильтр
  после обновления из main. Это описывается, чужие PR не перебазируются.
- Статическая таблица не выдаётся за реальные GitHub события: теги/пробные PR
  не создаются, фактические CI runs фиксируются отдельно по SHA.

## Migration Plan

Обычный commit/push main после локальных проверок, ожидание всех девяти jobs,
Docs/audit и запись evidence. Откат — убрать только добавленные push filters.
Публикация пакета, release и tags не выполняются.
