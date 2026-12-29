## ADDED Requirements

### Requirement: Scheduled dependency audit

Проект SHALL еженедельно и вручную проверять весь universal lock, включая
все extras/groups и условные ветки Python, а также выбранные uv/build tools.
Аудит MUST сохранять lock, не подавлять предупреждения или advisories и
завершаться ошибкой при findings, непроверенном формате отчёта либо сбое.
CI SHALL использовать read-only доступ без публикации и PostgreSQL.

#### Scenario: Universal lock coverage
- **WHEN** audit выполняется на современном Python
- **THEN** проверены также зависимости для Python 3.10, optional profiles и FastAPI/docs/dev без фильтра текущей платформы

#### Scenario: Build tool coverage
- **WHEN** build backend отсутствует в project lock
- **THEN** фактические версии uv и bundled backend проверяются отдельно с учётом build-system requirements

#### Scenario: Audit failure
- **WHEN** найден vulnerability/adverse status, сервис недоступен либо формат отчёта неизвестен
- **THEN** job не считается успешным; нет ignore списка, изменения lock или автоматического исправления/слияния

#### Scenario: Inactive repository
- **WHEN** GitHub остановил scheduled workflow из-за простоя
- **THEN** maintainer может включить и вручную запустить его по документированной процедуре; подготовленное расписание не выдаётся за выполненный audit

### Requirement: Grouped reviewed dependency updates

Dependabot SHALL ежемесячно группировать patch/minor version updates отдельно
для Python и Actions с одним открытым плановым PR на ecosystem. Security
updates SHALL иметь отдельные группы без месячной задержки или major-ignore.
Слияние MUST требовать решения maintainer и прежних девяти CI сочетаний;
автослияние и повышение permissions MUST NOT добавляться.

#### Scenario: Routine updates
- **WHEN** наступает ежемесячная проверка версий
- **THEN** direct/transitive Python и SHA-pinned Actions попадают в группы своего ecosystem; совместимость не снимается автоматически

#### Scenario: Security update
- **WHEN** Dependabot обнаруживает доступное security исправление
- **THEN** оно обрабатывается отдельной security group независимо от monthly schedule и ограничения плановых PR

#### Scenario: Human merge
- **WHEN** update PR создан и проверки успешны
- **THEN** PR остаётся открытым до ручного решения maintainer; настройки процесса не разрешают автоматическое слияние или публикацию
