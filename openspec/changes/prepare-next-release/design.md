## Context

Base main — 222fb23, package/root lock 0.13.0. Unreleased описывает ранее
принятые Results/recover fixes и dependencies. Исторический publish.yml
запускается только вручную и закреплён на assets/hash/commit 0.13.0.
См. proposal.md; существующие runtime specs уже описывают новые Results.

## Goals / Non-Goals

**Goals:** воспроизводимый source candidate 0.14.0, согласованные metadata и
upgrade notes, новая проверка реальных artifacts и всей текущей CI матрицы.

**Non-Goals:** новый runtime, DDL, dependency upgrades или новая схема
publisher. Подготовка не создаёт tag/release и не запускает uv publish.

## Decisions

- Выбрать 0.14.0 вместо patch 0.13.1: уже реализованные изменения типа
  exception.message и blocking timeout <= 0 требуют заметного pre-1.0
  migration boundary. Публичные сигнатуры и minimums не меняются этой задачей.
- Обновить единственный источник версии pyproject и local project record
  uv.lock точечной правкой local record с обязательным uv lock --check;
  сравнить остальные registry records, artifacts,
  headers/markers/edges и dependency metadata побайтово/структурно с base.
- В CHANGELOG использовать дату подготовки и явное not published, отдельные
  Fixed/Changed/Security/Migration entries. Не превращать changelog в журнал
  OpenSpec, CI или Dependabot. Отдельные release notes объясняют переход.
- Сохранить опубликованные install pins/current-release 0.13.0. Добавить
  ссылку на prepared 0.14.0, обновить только source-build filenames/version.
  Не менять исторические release/RC notes и pin старого publisher.
- Новые venv Python 3.15/3.10 и собственный PG19 на loopback:55447 с marker
  и witness. Exact locked Ruff/pytest и full gates выполнять последовательно,
  сохраняя actual versions/counts/logs/hashes; никаких shared databases.
- Повторить audit universal lock и uv/build tools без ignores. Пустой audit
  не отменяет documented residual HTTP-group reports из предыдущего review.
- До commit провести независимое ревью diff; после push проверить main
  Tests 9/9, Docs build/deploy и audit точного SHA. Обновить evidence только
  по завершённым runs; отдельный docs closeout/архив допускается процессом
  OpenSpec, runtime/version preparation остаётся одним feature commit.

## Risks / Trade-offs

- Подготовленная версия выглядит опубликованной → явный prepared status,
  действующие PyPI pins остаются 0.13.0; дата не является датой публикации.
- Старый build command проверяет старый artifact → exact filenames 0.14.0,
  clean installed CLI/metadata/SQL/license acceptance и hashes каждого build.
- Lock неожиданно обновляет транзитивные версии → сравнение всех records;
  при drift разобраться и сохранить прежние versions, не принять новый bump.
- Dirty local gate приписан parent SHA → записать base и точный diff, затем
  отдельно дождаться clean CI на committed head.
- Автоматическая публикация → неизменный manual-only старый publisher,
  никаких tag/release/create/publish/dispatch publish операций.

## Migration Plan

Из опубликованной 0.13.0 DDL upgrade не требуется. Приложение сохраняет
исходный Dramatiq Message у caller; exception.message — только UUID string.
Snapshot reads используют block=False, blocking waits — положительный budget.
Для review рекомендуется согласованно обновить producers/workers/result
readers, сохранить at-least-once/idempotency и текущие storage settings.
Откат подготовки — обычный последующий commit; опубликованные assets не меняются.
