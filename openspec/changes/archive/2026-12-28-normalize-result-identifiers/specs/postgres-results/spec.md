## ADDED Requirements

### Requirement: Canonical result identifiers

Backend SHALL использовать канонический UUID для ожидания, сохранения и
уведомления об отмене в пределах выбранной схемы и префикса.

#### Scenario: Equivalent UUIDs
- **WHEN** сообщение и запрос отмены используют одно значение UUID в разном регистре
- **THEN** ожидающий клиент получает уведомление в своём канале и видит ResultCancelled

#### Scenario: Stored result and alternate UUID spelling
- **WHEN** результат сохраняется для сообщения, а ожидающий клиент использует тот же UUID в верхнем регистре или без дефисов
- **THEN** клиент пробуждается от уведомления и получает сохранённый результат

#### Scenario: Result wait resumes after disconnect
- **WHEN** PostgreSQL-сессия ожидающего клиента разрывается до сохранения результата
- **THEN** backend открывает новую сессию, повторно подписывается на канонический канал и получает результат после сохранения

#### Scenario: Pending or cancelled result
- **WHEN** backend выдаёт ResultMissing, ResultTimeout или ResultCancelled
- **THEN** строковое представление исключения содержит UUID без аргументов задачи
