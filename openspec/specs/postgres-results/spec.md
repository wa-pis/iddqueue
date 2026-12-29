## Purpose

Определить получение результатов и ошибок задач из PostgreSQL с ограниченным сроком хранения, блокирующим ожиданием и поддержкой больших значений.

## Requirements

### Requirement: Results and task failures
Backend SHALL возвращать сохранённый результат задачи и передавать сохранённую ошибку через стандартный контракт результатов Dramatiq.

#### Scenario: Stored result
- **WHEN** задача успешно завершена с сохранением результата
- **THEN** запрос результата возвращает исходное значение

#### Scenario: Stored exception
- **WHEN** задача завершилась ошибкой без дальнейших retries
- **THEN** запрос результата поднимает ResultFailure

### Requirement: TTL independent of database timezone
Backend SHALL считать истёкший результат отсутствующим. Срок хранения SHALL отсчитываться от текущего момента независимо от часового пояса сессии PostgreSQL.

#### Scenario: Expired result
- **WHEN** результат запрошен после истечения TTL без блокирующего ожидания
- **THEN** запрос поднимает ResultMissing

#### Scenario: Non-UTC timezone
- **WHEN** результат сохранён с TTL 60000 миллисекунд в сессии с часовым поясом Europe/Samara
- **THEN** он доступен сразу после сохранения и не истекает из-за смещения часового пояса

### Requirement: Blocking waits and precise timeout
Backend SHALL учитывать blocking timeout в миллисекундах без округления до
секунд одним monotonic deadline от начала вызова: пул, reconnect/backoff и
NOTIFY используют остаток бюджета. По исчерпании SHALL выдаваться
ResultTimeout(UUID); новое ожидание после deadline MUST NOT начинаться.
Допустимы накладные расходы текущих синхронных SQL, pool check и cleanup;
принудительная отмена сетевого I/O не гарантируется.

#### Scenario: Subsecond timeout
- **WHEN** отсутствующий результат запрошен с block=true и timeout=100
- **THEN** ожидание завершается ResultTimeout примерно через 100 миллисекунд с допустимым накладным временем выполнения

#### Scenario: Zero timeout
- **WHEN** результат запрошен с block=true и timeout=0
- **THEN** вызов сразу возвращает ResultTimeout без обращения к пулу и без перехода к таймауту по умолчанию

#### Scenario: Exhausted connection pool
- **WHEN** все соединения пула заняты дольше оставшегося бюджета blocking get_result
- **THEN** вызов выдаёт ResultTimeout в пределах бюджета без ожидания полного timeout пула

#### Scenario: Pool acquisition consumes budget
- **WHEN** соединение выдано после части общего бюджета, а результата ещё нет
- **THEN** ожидание результата использует только оставшееся время

#### Scenario: Repeated disconnects
- **WHEN** LISTEN-сессия разрывается несколько раз или полученное соединение неисправно
- **THEN** повторы и backoff ограничены исходным deadline, а не новым бюджетом каждой попытки

#### Scenario: Recovery within budget
- **WHEN** после разрыва связи новое соединение и сохранённый результат доступны до deadline
- **THEN** вызов получает результат и возвращает соединение с очищенной подпиской в пул

#### Scenario: Subsequent caller after timeout
- **WHEN** blocking вызов завершился по timeout, а следующий вызов использует тот же пул
- **THEN** соединения не потеряны и следующий вызов может получить результат

#### Scenario: Nonblocking snapshot
- **WHEN** результат читается с block=false
- **THEN** сохраняется прежнее чтение без ожидания результата, включая ResultMissing для отсутствующего результата и ResultCancelled для отменённого

### Requirement: Large blocking results
Backend SHALL возвращать полный результат, превышающий лимит payload NOTIFY, как при обычном чтении, так и при блокирующем ожидании.

#### Scenario: Large result arrives during wait
- **WHEN** после начала ожидания сохраняется результат из 10000 символов «ж»
- **THEN** ожидание завершается и возвращает полное значение без ошибки размера уведомления

### Requirement: Canonical result identifiers

Backend SHALL использовать канонический UUID для ожидания, сохранения и
уведомления об отмене в пределах выбранной схемы и префикса.

#### Scenario: Equivalent UUIDs
- **WHEN** сообщение и запрос отмены используют одно значение UUID в разном регистре
- **THEN** ожидающий клиент получает уведомление в своём канале и видит ResultCancelled

#### Scenario: Stored result and alternate UUID spelling
- **WHEN** результат сохраняется для сообщения, а ожидающий клиент использует тот же UUID в верхнем регистре или без дефисов
- **THEN** клиент пробуждается от уведомления и получает сохранённый результат

#### Scenario: Result wait resumes after disconnect
- **WHEN** PostgreSQL-сессия ожидающего клиента разрывается до сохранения результата
- **THEN** backend открывает новую сессию, повторно подписывается на канонический канал и получает результат после сохранения

#### Scenario: Pending or cancelled result
- **WHEN** backend выдаёт ResultMissing, ResultTimeout или ResultCancelled
- **THEN** строковое представление исключения содержит UUID без аргументов задачи
