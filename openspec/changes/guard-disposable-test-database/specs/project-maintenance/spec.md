## ADDED Requirements

### Requirement: Dedicated PostgreSQL test safeguards

Функциональные тесты и tests/perf.py SHALL проверять настройки выделенной БД
и наличие functest.witness перед очисткой очереди. Тесты MUST ограничивать
обрыв соединений своей группой процессов worker в текущей базе.

#### Scenario: Missing confirmation
- **WHEN** IDDQUEUE_TEST_DATABASE не равно dedicated или пусты PGHOST либо PGDATABASE
- **THEN** подготовка очереди завершается ошибкой до подключения

#### Scenario: Missing test table
- **WHEN** в выбранной базе отсутствует functest.witness
- **THEN** подготовка завершается ошибкой без очистки dramatiq.queue

#### Scenario: Reconnecting a worker
- **WHEN** тест обрывает сеансы своего worker
- **THEN** отключён хотя бы один его сеанс, постороннее соединение остаётся доступным и получено подтверждение нового сообщения

#### Scenario: Inherited application configuration
- **WHEN** окружение содержит DATABASE_URL или IDDQUEUE_DATABASE_URL
- **THEN** тесты примеров Domain и FastAPI используют параметры выделенной БД из PG*
