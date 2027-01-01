## 1. Планирование и регрессии

- [x] 1.1 Зафиксировать scope существующего native lifecycle и skip_specs; proposal/design/tasks согласованы, strict validation проходит.
- [x] 1.2 Добавить изолированный actor/gate и минимальные WorkerManager параметры с прежними defaults; SIGTERM/SIGHUP tests подтверждают signal во время активной задачи, результаты/done, reload PID/backlog, exit 0 и sessions/locks cleanup на собственном PostgreSQL.
- [x] 1.3 Повторить targeted tests на Python3.15/3.10; отрицательный контроль с недоступным результатом должен падать на содержательной проверке, без изменения штатных tests ради зелёного результата.

## 2. Документация и независимая проверка

- [x] 2.1 Уточнить lifecycle guide и roadmap: исторический acceptance отличён от поддерживаемых регрессий, ограничения сохранены; runtime/API/SQL/manifest/lock/LICENSE/version/publisher и девять CI сочетаний неизменны.
- [x] 2.2 Независимо проверить signal/gate ordering, PID/session/lock checks, bounded cleanup и failure paths; исправить findings, пройти Ruff/docs/MkDocs/OpenSpec/diff checks.

## 3. Полная приёмка и main

- [x] 3.1 На новом own PG19 выполнить exact locked AGENTS Ruff/pytest/lock и full release gates обоих Python, build/license/SQL/6 clean wheel profiles/recipes/docs, native audit54+2; записать actual commands/counts/times/hashes.
- [ ] 3.2 Создать отдельный signed feature commit и normal push main; дождаться exact SHA Tests9/9/Docs/audit success и проверить все полные CI logs, runtime/counts/metadataCLI/source hashes.
- [ ] 3.3 Записать actual evidence, после fresh owned guard удалить только свой PGDATA и проверить отсутствие orphan workers; подготовить roadmap/config/tasks и все artifacts к архивированию без spec deltas, проверить docs/OpenSpec/неизменность published version/assets.

После выполненных задач change архивируется отдельным signed docs closeout
commit и отправляется обычным push в main. Его actual CI проверяется после
push и сообщается в итоговом ответе; будущий run не объявляется успешным
заранее. Новый tag/Release/PyPI upload не выполняется.
