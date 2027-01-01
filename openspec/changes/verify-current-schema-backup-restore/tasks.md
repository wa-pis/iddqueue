## 1. Smoke и эксплуатационная документация

- [x] 1.1 Добавить guarded UUID source/target БД и matching tools; проверить реальный custom dump/restore, snapshot всех шести таблиц и decoy namespace.
- [x] 1.2 Проверить restored Results/cancellation, optional storage и реальную обработку/ACK queued и abandoned consumed задач; targeted repeats и meaningful negative control должны выявлять потерю данных.
- [ ] 1.3 Подключить matching service tools ко всем девяти CI jobs без изменения triggers/permissions/matrix; проверить workflow diff и фактический remote smoke.
- [x] 1.4 Добавить короткий runbook, ссылки из deployment/migration и обновить roadmap; strict docs/link check подтверждает доступность и инструкции согласованы с текущим API/retention.

## 2. Проверки и завершение

- [x] 2.1 Пройти точные lock/Ruff/unit+func команды и полный release gate на Python 3.15/3.10 с новым dedicated PostgreSQL 19; записать actual results, docs/build/license и шесть clean wheel profiles.
- [x] 2.2 Пройти locked audit и strict OpenSpec, выполнить независимое ревью; evidence указывает конкретные результаты без подавления предупреждений и изменения совместимости.
- [ ] 2.3 Отправить отдельный verified feature commit в main обычным push; дождаться Tests 9/9, Documentation и audit на exact SHA и проверить smoke в каждом job.
- [ ] 2.4 Зафиксировать actual evidence, guard-cleanup только своего PG и отсутствие чужих изменений; подготовить OpenSpec/docs closeout, сохранив published 0.14.0 и отсутствие нового release/tag/upload.

После выполнения — archive change и отдельный документационный closeout commit;
после его push проверить финальный CI. Это завершение учёта, а не новая feature.
