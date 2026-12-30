## 1. Candidate

- [x] 1.1 Проверить clean final main, фактический Tests 9/9/Docs/audit, отсутствие v0.14.0/PyPI 0.14.0 и независимым review подтвердить scope/лицензию/совместимость.
- [x] 1.2 Обновить release-facing CHANGELOG/notes/current install guides 0.14.0; проверить docs/MkDocs/strict OpenSpec, неизменность runtime/manifest/lock/исторических notes и явные Results migration steps.
- [x] 1.3 На новом собственном PG19 и fresh venv315/310 выполнить exact locked Ruff/pytest, lock check, полный release gate, audit54+2, build/LICENSE/6clean wheel profiles/quickstart; записать commands/counts/hashes и точный dirty scope.
- [x] 1.4 Подписать candidate, отправить обычным push в main и проверить фактический Tests 9/9/Docs точного SHA и совпадение всех CI hashes с local.

## 2. GitHub и PyPI

- [x] 2.1 Создать подписанный tag v0.14.0 exact candidate и stable GitHub Release с exact wheel/sdist/SHA256SUMS; проверить remote tag/target, downloaded hashes и tag Tests 9/9.
- [x] 2.2 Закрепить штатный manual publisher на version/candidate/hashes, проверить diff/permissions/manual-only, подписать push и дождаться Tests 9/9/Docs/audit publisher SHA.
- [x] 2.3 Повторно проверить registry state, единожды dispatch publish.yml на main и подтвердить фактический OIDC upload success без rebuild/обхода Trusted Publishing.
- [x] 2.4 Сверить обе PyPI metadata/digests/downloaded bytes с GitHub/local; в fresh environments вне checkout проверить index install0.14.0 на315/310, pip check/CLI/metadata/import/SQL/license и installed quickstart/async actor recipe на собственном PG.

## 3. Завершение

- [x] 3.1 Записать фактические SHA/runs/versions/counts/hashes/GitHub/PyPI/installation evidence, актуализировать publication status/docs/config/roadmap и подготовить полные артефакты к архивированию без фиктивной main-spec delta; docs/MkDocs/strict OpenSpec должны пройти.
- [x] 3.2 После fresh path/port/role/marker/client guard остановить и удалить только свой PG; подтвердить cleanup и подготовить closeout без ретега; проверить финальный локальный docs/OpenSpec/diff и сохранение exact artifact hashes.

После выполнения этих проверяемых задач change архивируется и отправляется
signed closeout commit в main. Фактический CI этого последнего документационного
commit проверяется после push отдельно; его результат включается в итоговый
отчёт. Архив не приписывает будущему CI заранее успешный результат.
