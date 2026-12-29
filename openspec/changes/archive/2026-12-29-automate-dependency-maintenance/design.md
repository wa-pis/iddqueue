## Context

Native uv audit 0.14 охватывает все 54 registry records universal lock, включая
обе ветки SQLAlchemy, но uv_build в lock отсутствует. Bundled backend равен
версии закреплённого uv 0.14.0. Native audit даёт exit 0 при adverse statuses.
Существующие девять release gates менять не требуется. Auto-merge=false,
Dependabot alerts/security updates уже включены в GitHub; настройки сохраняются.

## Goals / Non-Goals

Один короткий audit workflow и два Dependabot блока без новых runtime deps.
Не добавлять второго аудитора, write tokens, auto-merge, issue spam, новую
матрицу или lock upgrades в рамках запуска audit. npm/OpenSpec/system packages
и произвольные чужие sdist build dependencies вне Python-аудита.

## Decisions

- Audit еженедельно по понедельникам 07:23 UTC, вручную, на dependency push/PR.
  Отдельный Python 3.15 job без установки проекта/БД: stdlib helper, pinned uv,
  contents:read, checkout persist-credentials=false, timeout 10min.
  Каждый dependency PR также проходит существующие Tests и Documentation.
- Helper запускает uv audit --locked --output-format json без фильтра extras,
  групп или Python/platform. Из копии окружения убираются UV_NO_DEV,
  UV_NO_GROUP, UV_NO_DEFAULT_GROUPS, UV_PROJECT и UV_WORKING_DIR: локальные
  настройки не могут сузить аудит или перенаправить его на чужой lock.
  Отдельный временный PEP 723 manifest содержит
  build-system.requires и точные uv/uv_build из фактически запущенного uv.
  Native resolver пересекает диапазон backend с bundled версией; несовпадение
  требует осознанного обновления toolchain. Постоянного второго lock нет.
- Проверять известный JSON preview schema и summary/counts/list consistency,
  блокировать findings, включая native exit 0 с adverse status. Неизвестный
  формат и сетевые ошибки — failure. Stderr с предупреждениями не подавлять;
  результаты обоих audit видимы. Python 3.11+ нужен только для TOML stdlib
  helper; чистые функции тестируются и на 3.10, runtime не меняется.
- Dependabot: uv и github-actions в /, monthly 07:23 UTC, по одному открытому
  version PR. allow dependency-type all и update-types patch/minor действуют
  только на version updates; две patterns '*' группы с разными applies-to.
  Нет target-branch, ignore, cooldown и автоматического merge. uv использует
  increase-if-necessary, чтобы build-system updates тоже не терялись.
- Оставить major version updates для отдельного решения; security группы не
  ограничивать semver уровнем. Диапазоны, Python 3.10 и девять CI случаев
  сохраняются; потенциально несовместимый dependency PR должен оставаться
  непринятым до исправления и полного gate.

## Risks / Trade-offs

- GitHub schedules не гарантируют точное время и отключаются после 60 дней
  простоя public repo: документировать enable/manual run без keepalive commits.
- Managed Dependabot имеет собственный updater uv и ограничения conditional
  markers: проверить чтение/перезапись нашего lock его uv 0.13.7; независимый
  universal audit сохраняет старую ветку SQLAlchemy. Наличие YAML не доказывает
  будущий автоматический PR; реальные запуски фиксировать отдельно.
- OSV может не сопоставить Git-only advisory с PyPI. Triage сверяет официальный
  advisory, версию и применимость HTTPX/AnyIO и других optional пакетов; без
  blanket ignores. Аудит не заменяет ревью и закрепление Actions SHA.
- Preview report format закреплён uv 0.14; обновление uv требует проверки
  helper/schema и согласования bundled backend с build-system.

## Migration Plan

Runtime, SQL, pyproject.toml/uv.lock и версия пакета не меняются. Добавляются только
maintenance files/регрессии/документация. После локального полного gate —
отдельный commit/push в main, девять jobs, Docs и audit (включая manual run).
Отдельно зафиксировать проверку конфигурации Dependabot и границы evidence,
затем синхронизировать/архивировать OpenSpec. Не публиковать release/tag/PyPI.
