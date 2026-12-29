# project-maintenance Specification

## Purpose

Обеспечить воспроизводимые проверки поставки IDDQueue, актуальную документацию
и понятные правила совместимости, участия и подготовки релизов.

## Requirements

### Requirement: Observable continuous checks

CI SHALL сохранять обязательную матрицу Python/PostgreSQL и предоставлять
ручной запуск, ограниченное время выполнения и результаты всех комбинаций
без прекращения оставшихся jobs из-за ошибки одной комбинации.

#### Scenario: Matrix failure
- **WHEN** одна комбинация завершается ошибкой
- **THEN** остальные выполняются до собственного результата, общий CI не считается успешным

#### Scenario: Manual validation
- **WHEN** maintainer запускает проверки вручную на выбранном ref
- **THEN** результаты относятся к конкретному checked-out commit

### Requirement: Installed distribution acceptance

Проверки поставки SHALL устанавливать собранный wheel вне checkout и
подтверждать import, CLI version, сохранение лицензии и доступность всех SQL
resources; обязательные и optional installations SHALL проверяться раздельно.

#### Scenario: Missing resource
- **WHEN** wheel не содержит нужный SQL resource либо установленный CLI не работает
- **THEN** acceptance завершается ошибкой даже при успешных тестах из checkout

#### Scenario: Optional monitoring
- **WHEN** установлен пакет с monitoring extra
- **THEN** monitoring доступен; base installation не обязана содержать optional monitoring dependency

### Requirement: Current user documentation

Документация SHALL описывать IDDQueue, актуальные API/CLI и SQL upgrade,
at-least-once, ограничения pause/cancellation/history/scheduler и процедуры
эксплуатации; проверки SHALL выявлять повреждённые локальные ссылки,
ошибки разметки и неработающие выбранные quickstart примеры.

#### Scenario: Documentation regression
- **WHEN** локальная ссылка сломана либо проверяемый пример не выполняется
- **THEN** docs check завершается ошибкой с указанием проблемного документа

### Requirement: Compatibility and contribution guidance

Проект SHALL документировать проверенные runtime версии, supported и
experimental public surfaces, правила breaking changes, migration guidance
и короткую процедуру contribution; issue/PR templates SHALL запрашивать
reproduction, ожидаемое поведение и фактически выполненные проверки.

#### Scenario: Compatibility change
- **WHEN** изменяется поддержка Python/PostgreSQL либо публичный контракт
- **THEN** пользователь видит изменение и необходимые действия в support policy и release notes

### Requirement: Release readiness without implicit publication

Единая команда release checks SHALL завершаться ошибкой при непрошедшем
обязательном check. Changelog SHALL отражать пользовательские изменения и
миграции; release evidence SHALL связывать результаты с commit и artifacts.
Публикация MUST оставаться отдельным явно авторизованным действием.

#### Scenario: Candidate readiness
- **WHEN** проверки выполняются для кандидата
- **THEN** evidence показывает commit, фактически выполненные проверки и непроверенные шаги; успешная проверка сама не создаёт tag и не публикует пакет

#### Scenario: Internal bookkeeping
- **WHEN** изменены только OpenSpec tasks либо внутренние CI детали
- **THEN** пользовательский changelog не заполняется внутренним журналом этих действий


### Requirement: Locked uv verification environment

Проект SHALL использовать version-controlled uv.lock для development и CI. Обязательные проверки SHALL отклонять рассогласование metadata/lock без автоматического изменения lock. Base и monitoring wheel acceptance, LICENSE/SQL resources и полная Python/PostgreSQL матрица MUST сохраняться.

#### Scenario: Stale lockfile
- **WHEN** dependency metadata изменена без обновления uv.lock
- **THEN** locked sync или lock check завершается ошибкой до успешного CI/release gate

#### Scenario: Installed wheel acceptance
- **WHEN** uv собирает wheel и sdist
- **THEN** установленный вне checkout wheel поддерживает import/CLI и все SQL resources, LICENSE сохранён в обоих форматах, base/monitoring проверены отдельно

#### Scenario: Contributor setup
- **WHEN** contributor выполняет документированные uv sync и release checks на выделенном PostgreSQL
- **THEN** установлен dev group и нужные extras; тесты, docs и сборка выполняются без Poetry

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
