# Независимое review контроля claim/ACK

## Scope

Проверены baseline3b5d514, FETCH_PENDING и последующий consumer/ACK путь,
старые raw и неизменённый benchmark, новый bounded tool и29unit cases,
200полных измерительных процессов и пересчёт результатов. Разные участники
независимо проверили метод, данные и compatibility; производственные изменения
не вносились для получения желаемого результата.

## Findings

1. **P2 — недостаточная изоляция исходного короткого окна.** Полный scan
   оплачивает relation writes до timer, UUID scan — частично внутри блоков.
   Прямые backend counters подтверждают распределение стоимости в текущем
   synthetic dataset. Добавлены total1000, блоки499/500, timestamps/order trace,
   factorial controls, counterbalanced repeat и отдельная диагностика.
   Новый протокол делает границы и объём измеряемой работы явными;
   точная доля прежних5–11% не восстановлена.
2. **P3 — различие estimands.** Отношение отдельных медиан математически
   допустимо, но не равно медиане парных отношений. Оба показателя и все пары
   сохранены; unit regression закрепляет различие и исключение warmups.
   Старые результаты не заменены новым estimand.
3. **P3 — CHECKPOINT/time confounds.** CHECKPOINT меняет FPI/WAL, а fixed sleep
   не matched-time control. Уточнены design/docs, выполнены idle repeats,
   вывод не приписан одному фактору по корреляции.
4. **P3 — counts не равны latency.** Дополнительный заранее объявленный
   post-data профиль с session timing показал малую прямую relation-write
   стоимость и большие колебания WAL write time. Он опровергает достаточность
   простого объяснения количеством dirty writes и не подменяет primary rates.

## Implementation review

Opt-in guard проверяется до connect; нужны wholly disposable PG19 и0otherclients.
CHECKPOINT cluster-wide явно описан. Работа ограничена fixtures/размерами/
pairs/child timeouts, существующие outputs не перезаписываются. Cleanup удаляет
только собственную marked schema после owner/marker/alone guard.

Backend flush локален: каждый собственный idle connection запрашивает flush,
observer очищает snapshot. Role PID и stats reset проверены; relation I/O,
WAL-file I/O и generated WAL не смешиваются. Primary не содержит intermediate
statistics/ps; intrusive profile не считается acceptance. Tests проверяют
guards, ordered pairing, расчёт и границы фаз на Python3.15/3.10.

Runtime regression не удовлетворяет заранее заданному критерию двух settled
repeats. Public MessageProxy, authoritative claim, retry/cancellation,
LISTEN/reconnect, session locks и API не менялись. Runtime, DDL, dependency
manifest/lock, matrix и лицензия побайтово совпадают с baseline. Общая
эквивалентность любых реальных нагрузок этими синтетическими samples не доказана.

Локальные full gates, actual9CI/Docs/audit и cleanup подтверждены в evidence.md;
подготовленный workflow не является результатом исполнения. Все P3 уточнения
применены; полные данные и исходный runtime сохранены.
