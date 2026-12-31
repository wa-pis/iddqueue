## 1. Выбор и регрессии

- [x] 1.1 Пересмотреть roadmap после 0.14.0, записать выбор/приоритет/стоимость и следующие небольшие работы; proposal/specs/design/tasks согласованы, strict validation проходит.
- [x] 1.2 Добавить unit и PostgreSQL regressions для listener-only gap, normal/DQ и сохранения active lock; подтвердить ожидаемое падение на прежней реализации без random recovery и следующего NOTIFY.

## 2. Исправление

- [x] 2.1 Выполнить catch-up scan после смены LISTEN-сессии, сохранить idle wait/active consume session; targeted regressions должны пройти, включая steady/empty/repeated-reconnect пути.
- [x] 2.2 Обновить CHANGELOG Unreleased и операционное пояснение; подтвердить неизменность публичного API, версии, manifest/lock, SQL/лицензии, publisher и CI matrix.

## 3. Локальная приёмка

- [x] 3.1 На новом собственном PG19 и fresh Python3.15/3.10 выполнить точные locked Ruff/pytest AGENTS, uv lock --check и полные release gates; build/LICENSE/SQL/6clean wheel profiles/recipes/docs/OpenSpec и audit54+2 должны пройти, actual commands/counts/hashes записаны.
- [x] 3.2 Провести независимый review runtime/tests/docs/roadmap, синхронизировать единственную delta в main spec без потери прежних scenarios; финальные docs/MkDocs/OpenSpec/diff проверки проходят.

## 4. Main и завершение

- [x] 4.1 Отправить исправление отдельным signed feature commit в main обычным push; дождаться exact SHA Tests9/9 и Docs success, сверить metadata/CLI, runtime/counts/hashes всех CI jobs.
- [x] 4.2 Записать actual CI evidence, после fresh owned-PG guard выполнить cleanup; подготовить все artifacts к архивированию и проверить docs/OpenSpec/неизменность published version/assets. Новая публикация не выполняется.

После выполненных задач change архивируется отдельным docs closeout commit.
Его фактический CI проверяется после push и включается в итоговый отчёт;
будущая очередь CI не считается успешной заранее.
