# Tests без повторного push для Dependabot

## Scope and review

База — main 4dcff19b4e60fdca434592daff2aec55cd4a5e17. Его незавершённые в
предыдущей сессии [Tests](https://github.com/wa-pis/iddqueue/actions/runs/52479768707),
[Documentation](https://github.com/wa-pis/iddqueue/actions/runs/52479768616) и
[manual audit](https://github.com/wa-pis/iddqueue/actions/runs/52479800292)
фактически завершились success до начала этого изменения.

В tests.yml добавлены только branches-ignore: ['dependabot/**'] и tags: ['**'].
Универсальный tag pattern сохраняет имена со slash. Подтверждено по
[официальной семантике GitHub](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#onpushbranches-tags-branches-ignore-tags-ignore).
Один branches-ignore без tags отключил бы прежние tag pushes. Actor/job if и
новые concurrency правила не добавлены.

Независимое read-only ревью и PyYAML BaseLoader сравнили весь workflow с базой:
вне on.push полная структурная идентичность. Сохранены девять сочетаний,
PR/manual events, fail-fast=false, timeout 15min, gate, services, Actions SHA,
permissions, checkout persist-credentials=false и concurrency. Runtime/SQL,
pyproject/lock, тесты и версия пакета не изменены. Пользовательский changelog
не пополнялся внутренним CI журналом согласно main spec.

## Event policy verification

Статически проверены 12 случаев против выбранных patterns; это не эмулятор
всего GitHub Actions и не утверждение о созданных живых событиях:

| Событие/ref | Tests |
| --- | --- |
| push branch dependabot/uv/group, dependabot/github_actions/group | исключён |
| push branch main, feature/example, dependabot, Dependabot/example, feature/dependabot/example | сохранён |
| push tag v-example, releases/example, dependabot/example | сохранён |
| pull_request из dependabot/uv/group | сохранён без новых фильтров |
| workflow_dispatch на dependabot/uv/group | сохранён без новых фильтров |

Развёрнутая матрица точно равна 3.10/3.13/3.14 × PostgreSQL 14/18 плюс
3.15/14, 3.10/19 и 3.15/19. Временный JSON проверки сохранён вместе с локальными
логами; постоянный тест, копирующий две строки YAML, не добавлялся.

[Выбор workflow по commit/ref](https://docs.github.com/en/actions/concepts/workflows-and-actions/workflows)
означает, что старые bot branches используют прежний YAML, пока не получат
новый main. Namespace dependabot/ резервируется за bot branches; push человека
в таком namespace тоже исключается, PR/manual остаются. Существующие PR #4/#5/#7
не менялись нами. Теги/пробные PR не создавались. Эта граница описана в
docs/dependencies.md и design, не выдаётся за ретроактивное изменение старых runs.

## Local verification

Новый выделенный PostgreSQL 19.0, PGDATA
/private/tmp/iddqueue-dedup-jlx7ihv9/pgdata19, host 127.0.0.1, port 55444,
db postgres, user agrudin, IDDQUEUE_TEST_DATABASE=dedicated. Схемы проекта и
functest.witness подготовлены; существующие рабочие БД не использованы.
Python 3.15.3/uv 0.14.0, отдельный temp venv; исходная .venv не менялась.

Статическая event policy, независимое ревью, git diff --check, check_docs,
strict MkDocs и strict OpenSpec (20 items) прошли. Точные locked Ruff и
uv lock --check успешны; pytest tests/unit tests/func — 260 passed in 61.23s.
Все команды выполнены с binary/monitoring extras и fastapi-example/docs groups.
Полный scripts/check_release.sh также exit 0: 260 passed in 62.12s; lock/sync,
pip check, расширенный Ruff, async example, docs/MkDocs/OpenSpec, build/LICENSE,
три чистые установки wheel вне checkout (base/monitoring/sqlalchemy) и quickstart.
Это рабочее дерево с новым filter поверх 4dcff19, не проверка исходного baseline.
После gate других client connections нет. Свой кластер штатно остановлен
после проверки PID 52435, точного пути/порта/PG_VERSION=19; после удаления
postmaster.pid удалён только свой pgdata19. Другие кластеры не затронуты.

- wheel SHA256: 49bcdb51717eae337e4a5b5e6e9be987d3a4d8b6278b9da442a53cf903550e9e
- sdist SHA256: d4f5dbc2bdb6819268cd710b3a918b857199405f6dec05e80dabebec8663c8ad

## GitHub CI

[Feature 8e7bea4](https://github.com/wa-pis/iddqueue/commit/8e7bea448144bee98bc12a01961968b9bdb4eb42)
отправлен обычным push в main. На точном SHA с первой попытки прошли
[Tests 52573282127](https://github.com/wa-pis/iddqueue/actions/runs/52573282127),
[Documentation 52573282192](https://github.com/wa-pis/iddqueue/actions/runs/52573282192)
с build/deploy и [Dependency audit 52573282145](https://github.com/wa-pis/iddqueue/actions/runs/52573282145).
Audit проверил 54 lock records и два tools, ноль vulnerabilities/adverse statuses,
предупреждения не скрывались.

| Python | PostgreSQL | pytest | Release gate |
| --- | --- | --- | --- |
| 3.10.22 | 14.25 | 256 passed in 64.35s | [success](https://github.com/wa-pis/iddqueue/actions/runs/52573282127/job/162670714749) |
| 3.10.22 | 18.7 | 256 passed in 72.54s | [success](https://github.com/wa-pis/iddqueue/actions/runs/52573282127/job/162670715306) |
| 3.10.22 | 19.0 | 256 passed in 64.27s | [success](https://github.com/wa-pis/iddqueue/actions/runs/52573282127/job/162670715241) |
| 3.13.18 | 14.25 | 260 passed in 79.97s | [success](https://github.com/wa-pis/iddqueue/actions/runs/52573282127/job/162670715173) |
| 3.13.18 | 18.7 | 260 passed in 69.69s | [success](https://github.com/wa-pis/iddqueue/actions/runs/52573282127/job/162670715426) |
| 3.14.11 | 14.25 | 260 passed in 81.85s | [success](https://github.com/wa-pis/iddqueue/actions/runs/52573282127/job/162670715134) |
| 3.14.11 | 18.7 | 260 passed in 70.89s | [success](https://github.com/wa-pis/iddqueue/actions/runs/52573282127/job/162670715331) |
| 3.15.3 | 14.25 | 260 passed in 69.71s | [success](https://github.com/wa-pis/iddqueue/actions/runs/52573282127/job/162670715085) |
| 3.15.3 | 19.0 | 260 passed in 83.82s | [success](https://github.com/wa-pis/iddqueue/actions/runs/52573282127/job/162670715246) |

Каждый job подтвердил реальные runtime версии, Checked commit=feature SHA,
tree=clean, полный release gate и три чистые wheel profiles с quickstart.
Оба artifact SHA256 совпали с локальными выше. Python 3.10 сохраняет прежний
marker четырёх FastAPI cases; остальные 256 выполняются. Исключений тестов,
rerun или ослабления gate не понадобилось.

Main spec точно синхронизирован с пятью сценариями delta; change архивирован
после этих проверок. Последующий коммит закрытия меняет только OpenSpec,
проверяется отдельно после push; эта таблица относится к feature SHA.
Публикация, новые версии, release/tag и автослияние не выполнялись.
