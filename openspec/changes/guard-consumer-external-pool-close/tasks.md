## 1. Регрессии

- [x] 1.1 Добавить два bounded real-PG случая живого/потерянного LISTEN:
  три prefetched tasks/locks, прямой close, возврат всех слотов внешнего
  пула, новый consumer reclaim/ACK/done/lock cleanup. Независимое review
  подтверждает синхронизацию, владение PID и отсутствие дублирования coverage.
- [x] 1.2 Выполнить целевые тесты по три раза на Python 3.15 и 3.10 с fresh
  dedicated PG19; сохранить фактические PID/UUID и JSON proof records.
- [x] 1.3 Частные in-memory negative controls с пропуском закрытия каждой
  consumer-сессии дают ожидаемые смысловые падения; обычный прогон снова зелёный.

## 2. Документация и проверки

- [x] 2.1 Пояснить владение внешним пулом/close в deployment guide и
  roadmap/evidence; пройти docs links, MkDocs strict, OpenSpec strict и diff.
- [x] 2.2 Пройти штатные locked lock/Ruff/pytest и оба release gate на Python
  3.15/3.10, audit, LICENSE/build/шесть чистых wheel profiles; подтвердить
  неизменность runtime/deps/API/матрицы и прежних tests/artifacts.

## 3. Завершение

- [ ] 3.1 Подписанный feature-коммит отправлен обычным push в main;
  фактические девять Tests jobs, Docs build/deploy и audit успешны для exact
  SHA; полные логи подтверждают новые два случая без skips во всех jobs.
- [ ] 3.2 Удалить только собственный PG после fresh ownership guard и нуля
  клиентов/временных БД/схем/orphan processes; сохранить artifacts и проверить
  чтением неизменность published 0.14.0/tag/assets/PyPI.
- [ ] 3.3 Записать фактическое закрытие/context/roadmap, проверить done/skipped,
  отсутствие spec deltas и strict/docs/diff для штатного архивирования.

После восьми задач архивировать change штатно без validation bypass.
Закрывающий коммит содержит только OpenSpec; его main SHA также требует
собственных фактических девяти Tests jobs, Docs и audit по полным логам.
Перед итоговым ответом подтвердить чистое дерево, подписанные коммиты и
HEAD=origin/main. Новый release/tag/PyPI upload не выполнять.
