## ADDED Requirements

### Requirement: Tests event coverage without duplicate bot pushes

Tests SHALL исключать push веток с префиксом dependabot/ при сохранении
проверок всех PR, обычных веток, всех тегов и ручного запуска.
Каждый разрешённый запуск MUST сохранять полную обязательную матрицу и gate.

#### Scenario: Dependabot branch push
- **WHEN** push относится к ветке dependabot/uv/example с новым workflow
- **THEN** отдельный Tests run на push не создаётся

#### Scenario: Dependabot pull request
- **WHEN** PR Dependabot создаётся, повторно открывается или получает новые коммиты
- **THEN** Tests выполняет все девять сочетаний без фильтра по автору или имени исходной ветки

#### Scenario: Ordinary branch push
- **WHEN** push относится к main, feature/example, dependabot без slash либо feature/dependabot/example
- **THEN** Tests запускается с прежней полной матрицей

#### Scenario: Any tag push
- **WHEN** создаётся или обновляется тег, включая releases/example или dependabot/example
- **THEN** Tests запускается независимо от фильтра имён веток; публикация из этого изменения не следует

#### Scenario: Manual validation on any branch
- **WHEN** maintainer запускает Tests через workflow_dispatch, включая ref ветки dependabot/
- **THEN** выполняется полная матрица, push-фильтр не ограничивает ручную проверку
