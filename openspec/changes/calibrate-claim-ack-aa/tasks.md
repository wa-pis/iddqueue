## 1. Протокол и инструмент

- [x] 1.1 Зафиксировать prospective design и добавить wrapper с explicit mapping, balanced schedule, fail-closed guards и pairing; проверить независимым ревью и unit regressions.
- [x] 1.2 Проверить bounded smoke на свежем dedicated PG19 и negative controls без повреждения чужих БД; сохранить proof и source hashes.

## 2. Измерения и вывод

- [x] 2.1 Выполнить ровно144 primary и72 diagnostic children по design, сохранить все raw/warmups/outliers и lossless hashes; проверить schedule/traces/settings/state независимо.
- [x] 2.2 Построить проверенный summary обоих A/A и A/B с заранее заданным критерием, фазовыми WAL/I/O и ограничениями; обновить performance docs, CHANGELOG и roadmap по фактическим данным.

## 3. Проверки и завершение

- [x] 3.1 Выполнить штатные exact checks и полные release gates на Python315/310 с PG19, audit54+2, docs/LICENSE/build/чистые wheel profiles/OpenSpec; сохранить результаты и неизменность runtime/deps/старых scripts/raw.
- [ ] 3.2 Создать отдельный signed feature commit и normal push main; дождаться actual9/9 Tests, Docs build/deploy и audit exact SHA, проверить полные логи и сохранить ссылки.
- [ ] 3.3 Guarded cleanup собственного PG с proof0clients/backupDB/schemas/orphans; сохранить logs/raw/artifacts и проверить published0.14.0 без публикации.
- [ ] 3.4 Подготовить фактический архивный closeout: обновить context/roadmap/evidence по feature CI и cleanup, проверить done/skipped artifacts и отсутствие main-spec deltas; strict validation и diff check проходят.

После выполненных задач change архивируется; closeout отправляется в main.
Его actual9/9 CI, Docs и audit проверяются отдельно до итогового ответа,
как и clean HEAD=origin/main. Release/tag/upload не создаются.
