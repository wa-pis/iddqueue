## 1. Регрессии

- [x] 1.1 Добавить два bounded real-PG случая normal/DQ для уже работающего
  reader: реальный hint пропущен при живом owner, только owner consume PID
  завершён, существующий fallback scan повторно claims задачу без нового
  NOTIFY. Независимое review подтверждает синхронизацию, ACK и lock cleanup.
- [x] 1.2 Выполнить целевые тесты по три раза на Python 3.15 и 3.10 с новым
  dedicated PG19; сохранить фактические PID, scan и terminal proof records.
- [x] 1.3 Частный negative control с пропущенным fallback snapshot даёт два
  ожидаемых смысловых падения; обычный восстановленный прогон снова проходит.

## 2. Документация и проверки

- [x] 2.1 Уточнить deployment guide/roadmap/evidence без нового recovery SLA;
  пройти docs links, MkDocs strict, OpenSpec strict и diff check.
- [x] 2.2 Пройти штатные locked lock/Ruff/pytest и оба полных release gate на
  Python 3.15/3.10, аудит 54+2, LICENSE/build/шесть чистых wheel profiles;
  проверить сохранение baseline runtime/deps/матрицы/прежних artifacts.

## 3. Завершение

- [ ] 3.1 Подписанный feature-коммит отправлен обычным push в main; фактические
  девять Tests jobs, Docs build/deploy и audit успешны для exact SHA, что
  подтверждено полными логами и новыми двумя случаями без skips в каждом job.
- [ ] 3.2 Удалить только собственный PostgreSQL после fresh ownership guard и
  проверки нуля клиентов, временных БД/схем и orphan processes; сохранить
  артефакты и подтвердить чтением неизменность published 0.14.0/tag/assets/PyPI.
- [ ] 3.3 Записать фактическое закрытие/context/roadmap, проверить done/skipped,
  пустые spec deltas и strict/docs/diff для штатного архивирования.

После выполнения восьми задач архивировать change штатной командой без
validation bypass. Закрывающий коммит содержит только OpenSpec. После push проверить его
собственные девять Tests jobs, Docs и audit по полным логам. Перед итоговым
ответом подтвердить чистое дерево, подписанные коммиты и HEAD=origin/main.
Новый release/tag/PyPI upload не выполнять.
