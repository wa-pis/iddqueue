## 1. Измерение и решение

- [x] 1.1 Добавить bounded dedicated benchmark с собственным namespace, свежими children, проверкой RSS units и реальных claim/ACK; targeted smoke подтверждает корректность данных и cleanup.
- [x] 1.2 Выполнить четыре case с excluded warmups и пятью AB/BA парами; сохранить raw JSON/SQL diagnostics/median/range, фактические версии и честные границы метрик.
- [x] 1.3 Сопоставить результаты с заранее заданными порогами; принять только полезную минимальную SQL projection либо зафиксировать сохранение прежнего runtime, без изменения критериев задним числом.

## 2. Совместимость и документация

- [x] 2.1 При принятой оптимизации закрепить minimal scan/authoritative payload/normal-DQ-namespace/obsolete hints регрессиями, показать failure на старом full scan и pass на новом; проверить существующие recovery/retry/locks tests.
- [x] 2.2 Обновить performance docs, CHANGELOG при runtime изменении, CONTRIBUTING и roadmap по actual results; docs links/MkDocs strict и независимое review подтверждают воспроизводимость и отсутствие SLA обещаний.

## 3. Проверки и завершение

- [x] 3.1 Пройти точные lock/Ruff/unit+func и full release gates на Python3.15/3.10 с новым dedicated PG19, build/LICENSE и шесть clean wheel profiles; recorded reports exit0.
- [x] 3.2 Пройти locked audit/OpenSpec strict и независимое review; отправить отдельный signed feature commit обычным push main, дождаться фактических CI9/9/Docs/audit exact SHA.
- [x] 3.3 Зафиксировать actual evidence и guard-cleanup только своего PG, проверить неизменность published0.14.0 и подготовить OpenSpec/docs closeout без нового release/tag/upload.

После фактического выполнения — archive change и документационный closeout;
его CI проверяется отдельно после push, без предварительной отметки success.
