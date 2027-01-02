## Why

После закрытия consumer приложение должно получить обратно ёмкость своего
пула, а оставленные задачи — стать доступны другому consumer. Существующий
close-test проверяет один lock после requeue без открытого LISTEN; совместное
освобождение двух сессий при потере listener пока не проверено.

## What Changes

- Добавить два bounded real-PostgreSQL случая: закрытие consumer с живым
  LISTEN и после завершения только его собственной LISTEN-сессии.
- Проверить три удерживаемых message locks, возврат всех трёх слотов внешнего
  пула, отсутствие подписок и последующий reclaim/ACK новым consumer.
- Кратко пояснить владение пулом и закрытие consumer в deployment guide;
  записать фактические проверки и приоритет P2 в roadmap.

## Capabilities

### New Capabilities

Нет.

### Modified Capabilities

Нет. `postgres-broker / Connection lifecycle` уже требует освобождения locks
и подписок при остановке consumer и сохранения чужого пула. Новое поведение
не вводится; `skip_specs: true`. Runtime исправлять только при доказанном
дефекте с соответствующим уточнением артефактов.

## Impact

Один функциональный модуль и документация/OpenSpec; стоимость сопровождения
низкая. Сохраняются API, at-least-once, Python >=3.10, девять CI сочетаний,
SQL/DDL, зависимости, лицензия и upstream credits. Закрытие не обещает requeue:
новый consumer должен подобрать оставшиеся `consumed` строки обычным scan.
Новый release/tag/PyPI upload не входит в задачу.
