## Context

Существующий tests.yml использует cartesian matrix 3×2 и один check_release.sh.
Gate уже проверяет краши, locks, Results/reconnect, async и установленные wheel.
Python requirements >=3.10,<4 и Ruff py310 не требуют изменения. См. proposal.md.

## Goals / Non-Goals

Подтвердить новые версии без снятия прежней совместимости и отдельных путей
облегчённых проверок. Не переходить на free-threaded Python, Psycopg dev branch,
новый ORM/драйвер, не менять PostgreSQL schema либо процедуру публикации.

## Decisions

- Сохранить исходную matrix и добавить три include записи. Девять jobs
  проверяют новый Python с самой старой и новой БД, новую БД со старым и новым
  Python. Полный продукт 4×3 увеличил бы стоимость вдвое; текущая политика
  явно перечислит девять сочетаний и не обещает отсутствующие три.
- Каждый job использует прежний полный gate, fail-fast=false и timeout 15min.
  Добавить раннюю проверку sys.version_info и PostgreSQL server_version,
  чтобы замена образа либо interpreter не дала ложного evidence.
  Закреплённые SHA Actions и permissions сохраняются.
- Psycopg stable 3.3.11 официально поддерживает Python 3.15/PG19, cp315 wheels
  остальных native dependencies доступны. Сохранять текущий lock кроме
  целевого PyYAML 6.0.3 → 6.0.5. Docs floor >=6.0.5,<7 обеспечивает cp315
  wheels и исправление CVE-2026-142207; runtime YAML не использует.
- Настоящий локальный gate выполнить на отдельной Python 3.15 среде и новом
  одноразовом PostgreSQL 19; старый Python 3.10 проверить на том же кластере
  отдельным последовательным запуском. Все девять сочетаний подтвердит CI.
- Текущие support/contribution/release guides обновить вместе с matrix.
  Исторические результаты опубликованного 0.13.0 и RC оставить неизменными.

## Risks / Trade-offs

- Три дополнительные jobs увеличивают CI на 50%; повторного workflow и
  дополнительных регулярных запусков нет. Остальные сочетания не заявлены.
- Новый interpreter/server может выявить проблему middleware, planner или
  native package: исправлять причину, не убирать тесты и не скрывать warnings.
- PyYAML advisory имеет Git-range в OSV: нулевой uv audit не заменяет проверку
  upstream release notes. YAML docs обычно доверенный; remote exploit брокера
  не заявляется. Источники и применимость сохраняются в evidence.
- Локальный PG19 собран без ICU; CI проверит официальный Linux image.
  macOS/Windows и free-threaded builds вне этой матрицы.

## Migration Plan

Runtime/DDL не меняются, пользователям миграция не нужна. Новый docs lock
устанавливается штатным uv sync --locked. Откат — feature-коммит целиком;
данные, существующие Python и PostgreSQL продолжают использовать прежний API.
Commit/push выполняются после локальных проверок; успешный remote CI записать
отдельно и архивировать change. Release, tag и PyPI не публиковать.
