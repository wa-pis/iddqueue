# Независимое review

Baseline: `8dec2806c78ee34ab7126679a71974f1294e715e`.
Новый runtime-дефект не подтверждён; проверяется существующий fallback пути
at-least-once. Независимый reviewer одобрил финальный SHA256
`04bc77acae83126629ce42c55a6a22f61839f467610ec65ca4ec4d1bd7c8c367`,
planning artifacts и документацию, без блокеров.

| Наблюдение | Серьёзность | Решение |
| --- | --- | --- |
| Прежние scan tests отпускают owner до scan, reconnect/crash tests восстанавливают listener или новый worker | P2 приоритет покрытия, нового дефекта нет | Проверяется уже живой reader, отбросивший locked hint, без нового уведомления |
| Поздний исходный NOTIFY может скрыть отсутствие fallback | Риск ложного теста устранён | Настоящий bounded poll получает точный UUID до skip/terminate; post-kill no-scan control пуст |
| pg_terminate_backend сигнализирует завершение асинхронно | Риск гонки устранён | Ограниченный по времени controller lock/unlock доказывает освобождение перед claim |
| Детерминированный тест мог выглядеть как обещание срока восстановления | Низкая, точность документации | Test-only выбор ветки; docs сохраняют вероятностный scan, at-least-once и отсутствие SLA |

Тест не подменяет SQL, claim или notification wait. Spy вызывает настоящий
fetch; control с пропущенным snapshot выполняется только частным плагином.
Четыре сессии изначально различны; завершается только точный owner consume PID
с database/role/application guards. Две reader-сессии и owner listener остаются
прежними. ACK/state=done/lock availability проверяются настоящим SQL.
ExitStack закрывает reader/owner, затем broker и только свою схему.

Для DQ сравниваются фактические returned queue/options/ETA. Это прямой
consumer claim, не доказательство запуска actor до ETA. Exactly-once,
принудительное прерывание actor I/O и новый recovery deadline не вводятся.
Runtime/API/DDL/deps/version/матрица и лицензия/upstream credits сохранены.

Независимо перечитаны все шесть repeat logs и восстановленный прогон:
14 корректных proof records, normal/DQ и 2 passed в каждом запуске. Оба
negative cases падают именно на отсутствии reclaimed message, без setup/
teardown ошибок. Частный плагин меняет только in-memory class method;
исходный SHA после всех запусков сохранён.
