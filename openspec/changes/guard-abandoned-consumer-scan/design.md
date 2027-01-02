## Context

Baseline — чистый `8dec2806c78ee34ab7126679a71974f1294e715e`, совпавший с
origin/main после fetch. Мотивация — в Why proposal.md. Проверены roadmap,
postgres-broker/consumer-consistency specs и завершённые changes.

`PostgresConsumer.__next__` иногда сканирует SQL после пустого ожидания
уведомлений. `CONSUME_ONE` допускает повторный claim оставленной consumed
строки через session advisory lock. Старые тесты сканируют после закрытия
владельца, восстанавливают listener либо запускают новый worker. Они не
проверяют steady reader, уже пропустивший hint при удерживаемой блокировке.

## Goals / Non-Goals

Закрепить существующую страховочную ветку доставки и её завершение через
ACK. Тест выбирает ветку детерминированно, не измеряет вероятностное время
восстановления. Повторный запуск actor после потери lock допускается
контрактом at-least-once; exactly-once и новый deadline не вводятся.

## Decisions

- Один новый функциональный модуль, два параметра: normal и DQ. Изолированные
  schema/prefix, синтетическое сообщение, собственные controller/owner/reader.
  Новые зависимости, subprocess actor и benchmark tooling не нужны.
- Подписать оба consumer до enqueue. Owner получает задачу обычным claim;
  reader настоящим bounded poll получает исходный NOTIFY с её UUID, затем
  обычным next пропускает заблокированную задачу. Проверить исчерпанный hint,
  пустой in_processing reader и отсутствие преждевременного scan.
- Случайный recovery scan сначала выключен тестовым dispatcher для randint;
  auto_purge остаётся выключенным. Нельзя подменять SQL, consume или ожидание
  уведомлений. Наблюдающий spy для fetch вызывает исходный метод.
- Завершить только известный consume PID owner с проверкой database, role и
  application_name. Успешный pg_terminate_backend ещё не доказывает освобождение
  locks: controller получает тот же advisory lock с ограниченным SQL timeout
  и сразу освобождает его. Owner после terminate не переподключается;
  его отдельная LISTEN-сессия остаётся живой.
- При выключенном scan reader после смерти owner по-прежнему не получает
  задачу: это внутренний контроль отсутствия нового hint, а не новый API
  запрет на иные варианты восстановления. Затем выбрать только существующую
  ветку randint(0,300)==0 и вызвать обычный next. Реальный SQL scan ровно один,
  возвращается прежний UUID и сохранённый payload/options; обе сессии reader
  имеют прежние PID. ACK/purge завершает строку и освобождает lock.
- Для DQ использовать возвращённые enqueue queue/ETA и проверять прямой
  consumer claim; запуск actor до ETA не утверждается.
- Connect/statement/lock timeouts и pytest timeout ограничивают ошибочные
  пути. Синхронизация не использует sleeps. Proof JSON печатается только
  после всех assertions; fixture закрывает consumer/pool и удаляет свою схему.
- По три повтора на Python 3.15 и 3.10, затем частный negative control:
  пропустить snapshot fallback scan только в памяти тестового процесса.
  Оба случая должны упасть на отсутствии reclaimed message; setup/import
  ошибки не считаются результатом. Обычный прогон после контроля снова green.

## Risks / Trade-offs

- Поздний исходный NOTIFY может скрыть fallback → до terminate явно проверить
  его реальное получение и исчерпание при живом owner.
- Асинхронный terminate может дать гонку lock release → bounded SQL lock/unlock.
- Ошибка выбранной вероятностной ветки может дать ложный успех → контролировать
  ноль scan до выбора, ровно один после и устойчивые reader PID.
- Изменение теста может выглядеть как новое обещание recovery → docs сохраняют
  probabilistic/no-SLA и at-least-once; specs явно skipped.

## Migration Plan

Применить тесты только после planning ready. Выполнить целевые повторы,
negative control и оба штатных release gate на свежем dedicated PostgreSQL 19
с Python 3.15/3.10. Отправить подписанный feature-коммит в main, проверить
фактические девять CI jobs, docs и audit по полным логам. После guarded cleanup
собственной БД записать фактическое закрытие и архивировать change штатной
командой. Проверить собственный CI OpenSpec-only закрывающего коммита.
Новый release/tag/upload не создаётся. Runtime править только при доказанном
дефекте с предварительным уточнением design и evidence.
