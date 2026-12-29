# Автоматизация сопровождения зависимостей

## Scope

База — main ba9df1977f603515ae2eb3913f53d5a8c069d353. Добавлены Dependabot,
один audit workflow, stdlib helper с 22 регрессиями и документация. Код
iddqueue/SQL, pyproject.toml, uv.lock, версия пакета и прежние Tests/Docs/Publish
workflows не изменены. README входит в package description, поэтому артефакты
пересобраны и проверены. API, Python >=3.10,<4 и девять CI сочетаний сохранены.
Публикация, теги и автоматическое слияние не входят в scope.

## Official sources and policy

Проверены 2026-12-29:

| Источник | Решение |
| --- | --- |
| [Dependabot options](https://docs.github.com/en/code-security/reference/supply-chain-security/dependabot-options-reference) | Native uv и github-actions, monthly 07:23 UTC, один открытый version PR на ecosystem, direct/transitive patch/minor через allow.update-types. Это ограничение относится к version updates, не security. |
| [Security updates](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/secure-your-dependencies/configure-security-updates) | Отдельные applies-to: security-updates группы без monthly задержки/major-ignore. Не добавлены target-branch, cooldown, ignore или auto-merge. |
| [Managed updater](https://github.com/dependabot/dependabot-core/blob/main/uv/Dockerfile) и [parser](https://github.com/dependabot/dependabot-core/blob/main/uv/lib/dependabot/uv/file_parser/pyproject_files_parser.rb) | Updater использует uv 0.13.7; условные manifest markers имеют ограничения. increase-if-necessary также позволяет предлагать build-system изменения. Universal audit и CI остаются независимыми проверками. |
| [uv audit](https://docs.astral.sh/uv/reference/cli/#uv-audit), [native failure logic](https://github.com/astral-sh/uv/blob/0.14.0/crates/uv-audit-operations/src/lib.rs) | Native uv 0.14 может вернуть exit 0 при adverse statuses. Helper проверяет JSON schema, counts и findings, включая этот случай, без подавления предупреждений. |
| [Bundled backend](https://docs.astral.sh/uv/concepts/build-backend/#bundled-build-backend) | uv_build отсутствует в project lock. Временный PEP 723 manifest пересекает build-system.requires с точными фактическими uv/uv_build 0.14.0; постоянного второго lock нет. |
| [Schedule limitations](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule) | Weekly Monday 07:23 UTC, ручной и dependency push/PR запуск. После 60 дней простоя public repo GitHub отключает scheduled workflows; документированы enable/manual run без keepalive commits. |

Read-only GitHub API подтвердил default_branch=main, allow_auto_merge=false,
Dependabot security updates enabled/paused=false и включённые vulnerability
alerts. Настройки репозитория не менялись. YAML/policy проверены: два ecosystem,
раздельные version/security группы, лимиты, schedule, отсутствие auto-merge,
contents:read, timeout 10min, checkout persist-credentials=false, три полных
Actions SHA, отсутствие services/write tokens/continue-on-error. Audit paths
включают workflows/**, поэтому Actions-only PR тоже запускает audit.

Updater uv 0.13.7 скачан из официального release, архив SHA256
81b811b57e4624df7ed3aac148e0359100d9962f3d9dce00aec533dc2e086731.
На временной копии metadata/source проекта выполнены:

```sh
uv0.13.7 lock --check --offline
uv0.13.7 lock --upgrade-package pyyaml==6.0.5 --index-url https://pypi.org/simple
uv0.14.0 lock --check --offline
```

Все exit 0, lock version=1/revision=5 принят обоими инструментами; повторное
разрешение через настоящий PyPI оставило pyproject/lock побайтово прежними.
Это проверка формата/updater tool, а не утверждение о будущем managed PR.

## Independent review

Ревью подтвердило корректность обеих областей аудита, проверки отчётов,
сохранения lock, удаления временных файлов и Python 3.10-safe импорта tests.
Обнаружен и устранён дефект средней серьёзности нового helper: UV_PROJECT мог
направить успешный аудит на чужой lock (реально проверялся один пакет вместо
54). Теперь из копии env очищаются UV_PROJECT/UV_WORKING_DIR и три фильтра
UV_NO_DEV/UV_NO_GROUP/UV_NO_DEFAULT_GROUPS. Регрессия проверяет все пять,
сохранение исходного env и полезного UV_CACHE_DIR. Остальных существенных
замечаний не осталось; исходные dev/runtime зависимости не обновлялись.

## Local verification

Новый отдельный кластер PostgreSQL 19.0:
/private/tmp/iddqueue-maintenance.Qe8DhA/pgdata19, порт 55443,
PGHOST=127.0.0.1, PGDATABASE=postgres, PGUSER=agrudin,
IDDQUEUE_TEST_DATABASE=dedicated. Использован проверенный официальный PG19
binary из предыдущего compatibility change, но новый PGDATA и схема;
существующие рабочие базы не использованы. Отдельный venv Python 3.15.3,
uv/uv_build 0.14.0, OpenSpec 1.12.0. Исходная .venv не менялась.

| Проверка | Фактический результат |
| --- | --- |
| Точный locked Ruff iddqueue tests/unit tests/func | success |
| Точный locked pytest tests/unit tests/func | 260 passed in 62.85s |
| Полный scripts/check_release.sh с locked binary/monitoring и fastapi-example/docs | exit 0; 260 passed in 65.23s |
| После env-filter исправления helper: целевые Ruff/pytest на Python 3.15 | success; 22 passed in 0.04s |
| Те же 22 регрессии/Ruff на Python 3.10 | success; 22 passed in 0.04s |
| Реальный audit после исправления с намеренно чужими UV_PROJECT/UV_WORKING_DIR и тремя group exclusions | exit 0; 54 lock records + 2 tools, ноль vulnerabilities/adverse statuses |
| uv build после исправления helper | success, хеши ниже совпали |

Полный gate включал uv lock --check, locked sync, pip check, расширенный
Ruff, unit/func, async example, check_docs, strict MkDocs, strict OpenSpec
(20 items), build/LICENSE и три чистые установки wheel вне checkout
(base/monitoring/sqlalchemy) с quickstart. Это проверка рабочего дерева
поверх ba9df19; полный gate исполнил unit часть до последнего env-filter fix,
после которого повторены затронутые 22 регрессии/Ruff и реальный audit.
Проверки БД не ослаблялись и не требовали повторения. После gate не осталось
других client connections.

- wheel SHA256: 49bcdb51717eae337e4a5b5e6e9be987d3a4d8b6278b9da442a53cf903550e9e
- sdist SHA256: d4f5dbc2bdb6819268cd710b3a918b857199405f6dec05e80dabebec8663c8ad

Все 54 registry records проверяются универсально: обе версии SQLAlchemy и
все optional/docs/dev/example profiles. В project lock 55 packages вместе с
локальным iddqueue. JSON preview предупреждения сохранены; ни advisory ignore,
ни --preview-features для их скрытия не добавлялись. Неизвестный JSON, пустой
audit, несовпадение counts, findings/adverse, network/native failure и mutation
lock проверяются регрессиями. OSV Git-only advisories, npm/system и чужие sdist
build environments не выдаются за покрытые; ограничения и triage описаны в
docs/dependencies.md. Локальные ссылки и git diff --check прошли.

## GitHub CI

[Feature a3d4522](https://github.com/wa-pis/iddqueue/commit/a3d4522b171dc5fc36ed4a36ec9c7ce0dd478b96)
отправлен обычным push в main. Автоматический [Dependency audit 52476809456](https://github.com/wa-pis/iddqueue/actions/runs/52476809456)
успешен на точном SHA; Linux/Python 3.15.3 проверил 54 lock records и два tools,
ноль findings/adverse statuses, preview warnings видимы. [Documentation 52476809579](https://github.com/wa-pis/iddqueue/actions/runs/52476809579)
полностью успешен, включая build/deploy. Отдельный [ручной audit 52477205755](https://github.com/wa-pis/iddqueue/actions/runs/52477205755)
через workflow_dispatch также success на том же SHA с проверкой 54+2 records.

[Tests 52476809509](https://github.com/wa-pis/iddqueue/actions/runs/52476809509)
прошёл с первой попытки, все девять jobs на точном feature SHA:

| Python | PostgreSQL | pytest | Release gate |
| --- | --- | --- | --- |
| 3.10.22 | 14.25 | 256 passed in 67.03s | [success](https://github.com/wa-pis/iddqueue/actions/runs/52476809509/job/162341439675) |
| 3.10.22 | 18.7 | 256 passed in 66.39s | [success](https://github.com/wa-pis/iddqueue/actions/runs/52476809509/job/162341439558) |
| 3.10.22 | 19.0 | 256 passed in 62.76s | [success](https://github.com/wa-pis/iddqueue/actions/runs/52476809509/job/162341439498) |
| 3.13.18 | 14.25 | 260 passed in 79.86s | [success](https://github.com/wa-pis/iddqueue/actions/runs/52476809509/job/162341439511) |
| 3.13.18 | 18.7 | 260 passed in 78.38s | [success](https://github.com/wa-pis/iddqueue/actions/runs/52476809509/job/162341439182) |
| 3.14.11 | 14.25 | 260 passed in 79.02s | [success](https://github.com/wa-pis/iddqueue/actions/runs/52476809509/job/162341439581) |
| 3.14.11 | 18.7 | 260 passed in 69.38s | [success](https://github.com/wa-pis/iddqueue/actions/runs/52476809509/job/162341439629) |
| 3.15.3 | 14.25 | 260 passed in 69.26s | [success](https://github.com/wa-pis/iddqueue/actions/runs/52476809509/job/162341439441) |
| 3.15.3 | 19.0 | 260 passed in 69.92s | [success](https://github.com/wa-pis/iddqueue/actions/runs/52476809509/job/162341439610) |

Каждый job выполнил полный release gate, LICENSE и три clean wheel profiles
с quickstart; Checked commit=feature SHA, tree=clean, оба artifact SHA256
совпали с локальными. Четыре FastAPI cases на Python 3.10 не собираются по
прежнему marker, все 22 новые регрессии выполняются. Проверки не ослаблялись,
rerun/исключения не понадобились. Собственный PGDATA19 после проверки PID,
пути/порта/версии штатно остановлен и удалён; другие кластеры не затронуты.

Managed Dependabot действительно принял конфигурацию обоих ecosystem:

| Запуск | Фактический результат |
| --- | --- |
| [Actions 52476815273](https://github.com/wa-pis/iddqueue/actions/runs/52476815273) | success; all + patch/minor и version group приняты, шесть pinned Actions актуальны, нового PR нет |
| [uv 52476815124](https://github.com/wa-pis/iddqueue/actions/runs/52476815124) | success; updater uv 0.13.7 Linux, all + patch/minor и version group приняты; создан grouped PR #7 |

[PR #7](https://github.com/wa-pis/iddqueue/pull/7) предлагает 19 direct/transitive
обновлений и меняет только uv.lock. Он OPEN, mergedAt=null,
autoMergeRequest=null; его изменения в main не принимались. Его PR audit,
Tests и Documentation запустились, но пока не считаются пройденными. Старые
Dependabot PR #4/#5 предшествуют этому change и не изменялись нами. В managed
логах есть service notices пустого registries proxy и CA rehash; они не скрыты
и не привели к failure. Это реальные version-update runs, а не утверждение о
выполненном security-update PR или будущем weekly/monthly cron.

PR #7 также подтвердил существующий двойной Tests trigger: push bot branch и
pull_request создают по девять jobs с разными concurrency refs. Это расход
CI, а не пропуск gate; прежний workflow сохранён. Небольшая оптимизация
записана в roadmap отдельно с условием сохранения обычных branch/tag pushes,
manual dispatch и полной PR матрицы.

Main spec синхронизирован со всеми требованиями delta; change архивирован
после успешных проверок. Последующий коммит закрытия меняет только OpenSpec
evidence/tasks, roadmap/config и путь архива. Его Tests/Documentation и ручной
audit проверяются отдельно после push; таблица выше не приписывает ему
результаты feature SHA. Публикация, версия пакета, release и tag не менялись.
