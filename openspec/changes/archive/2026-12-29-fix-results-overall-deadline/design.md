## Context

Сейчас @retry_pg заново вызывает get_result и создаёт deadline каждой попытки.
transaction(pool) использует ещё один retry_pg в getconn и timeout пула.
Psycopg pool поддерживает публичный getconn(timeout=seconds) с ограничением
ожидания соединений и внутреннего reconnect; значение 0 не выдаёт даже готовое
соединение. LISTEN и очистка уже реализованы transaction(connection).

## Goals / Non-Goals

Ограничить управляемые ожидания блокирующего чтения одним бюджетом. Не менять
поведение других пользователей utils.getconn/transaction и мутаций хранилища.
Не вводить фоновые потоки, async API и принудительное прерывание произвольного
пользовательского pool check callback либо зависшего сетевого SQL-вызова.

## Decisions

- Вычислять monotonic deadline один раз до первой попытки. Положительный остаток
  передавать напрямую pool.getconn(timeout=...), обходя вложенный utils.getconn.
- Повторять только прежние disconnect errors, сохранив максимум десять попыток.
  Переиспользовать Tenacity policy неблокирующего helper через copy с обрезанным остатком backoff.
  До каждой попытки и после acquisition/query проверять исходный deadline.
- Использовать transaction(connection, listen=channel) и finally putconn.
  Он сохраняет autocommit внешнего пула, освобождает LISTEN и отбрасывает
  закрытое соединение. После разрыва повторно подписываться на тот же UUID.
- PoolTimeout блокирующего acquisition преобразовывать в ResultTimeout(UUID).
  Не повторять ResultMissing, ResultTimeout, ResultCancelled и ошибки вне
  прежнего retry predicate; его набор OperationalError сохраняется.
- Неблокирующий путь оставить на прежнем retry_pg и transaction(pool).
  Нулевой/отрицательный blocking timeout сразу завершать ResultTimeout:
  ожидание подключения ради snapshot противоречило бы нулевому бюджету.

## Risks / Trade-offs

Синхронный SQL, pool check и cleanup имеют накладное время; timeout не является
принудительной отменой произвольного callback или отказавшего сетевого стека.
Их не запускать повторно после deadline; настраивать libpq timeouts отдельно.
Не менять timeout/read-only session settings внешнего пула. Регрессии проверяют
остаток бюджета, ограниченный backoff, насыщенный пул, настоящий разрыв сессии,
внутренние неуспешные pool checks и отсутствие утечек/подписок.

## Migration Plan

DDL и обновления зависимостей не нужны. Указать в API/CHANGELOG, что blocking
нулевой timeout теперь всегда ResultTimeout; для немедленного snapshot есть
block=false. Откат — предыдущий код Results, схема и уведомления совместимы.
