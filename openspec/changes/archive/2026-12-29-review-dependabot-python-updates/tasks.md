## 1. Обновление и ревью

- [x] 1.1 Подготовить merge main в PR без force; проверить diff и Tests filters (отправка в 2.2).
- [x] 1.2 Независимо проверить все 19 версий, Python/advisories/применение; записать решения и источники.
- [x] 1.3 Проверить lock/хеши через PyPI, неизменность markers и полный audit lock/tools без подавления findings.

## 2. Приёмка и слияние

- [x] 2.1 Выполнить locked Ruff/pytest и полный gate на новых venv 3.15/3.10 и отдельном PG; проверить build/LICENSE/wheel/docs/OpenSpec.
- [x] 2.2 Отправить follow-up в PR без force, обновить описание; дождаться Tests 9/9, Docs/audit на точном head.
- [x] 2.3 Слить проверенный head в main вручную, дождаться main CI; записать SHA/результаты.
- [x] 2.4 Архивировать change после PR/main CI; проверить archive/docs/OpenSpec; release/tag/PyPI не создавать.
