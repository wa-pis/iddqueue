## 1. Автоматизация сопровождения

- [x] 1.1 Добавить месячные grouped updates uv/Actions без auto-merge; проверить YAML/policy, security группы, updater/lock совместимость и настройки репозитория.
- [x] 1.2 Добавить weekly/manual/dependency-PR audit с read-only permissions и универсальным lock/build tools coverage; регрессиями проверить findings, adverse/format/network failure и отсутствие изменения lock.
- [x] 1.3 Описать запуск/triage/re-enable после простоя, обновить roadmap и main spec; проверить ссылки, MkDocs и строгий OpenSpec.

## 2. Проверки и завершение

- [x] 2.1 Выполнить штатные locked Ruff/unit+func, lock check, полный release gate на новой одноразовой БД и реальный audit lock/tools; записать counts и хеши.
- [x] 2.2 Независимо проверить diff/permissions/no-auto-merge, сохранение девяти CI сочетаний, runtime/pyproject/lock и доказательства updater; устранить замечания.
- [x] 2.3 Отправить отдельный feature-коммит в main, дождаться девяти Tests jobs, Documentation и audit; отдельно подтвердить ручной audit и доступную managed Dependabot validation, не приписывая будущим cron/PR уже выполненный запуск.
- [x] 2.4 Записать фактическое CI evidence, синхронизировать и архивировать change после проверок; release/tag/PyPI не публиковать.

Точные проверенные SHA и фактические результаты: [evidence.md](evidence.md).
Отправка коммита закрытия и проверка его Tests/Documentation и ручного audit
выполняются отдельно; таблица evidence относится к feature, а не будущему SHA.
