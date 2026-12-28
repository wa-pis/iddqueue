## 1. Зависимости и проверки

- [x] 1.1 Сверить advisories, обновить metadata, lock, CI и инструкции.
- [x] 1.2 Проверить безопасный ответ и журнал примера, запрет raw и include в RST, поведение проверки ref.
- [x] 1.3 Проверить согласованность lock, Ruff, документацию и OpenSpec. Записать [результаты и ограничения](review.md).
- [x] 1.3.1 Выполнить установку из нового lock, аудит OSV, тесты с выделенным PostgreSQL и сборку с uv_build 0.14.
- [x] 1.4 Проверить реальные результаты шести комбинаций CI и отправку в main.

- [x] 1.5 Пересмотреть roadmap для одного сопровождающего: приоритет, обоснование и стоимость небольших изменений; не реализовывать новые крупные возможности.


## Подтверждённый GitHub CI

Коммит b51ff2231420595aea89354ed2fd91a37b7f1e73 отправлен в main обычным push.
[Tests: все шесть jobs success](https://github.com/wa-pis/iddqueue/actions/runs/52385776833), без повторного запуска.
[Documentation: build/deploy success](https://github.com/wa-pis/iddqueue/actions/runs/52385776945).
Полный release gate выполнен в каждой комбинации: 215 тестов на Python 3.10,
219 на Python 3.13/3.14; build/LICENSE/чистые base/monitoring/sqlalchemy
установки и quickstart прошли. Публикация и теги не выполнялись.
