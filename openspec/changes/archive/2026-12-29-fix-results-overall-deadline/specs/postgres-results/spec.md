## MODIFIED Requirements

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
