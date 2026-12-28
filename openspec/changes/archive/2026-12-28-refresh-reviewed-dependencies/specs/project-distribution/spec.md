## ADDED Requirements

### Requirement: Patched installation profiles

Проект SHALL требовать Psycopg от 3.3.11, включая binary, и при выборе
SQLAlchemy исключать версии до 2.0.59 и ветку 2.1 до 2.1.10.
Пример FastAPI SHALL использовать исправленные зависимости на Python 3.11+.

#### Scenario: Optional dependencies
- **WHEN** установлен брокер без дополнительных пакетов
- **THEN** SQLAlchemy и FastAPI для его работы не требуются

#### Scenario: Legacy interpreter
- **WHEN** CI выполняется на Python 3.10
- **THEN** брокер и адаптер SQLAlchemy проходят штатные проверки без HTTP-примера

#### Scenario: Example publication failure
- **WHEN** при отправке задачи возникла ошибка с параметрами подключения
- **THEN** HTTP-пример возвращает 503 и не пишет текст ошибки в свой журнал
