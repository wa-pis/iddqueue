## MODIFIED Requirements

### Requirement: GitHub compatibility checks
GitHub CI SHALL сохранять Python 3.10/3.13/3.14 × PostgreSQL 14/18 и добавлять
3.15/14, 3.10/19, 3.15/19. Все девять сочетаний SHALL проходить полный locked
release gate без допуска ошибок. CI MUST проверять фактические версии Python
и PostgreSQL; политика поддержки SHALL перечислять именно эти сочетания.

#### Scenario: Repository update
- **WHEN** в настроенный GitHub-репозиторий отправлен commit либо открыт pull request
- **THEN** запускается матрица проверок, а результаты каждой комбинации доступны в GitHub Actions

#### Scenario: Retained compatibility
- **WHEN** добавлены Python 3.15 и PostgreSQL 19
- **THEN** прежние шесть сочетаний остаются обязательными, Python >=3.10,<4 и существующий публичный API сохраняются

#### Scenario: Boundary coverage
- **WHEN** CI проверяет 3.15/14, 3.10/19 или 3.15/19
- **THEN** фактические версии совпадают с выбранным сочетанием, полный gate проверяет unit/func, документацию, сборку, лицензию и чистые установки wheel

#### Scenario: Incompatible dependency
- **WHEN** locked dependency не устанавливается или проверка падает на одной из девяти комбинаций
- **THEN** соответствующий job и общий CI завершаются ошибкой без пропуска проверки или скрытого изменения lock
