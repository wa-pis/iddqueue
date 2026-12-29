## 1. Актуализация и ревью

- [x] 1.1 Включить main и исходный PR в merge без force; сравнением подтвердить неизменность всего lock/manifest/runtime/tests/workflows.
- [x] 1.2 Записать независимый разбор Certifi releases/metadata/advisories/TLS usage с официальными источниками и решением superseded.
- [x] 1.3 Проверить PyPI artifacts/fresh resolver, audit lock/tools и загрузку Certifi bundle в SSLContext без отключения TLS verification.

## 2. Приёмка

- [x] 2.1 Выполнить exact locked Ruff/pytest и полный release gate Python 3.15/3.10 на отдельном PG19; записать build/LICENSE/wheel/docs/OpenSpec результаты.
- [ ] 2.2 Отправить review commit обычным push, обновить PR; подтвердить Tests 9/9, Docs и manual audit точного head.
- [ ] 2.3 Вручную слить проверенный SHA, дождаться main CI и записать результаты.

## 3. Завершение

- [ ] 3.1 После приёмки архивировать OpenSpec и проверить archive/docs/strict validation; публикацию не выполнять.
