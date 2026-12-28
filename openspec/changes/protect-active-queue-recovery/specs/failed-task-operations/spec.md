## ADDED Requirements

### Requirement: Manual retry start state

Команда `retry` SHALL сбрасывать признак старта предыдущей попытки при
переводе задачи в `queued` и сохранять существующий запрос отмены.

#### Scenario: Cancellation before retry starts
- **WHEN** пользователь отменяет задачу после ручного повтора до разрешения нового старта
- **THEN** задача сразу получает состояние `cancelled`

#### Scenario: Pending cancellation
- **WHEN** до перехода в `rejected` уже была запрошена отмена
- **THEN** после ручного повтора запрос отмены остаётся видимым проверке перед стартом
